<!-- SPDX-License-Identifier: Apache-2.0 -->
# GPU: the Adreno 615

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-16 · Neighbours: [display](display.md) (the DPU),
[gpu-mesa](gpu-mesa.md) (OpenGL ES), [venus](venus.md), [smooth-ui](../neoui-shell/smooth-ui.md)

Started 2026-12-16. This replaces smooth-ui's parked S6. The program has three documents:
- this one: the kernel driver (GX0–GX6), the `neogpu` 2D engine and its users (GX7–GX10);
- [display.md](display.md): the display processor (DP0–DP5): vsync, swapchain, planes;
- [gpu-mesa.md](gpu-mesa.md): Mesa's freedreno OpenGL ES and the browser on it (GL0–GL4).

## Why

- **The UI:** every pixel is drawn by the CPU and copied into ABL's uncached splash framebuffer, at about 3.5 ns a
  pixel (8 ms a full screen). Fades and scrolls miss 16.7 ms ([smooth-ui S2](../neoui-shell/smooth-ui.md#s2-retained-layers-and-a-cpu-compositor)).
- **Video:** YUV → RGB, scaling and turning cost 12–28 ms a frame on the CPU ([video-sync.md](../apps/files/video-sync.md)).
- **The browser:** WebRender runs on SWGL, software GL.

## Decisions (the owner, 2026-12-16)

| # | Decision |
|---|---|
| 1 | Two user-side APIs: `neogpu`, a `no_std` Rust 2D engine for the shell and video; and Mesa's freedreno OpenGL ES 3.2 for the browser and future GL apps. Vulkan (turnip) is a later option. |
| 2 | The display processor is a parallel lane ([display.md](display.md)); GPU output is scanned out without copies. |
| 3 | Slint keeps its CPU renderer. The GPU and the planes do the compositing. |
| 4 | The Pixel first. Per-chip tables keep the OnePlus 6T (Adreno 630) a later small stage (GX10). |
| 5 | **Per-process GPU page tables from the first submit.** |
| 6 | The kernel interface is a Symbian LDD whose operations mirror Linux msm's uAPI, so Mesa's msm backend needs only a shim. |

## Architecture

```
 Slint (CPU) ─┐   apps (neoapp) ─┐      browser NEOWEBE ── WebRender ── Mesa GLES (freedreno)
              │                  │                                         │  neodrm (msm ioctls)
              ▼                  ▼                                         ▼
 SYSSTART compositor ── neogpu (no_std: r2d blits, fixed r3d shaders) ── e32::gpu ──┐
        │  planes                                                                     │
        ▼                                                                             ▼
 e32::display ── d_display LDD ── qcom_dpu          d_gpu LDD (msm-shaped) ── qcom_adreno PDD
                                                    Adreno SMMU (TTBR1 global, TTBR0 per process)
                                                    GMU (HFI, DCVS) · SQE · zap (PAS 13)
```

**Buffers** are one kind everywhere: shared kernel chunks (GEM buffer objects). A chunk handle crosses processes
(app → shell → display), so an app's GPU-rendered buffer can be scanned out with no copy.

### Kernel (`kernel`, `baseport/arm64`)

| File | What |
|---|---|
| `sdm670_assp/qcom_gpucc.cpp` | GPU_CC: the CX GDSC, the GMU clocks, the GCC GPU branches |
| `sdm670_assp/qcom_gmu.cpp` | GMU firmware load, boot, HFI, OOB handshakes, DCVS, the PDC/RSC sequences |
| `sdm670_assp/qcom_adreno.cpp` | The PDD: SQE, ring buffer, `CP_ME_INIT`, the per-chip hwcg and protect tables, zap via PAS 13, the RBBM interrupt, fence retire, hang recovery |
| `sdm670_assp/qcom_smmu.cpp` | Refactored into instances (base, bank count), so it drives the apps SMMU and the Adreno SMMU |
| `common/specific/d_gpu.cpp`, `common/inc/neo_gpu.h` | The generic LDD and its uAPI header (mirrored in `e32-sys`) |
| `virt_assp/` stub PDD | No GPU on QEMU `virt`: fences signal at once, so buffer lifetime and process-death cleanup run in CI |

### The uAPI, v1 (msm-shaped)

One `RBusLogicalChannel` per process; the kernel cleans up when the process dies.

| Op | Linux msm twin | What |
|---|---|---|
| GET_PARAM | `MSM_GET_PARAM` | chip id, GMEM size and base, VA range, timestamp, clock |
| GEM_NEW | `MSM_GEM_NEW` | a buffer: a shared chunk, cached or write-combined, mapped into the channel's GPU page table |
| GEM_INFO | `MSM_GEM_INFO` | its GPU address and chunk handle |
| GEM_IMPORT | prime import | a buffer from another process's chunk handle |
| GEM_CPU_PREP / FINI | `MSM_GEM_CPU_PREP/FINI` | wait for the GPU, cache maintenance |
| SUBMITQUEUE_NEW / CLOSE | same | queues with a priority (one ring at first) |
| SUBMIT | `MSM_GEM_SUBMIT` | IB list + buffer list (read/write flags) → a fence |
| WAIT_FENCE | `MSM_WAIT_FENCE` | asynchronous, a `TRequestStatus` |
| LOAD_FIRMWARE | — | one-shot, `ECapabilityCommDD`, from `GPUINIT.EXE` |

**Isolation:** each channel has its own TTBR0 page table, switched in the ring before its IBs
(`CP_SMMU_TABLE_UPDATE`). The kernel's own buffers live in TTBR1. The CP protect table stops IBs writing registers.

### Firmware

`GPUINIT.EXE` (neohw, one-shot) reads `a630_sqe.fw`, `a630_gmu.bin` and the zap shader from `vendor_a` through ext4ro
and hands them to LOAD_FIRMWARE, as VENUSD does for Venus. The kernel keeps the SQE and GMU images for recovery and
resume. Firmware is never stored in a repository.

### `neogpu` (new repository, Apache-2.0, `no_std`)

- `adreno-regs`: registers and packet opcodes generated from Mesa's rnndb XML (MIT).
- `neogpu`: buffers, submit and fences over `e32::gpu`; a PM4 builder; 2D operations: r2d for fill, copy, scaled
  copy and format conversion; r3d with fixed shaders (alpha blend, NV12 → RGB, turning), assembled offline with
  Mesa's ir3 tools.
- Host golden tests of the command streams.

### Users

| User | What it gets | Stage |
|---|---|---|
| neoui shell | Planes for its layers ([display.md](display.md) DP4); `neogpu` composes what doesn't fit the planes, scroll shifts, copies | GX8 |
| Files video | Windowed and landscape video: NV12 → RGB + scale on the GPU | GX9 |
| Browser | WebRender on OpenGL ES ([gpu-mesa.md](gpu-mesa.md)) | GL3, GL4 |
| Full-screen video | A display video plane, no GPU ([display.md](display.md) DP5) | DP5 |

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| GX0 | Facts: firmware on `vendor_a`, the speed-bin fuse, GPU_CC, the GMU bring-up and HFI version, PDC/RSC, the Adreno SMMU's state after ABL, the SCM aperture call, PAS 13 | active | 2026-12-16 | facts being gathered |
| GX1 | Power + GMU: GPU_CC CX GDSC and clocks, GCC GPU branches, the bandwidth vote, GMU firmware load and boot, HFI init, GX on | open | — | exit: RBBM chip id reads 0x06010500, the GMU's HFI answers |
| GX2 | The Adreno SMMU: `qcom_smmu.cpp` as instances; TTBR1 global, TTBR0 per address space; fault logging | open | — | exit: GMU and CP buffers mapped, no faults |
| GX3 | The CP: SQE, ring, `CP_ME_INIT`, hwcg, protect, zap via PAS 13, `CP_SET_SECURE_MODE 0`; the RBBM interrupt and fences; `CP_SMMU_TABLE_UPDATE` per submit | open | — | exit: a kernel self-test fence lands; two address spaces isolated |
| GX4 | The `d_gpu` LDD (uAPI v1), per-process TTBR0, process-death cleanup, the `virt` stub PDD, `e32::gpu`, `GPUINIT.EXE` | open | — | exit: two processes can't read each other's buffers; `virt` CI `NEOGPU1` |
| GX5 | Robustness: hang detection, GMU/CP recovery, the guilty fence fails; idle power collapse and resume | open | — | exit: a forced hang recovers; 30-minute soak; `stdtest smp` 7 ok ×3 |
| GX6 | DCVS: GMU performance levels from the OPPs and the speed bin; bandwidth by load; a thermal hook | open | — | exit: the clock follows the load |
| GX7 | `neogpu`: register tables, PM4 builder, r2d operations, fixed r3d shaders, host golden tests | active | 2026-12-16 | scaffold started |
| GX8 | neoui on the GPU: what the planes can't hold, scroll shifts, copies; the CPU path as the fallback | open | — | exit: smooth-ui's S2 table all ≤ 16.7 ms |
| GX9 | Files video through the GPU (zero copy from Venus after VN5) | open | — | exit: landscape ≥ 29.5 fps, ≤ 1 % dropped |
| GX10 | The Adreno 630 (OnePlus 6T) through the per-chip table | parked | — | later, outside the program's acceptance |
<!-- /stages -->

## Order and lanes

| Wave | GPU (kernel) | Display (kernel) | Rust | Mesa / browser |
|---|---|---|---|---|
| W0 | GX0 facts | DP0 facts | `neogpu` scaffold | GL0 spike |
| W1 | GX1 | DP1 | PM4 builder, golden tests | GL0 |
| W2 | GX2, GX3 | DP2 (+ `e32::display`, vsync pacing) | `e32::gpu` | — |
| W3 | GX4 | DP3 | — | GL1 |
| W4 | GX5 | DP4 (protocol 1.26) | GX7 on the phone | GL1 on the phone |
| W5 | GX6 | DP5 (after VN5) | GX8, GX9 | GL2 |
| W6 | soak | soak | — | GL3, GL4 |

Each wave ends with one RAM boot of an integration image on the Pixel. Nothing is flashed or installed.

## Program acceptance (the Pixel)

1. smooth-ui's S2 animation table re-run: everything ≤ 16.7 ms, no tearing.
2. Files: 1080p video full screen on a plane, landscape through the GPU, ≤ 1 % dropped.
3. The browser on OpenGL ES: the WB9 sites render as on SWGL; scrolling at 60 fps.
4. Two GPU processes are isolated: a cross-read faults only the guilty process.
5. A forced GPU hang recovers.
6. A 30-minute mixed soak: no reset, no SMMU fault; `stdtest smp` 7 ok ×3.

## Risks

- **PAS 13:** if TrustZone refuses the zap shader, the GPU can't leave secure mode. That blocks the GPU.
- **The GMU:** its firmware and HFI version decide the boot path (GX0 checks).
- **Per-process tables:** they may need the SCM aperture call. The fallback is a CPU-side TTBR0 switch with
  serialized submits.
- **Licences:** Linux (`drivers/gpu/drm/msm`) is GPL-2.0 and read for facts only. Mesa and its rnndb are MIT.
  Firmware stays on `vendor_a`.
