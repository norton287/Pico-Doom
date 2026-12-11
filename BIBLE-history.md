# rp2040-doom (destroyer) — BIBLE history (cold archive)

Extracted verbatim from BIBLE.md on 2026-12-11. Not auto-loaded — search it:

  python3 bible.py search BIBLE-history.md "<query>" --include-cold

Current-state reference is BIBLE.md. Append new history entries here.

---

## 9. Change log

- **2026-11-22** - Display Pack port (ST7789 driver, core-1 button state machine, debug strip), Bluetooth
  gamepad build, build fixes (commit a2908e07). Display Pack build confirmed on hardware.
- **2026-11-24** - Bluetooth confirmed on hardware with an 8BitDo Zero 2. "No pairing" was the controller not
  being in pairing mode (Select 3s on the Zero 2). Added the `DOOM_BT_DEBUG` bring-up strip; d-pad-only
  layout with behaviour-based detection (the Zero 2's d-pad arrives as the left stick and was strafing); turn
  acceleration with capped top speed for button / d-pad turning; BIBLE.md started.
  Release build verified on hardware: save/load across a power cycle works and the Zero 2 reconnects by
  itself. Published to github.com/norton287/Pico-Doom (replacing GitHub's MIT-licence initial commit).
- **2026-11-24** - Trim stage 1: removed the never-built Heretic/Hexen/Strife sources, the PC/SDL build
  (setup, textscreen except its font, pcsound, midiproc, SDL platform/net sources, OPL PC backends, win32, man,
  data, packaging), autotools, Travis, stale scripts/images and the unused TinyUSB submodule (USB builds use
  the SDK's TinyUSB). All 17 firmware binaries byte-identical to before.
- **2026-11-24** - Trim stage 2: removed the VGA (vgaboard / scanvideo) display path - `video_doom.pio`, the
  non-LCD half of `src/pico/i_video.c` (-528 lines, resolved with `unifdef -DPICO_DOOM_LCD=1`), the VGA
  CMake/build.sh options and README VGA build/pin sections. The `PICO_SCANVIDEO_*` defines stay: the LCD code
  uses them to size its text buffers. All 17 binaries byte-identical again. Host (`PICO_PLATFORM=host` / pico_host_sdl)
  builds went with it: they used the VGA path, and the README section describing them was removed.
- **2026-11-24** - Trim cleanup: removed the dead `PICO_NO_HARDWARE` (host) branches in `src/pico/i_input.c` /
  `i_system.c`, the `chocolate-doom` and host-mode leftovers in `src/CMakeLists.txt`, and the broken `.lvimrc`
  (it looked for autotools' `configure.in`); `build.sh -h` no longer prints a stray line; README lists
  `doom_tiny_bt` and points to upstream for its `upstream` branch. Firmware byte-identical again.
- **2026-11-25** - Turning/latency: measured with new `DOOM_BUTTON_DEBUG` bars (frame time, queue depth,
  press->turn). Bluetooth scanning while connected halved the frame rate (~100ms vs ~50ms avg); scanning now
  stops once a controller is ready and resumes on disconnect. Taps restored to vanilla precision (first 2 tics
  at 320, then ramp 640->896 over 6 tics).
- **2026-11-25** - whd_gen: validates the WAD header and every directory entry against the file size and names a
  damaged/truncated WAD (lump number, how many entries are bad) instead of crashing with
  "cannot create std::vector larger than max_size()". Found with a copy of Ultimate Doom whose last 1504 bytes
  (94 flat directory entries) were corrupt; good WADs convert byte-identically. Tested WADs: shareware DOOM1 ->
  1.8MB WHX; Doom II v1.9 -> 7.8MB WHD (needs a 16MB board, e.g. Pimoroni Pico Plus 2 W); Plutonia/TNT stop on
  "Mismatch in anim textures" (upstream: not yet supported).
- **2026-11-25** - New `doom_tiny_bt_usb` target (Pico 2 W): the Bluetooth build plus USB host keyboard/mouse via
  an OTG adapter. The Bluetooth target recipe moved into `add_doom_tiny_bt()`; `doom_tiny_bt` and the other
  Pico 2 W firmwares stay byte-identical. Flashed; Zero 2 confirmed, USB keyboard test pending.
