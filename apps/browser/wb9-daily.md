<!-- SPDX-License-Identifier: Apache-2.0 -->
# WB9: a browser for daily use

Part of [Web browser](README.md) · Status: active · Updated: 2026-12-10

WB7 and WB8 made the chosen sites and video work on the Pixel. WB9 is what's still in the way of using the browser
every day: memory, speed, input and tabs, and the end of WB7. It runs as four lanes in parallel (agents in their own
worktrees, the main session merging, building ARM images and testing on the Pixel).

**Owner's decisions (2026-12-09):**
- **Scope:** the daily-use round below. Venus VN5–VN6 (hardware decode) come after it.
- **Memory:** raise NEOWEBE's heap cap first (512 MB → 1 GB asked; 576 MB is what the address space takes, below). A
  budget and tab eviction come later.
- **JIT:** on by default if jssuite passes and the four sites load faster with it; the setting keeps an off switch.
  The timing came out mixed; the owner chose **on by default, with the switch** (2026-12-10).
- **webrender:** lane B's one-line change stays on the fork's `wb9b` branch, pinned by the browser (2026-12-10).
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

On the Pixel, 2026-12-10, browser `wb9-int` (images wb9g–wb9l, RAM boots; the engine on C: through phonedrop).

**WB9a memory:**
- **The cap:** 1 GB (`heap=0x40000000`) stops NEOWEBE at start (`USER 99`). 768 and 640 MB start, but leave no room to
  map NEOWEB's 9 MB surface chunk (`video surface: open -4`). **576 MB** (`heap=0x24000000`) is the most that works;
  it's in `std/exes.txt`. The real fix is a budget with tab eviction (next round).
- The 30 s heap line was not built.

**WB9b speed:**
- **Scrolling** (Wikipedia, page path straight into NEOWEB's surface, `SURFACE` with a negative turn, `Frame` buffer
  2): the engine paints a frame in 6–8 ms (it was 43–53 ms) at 41–44 frames/s; neoui shows 38–50 a second (it was
  15–18). The chrome hides on scroll. An idle page sends nothing (`0 direct`). The direct-path log lines (row
  checksums on both sides) stay.
- **Fixed on the way:**
  - a doubled page after a load: new rows repaint once in full;
  - an idle page composited about 37 times a second: webrender `wb9b` skips a composite with no dirty rectangle;
  - the engine's `load Complete N ms` line never printed: the start is now taken from the navigation command.
- **The JIT** (Baseline, no Ion; seconds from typing the address to `Load(Complete)`, fresh engine, two runs each):

  | Site | JIT off | JIT on |
  |---|---|---|
  | github.com/servo/servo | 19, 19 | 21, 23 |
  | bbc.com/news | 19, 26 | 16, 26 |
  | reddit.com/r/rust | 18, 21 | 21, 22 |
  | m.youtube.com | 15, 15 | 11, 11 |

  The loads are mostly network and layout; only YouTube's script-heavy start gains. On by default, with Settings'
  "JavaScript JIT" switch (protocol 1.9: `Prefs.jit`; the engine keeps `C:\Private\e0007008\jit.off`, read at its
  next start). Checked on the Pixel: off → `neowebe: jit off (setting)` after a restart, on → `jit on (baseline)`.

**WB9c input and tabs:**
- Protocol 1.8 (tab id on every part, events in parts): page loads, tab switches and popups behave.
- **History list:** holding ← lists the tab's pages (`HistoryList`), and picking one goes there (`Go(-1)`).
- **Tabs after Quit:** quitting from Open apps and starting again brings the tabs back, with the same current tab.
- **Fixed after the first phone pass** (`wb9c2`):
  - tab cards take the site's letter (W for en.wikipedia.org, B for www.bbc.com);
  - a card shows its own page, never the one before going back;
  - → is no longer lit on a new tab.
- Not checked on the phone yet: contenteditable's keyboard, a 300-option `<select>`.

**WB9d video:** 720p H.264 full screen holds about 23 fps (230–233 shown every 10 s, p95 34–36 ms). Splitting the
conversion over CPU 6 + CPU 3 barely helps: each half costs 20–24 ms, so memory bandwidth is the limit. 25 fps needs
Venus (VN5–VN6) or a NEON converter. The WB7f gate is still open.

**A kernel crash found on the way:** twice the phone stopped (no monitor, no shell) under the browser.
- `lastlog` showed `kernel abort (EC 3c) … esr f200deff` in `TScheduler::ReBalance`: the 2010 `__crash()` when the
  heavy-thread loop runs past its queue.
- **Cause:** a CPU whose budget `AddLoad` had floored at `EMaxedOut` (−2^28) gave a hugely negative share, which made
  the count of threads left grow. S3d's capacity-scaled budgets made that common.
- **Fix:** kernel `lb-heavy` 6b880d89 (PR #61): a maxed-out CPU takes no heavy threads. With it on the Pixel (wb9l):
  the JIT switch and tab runs, no fault. `neo kernel qemu` + a 60 s boot pass.

**Found in the soak and fixed** (`wb9d2`, not yet on the Pixel): a full-screen video that ends kept its last picture
with no controls until a tap; an end or a page-side pause now brings the controls back.

**Left for the next round:**
- **The long one-engine session at 576 MB:** video, then GitHub, BBC, Reddit, YouTube and Wikipedia. The two tries
  were spoiled by the full-screen bug above and then by the phone dropping off USB.
- contenteditable's keyboard and a 300-option `<select>` on the phone.
- The heap line; a memory budget with tab eviction.
- 25 fps full screen (Venus VN5–VN6, or a NEON converter); the WB7f gate.
- Once, after leaving full screen, a screenshot showed the status bar at 23:16 while neoui's log said 12:59. Not
  reproduced.
