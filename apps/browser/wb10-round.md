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
| WB10a | Owed checks: the controls after a full-screen video ends, contenteditable's keyboard, a 300-option `<select>`, the long one-engine session | done | 2026-12-16 | Pixel: all three, plus the long one-engine session (Results) |
| WB10b | Memory: a heap line every 30 s, heap pressure → tab eviction (protocol 1.10), the heap cap at 1 GB (kernel address space) | active | 2026-12-16 | 1 GB heap merged (kernel#64); eviction under pressure not yet seen on the Pixel |
| WB10c | The JIT's code flush reaches every core (WB8d's left item) | done | 2026-12-16 | kernel#64; jssuite 11 ok, smp 7 ok ×3 |
| WB10d | Logins: per-tab JavaScript switch and cookie rule applied, GitHub (+ Google) sign-in kept across restarts, `set2-app-browser` | active | 2026-12-16 | switch + cookie rule merged; NEOSET row merged (neoui#84); GitHub sign-in across a restart (owner types the credentials) and the row's phone look left |
| WB10e | `KEYSTORE.EXE`: sealed passwords and Wi-Fi keys | active | 2026-12-16 | KEYSTORE merged (neohw#36), Wi-Fi keys sealed; a browser password as a sealed blob not yet checked |
| WB10f | Page loads under 10 s: timing per phase first, then the biggest costs | active | 2026-12-16 | phases logged, history 2; long-session slowdown open (Wikipedia after YouTube 12.4 s vs 5.6 s cold) |
| WB10g | A NEON YUV → RGB converter in `neo-format-media` (browser and Files) | done | 2026-12-16 | files#21; NEON YUV, 5.1 Opus; WB7f gate met |
| WB10h | Venus VN5–VN6: hardware H.264/VP9 decode (hardware/venus.md) | done | 2026-12-16 | neohw#36, files#21: Venus decode in the browser; Files' own Venus playback still to see |
| WB10i | Ion (the optimising JIT) on ARM32 | done | 2026-12-16 | mozjs#7: Ion 119 ms vs 232 ms |
| WB10j | WebAssembly without POSIX signals | done | 2026-12-16 | mozjs#7: wasm without signals |
| WB10k | Reading mode, Files opens downloads, Memory card start folder | active | 2026-12-16 | built and merged (files#21); Reading view, downloads into Files and the picker's start folder not yet checked on the Pixel |
| WB10l | The page's video player: NeoSymbian controls over the picture in three sizes (wide ≥ 420 px one row, medium the seek bar above the buttons, small the big play + full screen), double tap ±10 s, buffered range, time left, playback speed 0.5–2× with the pitch kept | done | 2026-12-16 | servo#6 + browser: Pixel at all sizes; boards `br2-video-inline`, `br2-video-inline-sizes`; the owner listens to 0.5×/2× |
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

All on the Pixel 3a XL by RAM boot (images `wb10j`–`wb10n`, engines up to `wb10q`), 2026-12-12 and 2026-12-16.

**Wave 1 (stability):**
- **WB10a:** contenteditable's keyboard, a 300-option `<select>` and the controls after a full-screen video ends all
  work. The long one-engine session (video, GitHub, BBC, Reddit, YouTube, Wikipedia) ran with no crash.
- **WB10b:** the heap cap is 1 GB. The kernel's hybrid heap keeps its paged zone at most 128 MB, and a paged ReAlloc
  that doesn't fit moves to DL (kernel#64). The six-site soak peaked at 610 MB with no allocation failure. The
  address space is 2028 MB in all: the heap chunk 1152 MB, the GC at most 256 MiB (it took 512 MiB, and rayon then
  failed to start threads with EAGAIN), the JIT 32 MiB, plus the thread stacks.
- **WB10c:** `IMB_Range`'s ISB broadcast is now a build requirement (kernel#64). jssuite with the JIT gives 11 ok,
  0 failed; STDTEST's seven `smp` checks give 7 ok ×3. `neo kernel qemu` boots the UI, and `neo nkernsa qemu` ran
  900 s with no fault.

**Wave 2 (daily use):**
- **WB10d:** the per-tab JavaScript switch and the third-party cookie rule apply: an httpbin iframe's cookie is
  blocked, the page's own is kept.
- **WB10e:** Wi-Fi's saved keys are sealed by `KEYSTORE.EXE`, and Wi-Fi rejoins after the move.
- **WB10f:** each load logs its phases (`neowebe: phases …`). Servo keeps 20 session-history entries by default;
  with 2, YouTube went from 17 s to 8 s on the second visit. GitHub's pull list fell from 169 s to 17.5 s.

**Wave 3 (video):**
- **WB10h:** Venus needed `SYS_CODEC_POWER_PLANE_CTRL` after SYS_INIT: its GDSC is under hardware control, and the
  firmware stalled in ResetCore without it. The test decode runs 1080p H.264 at 48 fps, with checksums equal to
  ffmpeg's. The browser and Files start `VENUSD.EXE` when they first need it.
- **WB10g / WB7f:** 1080p H.264 full screen on Venus plays at 25 fps, |A−V| p95 30 ms. On m.youtube.com, MSE
  full screen gives 302 frames per 10 s, 0 dropped, |A−V| p95 21 ms. A 10-minute soak ran with TSENS at 52 °C
  at most. Full screen first leaked about 150 MB a minute (WebRender's frames queued while the video drew
  directly); one render a second now keeps the heap at 276–316 MB. Commons' WebM transcodes carry 5.1 Opus,
  which the decoder refused; it now mixes them down to stereo (files `neo-format-media`).

**Wave 4 (JavaScript and extras):**
- **WB10i:** jssuite `--ion` gives 11 ok, 0 failed, at 119 ms against 232 ms for the baseline.
- **WB10j:** wasm runs without signals. Null indirect calls and `call_ref` on null trap by an explicit test, and the
  GC chunk commits zeroed pages (EKA2 fills new pages with 0x03).

**WB10l (the page's video player):** Servo's media controls restyled in three sizes (servo#6), with playback speed
keeping the pitch (media-neo `stretch.rs`, WSOLA). On the Pixel: every size and the audio row, auto-hide, a seek tap,
time left, a double tap +10 s, 2× = 21 s of media in 10 s.

**Merged 2026-12-16:** kernel#64, mozjs#7, servo#5 and #6, build#89, neohw#36, files#21, browser#25, neoui#84.

**Still open:** the unchecked Pixel items in the stage rows above (WB10b eviction, WB10d sign-in and the NEOSET row,
WB10e browser password, WB10k), the long-session slowdown (WB10f), and the issues in
[known-issues.md](../../known-issues.md) and the [browser hub](README.md#open-items).

