<!-- SPDX-License-Identifier: Apache-2.0 -->
# Web browser

Part of [Apps](../README.md) · Status: active · Updated: 2026-12-12

The hub for the native web browser (roadmap U3): Servo on the phone, in the Browser app `NEOWEB.EXE`
([NeoSymbian/browser](https://github.com/NeoSymbian/browser)). Details live in [`browser/`](./), one document per
stage or area. Reorganised 2026-11-21: the engine plan, the UI spec and the WB2 and WB3 working docs moved into the
folder.

## Tracker

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| WB0 | Host proof: Servo on emulated 32-bit ARM Linux | done | 2026-11-16 | GO; results in browser `wb0/` |
| WB0p | Speed gate on a physical ARM board | parked | 2026-11-16 | no board; the Pixel gives the numbers now (WB4, WB5) |
| WB1 | Kernel: FP/NEON, 16 MiB stacks, GC memory, entropy | done | 2026-11-17 | kernel#19, e32-rs#3 |
| WB2 | Rust std over P.I.P.S., Tokio, TCP over NeoNet | done | 2026-11-19 | browser#3–#6, build#33 #34 #37, e32-rs#4 #5, kernel#21 #24, legacy#6, ossrv#1 #2 |
| WB3 | SpiderMonkey, interpreter only (JSSHELL.EXE) | done | 2026-11-19 | browser#7, mozjs#1; jssuite 9 ok on the Pixel |
| WB4 | Servo in the Browser app (engine NEOWEBE) | done | 2026-11-20 | browser#8, build#40, kernel#31, ossrv#3, mozjs#2 |
| WB5 | Input and chrome; scrolling 15–18 fps | done | 2026-11-21 | browser#10 #11, ossrv#5, servo#1, webrender#1, build#47, docs#52 #53 |
| WB6 | Certificates, cookies, logins, Wi-Fi portals | active | 2026-12-05 | UI5 done (browser#13); site storage on C: (W6: servo#3, browser#21); the rest moved to WB8e |
| WB7 | Media: video and sound, MSE, full screen (plan 2026-12-08: wb7-media.md) | active | 2026-12-08 | WB7a–WB7f below |
| WB7a | servo-media backend `std/media-neo` over Files' decoders and NeoAudio | active | 2026-12-08 | servo `wb7`: the `media-embedder` hook |
| WB7b | MSE: MediaSource, SourceBuffer in the Servo fork | active | 2026-12-08 | the MSE contract fixed (servo `wb7`) |
| WB7c | Full-screen video `br2-video` (= UI6), protocol 1.7, the direct frame path | done | 2026-12-09 | the direct path into NEOWEB's surface (protocol 1.7, browser `wb7` `c4e4adc`): on the Pixel 2026-12-09 |
| WB7d | A/V sync and speed (video-sync.md's rules, threaded H.264, boost) | active | 2026-12-09 | timed NeoAudio clock, the non-reference skip, 10 s stats; 720p full screen 15–23 fps (goal 25) |
| WB7e | Platform: P.I.P.S. high-res timeouts, cacheable framebuffer, NeoAudio stereo + timed position, NEOWEBE caps, the lingering engine | active | 2026-12-08 | started |
| WB7f | The gate: direct files + YouTube with sound, full screen, soak | open | — | |
| WB8 | The chosen sites work (wb8-sites.md) | active | 2026-12-08 | WB8a–WB8e below |
| WB8a | Intl (ICU en/hy/ru) | done | 2026-12-11 | on browser main (browser#22, mozjs `wb8a`); in the wb7-int Pixel image 2026-12-08 |
| WB8b | DOM prefs and a mobile user agent | done | 2026-12-11 | IntersectionObserver, FontFace, viewport meta, visualViewport, columns and the mobile UA on in `std/webengine` (browser#22); Web Animations and container queries stay off |
| WB8c | Mask icons ✅ (2026-12-08), module-script CORS, the offline cause | done | 2026-12-09 | masks, GitHub (no CORS error), Reddit's inline SVG icons, the No connection cause (DNS / refused / timed out): Pixel 2026-12-09 |
| WB8d | JIT (Baseline) over local code chunks | done | 2026-12-10 | Baseline on by default with a switch (WB9b); the cross-core flush, Ion and wasm moved to WB10c/i/j |
| WB8e | Logins: cookie rule, JavaScript switch, certificate and password stores, `set2-app-browser` | active | 2026-12-08 | started |
| WB9 | A browser for daily use (plan 2026-12-10: wb9-daily.md) | active | 2026-12-10 | WB9a–WB9d below |
| WB9a | Memory: heap cap 1 GB, heap log, media buffers freed | active | 2026-12-10 | cap 576 MB (the most that maps); heap log not built; budget/eviction next |
| WB9b | Speed: the JIT on by default if faster, scrolling toward 30 fps, the chrome hides on scroll | done | 2026-12-10 | scroll 38–50 fps on the Pixel; JIT on + switch (owner); webrender `wb9b` |
| WB9c | Input and tabs: contenteditable, long `<select>`/URLs, tab ids (protocol 1.8), tabs kept, history list | active | 2026-12-10 | tabs, history list, restore checked on the Pixel; contenteditable + long select left |
| WB9d | Video: 25 fps full screen, the WB7f gate | active | 2026-12-10 | ~23 fps (bandwidth-bound: Venus VN5–6 or NEON next); WB7f gate open |
| WB10 | The remaining parts (plan 2026-12-12: wb10-round.md): memory, logins, load speed, video, Ion, wasm, extras | active | 2026-12-12 | WB10a–WB10k in wb10-round.md |
| UI0 | The app and its chrome | done | 2026-11-17 | browser#1; 5/5 built; Buttons mode not run on Servo |
| UI1 | Address, loading, reading | done | 2026-11-17 | browser#2; 3/3 built; the chrome doesn't hide on scroll with Servo |
| UI2 | Opened pages and Options | done | 2026-11-21 | in WB5c (browser#10); eviction not checked on the phone |
| UI3 | Forms and dialogs | done | 2026-11-21 | in WB5a (browser#10); all 5 work on Servo |
| UI4 | Library and settings | active | 2026-11-21 | 6/7 built (browser#10); `set2-app-browser` not re-checked since the Settings app's Apps pages (SE4a) |
| UI5 | Safety and errors | done | 2026-11-22 | browser#13, servo and neoui `ui5` branches; 4/4 on Servo on the Pixel |
| UI6 | Media (`br2-video`) | active | 2026-12-08 | = WB7c; 1/1 built, Pixel-tested 2026-12-09 |
<!-- /stages -->

Each stage has its own document (below); each screen's status, built and on Servo, is in
[ui-screens.md](ui-screens.md). The estimate for all of it was about 29–56+ person-months, not counting audio-driver
bring-up or upstream web compatibility. The UI track (UI0–UI6) ran beside the stages: every screen was built first on
a stand-in engine, and each one's engine side arrives with its WB stage.

### Platform

Every prerequisite is met ([architecture.md](architecture.md#platform-prerequisites)). The user side moved to ARMv8
(owner, 2026-11-21; [../../user-side/user-side-smp.md](../../user-side/user-side-smp.md)): US4 (browser#15,
2026-11-25) rebuilt both browser EXEs, NEOWEB on `armv8a-neosymbian-eabi` and NEOWEBE on `armv8a-symbian-eabi`
(`cargo sym`), and the owner browsed on that ROM on the Pixel. WB5's runs used a user side from before US2.

### Open items

WB10 ([wb10-round.md](wb10-round.md)) merged on 2026-12-16: memory, logins, page timing, Venus video, Ion and wasm, the reading view and the page's video player. What it left:

| Item | Where | Stage |
|---|---|---|
| Tab eviction under heap pressure not yet seen on the Pixel | [wb10-round.md](wb10-round.md#results) | WB10b |
| GitHub sign-in across an engine restart not checked (the owner types the credentials); Google with the Chrome UA untried | [wb10-round.md](wb10-round.md#results) | WB10d |
| The Settings app's Browser page (`set2-app-browser`): merged (neoui#84), not yet seen on the Pixel | [ui-screens.md](ui-screens.md#ui4-library-and-settings) | WB10d |
| A saved browser password as a sealed `NKS1` blob, filled back after a restart: not checked | [wb10-round.md](wb10-round.md#results) | WB10e |
| Long sessions slow down: Wikipedia after YouTube 12.4 s (cold 5.6 s); GitHub and BBC over 10 s | [wb10-round.md](wb10-round.md#results) | WB10f |
| Reading view, downloads opening in Files, the picker's start folder: built, not checked on the Pixel | [wb10-round.md](wb10-round.md#results) | WB10k |
| 5.1 AAC is refused (symphonia), and the whole element fails; one Venus session at a time | [wb10-round.md](wb10-round.md#results) | WB10g, WB10h |
| An inline video wider than the screen (a media document) draws at ~5 fps through SWGL | [wb10-round.md](wb10-round.md#results) | WB10g |
| The video controls' glyphs come late on the engine's first page | [known-issues.md](../../known-issues.md) | WB10l |

## Documents

| Document | Covers | Status |
|---|---|---|
| [design.md](design.md) | The decisions of 2026-11-15, the platform then, every candidate engine, why Servo, open questions, prior art | reference |
| [architecture.md](architecture.md) | The repositories, forks and pinning, the architecture, the platform prerequisites | reference |
| [protocol.md](protocol.md) | neoweb-proto: NEOWEB ↔ NEOWEBE, every command and event | reference |
| [ui.md](ui.md) | The app's spec: decisions B01–B11, the chrome and its rules, Back, memory, the shell calls, storage | active |
| [ui-screens.md](ui-screens.md) | Phases UI0–UI6 and every canvas board, with its status | active |
| [wb0-host-proof.md](wb0-host-proof.md) … [wb8-sites.md](wb8-sites.md) | One per stage: scope, gate, result, open items | see the [tracker](#tracker) |
| [wb9-daily.md](wb9-daily.md) | WB9, a browser for daily use: memory, speed, input and tabs, the end of WB7 (the owner's decisions of 2026-12-09) | active |
| [wb10-round.md](wb10-round.md) | WB10, the remaining parts: memory, logins, load speed, video, Ion, wasm, extras (the owner's decisions of 2026-12-11) | active |
| [wb2-layout-values.md](wb2-layout-values.md) | WB2's appendix: every P.I.P.S. size, offset and constant PIPSPROB measured | reference |

## Where the code is

| Repo | What |
|---|---|
| [browser](https://github.com/NeoSymbian/browser) | `app/` (neoweb-core, neoweb-ui, neoweb-proto; host-tested), `symbian/neoweb` (NEOWEB.EXE), `std/webengine` (NEOWEBE.EXE), `std/` test EXEs, `crates/neoweb-host` (the WB0 Linux embedder), `wb0/` |
| [servo](https://github.com/NeoSymbian/servo), [webrender](https://github.com/NeoSymbian/webrender), [mozjs](https://github.com/NeoSymbian/mozjs), rust, libc, mio, tokio… | Forks on branch `neosymbian` ([architecture.md](architecture.md#forks)) |
| [ossrv](https://github.com/NeoSymbian/oss.FCL.sf.os.ossrv) | P.I.P.S. fixes, pinned in build's `sources.lock` |

## Canvas map

The canvas's Browser page (https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#page-9cb33ae9a178): 30 `br2-*` screens,
the prototype and 3 spec sheets; `set2-app-browser` is on the Settings page.

| Boards | Document |
|---|---|
| `br2-spec-chrome`, `br2-spec-screens`, `br2-spec-shell` | [ui.md](ui.md) |
| Every screen (`br2-start` … `br2-video`), `br2-prototype`, `set2-app-browser` | [ui-screens.md](ui-screens.md) |
