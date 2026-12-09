<!-- SPDX-License-Identifier: Apache-2.0 -->
# WB7: media

Part of [Apps](../README.md) · Status: active · Updated: 2026-12-08 · Neighbours: [the browser hub](README.md), [WB8 sites](wb8-sites.md), [Venus](../../hardware/venus.md)

**Status:** 🔵 started 2026-12-08 (plan approved by the owner). Replaces the 2026-11-21 plan (FFmpeg/dav1d,
DevSound/MMF): the Files app's own decoders (FA12) and NeoAudio do that job now.

## Scope

| Stage | Work | Gate |
|---|---|---|
| WB7 media | `<video>`/`<audio>`, MSE, full-screen video (`br2-video`, UI6), sound through NeoAudio | Direct video files and YouTube play with sound on the Pixel, seek, full screen, a 10-minute soak |

**The owner's decisions (2026-12-08):**
- Gate sites: YouTube, direct video files, reading/news sites, logins/web apps (the last two are [WB8](wb8-sites.md)).
- MSE is built now: Servo 0.8 has none (a TODO at `htmlmediaelement.rs:1887`), and YouTube needs it.
- Both video paths: inline video through WebRender, full screen straight into NEOWEB's surface.
- Hardware decode (Venus) runs in parallel: [venus.md](../../hardware/venus.md). Software decode is the fallback and
  closes this stage if Venus slips.

## Stages

| Stage | Work | Repos |
|---|---|---|
| WB7a backend | A `servo-media` backend, crate `browser/std/media-neo` (below) | browser, servo |
| WB7b MSE | `MediaSource`, `SourceBuffer`, `SourceBufferList` in the Servo fork's script crate, over [the MSE contract](#the-mse-contract) | servo |
| WB7c full screen (= UI6) | `br2-video` in NEOWEB, protocol 1.6, the direct frame path | browser |
| WB7d A/V and speed | [video-sync.md](../files/video-sync.md)'s rules in the backend, threaded H.264, CPU pinning and boost | browser |
| WB7e platform | High-resolution P.I.P.S. timeouts, a cacheable framebuffer, NeoAudio stereo + a timed position, NEOWEBE's `exes.txt` line and caps, the lingering engine | ossrv, kernel, neohw, build, browser |
| WB7f gate | The runs below on the Pixel | — |

## WB7a: the backend

- **Where:** `browser/std/media-neo` (Apache-2.0), a `servo_media::Backend`. The Servo fork's feature
  `media-embedder` (branch `wb7`) stops Servo from installing the dummy backend; NEOWEBE calls
  `ServoMedia::init_with_backend` before it builds Servo.
- **Decoders:** Files' `neo-format-media` with feature `video`, unchanged (no_std, builds under std):
  - containers: MP4 (shiguredo_mp4) and Matroska/WebM (Files' reader);
  - video: H.264 (rust_h264, NEON), VP8, VP9 (rusty_vp9, scalar on AArch32);
  - sound: AAC-LC and Vorbis (Symphonia fork, MPL-2.0), Opus.
  
  fMP4 fragments (`moof`/`mdat`) and WebM media segments for MSE are new parsing in `media-neo`.
- **Progressive input:** a `ReadAt` over a sparse byte cache filled by `push_data`. `read_at` blocks on a Condvar
  until its range arrives and sends `PlayerEvent::SeekData` for a range far from what is coming. `NeedData` and
  `EnoughData` bound the cache.
- **Threads:** std threads (P.I.P.S. pthreads) for demux, video decode, conversion and audio. Each one pins itself
  with HAL function 19 (Files' calls) and holds the media boost (HAL 0x4e29, renewed every second) while playing.
- **Clock:** audio-master, written fresh from [video-sync.md](../files/video-sync.md). Files' `video.rs` is GPL and
  tied to its UI, so its code isn't copied.
- **Frames:** BGRA8 `VideoFrame`s to Servo's `VideoFrameRenderer` (inline). In full screen, frames go straight to
  NEOWEB instead (WB7c).
- **Sound:** a NeoAudio client (about 70 lines, rewritten after Files' `audio.rs`), behind a trait so host tests run
  without AUDIOD. WebAudio's `AudioSink` uses the same client.
- **`can_play_type`:**

  | Answer | Types |
  |---|---|
  | `Probably` | `video/mp4` and `audio/mp4` with avc1 + mp4a; `video/webm` and `audio/webm` with vp8, vp9, vorbis, opus |
  | `No` | av01, hev1/hvc1, and anything else |

  MSE's `isTypeSupported` asks the same question, which steers YouTube to H.264.

## The MSE contract

Fixed in the Servo fork's branch `wb7` (`components/media/player/lib.rs`) so WB7a and WB7b build in parallel:
- **Who does what:** the backend parses the byte streams; script keeps the MediaSource and SourceBuffer state
  machines.
- **No `push_data`:** a player used for MSE never gets it.
- **Answers:** each call answers with a `PlayerEvent`.

| `Player` method (default: unsupported) | Answer |
|---|---|
| `mse_add_source_buffer(id, mime)` | — |
| `mse_remove_source_buffer(id)` | — |
| `mse_append(id, data, timestamp_offset, append_window)` | `MseInitSegment(id, tracks)` for each init segment, then `MseAppendDone(id, Ok(buffered) \| Err(parse error))` |
| `mse_reset_parser(id)` (`abort()`) | — |
| `mse_remove(id, start..end)` | `MseRemoveDone(id, buffered)` |
| `mse_set_duration(Some(s) \| None)` | `DurationChanged` |
| `mse_end_of_stream()` | `EndOfStream` when the buffered data has played |

The usual events (`PositionChanged`, `StateChanged`, `SeekDone`, `VideoFrameUpdated`, `MetadataUpdated`) work as
for a progressive player. A seek into an unbuffered range waits (`Buffering`) until an append covers it.

**Script side (WB7b):**
- `MediaSource`: `readyState`, `duration`, `addSourceBuffer`, `removeSourceBuffer`, `endOfStream`,
  `isTypeSupported`, `sourceopen`/`sourceended`/`sourceclose`.
- `SourceBuffer`: `appendBuffer`, `abort`, `remove`, `buffered`, `timestampOffset`, `appendWindowStart`/`End`,
  `mode` (`segments`; `sequence` minimal), `updating`, `updatestart`/`update`/`updateend`/`error`/`abort`.
- `SourceBufferList`.
- `URL.createObjectURL(MediaSource)` and `srcObject`.

## WB7c: full screen (UI6, `br2-video`)

**The board** (canvas Browser page):
- 720 × 360 landscape, black, no status bar or nav;
- title and domain on top;
- a centre pause button;
- a bottom row: pause, time, seek bar (buffered + played), total, volume, exit full screen;
- a tap shows the controls for 3 s.

**Protocol 1.6** (minor; the engine checks only the major number):

| Kind | Tag | Name | Fields |
|---|---:|---|---|
| Command | 30 | `MediaOp` | op (Play, Pause, Seek, Volume, ExitFullscreen), value (seconds × 1000 or volume 0–100) |
| Event | 21 | `Fullscreen` | on |
| Event | 22 | `Media` | title, domain, position ms, duration ms (0 = live), buffered end ms, playing, volume |
| Event | 23 | `VideoSurface` | on, width, height (the engine draws frames itself; below; not built yet) |

WB8e's command 31 `Prefs` is in 1.6 too ([protocol.md](protocol.md)).

**NEOWEB:**
- On `Fullscreen{on}`, NEOWEB sends neoui `PAGE` with `full` and `awake`, turns to landscape, and draws the
  `br2-video` controls in Slint over the picture.
- `Visible(false)` sends `MediaOp(Pause)` (ui.md: hidden pages pause media).

**As built (2026-12-08, browser `wb7c`, merged into `wb7` `ac56e32`; on the Pixel 2026-12-09, [results](#results)):**
- Protocol 1.6, `br2-video` in Slint (`app/neoweb-ui/ui/video.slint`, `snapshots/br2-video.png`), the media state in
  `neoweb-core::media` (host-tested), the engine's `media.js` ([protocol.md](protocol.md#media-16-wb7c)).
- **The screen:** `PAGE` awake while the page's media plays, inline too, and all the time in full screen.
- **Touches:** in full screen the controls take every touch (a tap shows them for 3 s while playing; paused, they
  stay). A full-screen element without media gets the touches, turned back from landscape.
- **Back** leaves full screen. The volume button mutes and gives the volume back.
- **Shortcut:** in full screen the engine paints the page at half the pixels and NEOWEB scales it up, until the direct
  path.
- **The direct path** (built 2026-12-09, browser `wb7` `3172dfd`; owner's choice: straight into NEOWEB's surface):
  neoapp hands out its surface chunk (`App::surface_handle`, neoui `wb9-surface` `652d985`; only NEOWEB moves its
  neoui pin), e32 opens a chunk a client sends as a handle argument (`Message::open_chunk`, e32-rs `wb9-chunk`
  `7fed399`), protocol 1.7 ([protocol.md](protocol.md#media-16-wb7c)). As Files does, the direct path runs only while
  the controls are hidden and the video plays; with the controls up, the page path (half size, above) shows them over
  the picture.

**The direct path, as built:**
- NEOWEB sends `SURFACE` with its surface chunk as a handle argument (width, rows, turn; width 0 ends it). The engine
  opens the chunk from the message and hands media-neo the target.
- media-neo's **converter thread** (pinned to CPU 6, fed through a one-slot channel) letterboxes and converts YUV to
  XRGB at the screen's size and turn straight into the surface (`neo_format_media::av::yuv::draw`), then posts
  `VideoFrame{seq}`. NEOWEB damages the whole surface and answers `VideoShown{seq}`; the converter waits for that answer
  (at most 100 ms) before it writes again, so a picture is never torn. The video thread decodes the next picture
  meanwhile: one thread did both at ~10 fps, the two do ~23.
- The engine doesn't paint the webview while the path is on, and repaints once when it ends.
- When it ends (the controls come back, a pause, leaving full screen), the last converted picture goes to the page's
  renderer, so the controls show over the picture, not over a blank page.
- The fallback (a video ring in the frame chunk) wasn't needed: a chunk handle crosses processes.

## WB7d: A/V and speed (built 2026-12-09, browser `wb7` `3172dfd`)

- **The clock:** NeoAudio 1.2's INFO (the frames the ADSP still holds and the fast-counter time of the count, WB7e)
  replaces the fixed 160 ms guess: latency = held frames − the time since the count. An older AUDIOD keeps the guess.
- **Late pictures:** while the last verdict was a drop, H.264 samples holding only non-reference slices
  (`nal_ref_idc` 0, not IDR) are not decoded (video-sync.md step 3). Assumes 4-byte NAL lengths.
- **Numbers:** every 10 s of play the engine logs `media: 10 s: N shown, |A-V| p95 X ms, D dropped late, S not decoded`.
- **Threaded H.264:** rust_h264's `ThreadedDecoder` (two pictures at once, the same output as the serial decoder)
  while `C:\neowebe.h264mt` exists: it starts a thread per picture, which P.I.P.S. may make dear, so the phone
  measures both before it becomes the default.
- **Inline frames:** converted to BGRA in one pass (was XRGB, then a second copy).
- **Kept:** the 10 ms hold (video-sync.md's 50 ms is for players that queue pictures to a display with a time; here a
  picture shows when it is drawn).

## WB7e: platform

| Item | Where | Why |
|---|---|---|
| `select`, `poll` and `nanosleep` time out on `RTimer::HighRes` | ossrv (`localif.cpp`, `nanosleep.c`) | They round up to the 1/64 s tick, which jitters `thread::sleep` and mio timeouts by 15–31 ms |
| A cacheable framebuffer, cleaned after each draw | kernel `a64_display.cpp` | Uncached writes cost ~8 ms a frame |
| NeoAudio: stereo out and an INFO answer that pairs frames with the time | neohw AUDIOD | The mix is mono; the clock steps by ~20 ms ([video-sync.md](../files/video-sync.md) step 4) |
| NEOWEBE's `exes.txt` line kept in `browser/std/exes.txt`, with `caps=` including PowerMgmt (the media boost) | browser, build | The line only lived in a staging file |
| The engine exits when it says so | browser `serve.rs` | A second engine shares the SQLite files ([known-issues.md](../../known-issues.md)) |

## The gate (WB7f)

On the Pixel:
- **Direct files:** a Wikimedia Commons WebM (VP9/Opus) and an MP4 (H.264/AAC) play with sound. Seek and pause
  work, and full screen matches `br2-video`.
- **Full-screen numbers:** 720p H.264 at 25 fps or more; |A − V| under 80 ms by video-sync.md's metric.
- **YouTube:** m.youtube.com, search, then a video through MSE (H.264 up to 720p) with sound, seek and full screen.
- **Soak:** 10 minutes without a stall, with TSENS logged.
- **Regressions:** STDTEST's seven `smp` checks ×3, the UI and the modem.

## Results

**First phone run, 2026-12-08** (the wb7-int RAM image: WB7a/b/e + WB8a/e; the engine on C:, the test pages
served over Wi-Fi from phonedrop):

| Test | Result |
|---|---|
| `video-mp4.html` (H.264 + AAC, 320×180, 4 s) | plays with sound (NeoAudio speaker route), the clock advances, `seeking`/`seeked` fire |
| `video-webm.html` (VP9 + Opus) | plays |
| `mse.html` (fMP4: init + moof/mdat appends) | first frame from the init segment, then plays (frame 58 at 2.32 s) |
| Inline frame rate | 3–7 fps: the engine paints at 120–435 ms a frame through WebRender (WB7c's direct path and WB7d are the fix) |
| m.youtube.com | home in ~45 s, search with thumbnails; the watch page opens in 18 s and a tap on play starts Big Buck Bunny through MSE (`video/mp4; avc1.4D4015` + `audio/webm; opus`, NeoAudio 48 kHz stereo) within ~15 s; the picture keeps moving |
| Screen | inline playback doesn't hold the screen awake: it goes off after a minute (WB7c's `Page{awake}` covers it) |
| WB7c full screen (2026-12-09, `fs2.html`, boot-h) | `requestFullscreen` turns NEOWEB to landscape with `br2-video`'s controls: title, domain, centre play, seek bar, times, mute, exit. Play, seek (`MediaOp Seek 2000` at the bar's middle), mute and exit all work; a tap toggles the controls, which hide after 3 s while playing; going home sends `Pause` |
| WB7c screen kept on | playing inline, the screen stayed on past 75 s; paused, it went off after 66 s |
| WB7c direct path (2026-12-09, `fs720.html`: 720p H.264 30 fps, 20 s; wb9a image, engine `wb9a3`) | letterboxed and turned in landscape; a tap hands the surface back (`Surface None`) and the controls show over the last picture; hidden again, the path resumes |
| WB7d numbers (the engine's 10 s lines) | best run 233 shown in 10 s (23 fps), \|A−V\| p95 40 ms, 43 late drops, 26 not decoded; after a screen lock and wake 147 shown (15 fps), p95 90 ms. One thread converting and decoding: 105 shown, p95 83 ms. Goal 25 fps, p95 < 80 ms: not met yet |
| WB7d threaded H.264 (`C:\neowebe.h264mt`) | slower than the serial decoder on the Pixel (a thread per picture under P.I.P.S.): stays off |

**Found on the way:**
- **The seek bar stood at 0:00:** Servo's `time_marches_on` returned before its `timeupdate` step when the element
  had no text track list (made only when a page reads `textTracks`), so `timeupdate` never fired while playing.
  The servo fork (`1ae8b7c54c`) runs that step first.
- **Sockets hung** (NEOGET, STDTEST `smp_cross_thread_fd`) with WB7e's first P.I.P.S. change. An A/B image with the old
  pin worked, so the `select`-with-sockets and timed-read waits went back to `RTimer::After` (ossrv `61c9820b`). Only
  the fd-less `select` (`nanosleep`) keeps the 1 ms timer. `smp_cross_thread_fd`'s EINTR and `net_loopback`'s refusal
  happen with the old pin too: they are older, not WB7's.
- **The Canvas thread panicked** on YouTube's watch page: vello_cpu's `RenderSettings::default()` unwraps
  `available_parallelism()`, which this target lacks. Fixed in the servo fork (`75d88021f4`: the settings without
  `Default`).
- **The engine then died `Killed 1` without a message.** That is P.I.P.S.'s `abort()` (`_exit(1)`, so no atexit and no
  output). ossrv `027166a0` makes it a null write, so the kernel's report names the caller; the engine also runs
  with `hard_fail: false` now and logs every panic.
- **Main thread: SWGL's `assert(p.impl)`** (`gl.cc:1523`, `BindAttribLocation`). The null write put lr in
  `__assert`; its registers named the file, line and expression. Servo asks WebRender for dithered gradients, but
  SWGL builds no `DITHERING` shader variants, so `ps_quad_gradient_DITHERING` had no loader. The servo fork
  (`07098f3a1b`) turns dithering off under software WebRender.
- **BBC News: a Style thread's taffy assertion** (`compact_length.rs:307`): taffy keeps a tag in a `calc()`
  pointer's low 3 bits, and the hybrid heap's 12- and 20-byte slab cells are only 4-aligned. The rust fork's std
  (`c09c92ee4d1`) rounds every symbian `malloc` size up to 8, so every block is 8-aligned as with glibc.
- **BBC News: `connect` ERANGE again at 64 sockets**: Servo opens one HTTP/1.1 connection per parallel request to a
  host. neohw `wb7e`: 128 sockets, NEONET heap 32 MB.
- **A kernel BRK in `TScheduler::ReBalance`** under load: S3d's capacity-scaled share of heavy threads could exceed the
  threads left, and the queue ran dry. kernel `lb-heavy` (`8f73a162`) caps the share; nkernsa on QEMU 94 OK, 0 FAIL.
- **GitHub and BBC: `connect` failed with ERANGE.** NeoNet's 24 sockets per interface ran out (closed TCP sockets keep
  their slot while closing). neohw `wb7e`: 64 sockets, NEONET heap 16 MB.
