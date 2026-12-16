<!-- SPDX-License-Identifier: Apache-2.0 -->
# WB10: the browser's remaining parts

Part of [Web browser](README.md) · Status: active · Updated: 2026-12-12

WB7–WB9 were merged on 2026-12-11. WB10 is everything still left: the checks WB9 still owes on the phone, memory,
logins, page-load speed, the end of video, the rest of the JIT, and a few app items. It runs in four waves of agent
lanes, each in its own worktree. The main session merges, builds the ARM images and tests on the Pixel. A wave is
merged once it passes on the Pixel by RAM boot; installing it is a separate decision.

**Owner's decisions (2026-12-11):**
- **Scope:** every track below, in the order *stability first*.
- **Memory:** a budget that evicts tabs, and the heap cap raised to 1 GB with kernel address-space work.
- **Eviction:** drop the least-recently-used hidden tab's page but keep its address, history and card, and reload it
  when the tab is shown. The visible tab and a tab playing sound are never evicted.
- **Page loads:** measure first, then under 10 s for Wikipedia, GitHub, BBC and Reddit.
- **Google sign-in:** try a common mobile user agent for `accounts.google.com`. If Google still refuses, note it and
  gate on GitHub plus one more site.
- **Video:** a NEON converter now, with Venus VN5–VN6 in a parallel lane.
- **JavaScript:** fix the JIT flush across cores, then Ion and WebAssembly.
- **Passwords:** encrypted with a random 256-bit key held by a new key server, `KEYSTORE.EXE` (AES-GCM seal and
  unseal). Wi-Fi's saved keys use it too. This guards against copying files off C:, not against a rooted phone.
- **Extras:** reading mode; Files opens a download (a page for a file another app opens); downloads and uploads can
  start in the Memory card folder.

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| WB10a | Owed checks: the controls after a full-screen video ends, contenteditable's keyboard, a 300-option `<select>`, the long one-engine session | open | — | wave 1, image `wb9m` |
| WB10b | Memory: a heap line every 30 s, heap pressure → tab eviction (protocol 1.10), the heap cap at 1 GB (kernel address space) | open | — | wave 1 |
| WB10c | The JIT's code flush reaches every core (WB8d's left item) | open | — | wave 1 |
| WB10d | Logins: per-tab JavaScript switch and cookie rule applied, GitHub (+ Google) sign-in kept across restarts, `set2-app-browser` | open | — | wave 2 |
| WB10e | `KEYSTORE.EXE`: sealed passwords and Wi-Fi keys | open | — | wave 2 |
| WB10f | Page loads under 10 s: timing per phase first, then the biggest costs | open | — | wave 2 |
| WB10g | A NEON YUV → RGB converter in `neo-format-media` (browser and Files) | open | — | wave 3 |
| WB10h | Venus VN5–VN6: hardware H.264/VP9 decode (hardware/venus.md) | open | — | wave 3, parallel |
| WB10i | Ion (the optimising JIT) on ARM32 | open | — | wave 4 |
| WB10j | WebAssembly without POSIX signals | open | — | wave 4 |
| WB10k | Reading mode, Files opens downloads, Memory card start folder | open | — | wave 4 |
<!-- /stages -->

WB7f (the video gate) closes in wave 3, after WB10g.

## Wave 1: stability

- **WB10a** (main session, on the Pixel): run image `wb9m` (in `private/wb9-run`). Check the controls when a
  full-screen video ends, contenteditable's keyboard and a 300-option `<select>`. Then one engine for the whole
  session: video, then GitHub, BBC, Reddit, YouTube and Wikipedia.
- **WB10b:**
  - `neowebe: heap N MB used, M MB committed` every 30 s.
  - The engine reports heap pressure (protocol 1.10). NEOWEB evicts the least-recently-used hidden tab: its webview
    goes, but its address, history and card stay, and it reloads when shown.
  - **1 GB:** at 768 MB the process has no room left for NEOWEB's 9 MB surface chunk ([wb9-daily.md](wb9-daily.md#results)).
    Find where the address space goes in the flexible memory model (ILP32) and change the layout, then set
    `heap=0x40000000`.
- **WB10c:** `FlushExecutionContextForAllThreads` assumes the instruction barrier reaches every core, but the other
  cores never run an `isb`. Make the flush reach all cores (through the kernel), with a test.
- **The gate:** the long session at 1 GB with no "Page crashed"; evictions show in the log; jssuite with the JIT on;
  STDTEST's seven `smp` checks ×3.

## Wave 2: daily use

- **WB10d:** per-webview prefs in the Servo fork, so the JavaScript switch and the third-party cookie rule actually
  apply. The gate is GitHub sign-in, still signed in after an engine restart; then Google as decided above. NEOSET
  gets the Browser page (`set2-app-browser`).
- **WB10e:** `KEYSTORE.EXE` in neohw, with a UID from the 0xE0003xxx block. It keeps a random key in its private cage
  and offers seal and unseal. NEOWEBE's `passwords` and WIFID's saved keys become sealed blobs, and the plain-text
  files are moved over once.
- **WB10f:** NEOWEBE logs each load's phases: DNS, connect/TLS, first byte, parse, script, style/layout, first paint.
  The biggest costs on the four sites get fixed. Likely candidates are an HTTP disk cache on C:, connection reuse or
  HTTP/2, the style and layout thread counts, and image decoding.
- **The gate:** GitHub still signed in after a restart; no plain-text password or key on C:; Wi-Fi rejoins after the
  move; the four sites under 10 s (the times go in [wb8-sites.md](wb8-sites.md#the-site-list-and-timings)).

## Wave 3: video

- **WB10g:** NEON YUV → RGB conversion beside `yuv::draw_rows`, host-tested against the scalar code. Used by the
  browser and by Files.
- **WB10h:** Venus VN5–VN6, in parallel. Its gate is 1080p30 on the Pixel; software decoding stays as the fallback.
- **The WB7f gate:** Commons WebM and MP4 with sound; m.youtube.com through MSE, full screen; a 10-minute soak with
  TSENS; STDTEST ×3; the UI and the modem; 25 fps with |A−V| p95 under 80 ms.

## Wave 4: JavaScript and extras

- **WB10i:** Ion on ARM32, over `CreateLocalCode` chunks. Run jssuite, time the four sites and note the memory it
  takes. It becomes the default only if it's faster, and only with the owner's say.
- **WB10j:** on 32-bit, SpiderMonkey's wasm already checks bounds explicitly. First find which traps still need
  signals (stack overflow, interrupts), replace that path, then turn wasm on.
- **WB10k:** reading mode (it turned out to be WB9b's chrome hiding over the page, already done; the lane added a Reading view, an Options tile showing the article alone, kept by the owner 2026-12-16); Files' page for a file another app opens;
  the Memory card as the start folder.

## Results

None yet.
