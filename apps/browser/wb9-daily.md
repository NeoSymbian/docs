<!-- SPDX-License-Identifier: Apache-2.0 -->
# WB9: a browser for daily use

Part of [Web browser](README.md) · Status: active · Updated: 2026-12-10

WB7 and WB8 made the chosen sites and video work on the Pixel. WB9 is what's still in the way of using the browser
every day: memory, speed, input and tabs, and the end of WB7. It runs as four lanes in parallel (agents in their own
worktrees, the main session merging, building ARM images and testing on the Pixel).

**Owner's decisions (2026-12-09):**
- **Scope:** the daily-use round below. Venus VN5–VN6 (hardware decode) come after it.
- **Memory:** raise NEOWEBE's heap cap first (512 MB → 1 GB). A budget and tab eviction come later.
- **JIT:** on by default if jssuite passes and the four sites load faster with it; the setting keeps an off switch.
- **Passwords:** stay plain text in the engine's cage; encryption comes in its own round, with the Wi-Fi keys.

## Stages

| Stage | What | Lane |
|---|---|---|
| WB9a memory | Heap cap 1 GB; a heap line on the debug log every 30 s; a finished or paused-and-hidden video frees its buffers | main session |
| WB9b speed | The JIT on by default (if faster) with a switch in the Browser's settings; scrolling toward 30 fps (the composite straight into NEOWEB's surface, as video does); the chrome hides on scroll (`ChromeScroll`) | agent B |
| WB9c input and tabs | contenteditable gets the keyboard; `<select>` lists and link URLs past one 4 KiB event; page events carry the tab id (protocol 1.8); the tab list is kept across Quit; the ←/→ history list | agent C |
| WB9d video | 720p H.264 full screen at 25 fps (the conversion split across two cores, as Files' Helper does); the WB7f gate | agent D, then the main session on the phone |

## WB9a: memory

**Found 2026-12-09:** in one engine, a 720p video, then GitHub, BBC and Reddit ran NEOWEBE out of its 512 MB heap
(`memory allocation of 2144 bytes failed`, then Page crashed).

**The change:**
- `heap=0x40000000` in NEOWEBE's `exes.txt` line, if the process's address space takes it; else the largest that
  does, measured.
- `neowebe: heap N MB used, M MB committed` every 30 s, to see growth per site.

**The gate:** the same session (video, GitHub, BBC, Reddit, YouTube) without a crash.

## WB9b: speed

- **The JIT:** WB8d's Baseline JIT (no Ion) behind `C:\Private\e0007008\jit.on`. The phone times it off → on → off on
  YouTube, GitHub, Reddit and BBC. If it's faster, the default flips and the Browser's settings get a
  "JavaScript JIT" switch.
- **Scrolling:** today 15–18 fps. The composite (about 45 ms full screen) and two copies (engine 6 ms, NEOWEB 8 ms)
  are the cost. The plan: SWGL composites straight into NEOWEB's surface chunk (WB7c's handle path), and WebRender's
  threaded software compositor spreads the tiles over the cores.
- **The chrome hides on scroll:** `ChromeScroll` (built, host-tested) driven by Servo's scroll offsets.

## WB9c: input and tabs

- contenteditable elements get the keyboard (Servo's focus of an editing host, as for `<input>`).
- `<select>` options and link URLs longer than one 4 KiB event go in parts.
- Page events and frames carry the tab id (protocol 1.8), so a fast tab switch or a popup can't mix them up.
- The tab list is saved on Quit and restored on start.
- Long-pressing ← or → shows that tab's history list.

## WB9d: video

- **25 fps:** the converter splits each picture's rows over two cores (CPU 6 and CPU 5), as Files' Helper does with
  `yuv::draw_rows`.
- **The WB7f gate** (on the Pixel): Commons WebM and MP4 with sound; m.youtube.com through MSE, full screen; a
  10-minute soak with TSENS; STDTEST's seven `smp` checks ×3; the UI and the modem.

## Results

Filled in as the lanes land.
