<!-- SPDX-License-Identifier: Apache-2.0 -->
# Mesa: OpenGL ES on the Adreno

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-18 · Neighbours: [gpu](gpu.md),
[the browser](../apps/browser/README.md)

Started 2026-12-16 as the GL lane of the [GPU program](gpu.md).

## Design

- **Fork:** `fork/mesa`, branch `neosymbian`, from Mesa 26.3.2 (MIT), pinned in `build/sources.lock`. Patches stay
  small, guarded and one concern each.
- **Build:** the freedreno gallium driver, GLES and EGL (surfaceless), as static libraries, with a Meson cross file
  over the browser's `armv8-symbian-*` wrappers (AArch32 ARMv8-A, softfp). No LLVM, no dlopen. Since GL2 the shader
  cache is on, in the process's `C:\private\<SID>`. Built by build's `neo apps` from the `sources.lock` pin.
- **`neodrm`:** a libdrm subset. Its `drmIoctl` maps the msm ioctls that freedreno's `msm` backend uses onto the
  `d_gpu` LDD ([gpu.md](gpu.md#the-uapi-v1-msm-shaped)): `mmap` of a buffer is a chunk mapping, a prime fd is a
  chunk handle.
- **The browser:** a `GlesRenderingContext` beside `SwglRenderingContext` (`browser/std/webengine/src/swgl.rs`),
  chosen at start, with SWGL as the fallback. WebRender's GL path draws into a double-buffered GPU buffer, which is
  NEOWEB's surface; the display scans it out ([display.md](display.md) DP4).

## GL0 result (2026-12-16)

Mesa 26.3.2 builds for the user side: freedreno (msm backend), GLES 2/3, EGL surfaceless and desktop GL, as **one
static archive** `libneomesa.a`. A test program (`neosymbian/test/egltest.c`) links into an ELF with no undefined
symbols; every DRM call goes to a stub that fails. The build takes about 45 s on the Mac (the browser SDK runs there
natively): `fork/mesa/neosymbian/build.sh` (a venv with meson ≥ 1.5, mako, pyyaml, packaging; GNU bison ≥ 3).

| Build | Code + read-only data | data | bss |
|---|---|---|---|
| `-O3` | 19.2 MB (10.1 MB code, 9.1 MB rodata; `nir_opt_algebraic.c` alone 7.2 MB) | 11 KB | 182 KB |
| `-Os` | 14.9 MB | 11 KB | 182 KB |

The image fits the E32 format: only `R_ARM_ABS32`, `R_ARM_CALL`, `R_ARM_JUMP24` and `R_ARM_TARGET1` relocations, and
no TLS sections (`__thread` is emulated).

**Gaps:** eleven commits on `fork/mesa` `neosymbian` (`b257eb2`…`18905f9`), each guarded by `DETECT_OS_SYMBIAN`;
the full table is `fork/mesa/neosymbian/README.md`.
- Ten patches: a `symbian` host system; no libdl, librt or `posix_memalign`; mutex + condvar barriers; timed waits
  on the real-time clock; `os_mmap` and total memory through hooks (GL1 fills them); `u_memstream` over `tmpfile`;
  no `MAP_ANON` in rtasm; no device-tree scan; no ir3 disk cache without build-id.
- P.I.P.S. libc gaps go through `neosymbian/compat/` (a force-included header), so Mesa's sources stay untouched for
  them.
- libdrm: its MIT `xf86drm.h` behind a `libdrm.pc`, about 25 `drm*` functions stubbed.

**Decisions for GL1:**
- **The device fd:** EGL opens `/dev/dri/renderD128` and wants `drmGetVersion` = `msm`. P.I.P.S. `open()` can't
  reach an LDD, so `neodrm` owns a small range of fake fds (open, close, poll), or Mesa's loader gets an open hook.
- **ioctl numbers** come out in BSD encoding (P.I.P.S. `sys/ioccom.h`): `neodrm` decodes the `drmCommand*` index,
  never raw Linux numbers.
- **Fences:** freedreno uses sync objects and pollable sync-file fds; uAPI v1 has sync objects ([gpu.md](gpu.md)).
- **Size:** 15–19 MB for each EXE that links GL. One GL process (the browser engine is the only user now) or a DLL
  is decided before a second user appears. Thumb-2 and a GLES-only build are not tried yet.

## GL2: robustness, compile cost, the shader cache (2026-12-17)

**Mesa in the build:** `mesa` is pinned in build's `sources.lock` like the Symbian forks; `neo fetch` puts it in
`src/mesa` (the atlas mirror takes it from the lock too). `neo apps` builds it in the build image (Mesa's
`neosymbian/build.sh`, `BUILDTYPE=minsize`, the browser's C SDK and C++ runtime, the kernel checkout's `neo_gpu.h`)
and puts `libneogl.a`, `libneogles.a` and their `exes.txt` lines into `rust/`, so `neo rom` links NEOGL and NEOGLES
like any Rust EXE. The image needs Meson, Ninja, Mako, PyYAML, bison and flex (build's `docker/toolchain`,
GL2 branch). The Mesa source is not copied into the build volume (nothing there reads it).

**NEOGLES.EXE** (0xE000A003): our own focused GLES 3 cases, not a dEQP slice: dEQP's framework (C++ with exceptions,
its test log) is out of proportion to the subset the browser needs. `triangle` is NEOGL's GL1 check (so an image can carry NEOGLES
alone); 22 more cases cover what WebRender uses: state and
limits, buffers and their maps, its texture formats (RGBA8, BGRA8, R8, RG8, RGBA16F) sampled and rendered to,
pixel pack/unpack buffers with a row length, mipmaps, framebuffer completeness, blits (1:1, flipped, scaled), a 4x
MSAA resolve, indexed draws with depth and scissor, instancing, uniform buffers, vertex texture fetch from RGBA32F and
RGBA32I textures (its GPU cache), transform feedback, fences and occlusion queries, shader errors, premultiplied
blending and two colour attachments; `shader_cache` checks the cache's parts (zlib, stdio, a put and get). Then 33 WebRender programs (`brush_*`, `ps_*`, `cs_*`, `composite`; the variants
a plain page needs first, GLES, from `webrender_build`) are compiled and linked one by one and timed until freedreno's
compile threads are done (`GL_COMPLETION_STATUS_KHR`). Each line is `NEOGLES <case>: ok|FAIL <why>`, then
`NEOGLES wr: … min/avg/max …` and `NEOGLES: 57 cases, N ok, N failed`; the case list is in Mesa's
`neosymbian/README.md`. Arguments: `fake` (virt), `nocache`, `clean` (an empty cache first), `wronly`.

**The shader cache:** Mesa's disk cache, the database type, in `C:\private\<SID>\mesa_shader_cache_db`. What blocked
it on P.I.P.S., and the fix:
- the cache key came from the build-id note (`dl_iterate_phdr`): on Symbian it is Mesa's version and git commit;
- the multi-file cache walks its folders with `openat`/`fstatat`/`unlinkat`/`dirfd` and checks `statvfs`: Symbian
  always uses the database type, which needs only stdio and `ftruncate`;
- the index is mapped between guard pages (`MAP_ANONYMOUS`, `MAP_FIXED`), and P.I.P.S.'s file `mmap` goes through
  System V shared memory, which fails on the device image: on Symbian the index is read into the heap when the cache
  opens and written back when it closes;
- a cache miss reads the headers of every database part (50 by default), each read a file-server request on
  P.I.P.S.: with 50 parts a cold run was 5.6x slower than no cache at all (virt), so Symbian uses one part;
- no `flock`: it always succeeds (data caging gives every process its own cache folder);
- no `HOME`: the folder is `C:/private/<SID>` unless `MESA_SHADER_CACHE_DIR` is set;
- compression needs zlib: P.I.P.S.'s `libz.dll` is not in the ROM, so the calls go to `libzcore.dll`'s `*_r` exports.

**Results so far (QEMU `virt`, `fake`: the stub GPU runs no commands, so only the CPU side counts):** NEOGLES runs to
the end without a fault; the cases that need no GPU results pass (info, limits, state, framebuffer completeness, shader
errors, shader_cache) and so do all 33 WebRender programs; the 17 cases (18 with `triangle`) that read back pixels or GPU-written buffers
fail, as expected there. Compile + link of the 33 programs under QEMU's emulated CPU (TCG on a loaded host, so the
times only compare within one boot): no cache 28.3 s (min 95 ms, avg 858 ms, max 1.66 s); an empty cache 25.7 s
(avg 778 ms: the writes cost nothing visible); the next run, warm, 6.6 s (min 110, avg 200, max 425 ms). The cache
holds 2.3 MB after a run (2 MB of it the key index). The phone numbers are below.

**First Pixel run (2026-12-17, GL2 image 2, mesa 2ba7c03):** FD615, OpenGL ES 3.2, 164 extensions; 51 of 57 cases
ok, the same cold and warm; no SMMU fault, hang or recovery. The 33 WebRender programs: 4.55 s cold (avg 138 ms),
0.83 s warm (avg 25 ms: the cache saves 82 %), 4.24 s without the cache. The six failures trace to bugs in the cases (by
reading them; the next run confirms): the five `tex_*` cases sampled their own render target (making the target bound its texture to unit 0
after the sampled one), and `transform_feedback` drew with no framebuffer bound, which GL rejects
(INVALID_FRAMEBUFFER_OPERATION: the surfaceless default framebuffer is incomplete), so nothing was written; both fixed
in mesa 06623b7 (a failed case now also prints a pending GL error).

**Second Pixel run (image 3, mesa 06623b7):** both fixes confirmed (every `tex_*` case, `transform_feedback`,
`triangle` ok), but a Mesa worker thread panicked KERN-EXEC 0 (a bad handle) right after the WebRender line and the
process hung, so the run has no summary and the next runs never started. One cause found and fixed (mesa 40117b5):
neodrm forgot a GEM handle's chunk only after the LDD's GEM_CLOSE, and the LDD reuses the lowest free handle at once,
so another thread's new buffer could get the closing buffer's chunk from GEM_INFO, closed a moment later; its next
map then used a closed handle. Freedreno frees and allocates buffers on several threads (its compile threads, the
threaded context), so the window is real; a host test now reproduces it. Whether it was this run's panic, the next run
shows: Mesa's threads now carry their queue names (`ir3q0`, `gdrv0`, `disk$0`) in a panic line, and NEOGLES logs each
teardown step (`NEOGLES end: …`).

**Third Pixel run (image 4, mesa 40117b5):** the functional cases and the compile pass again, then at `eglTerminate`
the shader cache's second writer thread panicked: `NEOGLES.EXE::disk$1 Panic KERN-EXEC 0`, and the process hung.
`disk$1` is a thread Mesa's queue starts on demand, from whichever thread adds a job while another waits (here a
compile thread); the first one, started with the cache, never panicked, and the same run on `virt` ends cleanly.
Which handle it used is not known yet. Image 5 (mesa f359123) keeps the cache to that one thread on Symbian (a phone
needs no parallel cache writes), and NEOGLES ends a run that hangs for 300 s, so the next run still starts;
`neogles nocache` runs everything without the cache, to tell the two apart.

**Phone run** (a RAM boot of the GL2 image; the output is in the kernel log). The Pixel's bootloader refuses a RAM
boot over about 112 MB ("Buffer Too Small"): a ROM with both 15 MB GL EXEs made 141 MB, so the GL2 image carries
NEOGLES alone and leaves out the browser's 17 MB JSSHELL test shell:
1. boot, `phone.py sh gpuinit`, the monitor's `gpu cp`;
2. `neogles clean` (cold), `neogles` (warm), `neogles nocache wronly` (no cache).

Pass: each `neogles` run ends `NEOGLES: 57 cases, 57 ok, 0 failed` / `neogles: PASS (0 failed)` (`wronly`: 34 cases; with `nocache` 33);
the warm `NEOGLES wr:` total well under the cold one; no SMMU fault, GPU hang or recovery in the kernel log.

## GL4: inline video as NV12 textures (2026-12-18)

Inline video on the GLES engine is drawn by WebRender from textures. The CPU converts no colours, and Venus's pictures
are not copied (browser#33, servo#7):
- **Venus's pictures where Venus wrote them.** With VENUSD 1.1 (venus.md VN5), the browser's Venus client takes
  `SHARED` pictures: a chunk handle plus the NV12 layout. It holds each slot until the engine no longer reads it, then
  sends `RELEASE`.
  - Before each paint, the engine imports a new slot once: neodrm's prime fd from the chunk, then two
    `EGL_EXT_image_dma_buf_import` images (R8 luma, GR88 chroma at the CbCr offset, Venus's stride).
  - One shader then draws RGB into the player's texture: BT.709 from 720 rows, else BT.601, limited range.
  - WebRender samples that texture as an external image, through an embedder handler added to Servo, so it never
    waits on the script thread.
- **Fallbacks.** VENUSD 1.0, software codecs and a failed import (logged once, `buffer import failed`) take the
  copying `PICTURE`. On GLES their planes are uploaded as textures, so still no CPU conversion. SWGL keeps the BGRA
  path. Full-screen video still takes `PICTURE` (a shortcut).
- **Log, every 5 s:** `neowebe: video 5000 ms: N shown (F fps, Z zero-copy, U uploaded), H handed, D dropped; I imports
  avg … ms, upload avg … ms, convert cpu avg … ms, gpu avg … ms`.

**Pixel check** (image 7): RAM-boot, run `gpuinit`, install the engine, then open
`http://192.168.3.20:8099/gl4/` (inline 720p30 H.264 with text to scroll). Pass:
- `video on the GPU (Venus's buffers imported)`;
- the 5-s lines show ≥ 25 fps, all zero-copy, 0 uploaded, and ≤ 2 % dropped;
- then a 30-minute browse soak with no reset, SMMU fault or GPU hang, with the engine's and NEOWEB's RSS taken at 0,
  15 and 30 min.

**Result (2026-12-18):** inline 720p 28.6 fps, 2 dropped per 5 s, 144/144 zero-copy. The 30-minute browse soak
ran on the release candidate: 31 cycles (video page, flings, site loads), 0 phone resets, the engine's heap between 200
and 350 MB, inline 720p ~30 fps; `stdtest smp` 7 ok three times after. The engine itself is not yet steady: see the
address-bar crash and the handle growth in [known issues](../known-issues.md).

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| GL0 | Spike: a static freedreno + GLES + EGL build for the user side; the P.I.P.S. gaps listed and shimmed | done | 2026-12-16 | libneomesa.a links into egltest.elf, 14.9 MB at -Os; fork/mesa neosymbian b257eb2..18905f9 (local) |
| GL1 | `neodrm` over uAPI v1; `NEOGL.EXE` draws a triangle into a buffer and reads it back | done | 2026-12-17 | Pixel: NEOGL (surfaceless EGL, GLES 3.2) → GL_RENDERER FD615, a triangle into a 64×64 buffer read back 4096/4096 right, 0 GL errors, 0 SMMU faults; neodrm fixed (SYNCOBJ_IN/OUT flags, relative timeouts); fork/mesa `neosymbian` 78eec60 not published yet |
| GL2 | Robustness: a dEQP-GLES3 functional subset, shader compile cost, a shader cache on C: | done | 2026-12-17 | Pixel (image 5, mesa d55b12e = gl2 f359123): NEOGLES 57/57 ok cold and warm, 33/33 with no cache, no thread panic, no SMMU fault, no GPU hang; WebRender's 33 programs compile in 4.57 s cold → 0.79 s warm (avg 138.5 → 24.0 ms), 4.23 s with no cache; the cache holds 4 files, 2.3 MB. Fixes: neodrm handle-reuse race, one shader-cache thread on Symbian (an on-demand second thread panicked KERN-EXEC 0 at `eglTerminate`), a 300 s watchdog. Mesa in `neo apps` (build#101) waits for the toolchain image (meson etc.) to be published |
| GL3 | The browser on OpenGL ES: WebRender's GL path into a scanned-out buffer, SWGL as fallback | done | 2026-12-18 | Closed at ~30 fps by the owner's decision of 2026-12-18; 60 fps moves to GL5. Pixel (release 2026-12-18-yakquill: engine gl18, NEOWEB gl15; browser#32, servo#7, mesa#1): `renderer gles (FD615)`; scroll 28–37 fps, and gl15 keeps the GPU path through the toolbar's show/hide (no read-back stall); the WB9 site set loads (Wikipedia, DuckDuckGo, GitHub, Stack Overflow, BBC); background painting stopped by protocol 1.13 Visible; without a GPU the engine falls back to SWGL. Open: an engine crash on ~1 in 15 address-bar taps and handle growth per site load (known issues) |
| GL4 | Inline video as NV12 textures; memory, power, a 30-minute soak | done | 2026-12-18 | Pixel (browser#33, servo#7): inline 720p 28.6 fps, 2 dropped per 5 s, 144/144 pictures zero copy; on the release candidate inline 720p ~30 fps and a 30-min browse soak, 31 cycles, 0 phone resets, engine heap 200–350 MB; `stdtest smp` 7 ok ×3; the program's 30-min mixed soak passed (gpu.md, "The 30-minute mixed soak") |
| GL5 | 60 fps scrolling; CSS animations on the compositor; no animation of off-screen images; the Mesa null call | active | — | Pixel 2026-12-19 (kernel#79, mesa#3, servo#8, browser#34, e32-rs#25; release 2026-12-19-owlshell). Done: (2) CSS transform/opacity animations are WebRender property bindings: on Wikipedia idle, 20–33 of 29–36 display lists per 2 s are kept without a scene build (before: a build on every tick, ~17 ms); (3) only images within the viewport plus half a screen animate; (4) heap BOs map through their block (no jump to 0); (5) cached GPU buffers for read-backs (CPU-cached, cleaned at SUBMIT, invalidated at CPU_PREP; the Adreno SMMU is not IO-coherent): NEOGPU1 read-back 15 MB/s write-combined → 1429 MB/s cached, NEOGL `glReadPixels` 573 MB/s, 17/17 incl. isolation. (1) The page plane (protocol 1.14): WebRender draws the page straight into three scanned-out buffers, so the ~9 ms copy is gone (all frames into the plane, copy 0); scroll is still 20–28 fps because the main-thread paint takes 21–31 ms (Servo + WebRender). Open: (1) 60 fps, the paint itself |
<!-- /stages -->

## Risks

- P.I.P.S. lacks `MAP_ANON`, file `mmap`, `posix_memalign` and dlopen; Mesa must build static with shims (GL0).
- Shader compiling runs on the phone's CPU; the cache on C: hides it after the first run.
- If GL0 fails, the browser stays on SWGL; the shell and video still gain from `neogpu` and the planes.
