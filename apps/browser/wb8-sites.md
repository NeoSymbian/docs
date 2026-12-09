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

**Measure on the interpreter first.** If YouTube and GitHub are usable without it, WB8d is parked.

**What a JIT needs:**
- executable memory from a local code chunk;
- I-cache maintenance (`User::IMB_Range`) after writing code;
- SpiderMonkey's `ProcessExecutableMemory` for Symbian, in the mozjs fork;
- a kernel check that local code chunks and I-cache maintenance work for AArch32 EL0 on the AArch64 port.

The mozjs fork's arm32 `--disable-jit` patch (0055) is reverted for the JIT build.

## WB8e: logins

- **The password store (B11):** a store in NEOWEBE's data-caged `C:\private\e0007008` (only the engine can read it).
  Encryption with a device key comes later, shared with the Wi-Fi keys. **Save is on** (the owner, 2026-12-09):
  the store is **not encrypted yet**, plain text in the cage (`passwords`: site, user, password per line). A touched
  field of the site's https sign-in form gets its latest sign-in; a sign-in already saved as it is gets no sheet.
- **The cookie rule** (allow / block third-party) and **the JavaScript switch** need per-webview pref plumbing in the
  Servo fork.
- **The gate:** GitHub and Google sign-in, still signed in after an engine restart.

## The site list and timings

Measured on the Pixel over Wi-Fi: the time from Load to `Load::Complete`, and whether the page works.

| Site | Before WB8 | After WB8 | Notes |
|---|---|---|---|
| en.m.wikipedia.org (an article) | — | ~25 s, 12 s with masks (2026-12-08) | renders; icons right since WB8c's masks |
| github.com (a repo, a file) | — | ~23 s (2026-12-08, 64 sockets) | was blank: `connect` ERANGE with NeoNet's 24 sockets (neohw `wb7e`); module scripts (WB8c) |
| reddit.com (r/rust) | — | ~18 s (2026-12-08) | passes Reddit's JS challenge, the feed renders; icons missing (WB8c) |
| bbc.com/news | — | ~24 s (2026-12-08) | was blank: 64 sockets ran out too (now 128), then a taffy assertion on a 4-aligned `calc()` pointer (fixed in std: every heap block 8-aligned); 17 lookups fail (NEONET now logs their names) |
| news.ycombinator.com | — | 1.9 s (2026-12-08) | correct |
| developer.mozilla.org (`<video>` page) | — | ~20 s (2026-12-08) | renders, its examples create players; icons right since WB8c's masks (browser logos, notecards, external links) |
| m.youtube.com (home, search, watch) | — | home ~45 s, search works, watch page 18 s (2026-12-08) | the video plays through MSE: [WB7 results](wb7-media.md#results) |
| GitHub sign-in | — | — | |
| Google sign-in | — | — | |
| commons.wikimedia.org (a WebM video) | — | — | [WB7](wb7-media.md) |
