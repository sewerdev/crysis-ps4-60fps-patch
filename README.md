# Crysis Remastered — PS4 FPS research

[Русский](#русский) | [English](#english)

## Русский

**Рекомендуется только для PS4 Pro в рамках дальнейших экспериментов. На PS4 Pro не проверено; достижение 60 FPS не подтверждено. Для обычной PS4 не рекомендуется: в испытании наблюдалось 30–33 FPS.**

**Статус: эксперимент не дал рабочих 60 FPS.** На обычной PS4 пользователь наблюдал около 30–33 FPS. После испытаний патчи удалены с консоли. Это архив исследования, а не готовый FPS fix.

## Проверенная сборка

- Игра: Crysis Remastered, `CUSA18671`.
- `APP_VER`: `01.00` по метаданным и журналу запуска. Обозначение `V0103` в имени исходного пакета не подтверждает версию исполняемого файла.
- Платформа испытания: обычная PS4, GoldHEN.
- Исходный PKG не изменялся.

## Что пробовали

| Вариант | Изменение | Наблюдение |
| --- | --- | --- |
| AFR, цель 60 | `sys_maxfps = 60`, `r_DRMinTargetGPUTime = 16.5`, fliprate_remover | Пользователь сообщил о зависании загрузки на 100%; точная причина не установлена |
| AFR, цель 50 | `sys_maxfps = 50`, GPU target 20 ms, fliprate_remover выключен | По сообщению пользователя остался лимит 30 FPS |
| Машинный патч | Два установщика лимита 30 заменены на 60, AFR выключен | Пользователь сообщил о 30 FPS |
| Машинный патч + fliprate_remover | Дополнительно включено снятие системного flip-rate лимита | Пользователь сообщил, что выше 33 FPS не поднимается |
| Откат | Удалены XML, файл активации, два AFR-конфига и добавленные подключения плагинов для игры | Отсутствие файлов проверено по FTP; FPS после отката отдельно не измерялись |

Полноценные замеры времени кадра и контролируемое сравнение одинаковых сцен не проводились. Показания 30–33 FPS не доказывают ни снятия всех ограничений, ни конкретного аппаратного предела. Причина оставшегося ограничения не установлена.

## Что найдено в коде

Два участка получают объект `sys_MaxFPS` и передают значение через виртуальный setter. В обоих случаях код выбирает между 30 и 60 в зависимости от условия. Эксперимент меняет только непосредственное значение 30 на 60:

| RVA инструкции | До | После |
| --- | --- | --- |
| `0x0146F5CD` | `BE 1E 00 00 00` — `mov esi, 30` | `BE 3C 00 00 00` — `mov esi, 60` |
| `0x0146F5FD` | `BE 1E 00 00 00` — `mov esi, 30` | `BE 3C 00 00 00` — `mov esi, 60` |

RVA относятся к исследованному образу, не являются универсальными адресами для других сборок. XML использует уникальные сигнатуры вместо фиксированных адресов. Оба шаблона встретились ровно один раз в исходном образе. При последующей загрузке `eboot.bin` из смонтированного пути игры по FTP в этих местах наблюдались значения 60. Это подтверждает содержимое полученного файла, но само по себе не доказывает текущее состояние памяти процесса или достижение 60 FPS.

## Содержимое

- `src/build_patch.py` — автономный генератор XML из локального ELF, незашифрованного SELF или образа виртуальной памяти.
- `patches/CUSA18671.xml` — экспериментальный патч двух установщиков лимита.
- `evidence/analysis.json` — SHA-256 исходного SELF и найденные участки.
- `docs/rollback.md` — откат изменений этого эксперимента.

Исходный код игры, PKG, ELF/SELF, полные игровые конфиги, дампы, журналы консоли и бинарники сторонних плагинов не включены. «Исходники» здесь — код наших инструментов и описание изменений.

## Воспроизведение генерации

Нужен Python 3.10+; сторонние зависимости не требуются. Предоставьте собственный исполняемый файл или образ памяти:

```bash
python src/build_patch.py /path/to/eboot.bin --out build
```

Генератор ничего не отправляет на консоль и не изменяет входной файл. Он проверяет наличие ровно одного совпадения каждой сигнатуры и создаёт `CUSA18671.xml`, JSON-отчёт и файл активации. Если сигнатуры отсутствуют, повторяются либо SELF зашифрован/сжат, генерация прекращается. Извлечение PKG в этот инструмент не входит.

## Историческая схема установки

Приведена для воспроизводимости неудавшегося эксперимента. Рабочие 60 FPS не подтверждены.

1. Полностью закрыть игру и сохранить резервные копии затрагиваемых файлов.
2. Использовать официальный `game_patch.prx` и включить загрузку плагинов в GoldHEN.
3. Поместить XML в `/data/GoldHEN/patches/xml/CUSA18671.xml`.
4. Включить запись через менеджер патчей или скопировать сгенерированный `settings/0x....txt` в `/data/GoldHEN/patches/settings/`. Имя зависит от метаданных XML и полного пути файла; при их изменении его нужно пересчитать.
5. Добавить `/data/GoldHEN/plugins/game_patch.prx` в секцию `[CUSA18671]` существующего `/data/GoldHEN/plugins.ini`, сохраняя остальные записи.
6. Полностью перезапустить игру. Отдельно проверить уведомление о патче, прохождение загрузки, FPS и время кадра в одной и той же сцене.

Участки кода затрагивают установку лимита при выборе режимов. Они не гарантируют обход всех ожиданий, синхронизации, ограничений вывода или достижение постоянных 60 FPS.

## Источники и инструменты

- [GoldHEN Plugins: game_patch, AFR, fliprate_remover](https://github.com/GoldHEN/GoldHEN_Plugins_Repository)
- [Формат патчей GoldHEN](https://github.com/GoldHEN/GoldHEN_Patch_Repository)
- [qequ/ps4-pkg-unpacker](https://github.com/qequ/ps4-pkg-unpacker) — использован для извлечения после локальной корректировки выбора ключа.
- [LibOrbisPkg](https://github.com/maxton/LibOrbisPkg)
- [Capstone](https://github.com/capstone-engine/capstone) — использован при разборе инструкций.

Проект не связан с Crytek или авторами GoldHEN. Сторонние проекты сохраняют собственные лицензии; их код и бинарники здесь не распространяются.

---

## English

**Recommended only for PS4 Pro for further experimentation. Untested on PS4 Pro; 60 FPS has not been verified. Not recommended for base PS4: the reported test result was 30–33 FPS.**

### Status

This experiment did **not** produce a working 60 FPS fix. The base PS4 user reported approximately 30–33 FPS, and all experimental patches were subsequently removed from the console. This repository preserves the research and reproduction tools.

### Investigated build

- Game: Crysis Remastered, `CUSA18671`.
- `APP_VER`: `01.00`, according to package metadata and the launch log. `V0103` in the package filename does not establish the executable version.
- Tested platform: base PS4 running GoldHEN.
- The original PKG was not modified.

### Attempts and results

| Attempt | Change | Observation |
| --- | --- | --- |
| AFR, 60 FPS target | `sys_maxfps = 60`, `r_DRMinTargetGPUTime = 16.5`, fliprate_remover | User reported loading stuck at 100%; the cause was not established |
| AFR, 50 FPS target | `sys_maxfps = 50`, GPU target 20 ms, fliprate_remover disabled | User reported a remaining 30 FPS limit |
| Machine-code patch | Changed two mode-specific 30 FPS setters to 60; AFR disabled | User reported 30 FPS |
| Machine-code patch + fliprate_remover | Also enabled system flip-rate limit removal | User reported no more than 33 FPS |
| Rollback | Removed XML, activation file, two AFR configs and game-specific plugin entries added during the experiment | File removal verified over FTP; post-rollback FPS was not separately measured |

No controlled same-scene benchmark or full frame-time capture was performed. These observations establish neither complete limit removal nor a specific hardware ceiling. The remaining limitation has not been diagnosed.

### Code findings

Two code paths obtain the `sys_MaxFPS` object and pass a value through a virtual setter. Both choose between 30 and 60 conditionally. The patch changes only the immediate value 30 to 60:

| Instruction RVA | Original | Patched |
| --- | --- | --- |
| `0x0146F5CD` | `BE 1E 00 00 00` — `mov esi, 30` | `BE 3C 00 00 00` — `mov esi, 60` |
| `0x0146F5FD` | `BE 1E 00 00 00` — `mov esi, 30` | `BE 3C 00 00 00` — `mov esi, 60` |

These RVAs apply to the investigated image. The XML uses signatures rather than fixed addresses; each signature matched exactly once in the original image. A later FTP retrieval of `eboot.bin` from the mounted game path showed 60 at both locations. This establishes the contents of that retrieved file, not the current process memory or achievement of 60 FPS.

### Files

- `src/build_patch.py`: standalone XML generator accepting a local ELF, unencrypted/uncompressed SELF, or virtual memory image.
- `patches/CUSA18671.xml`: experimental patch for the two setters.
- `evidence/analysis.json`: original SELF SHA-256 and identified locations.
- `docs/rollback.md`: rollback instructions in Russian.

No game source, PKG, ELF/SELF, full game configs, dumps, console logs or third-party plugin binaries are included. The source files are the custom research tools.

### Reproduce the generated patch

Requires Python 3.10+ without third-party dependencies and your own executable or memory image:

```bash
python src/build_patch.py /path/to/eboot.bin --out build
```

The generator does not connect to a console or modify its input. It requires exactly one match for each signature and outputs XML, a JSON report, and an activation file. Generation stops if signatures are missing or ambiguous, or the SELF is encrypted/compressed. PKG extraction is outside this tool's scope.

### Historical installation procedure

This documents the unsuccessful experiment; it is not a verified 60 FPS installation guide.

1. Fully close the game and back up any affected existing files.
2. Use the official `game_patch.prx` and enable plugin loading in GoldHEN.
3. Copy the XML to `/data/GoldHEN/patches/xml/CUSA18671.xml`.
4. Enable its entry using a patch manager, or copy the generated `settings/0x....txt` to `/data/GoldHEN/patches/settings/`. Its filename depends on XML metadata and the full XML path; recalculate it if either changes.
5. Add `/data/GoldHEN/plugins/game_patch.prx` under `[CUSA18671]` in the existing `/data/GoldHEN/plugins.ini`, preserving other entries.
6. Fully restart the game. Check the patch notification, loading, FPS and frame times in a repeatable scene.

Changing these mode-specific setters does not guarantee bypassing other waits, synchronization or output limits, or maintaining 60 FPS.

### Rollback

Fully close the game. Restore any pre-existing files from backup. If created only for this experiment, remove:

- `/data/GoldHEN/patches/xml/CUSA18671.xml`;
- `/data/GoldHEN/patches/settings/0xc3d0fadac0f0aab0.txt` for this XML metadata;
- `/data/GoldHEN/AFR/CUSA18671/engine/config/console.cfg`;
- `/data/GoldHEN/AFR/CUSA18671/engine/config/orbis.cfg`.

Remove only the `afr.prx`, `fliprate_remover.prx`, and `game_patch.prx` lines added by this experiment under `[CUSA18671]`. Preserve other games and any pre-existing entries. Keep shared plugin binaries if other games use them. Restart the game to clear modifications in the previous process. The original PKG was not rebuilt.

### References and credits

- [GoldHEN Plugins](https://github.com/GoldHEN/GoldHEN_Plugins_Repository): game_patch, AFR and fliprate_remover.
- [GoldHEN Patch Repository](https://github.com/GoldHEN/GoldHEN_Patch_Repository): patch format.
- [qequ/ps4-pkg-unpacker](https://github.com/qequ/ps4-pkg-unpacker): extraction, with a local key-selection adjustment.
- [LibOrbisPkg](https://github.com/maxton/LibOrbisPkg).
- [Capstone](https://github.com/capstone-engine/capstone): instruction analysis.

Not affiliated with Crytek or GoldHEN. Third-party projects retain their own licenses; their code and binaries are not redistributed here.
