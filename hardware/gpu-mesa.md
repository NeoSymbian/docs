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

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| GL0 | Spike: a static freedreno + GLES + EGL build for the user side; the P.I.P.S. gaps listed and shimmed | active | 2026-12-16 | started |
| GL1 | `neodrm` over uAPI v1; `NEOGL.EXE` draws a triangle into a buffer and reads it back | open | — | exit: correct pixels on the Pixel; the driver reports an A615 |
| GL2 | Robustness: a dEQP-GLES3 functional subset, shader compile cost, a shader cache on C: | open | — | exit: the agreed subset passes, no GPU faults |
| GL3 | The browser on OpenGL ES: WebRender's GL path into a scanned-out buffer, SWGL as fallback | open | — | exit: the WB9 sites render; 60 fps scrolling |
| GL4 | Inline video as NV12 textures; memory, power, a 30-minute soak | open | — | exit: inline 720p ≥ 25 fps |
<!-- /stages -->

## Risks

- P.I.P.S. lacks `MAP_ANON`, file `mmap`, `posix_memalign` and dlopen; Mesa must build static with shims (GL0).
- Shader compiling runs on the phone's CPU; the cache on C: hides it after the first run.
- If GL0 fails, the browser stays on SWGL; the shell and video still gain from `neogpu` and the planes.
