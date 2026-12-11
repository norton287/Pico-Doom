# rp2040-doom (destroyer) — agent stub

`BIBLE.md` is canonical but do **not** read it whole (~3159 tok). Find your section, then read only that:

```bash
python3 bible.py search BIBLE.md "<task keywords>"
python3 bible.py show BIBLE.md "<§number or title words>"
```

History is cold in `BIBLE-history.md` — load it only when the task is about the past: `python3 bible.py search BIBLE-history.md "<query>" --include-cold`

Non-negotiables (detail in BIBLE):
- When you change code, config, or procedures, update the owning `BIBLE.md` section in the same change; append history entries to `BIBLE-history.md`, never to `BIBLE.md`.
- Regenerate the index below when BIBLE sections change: `python3 bible.py stub BIBLE.md --hot "What it is$"`.

## ALWAYS: 1. What it is
A fork of [kilograham/rp2040-doom](https://github.com/kilograham/rp2040-doom) (shareware Doom on RP2040/RP2350)
ported to a **Pimoroni Pico Display Pack 2.0 / 2.8** (ST7789 320x240 SPI LCD + A/B/X/Y buttons), with optional
**Bluetooth gamepads** on a **Pico 2 W**. Sound isn't used (I2S still works if a DAC is wired).

- Branch: `pimoroni-display-pack`, pushed to **github.com/norton287/Pico-Doom** (`main`) via remote
  `pico-doom`. `origin` is kilograham's upstream, fetch only. Licence: GPL-2.0 (`COPYING.md`), as for all
  Doom-derived code - never add a different licence file.
- Owner's hardware: Pico 2 W + Display Pack 2.0, **8BitDo Zero 2** controller.
- Backup of the board's original MicroPython arcade: `../pico2w-backup-2026-11-22/`
  (`RESTORE_micropython_arcade.uf2` = exact 4MB flash image; `files/` = its filesystem incl. WiFi config).

---

## BIBLE.md index (read on demand; generated 2026-12-11 by bible.py stub)
- §0 [WARM] ~92tok L1: BIBLE: Pico Doom on the Pimoroni Display Pack
- §1 [WARM] ~214tok L7: 1. What it is
- §2 [WARM] ~601tok L20: 2. Build
- §3 [WARM] ~189tok L55: 3. Flash
- §4 [WARM] ~159tok L72: 4. Display + Display Pack buttons
- §5 [WARM] ~1227tok L82: 5. Bluetooth gamepads (Pico 2 W, `doom_tiny_bt`)
- §6 [WARM] ~200tok L167: 6. Bluetooth debug strip (`-DDOOM_BT_DEBUG=ON`)
- §7 [WARM] ~91tok L180: 7. Tests
- §8 [WARM] ~290tok L187: 8. Status / open items
- §9 [COLD] ~35tok L203: 9. Change log
