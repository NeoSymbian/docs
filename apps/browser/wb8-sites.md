<!-- SPDX-License-Identifier: Apache-2.0 -->
# WB8: the sites we choose open and work

Part of [Apps](../README.md) · Status: active · Updated: 2026-12-08 · Neighbours: [the browser hub](README.md), [WB7 media](wb7-media.md), [WB6 services](wb6-services.md)

**Status:** 🔵 started 2026-12-08, together with [WB7](wb7-media.md).

## Scope

The owner's gate sites (2026-12-08): YouTube, direct video files, reading and news sites, logins and web apps.
WB7 plays the video; WB8 makes the pages themselves work.

| Stage | Work | Repos |
|---|---|---|
| WB8a Intl | SpiderMonkey with the Intl API, with ICU data cut to en/hy/ru as a ROM data file (mozjs is built `--without-intl-api` today) | mozjs, servo, browser |
| WB8b prefs and user agent | The DOM features the sites need, each checked on the list below; a mobile user-agent string that sites serve modern pages to | browser, servo |
| WB8c fixes | ✅ CSS mask icons (2026-12-08, below); GitHub's module scripts failing their CORS check; the No connection page's cause (Servo says only "client error (Connect)") | servo, webrender |
| WB8d JIT | Measure first (the table below). Then SpiderMonkey's ARM32 Baseline Interpreter and Baseline JIT, with Ion after, over executable memory from `RChunk::CreateLocalCode` and `User::IMB_Range` | mozjs, kernel |
| WB8e logins (= the rest of [WB6](wb6-services.md)) | The cookie rule and JavaScript switch applied; a certificate store shared with Files' viewer; the password store; redirects; `set2-app-browser` | browser, servo, neoui |

## WB8b: features

Servo 0.8 defaults that are off today, in `fork/servo/components/config/prefs.rs`. NEOWEBE turns them on in
`std/webengine/src/lib.rs` once each one works on a gate site:

| Feature | Pref | Why |
|---|---|---|
| IntersectionObserver | `dom_intersection_observer_enabled` | lazy images, infinite lists (YouTube, Reddit, news) |
| FontFace | `dom_fontface_enabled` | icon fonts |
| Web Animations | `dom_web_animations_enabled` | menus |
| viewport `<meta>` | `viewport_meta_enabled` | mobile layouts |
| visualViewport | `dom_visual_viewport_enabled` | mobile layouts, the keyboard |
| container queries, columns | `layout_css_container_queries_enabled`, `layout_css_columns_enabled` | news layouts |

## WB8c: CSS masks (done 2026-12-08)

Icons drawn as `background: currentColor` + `mask-image: url(icon.svg)` (Wikipedia, MDN, Reddit) were solid squares:
Servo 0.8 parsed `mask-image` only behind `layout.css.masking.enabled` and never painted it.

- **servo** `wb7-int` `a1145add70`: the pref is passed to stylo; a `mask-image` makes a stacking context, whose clip
  chain gets a WebRender image mask over the first layer's rect (`mask-size`, `mask-position` in the border box).
  An image still loading or rasterising hides the element.
- **webrender** `wb7-int` `ccda79ab` + `04015af2`: image masks go through the quad path, whose shader took the
  mask from `.r` (Gecko's A8 masks); `QuadFlags::MASK_FROM_ALPHA` takes `.a` for Servo's BGRA images. SWGL compiles
  its own copy of the shaders (`swgl/res/`), so the change is in both.
- **browser** `wb7` `0bf5769`: `layout_css_masking_enabled` on.
- Shortcuts: one mask layer, no `mask-repeat`, no other `mask-origin`; gradient masks are drawn unmasked.

## WB8d: JIT

**Status (2026-12-09):** the Baseline JIT is built and passes on QEMU `virt`; Pixel timings are next. The owner
decided to build it now: the Baseline Interpreter and the Baseline JIT. Ion stays off.

**The kernel check:** e32-rs `wb9-jit` `70a5633`, neowb1's `jit_code` test.
- It makes a disconnected local code chunk (`ECode`, the kernel's `EUserSelfModCode`) and commits a page.
- It writes `mov r0,#42; bx lr`, calls `User::IMB_Range` (`Exec::IMBRange`, now `e32_sys::imb_range`) and calls the
  code.
- It decommits and recommits the page, writes new code and calls it again.
- It patches the code in place and calls it pinned to each CPU.
- On QEMU `virt` (4 × A55): `jit_code: 0x510000 runs on 4 cpus`, `neowb1: 7 passed, 0 failed`. The kernel needed no
  change. The flexible memory model maps the chunk RWX, and the arm64 IMB is `dc cvau` + `ic ialluis`.

**mozjs:** NeoSymbian/mozjs `wb9-jit` `3a23d16c` (from `wb8a`), recorded as `etc/patches/0058-symbian-jit.patch`.
- **Executable memory:** `jit/ProcessExecutableMemorySymbian.cpp` uses one disconnected local code chunk:
  - 32 MiB reserved (`MaxCodeBytesPerProcess` on Symbian, not 140 MiB);
  - pages committed and decommitted as SpiderMonkey asks.
- **No W^X:** the chunk is RWX, so `writeProtectCode` is off and `ReprotectRegion` makes no protect call
  (P.I.P.S. `mprotect` does nothing).
- **The I-cache:** `FlushICache` is `User::IMB_Range`.
- **CPU features** are fixed for ARMv8 AArch32: ARMv7, VFPv3/v4, 32 D registers, NEON, IDIV. The calling convention
  stays softfp, from the compiler's macros.
- **Ion** is off by default on Symbian.
- **Wasm:** wasm's trap handlers are left out because EKA2 has no POSIX signals with a ucontext, so wasm is off.
- **0055** (arm32 no-JIT atomics) stays: it only applies without the ARM code generator.
- **Opt-in:** the JIT is the mozjs `jit` feature. A build without it is the interpreter as before.

**The browser:** browser `wb8` `dc630e7`.
- **JSSHELL:** `cargo sym -p jsshell --features jit`. It prints `js jit: blinterp 1 baseline 1 ion 0 regexp 1`, and
  `jsshell --nojit` turns the tiers off in the same EXE.
- **NEOWEBE:** `cargo sym -p webengine --features jit` (`servo/js_jit`). The Baseline prefs apply only while
  `C:\Private\e0007008\jit.on` exists, so the JIT is off by default. Ion, wasm and asm.js stay off.
- **The pins are local paths for now:** `std/Cargo.toml` and `jsshell/Cargo.toml` point at the mozjs `wb9-jit`
  worktree. Re-pin them to a mozjs rev when `wb8a` and `wb9-jit` merge.

**JSSHELL on QEMU `virt`** (TCG, 4 × A55). Both runs give `jssuite: 9 ok, 0 failed`. The timings show only the
direction: TCG must translate every new piece of JIT code again, so short scripts lose there.

| Test | Interpreter (`--nojit`) | Baseline JIT |
|---|---|---|
| types | 12 ms | 94 ms |
| objects | 18 ms | 91 ms |
| collections | 61 ms | 181 ms |
| text (regexps) | 345 ms | 122 ms |
| async | 16 ms | 36 ms |
| gc_stress | 19.7 s | 6.0 s |
| threads (4 × 5 scripts) | 2.4 s | 2.6 s |

**Next:**
- Run JSSHELL on the Pixel: `jsshell`, then `jsshell --nojit`.
- Time NEOWEBE's `neowebe: load … ms` lines for YouTube, GitHub, Reddit and BBC with the JIT off and on.
- Check the code chunk's memory under a real page.
- **Left for the next run:**
  - Ion;
  - turning the JIT on by default;
  - the cross-core execution-context flush: `FlushExecutionContextForAllThreads` assumes the IMB reaches every core,
    but other cores get no `isb`;
  - wasm, which needs a trap path without signals.

## WB8e: logins

- **The password store (B11):** a store in NEOWEBE's data-caged `C:\private\e0007008` (only the engine can read it).
  Encryption with a device key comes later, shared with the Wi-Fi keys. **Save is on** (the owner, 2026-12-09):
  the store is **not encrypted yet**, plain text in the cage (`passwords`: site, user, password per line). A touched
  field of the site's https sign-in form gets its latest sign-in; a sign-in already saved as it is gets no sheet.
- **The cookie rule** (allow / block third-party) and **the JavaScript switch** are applied since WB10d, as Servo
  prefs for the whole engine (not per webview): checked on the Pixel 2026-12-16.
- **The gate:** GitHub and Google sign-in, still signed in after an engine restart.

## The site list and timings

Measured on the Pixel over Wi-Fi: the time from Load to `Load::Complete`, and whether the page works.

| Site | Before WB8 | After WB8 | Notes |
|---|---|---|---|
| en.m.wikipedia.org (an article) | — | ~25 s, 12 s with masks (2026-12-08) | renders; icons right since WB8c's masks |
| github.com (a repo, a file) | — | ~23 s (2026-12-08, 64 sockets); 24 s (2026-12-09) | was blank: `connect` ERANGE with NeoNet's 24 sockets (neohw `wb7e`); 2026-12-09: no CORS or module-script error in the log (the failures were lookups and connects, now named, and the DNS work fixed them) |
| reddit.com (r/rust) | — | ~18 s (2026-12-08) | passes Reddit's JS challenge, the feed renders; icons show since 2026-12-09 (inline `<svg>` gets the page's colour, servo `3bf3870bfe`); after a long session (720p video, GitHub, BBC) the engine ran out of its 512 MB heap here (next: a heap budget) |
| bbc.com/news | — | ~24 s (2026-12-08) | was blank: 64 sockets ran out too (now 128), then a taffy assertion on a 4-aligned `calc()` pointer (fixed in std: every heap block 8-aligned); 17 lookups failed (2026-12-08); 2026-12-09: 7 s, 0 failed (both DNS servers, a retry, a cache, IPv4 reassembly: neohw `67ddba6`) |
| news.ycombinator.com | — | 1.9 s (2026-12-08) | correct |
| developer.mozilla.org (`<video>` page) | — | ~20 s (2026-12-08) | renders, its examples create players; icons right since WB8c's masks (browser logos, notecards, external links) |
| m.youtube.com (home, search, watch) | — | home ~45 s, search works, watch page 18 s (2026-12-08) | the video plays through MSE: [WB7 results](wb7-media.md#results) |
| GitHub sign-in | — | — | |
| Google sign-in | — | — | |
| commons.wikimedia.org (a WebM video) | — | — | [WB7](wb7-media.md) |
