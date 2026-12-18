<!-- SPDX-License-Identifier: Apache-2.0 -->
# neoweb-proto: the Browser app ↔ the engine

Part of [Apps](../README.md) · Status: reference · Updated: 2026-12-17 · Neighbours: [the browser hub](README.md)

**Version 1.12** (2026-12-17, GL3's GPU page path; 1.11 2026-12-12, WB10k's downloads folder and reading view; 1.10 WB10b's heap pressure; 1.9, WB9b's JIT switch in `Prefs`; 1.8 2026-12-10, WB9c's tabs and parts; 1.7 2026-12-09, WB7c's direct path; 1.6 2026-12-08, WB8e and WB7c). The source is
[`app/neoweb-proto/src/lib.rs`](https://github.com/NeoSymbian/browser/blob/main/app/neoweb-proto/src/lib.rs); this page
lists it, and the code wins where they differ.

## Two processes

| Process | What | Built for |
|---|---|---|
| `NEOWEB.EXE` (ROM) | The neoui app: the Slint chrome, every screen of [ui-screens.md](ui-screens.md), the library on C: | `armv8a-neosymbian-eabi`, `no_std` (`armv5te-none-eabi` until US4, 2026-11-25) |
| `NEOWEBE.EXE` (C:, `drive=c`) | The engine: Servo 0.8 with WebRender on OpenGL ES (Mesa linked in, GL3) or SWGL, downloads (ureq + rustls) | `armv8a-symbian-eabi`, `std`, built with `cargo sym` (`armv7a-symbian-eabi` until US4, 2026-11-25) |

- **Transport:** NEOWEBE runs the Symbian server `NeoWebEngine`; NEOWEB starts it (`neowebe.exe --serve`) when it
  can't connect. Each message is a tag byte and little-endian fields; strings are a `u32` length and UTF-8; lists a
  `u32` count.

| Function | Number | Use |
|---|---:|---|
| `COMMAND` | 1 | Argument 0: one encoded `Command` |
| `NEXT_EVENT` | 2 | Kept outstanding; argument 0 is a buffer of `EVENT_MAX` (4096) bytes; completes with an `Event`'s length |
| `FRAMES` | 3 | Completes with a handle to the frame chunk |
| `CANCEL` | 4 | Completes the held `NEXT_EVENT` with `KErrCancel`, before NEOWEB drops it |
| `SURFACE` | 5 | The direct video path (1.7): argument 0 NEOWEB's neoui surface chunk as a handle argument, 1 its width (pixels a row; 0 ends the path), 2 its rows, 3 the turn (0 none, 1 a quarter clockwise) |
| `BUFFERS` | 6 | The GPU page path (1.12), one message per buffer: argument 0 a neoui 1.26 app buffer as a handle argument, 1 `index \| count << 8 \| skip << 16` (count 0 ends the path), 2 its width, 3 `top \| rows << 16` |
| `FILL` | 7 | The GPU page path (1.12): argument 0 a buffer's index; completes once the newest page frame is in that buffer's rows |

- **Frames:** an unnamed global chunk holds a `FrameHeader` (magic `NWF1`, width, height, stride, two buffer offsets;
  4096 bytes) and two RGBA8 buffers. `Event::Frame` names the buffer just written; the engine writes into it again
  only after `Command::FrameShown` (WB0's rule: never paint faster than frames are shown). NEOWEB copies the frame
  into an opaque RGB image (WB5b).
- **Tabs:** NEOWEB numbers its tabs; a tab a page opens itself gets an engine id ≥ `0x8000_0000` (`ENGINE_TABS`).
  Load, Url, Title and History are the shown tab's; the other tabs report `TabInfo`.
- **Error pages (1.5):** the engine serves its own certificate and network error pages in place of Servo's; they
  only report to NEOWEB (`PageError`, through a console line with a token per engine run), and NEOWEB draws
  `br2-cert-error` or `br2-offline`. A tab keeps its error until its next load or a Reload.
- **The engine dies:** the held request fails with `KErrServerTerminated`; NEOWEB starts the engine again on the
  next Load, Open, Reload or Activate.

## Commands (NEOWEB → engine)

| Tag | Command | Fields | Since |
|---:|---|---|---|
| 0 | `Load` | url | 1.0 (WB4) |
| 1–4 | `Reload`, `Stop`, `Back`, `Forward` | — | 1.0 |
| 5 | `Resize` | w, h (page px), dpr × 1000 | 1.0 |
| 6 | `Touch` | kind (Down, Move, Up, Cancel), id, x, y | 1.0 |
| 7 | `Scroll` | dx, dy, x, y | 1.0 |
| 8 | `Key` | code (a Unicode scalar; Backspace 8, Enter 13; Ctrl 0x11 before a/c/v), down | 1.0, used from 1.1 |
| 9 | `Text` | text | 1.0 |
| 10 | `FrameShown` | seq | 1.0 |
| 11 | `ImeDismissed` | — (the user hid the page's keyboard) | 1.1 (WB5a) |
| 12 | `Answer` | id, ok, text (a dialog; a prompt's text) | 1.1 |
| 13 | `Choose` | id, cancel, picked ids (a `<select>`) | 1.1 |
| 14 | `Files` | id, paths (an upload; none = cancelled) | 1.1 |
| 15 | `Clipboard` | id, text (answers `ClipboardGet`) | 1.1 |
| 16 | `Open` | tab, url (make or reload the tab's page and show it) | 1.2 (WB5c) |
| 17 | `Activate` | tab | 1.2 |
| 18 | `Close` | tab (closed, or evicted: by `LOADED_MAX` or heap pressure, 1.10) | 1.2 |
| 19 | `Press` | x, y (a long-press; answered by `Pressed`) | 1.2 |
| 20 | `Select` | op (Copy, SelectAll, Clear, DragStart, DragEnd), x, y | 1.2 |
| 21 | `Find` | text, dir (0 from the top, 1 next, −1 previous; empty text stops) | 1.2 |
| 22 | `DesktopSite` | on | 1.2 |
| 23 | `Download` | url (the link menu's Download link) | 1.3 (WB5d) |
| 24 | `DownloadOp` | id, op (Pause, Resume, Cancel) | 1.3 |
| 25 | `Zoom` | percent (Settings' text size) | 1.4 |
| 26 | `ClearData` | — (cookies, every site's storage, the cache) | 1.4 |
| 27 | `AllowCert` | — (open the shown certificate error's site anyway; sent only with B10's switch on) | 1.5 (UI5) |
| 28 | `SiteInfo` | — (the shown page's connection and certificate: answered by `SiteInfo`) | 1.5 |
| 29 | `ClearSite` | — (the shown page's site: its cookies and stored data) | 1.5 |
| 30 | `MediaOp` | op (Play, Pause, Seek, Volume, ExitFullscreen), value (seek ms, or volume 0–100; 0 mutes) | 1.6 (WB7c) |
| 31 | `Prefs` | js, cookies (Settings' JavaScript switch; 0 all, 1 block third-party); jit (1.9, from the engine's next start); downloads (1.11: the folder new downloads go to, empty = `C:/Data/Downloads`) | 1.6 (WB8e) |
| 32 | `VideoShown` | seq (the `VideoFrame` now on screen: the engine may write the surface again) | 1.7 (WB7c) |
| 33 | `HistoryList` | — (the shown tab's history: answered by `HistoryList`) | 1.8 (WB9c) |
| 34 | `Go` | steps (negative back, positive forward) | 1.8 |
| 35 | `Reader` | — (the shown page's reading view on, or off again) | 1.11 (WB10k) |

## Events (engine → NEOWEB)

| Tag | Event | Fields | Since |
|---:|---|---|---|
| 0 | `Load` | Started, HeadParsed, Complete | 1.0 (WB4) |
| 1 | `Frame` | seq, buffer (0/1), width, height, dirty rect | 1.0 |
| 2 | `Url` | url | 1.0 |
| 3 | `Title` | title | 1.0 |
| 4 | `History` | back, forward | 1.0 |
| 5 | `Crashed` | reason ("page crashed" with Reload) | 1.0 |
| 6 | `Keyboard` | mode (neoui `KEYBOARD`: 0 none, 1 text, 3 number, 4 phone) | 1.1 (WB5a) |
| 7 | `Dialog` | id, kind (Alert, Confirm, Prompt, Unload), text, value | 1.1 |
| 8 | `Select` | id, multiple, items (id, label, disabled, selected; group rows have id `u32::MAX`), cut to fit 4096 bytes | 1.1 |
| 9 | `FilePick` | id, multiple, accept (extensions) | 1.1 |
| 10 | `ClipboardSet` | text (the page copied) | 1.1 |
| 11 | `ClipboardGet` | id | 1.1 |
| 12 | `Login` | user (a password form was sent: offer Save password) | 1.1 |
| 13 | `TabInfo` | tab, url, title (a hidden tab changed) | 1.2 (WB5c) |
| 14 | `Created` | tab (engine id), opener (`target=_blank`, `window.open`) | 1.2 |
| 15 | `Pressed` | kind (Nothing, Link, Image, Text), title, url, y | 1.2 |
| 16 | `Selection` | ends (start left/top, end right/top, line height; empty = none) | 1.2 |
| 17 | `Found` | index (1-based, 0 = none), count | 1.2 |
| 18 | `Download` | id, name, url, path, received, total, state (Downloading, Paused, Done, Failed, Cancelled) | 1.3 (WB5d) |
| 19 | `PageError` | kind (Cert, Net), reason, host, issued to, issued by, valid from, valid until (the cert fields empty for Net) | 1.5 (UI5) |
| 20 | `SiteInfo` | host (the site asked about), tls ("TLS 1.3"), issued to, issued by, valid until, cookies, error | 1.5 |
| 21 | `Fullscreen` | on (the shown page entered or left full screen) | 1.6 (WB7c) |
| 22 | `Media` | title, domain, position ms, duration ms (0 = live), buffered end ms, playing, volume 0–100 | 1.6 (WB7c) |
| 23 | `VideoFrame` | seq (a picture is in NEOWEB's surface: show it, then `VideoShown`) | 1.7 (WB7c) |
| 24 | `HistoryList` | current, urls (the shown tab's session history) | 1.8 (WB9c) |
| 25 | `HeapPressure` | used MB, max MB (the engine's heap is past 75 % of its maximum) | 1.10 (WB10b) |

## Media (1.6, WB7c)

- **Media:** a user script in every page (the engine's `media.js`) reports the page's media element (the full-screen
  one, else the one playing or last played) as a console line; the engine sends it as `Media` on play, pause, seek and
  volume changes and about once a second while it plays. `MediaOp` runs in the same script; ExitFullscreen is
  Servo's `WebView::exit_fullscreen`. A page can fake the line: it gets only our controls showing its numbers.
- **Full screen:** Servo's `notify_fullscreen_state_changed` sends `Fullscreen`. NEOWEB turns landscape and asks
  `Resize` for half the pixels and half the dpr (1080 × 540 at 1.5: the frame buffers are 1080 wide), and shows the
  frame scaled up to 2160 × 1080. A new load ends full screen in NEOWEB (a page that leaves doesn't say so).
- **The direct path (1.7):** while full screen plays with `br2-video`'s controls hidden, NEOWEB hands the engine its
  neoui surface (`SURFACE`, neoapp's `App::surface_handle`; the engine opens it with e32's `Message::open_chunk`). The
  engine then paints no page: media-neo converts each picture straight into the surface, letterboxed and turned, and
  sends `VideoFrame`; NEOWEB shows the whole surface with one neoui `DAMAGE` and answers `VideoShown`. A picture that
  comes before the last one is shown (100 ms) is dropped, never written over the one being copied. NEOWEB ends the path
  (`SURFACE` with width 0) when the controls come back, the video pauses or full screen ends; the engine ends it too
  when full screen ends or NEOWEB disconnects, and paints the page again
  ([wb7-media.md](wb7-media.md#wb7c-full-screen-ui6-br2-video)).

## Tabs and parts (1.8, WB9c)

Browser `wb9c` (2026-12-10).
- **Parts:** every NEXT_EVENT part begins with the event's tab (`u32`; `NO_TAB` = 0xFFFFFFFF for events about no tab:
  downloads, `Crashed`, `VideoFrame`) and a byte that is 1 when more parts follow; the rest is a piece of the encoded
  event. An event longer than one 4 KiB part goes in several (`neoweb_proto::parts`); NEOWEB joins them (`Joiner`, at
  most 256 KiB). A `<select>`'s rows (up to 64 KiB) and the addresses in `Url`, `TabInfo` and `Pressed` (up to
  64 KiB) are no longer cut to one event.
- **Routing:** NEOWEB takes only the events of the tab it last opened, activated or was told was `Created`
  (`neoweb_proto::route`), plus tab-less events, `TabInfo`, `Created`, `Download`, `Crashed` and `Keyboard{0}`. From
  any other tab, a late `Frame` is given back with `FrameShown`; a `Dialog`, `Login`, `Select`, `FilePick` or
  `ClipboardGet` is answered as cancelled; the rest is dropped.
- **History list:** `Command::HistoryList` asks for the shown tab's session history: `Event::HistoryList{current,
  urls}`, oldest first, at most 100 entries, addresses cut at 1 KiB (the list a hold of ← or → shows).
  `Command::Go(n)` goes n steps back (negative) or forward.
- **New tags:** commands 33 `HistoryList` and 34 `Go(i32)`; event 24 `HistoryList`.
- 1.8 changes the event format, but connecting checks only the major version: a 1.7 NEOWEB with a 1.8 engine (a
  stale `C:\sys\bin` copy) fails with KERR_CORRUPT.

## Heap pressure (1.10, WB10b)

- **The heap line:** every 30 s the engine prints `neowebe: heap N MB used, M MB committed (max X MB)`. Committed and
  the maximum come from the thread's `RAllocator` (`Size`, `MaxLength`, cheap); used is `User::AllocSize`, a walk of
  the heap under its lock (cxxrt's `cxxrt_heap_size` and `cxxrt_heap_used`). P.I.P.S.'s malloc allocates from that heap.
- **Pressure:** every 5 s the engine compares the committed size with `HEAP_PRESSURE_PERCENT` (75) % of the heap's
  maximum, and only past it walks the heap. While used stays past the mark it sends `HeapPressure` (tab-less), at most
  every 5 s, and logs `neowebe: heap pressure U/M MB`.
- **Eviction:** NEOWEB frees the page of its least recently used tab that has one, isn't shown, and wasn't playing
  sound when it was left (`neoweb_core::tabs::Tabs::evict`), with `Close`, and logs `neoweb: heap U/M MB: evicting tab
  T` (or `no tab to evict`). The tab keeps its address, title and card; showing it sends `Open` with its address (a
  fresh page: its session history and scroll position are not restored) and the "Page reloaded to save memory" note.
- **New tag:** event 25 `HeapPressure`. Connecting checks only the major version: an older NEOWEB with a 1.10 engine
  fails with KERR_CORRUPT at the first `HeapPressure`.

## Downloads folder and reading view (1.11, WB10k)

- **Downloads folder:** `Prefs` ends with the folder new downloads go to: Settings' *Save downloads to* (Phone, or
  Memory card when a removable drive with media is present; `neoweb_core::library::memory_card`). A download keeps the
  folder it started in; empty means `C:/Data/Downloads`.
- **Reading view:** `Reader` makes the engine run `std/webengine/src/reader.js` in the shown page (on demand only).
  It finds the article (the parent with the most non-link paragraph text, climbing to the ancestor that holds the
  article's other sections), shows a cleaned copy in a new body with its own style and the page's style sheets off.
  `Reader` again restores the page and its scroll position. NEOWEB keeps no state: the Options tile is a toggle.
- **Changed layout:** `Prefs` gained a field, so NEOWEB and NEOWEBE must both be 1.11.

## GPU page path (1.12, GL3)

With Mesa linked in (`NEOMESA_DIR` at build time) the engine draws with WebRender's GL path on the Adreno
([gpu-mesa.md](../../hardware/gpu-mesa.md) GL3); SWGL stays the fallback when EGL fails (no GPU, as on QEMU `virt`) or
`C:/neowebe.swgl` exists. The engine logs `neowebe: renderer gles (FD615 ...) in N ms` or `renderer gles failed: ...; swgl`.

- **No copy:** on a neoui 1.26 shell NEOWEB hands the engine its app buffers (`BUFFERS`, the chunks the display scans
  out; the kernel's GEM_IMPORT takes them). The page rows become neoapp's *foreign* rows: Slint never draws them, and
  before neoapp presents a buffer it asks the engine to `FILL` it. A compute shader copies WebRender's frame (an
  engine-owned RGBA8 texture: the Adreno's linear render targets need a 64-byte pitch, 1080 × 4 is not) into the
  buffer's rows, and the engine waits for its fence before it completes the request.
- **Frames:** after a paint the engine posts `Frame` with buffer `GL_FRAME` (3) and waits for `FrameShown` as before;
  NEOWEB marks the foreign rows changed, and the next present fills them.
- **Rows:** the rows start and end on even buffer rows (two rows of 1080 pixels are whole cache lines); `skip` is the
  page row the first buffer row shows.
- **Fallbacks:** a SWGL engine answers `BUFFERS` with `KErrNotSupported` and NEOWEB uses WB9b's `SURFACE` path; a
  GPU engine refuses `SURFACE` (it can't composite into a CPU surface), so without 1.26 buffers its frames go through
  `FRAMES` (read back with `glReadPixels`).
- **Timing:** every 2 s `neowebe: gl N paints/T ms (F fps): gpu avg X ms, fill N avg Y ms, read N avg Z ms`.

## Open

- WB9b's page path through `SURFACE` is described when it lands.
