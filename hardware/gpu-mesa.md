<!-- SPDX-License-Identifier: Apache-2.0 -->
# Mesa: OpenGL ES on the Adreno

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-16 · Neighbours: [gpu](gpu.md),
[the browser](../apps/browser/README.md)

Started 2026-12-16 as the GL lane of the [GPU program](gpu.md).

## Design

- **Fork:** `fork/mesa`, branch `neosymbian`, from Mesa 26.3.2 (MIT), pinned in `build/sources.lock`. Patches stay
  small, guarded and one concern each.
- **Build:** the freedreno gallium driver, GLES and EGL (surfaceless), as static libraries, with a Meson cross file
  over the browser's `armv8-symbian-*` wrappers (AArch32 ARMv8-A, softfp). No LLVM, no shader cache at first, no
  dlopen.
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

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| GL0 | Spike: a static freedreno + GLES + EGL build for the user side; the P.I.P.S. gaps listed and shimmed | done | 2026-12-16 | libneomesa.a links into egltest.elf, 14.9 MB at -Os; fork/mesa neosymbian b257eb2..18905f9 (local) |
| GL1 | `neodrm` over uAPI v1; `NEOGL.EXE` draws a triangle into a buffer and reads it back | done | 2026-12-17 | Pixel: NEOGL (surfaceless EGL, GLES 3.2) → GL_RENDERER FD615, a triangle into a 64×64 buffer read back 4096/4096 right, 0 GL errors, 0 SMMU faults; neodrm fixed (SYNCOBJ_IN/OUT flags, relative timeouts); fork/mesa `neosymbian` 78eec60 not published yet |
| GL2 | Robustness: a dEQP-GLES3 functional subset, shader compile cost, a shader cache on C: | open | — | exit: the agreed subset passes, no GPU faults |
| GL3 | The browser on OpenGL ES: WebRender's GL path into a scanned-out buffer, SWGL as fallback | open | — | exit: the WB9 sites render; 60 fps scrolling |
| GL4 | Inline video as NV12 textures; memory, power, a 30-minute soak | open | — | exit: inline 720p ≥ 25 fps |
<!-- /stages -->

## Risks

- P.I.P.S. lacks `MAP_ANON`, file `mmap`, `posix_memalign` and dlopen; Mesa must build static with shims (GL0).
- Shader compiling runs on the phone's CPU; the cache on C: hides it after the first run.
- If GL0 fails, the browser stays on SWGL; the shell and video still gain from `neogpu` and the planes.
