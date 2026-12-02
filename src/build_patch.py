"""Reproduce an unsuccessful CUSA18671 FPS experiment; no console writes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

PATTERNS = (
    'be1e0000004c89e70f44f1ff5048498b074c89ff31f6ff5048',
    'be1e0000004c89e70f44f1ff5048498b074c89ffbe01000000ff5048',
)
REMOTE_XML = '/data/GoldHEN/patches/xml/CUSA18671.xml'


def load_image(data):
    if data.startswith(bytes.fromhex('4f153d1d')):
        count = struct.unpack_from('<H', data, 24)[0]
        elf = data[32 + count * 32:]
        segments = []
        if not elf.startswith(b'\x7fELF'):
            raise ValueError('SELF ELF header missing')
        for i in range(count):
            flags, offset, size, memory = struct.unpack_from('<QQQQ', data, 32 + i * 32)
            if flags & 0x800:
                if flags & (8 | 2):
                    raise ValueError('Compressed/encrypted SELF is unsupported')
                index = flags >> 20
                ph = struct.unpack_from('<IIQQQQQQ', elf, 64 + index * 56)
                if ph[0] in (1, 0x61000010):
                    if offset + size > len(data):
                        raise ValueError('Truncated SELF segment')
                    segments.append((ph[3], data[offset:offset + size]))
    elif data.startswith(b'\x7fELF'):
        count = struct.unpack_from('<H', data, 56)[0]
        phoff = struct.unpack_from('<Q', data, 32)[0]
        phsize = struct.unpack_from('<H', data, 54)[0]
        segments = []
        for i in range(count):
            ph = struct.unpack_from('<IIQQQQQQ', data, phoff + i * phsize)
            if ph[0] in (1, 0x61000010):
                if ph[2] + ph[5] > len(data):
                    raise ValueError('Truncated ELF segment')
                segments.append((ph[3], data[ph[2]:ph[2] + ph[5]]))
    else:
        return data
    if not segments:
        raise ValueError('No loadable segments')
    size = max(address + len(payload) for address, payload in segments)
    if size > 512 * 1024 * 1024:
        raise ValueError('Image exceeds 512 MiB limit')
    image = bytearray(size)
    for address, payload in segments:
        image[address:address + len(payload)] = payload
    return bytes(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--out', type=Path, default=Path('build'))
    args = parser.parse_args()
    data = args.input.read_bytes()
    image = load_image(data)
    evidence = []
    for pattern in PATTERNS:
        raw = bytes.fromhex(pattern)
        count = image.count(raw)
        if count != 1:
            raise ValueError(f'Expected one signature match, found {count}: {pattern}')
        evidence.append({'rva': hex(image.find(raw)), 'original': pattern,
                         'change': 'mov esi,30 -> mov esi,60'})
    title = 'Crysis Remastered'
    name = '60 FPS engine mode limits (experimental)'
    version = 'mask'
    tree = ET.Element('Patch')
    ET.SubElement(ET.SubElement(tree, 'TitleID'), 'ID').text = 'CUSA18671'
    metadata = ET.SubElement(tree, 'Metadata', Title=title, Name=name,
        Note='Research only: reported result 30-33 FPS; not a working 60 FPS fix.',
        Author='Local custom patch', PatchVer='1.0', AppVer=version, AppElf='eboot.bin')
    lines = ET.SubElement(metadata, 'PatchList')
    for pattern in PATTERNS:
        ET.SubElement(lines, 'Line', Type='mask_byte',
            Address=' '.join(f'{x:02X}' for x in bytes.fromhex(pattern)),
            Offset='+1', Value='0x3c')
    h = 5381
    for c in (title + name + version + REMOTE_XML + 'eboot.bin').encode():
        h = ((h * 33) ^ c) & 0xffffffffffffffff
    args.out.mkdir(parents=True, exist_ok=True)
    ET.indent(tree)
    ET.ElementTree(tree).write(args.out / 'CUSA18671.xml', encoding='utf-8', xml_declaration=True)
    settings = args.out / 'settings'
    settings.mkdir(exist_ok=True)
    (settings / f'0x{h:016x}.txt').write_bytes(b'1\0')
    (args.out / 'analysis.json').write_text(json.dumps({
        'input_sha256': hashlib.sha256(data).hexdigest(),
        'status': 'unsuccessful experiment; reported 30-33 FPS',
        'edits': evidence}, indent=2), encoding='utf-8')
    print(f'Generated research files in {args.out}; no console changes made.')


if __name__ == '__main__':
    main()
