<!-- SPDX-License-Identifier: Apache-2.0 -->
# GPU: the Adreno 615

Part of [Hardware](README.md) · Status: done · Updated: 2026-12-18 · Neighbours: [display](display.md) (the DPU),
[gpu-mesa](gpu-mesa.md) (OpenGL ES), [venus](venus.md), [smooth-ui](../neoui-shell/smooth-ui.md)

Started 2026-12-16. This replaces smooth-ui's parked S6. The program has three documents:
- this one: the kernel driver (GX0–GX6), the `neogpu` 2D engine and its users (GX7–GX10); the start at boot (GX11);
- [display.md](display.md): the display processor (DP0–DP5): vsync, swapchain, planes;
- [gpu-mesa.md](gpu-mesa.md): Mesa's freedreno OpenGL ES and the browser on it (GL0–GL5).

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
| 7 | (2026-12-17) **UID block 0xE000Axxx** for the GPU program's user-side EXEs: `NEOGL.EXE` 0xE000A001 (Mesa GLES test), `NEOGPUT.EXE` 0xE000A002 (neogpu ops test), `NEOGLES.EXE` 0xE000A003 (GLES3 subset); the next is 0xE000A004. Earlier ones keep their UIDs (NEOGPU1 0xE000100D, NEODISP1 0xE000100E in e32-rs; GPUINIT 0xE0003007 in neohw). |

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
| SUBMIT | `MSM_GEM_SUBMIT` | IB list + buffer list (read/write flags) + in/out sync objects → a fence |
| WAIT_FENCE | `MSM_WAIT_FENCE` | asynchronous, a `TRequestStatus` |
| SYNCOBJ_CREATE / DESTROY / RESET / SIGNAL | `DRM_IOCTL_SYNCOBJ_*` | sync objects (the owner, 2026-12-16: in v1, so turnip can use the same interface later) |
| SYNCOBJ_WAIT | `DRM_IOCTL_SYNCOBJ_WAIT`, `TIMELINE_WAIT` | wait all or any, with a timeout; also asynchronous |
| SYNCOBJ_EXPORT / IMPORT | sync-file fds | a sync object's fence as a handle another process can wait on |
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

## GX0 facts

Sources: the phone's DTB (`private/bonito.dtb`), the factory image's `vendor.img` (SP2A.220505.008, read in a
scratch folder, never copied), Mesa's register files (MIT: `freedreno/registers/adreno/{a6xx.xml,a6xx_gmu.xml,
adreno_pm4.xml}`), and Linux (GPL-2.0, **facts only**): `msm/adreno/{a6xx_gpu.c,a6xx_gmu.c,a6xx_hfi.c,a6xx_catalog.c,
adreno_gpu.c}`, `clk/qcom/{gpucc-sdm845.c,gcc-sdm845.c,gdsc.c}`, `iommu/arm/arm-smmu/arm-smmu-qcom.c`,
`firmware/qcom/qcom_scm.c`, `soc/qcom/mdt_loader.c`, `interconnect/qcom/sdm670.c`, `dts/qcom/sdm670*.dts*`.

Register offsets in Mesa's files are in 32-bit words from the GPU base `0x5000000`; the tables below give physical
addresses (base + 4 × offset).

### The DTB

| Item | Value |
|---|---|
| GPU | `gpu@5000000`, `qcom,adreno-615.0` (chip id 0x06010500, Linux family ADRENO_6XX_GEN1 = "a630 family") |
| Registers | `kgsl_3d0_reg_memory` `0x5000000` + 0x40000; `cx_mem` (CX_MISC) `0x509e000` + 0x10 |
| GPU interrupt | SPI 300 (INTID 332), level high |
| GMU | `gmu@506a000`, `qcom,adreno-gmu-615.0`: `gmu` `0x506a000` + 0x30000, `gmu_pdc` `0xb280000` + 0x10000, `gmu_pdc_seq` `0xb480000` + 0x10000 |
| GMU interrupts | `hfi` SPI 304 (INTID 336), `gmu` SPI 305 (INTID 337), level high |
| GMU clocks | `gmu` = GPU_CC_CX_GMU_CLK, `cxo` = GPU_CC_CXO_CLK, `axi` = GCC_DDRSS_GPU_AXI_CLK, `memnoc` = GCC_GPU_MEMNOC_GFX_CLK |
| GMU power domains | `cx` = GPU_CX_GDSC, `gx` = GPU_GX_GDSC (GPU_CC); the GPU node itself has none |
| GPU_CC | `clock-controller@5090000` + 0x9000, `qcom,sdm845-gpucc`; parents `bi_tcxo`, GCC GPLL0 GPU tap, GPLL0 div tap |
| Adreno SMMU | `iommu@5040000` + 0x10000, `qcom,sdm670-smmu-v2` + `qcom,adreno-smmu` + `qcom,smmu-v2`; clocks `bus` = GCC_GPU_MEMNOC_GFX, `iface` = GCC_GPU_CFG_AHB; power domain GPU_CX_GDSC |
| SMMU interrupts | 2 global: SPI 229, 231 (INTID 261, 263), level; 8 context: SPI 364–371 (INTID 396–403), edge |
| Streams | GPU `iommus = <&adreno_smmu 0>` (SID 0), GMU `<&adreno_smmu 5>` (SID 5); one cell, so exact matches |
| Zap carve-out | `gpu@97a15000`, 8 KB (`0x97a15000`–`0x97a16fff`), `no-map`; `firmware-name` = `qcom/sdm670/sargo/a615_zap.mbn` (a mainline path) |
| Interconnect | `gfx-mem`: mem_noc `MASTER_GRAPHICS_3D` (7) → mem_noc `SLAVE_EBI_CH0` (14) |
| Speed bin | `nvmem-cells` → qfprom `0x784000` cell `gpu-speed-bin@1a2`: 2 bytes at +0x1a2, bits 5..12 |
| GMU OPP | 200 MHz, level 48 |

GPU OPPs (`opp-supported-hw` is a mask of speed-bin bits, below):

| MHz | Level | Peak kBps | supported-hw |
|---|---|---|---|
| 780 | 416 (TURBO_L1) | 7216000 | 0x08 |
| 750 | 384 (TURBO) | 7216000 | 0x08 |
| 700 | 384 | 7216000 | 0x04 |
| 650 | 320 (NOM_L1) | 7216000 | 0x0c |
| 565 | 256 (NOM) | 7216000 | 0x0c |
| 504 | 256 | 7216000 | 0x02 |
| 430 | 192 (SVS_L1) | 7216000 | 0x0f |
| 355 | 128 (SVS) | 6220000 | 0x0f |
| 267 | 64 (LOW_SVS) | 4068000 | 0x0f |
| 180 | 48 (MIN_SVS) | 1804000 | 0x0f |

### 1. The firmware on `vendor_a`

All in `/vendor/firmware` (nothing GPU-related in `/vendor/etc/firmware` or `/vendor/lib/firmware`):

| File | Bytes | What |
|---|---|---|
| `a630_sqe.fw` | 32136 | the CP microcode (SQE) |
| `a630_gmu.bin` | 32768 | the GMU's Cortex-M3 image |
| `a615_zap.mdt` | 6684 | zap: ELF headers (0x94) + hash segment (0x1988) |
| `a615_zap.b00` / `.b01` / `.b02` | 148 / 6536 / 1984 | the same split per program header |
| `a615_zap.elf` | 14272 | the zap whole (same headers; no `.mbn` on the phone) |

**SQE.** Linux loads the file from its second word (`adreno_fw_create_bo` skips dword 0, which is 0 here):
`CP_SQE_INSTR_BASE` points at file + 4. Its first word is then `0x016ee19a`: version `0x19a` (≥ 0x190) and patch
nibble 0xa with word 2's low nibble 1, so `a6xx_ucode_check_version` accepts it and sets `has_whereami`
(the `CP_WHERE_AM_I` rptr shadow).

**GMU.** A raw Cortex-M3 image, no block headers: word 0 = initial SP `0x00043f80` (in the DTCM at GMU address
0x40000), word 1 = reset vector `0x9` (Thumb). Code ends at 0x4664; the rest is zero padding to exactly 0x8000.
Linux picks the boot path by GPU family, not by the file: A615 is in the "a630 family", so `gmu->legacy = true`:
- the whole file is written from `GMU_CM3_ITCM_START` on (Linux refuses > 0x8000 bytes; this one is exactly
  0x8000). The ITCM (16 KB) and DTCM (16 KB) windows are back to back, so the file's second half is the DTCM's
  initial image;
- HFI v1: queue ids 0/4/5, `FW_VERSION` with "supported 1.10" (`0x100a0000`), the v1 perf table, no ACD/IFPC/CLX;
- OOB requests use the legacy bits (below); SPTPRAC is the CPU's job.
The file has no version field; the firmware answers `FW_VERSION`. `a6xx_gmu_start` reads `GMU_CORE_FW_VERSION`
(`0x5074fe0`, a DTCM word = file offset 0x7fe0) before releasing the reset: ≤ `0x20010004` means the init result to
wait for is `0xbabeface` (all 32 bits), else `0x100` (mask 0x1ff). After a cold load that word is the file's, 0:
the `0xbabeface` path.

**Zap** (`a615_zap.mdt`, ELF32, machine 164 = EM_QDSP6, the usual tag of Qualcomm signed images; entry 0x5000):

| Header | Type | File size | Memory size | Physical (link) | Flags | Note |
|---|---|---|---|---|---|---|
| 0 | null | 0x94 | 0 | 0 | 0x07000000 | the ELF headers (`.b00`) |
| 1 | null | 0x1988 | 0x2000 | 0x6000 | 0x02200000 | the hash segment (`.b01`) |
| 2 | load | 0x7c0 | 0x7c0 | 0x5000 | 0x08000007 | the shader, **relocatable** (bit 27) (`.b02`) |

The hash segment carries the `IN_USE_SOC_HW_VERSION` and `OEM_ID` fields.

**PAS 13** (Linux `GPU_PAS_ID`), `zap_shader_load_mdt` + `qcom_mdt_load`:
1. init_image (svc 2 cmd 1) with the `.mdt`;
2. mem_setup (svc 2 cmd 2): `0x97a15000`, size `ALIGN(0x5000 + 0x7c0, 4 KB) − 0x5000 = 0x1000` (fits the 8 KB);
3. the load segment copied to `0x97a15000`;
4. auth_and_reset (svc 2 cmd 5). `-EOPNOTSUPP` means "no zap on this SoC": Linux then writes
   `RBBM_SECVID_TRUST_CNTL = 0` itself (blocked on a secure device: a fault follows).
- Once per boot (`static bool loaded`). Every later `hw_init` only sends `CP_SET_SECURE_MODE 0`.
- **No** `qcom_scm_set_remote_state` on a6xx: only a5xx resumes the zap with it (`SCM_GPU_ZAP_SHADER_RESUME`).
- **No** `qcom_scm_gpu_init_regs` (svc 0x28 cmd 1): only A750 and A8xx (`a6xx_gmu_secure_init`).
- `qcom_scm_set_gpu_smmu_aperture` (svc 0x0c, cmd 0x1b; args `0xffff0000 | cb`, 3 × `0xffffffff`): in
  `adreno_hw_init`, every hw_init, for any 6xx+ GPU **if TZ reports the call available**; always context bank 0.
  It lets the CP reach the SMMU's context bank (for `CP_SMMU_TABLE_UPDATE`). A failure is only logged.

### 2. Power and clocks

**GPU_CC** (`0x5090000`; the GMU's register window also covers it):

| Block | Offset (phys) | Note |
|---|---|---|
| `gpu_gx_gdsc` | 0x100c (`0x509100c`), CFG 0x1010 | GX. Linux's enable does nothing (`gdsc_gx_do_nothing_enable`): **the GMU powers GX**. Flags CLAMP_IO, AON_RESET, POLL_CFG_GDSCR (status in CFG: bit 16 up, bit 15 down). The CPU collapses it only in recovery (`a6xx_gmu_force_off`, genpd synced poweroff) |
| GX clamp/reset | 0x1508 (`0x5091508`, Mesa `GPU_CC_GX_DOMAIN_MISC`) | bit 0 clamp IO, bit 4 AON reset |
| `gpu_cx_gdsc` | 0x106c (`0x509106c`) | CX. VOTABLE (the GMU's RSC votes too), status in `gds_hw_ctrl` 0x1540 (`0x5091540`) bit 31, 1 µs after the write; CLK_DIS wait 8; not polled when turned off |
| `gpu_cc_gmu_clk_src` (RCG, shared ops) | CMD 0x1120, CFG 0x1124 | parents: 0 XO, 3 PLL1, 5 GPLL0, 6 GPLL0 div. 200 MHz = GPLL0 div (300 MHz) / 1.5: CFG `0x602`. 500 MHz = PLL1 (unused by Linux) |
| `gpu_cc_cx_gmu_clk` | 0x1098 | the GMU's clock. Probe sets bits 11:8 (wake) and 7:4 (sleep) to 0xf |
| `gpu_cc_cxo_clk` | 0x109c | |
| `gpu_cc_pll1` (Fabia) | 0x100 | L 0x1a, alpha 0xaab (500 MHz) at probe |

There is no CPU-visible GPU core clock: the GX clocks and the GPU frequency belong to the GMU firmware (DCVS).

**GCC** (`0x100000`):

| Clock | Offset (phys) | Note |
|---|---|---|
| `gcc_gpu_cfg_ahb_clk` | 0x71004 (`0x171004`) | CLK_IS_CRITICAL (always on), hwcg reg = itself; GPU_CC and SMMU register access |
| `gcc_gpu_memnoc_gfx_clk` | 0x7100c (`0x17100c`) | BRANCH_VOTED (status unreliable); GMU `memnoc`, SMMU `bus` |
| `gcc_ddrss_gpu_axi_clk` | 0x44038 (`0x144038`) | BRANCH_VOTED; GMU `axi` |
| `gcc_gpu_gpll0_clk_src` | vote `0x52004` bit 15 (`0x152004`) | HALT_DELAY; GPU_CC parent 5 |
| `gcc_gpu_gpll0_div_clk_src` | vote `0x52004` bit 16 | HALT_DELAY; GPU_CC parent 6 (the GMU's 200 MHz) |
| `gcc_gpu_iref_clk` | 0x8c010 | not in the DTB's GPU nodes |

**RPMh.**
- `gfx-mem` = `qxm_gpu` (32-byte port, 2 channels) → `qns_llcc` (BCM **SH0**) → `llcc_mc` → `ebi` (**MC0**, **ACV**).
  The GPU has **no BCM of its own**: unlike Venus (MM2/MM3), every GPU DDR vote lands on SH0/MC0, the CPUs' BCMs.
- A615's catalog entry has no `bcms`, so the GMU does not scale the bus: Linux votes `gfx-mem` from the CPU
  (`dev_pm_opp_set_opp`, the OPP's peak kBps) at resume and on every frequency change.
- ARCs: the GMU votes the rails itself through its RSC/PDC. The CPU only hands it tables built from cmd-db aux data:
  GX votes from `gfx.lvl` (primary) and `mx.lvl` (secondary; `gmxc.lvl` if present), GMU/CX votes from `cx.lvl` +
  `mx.lvl`. A vote word = `level << 16 | secondary index << 8 | primary index`; index 0 is the "off" level.

**What `a6xx_gmu_rpmh_init` writes** (once at probe):
- RSCC (`0x508d000` = GMU base + 0x23000, word offsets): STATUS0_DRV0 (+0x10) = bit 24; PDC_SLAVE_ID_DRV0 (+0x2c) = 1;
  HIDDEN_TCS_CMD0 ADDR/DATA pairs (+0x34/+0x38, +0x3c/+0x40, +0x44/+0x48) = 0, 0, `0x80000000`; OVERRIDE_START_ADDR
  (+0x400) = 0; PDC_SEQ_START_ADDR (+0x20) = 0x4520; PDC_MATCH_VALUE_LO/HI (+0x24/+0x28) = 0x4510/0x4514;
  SEQ_MEM_0_DRV0 (+0x600) = `a7a506a0 a1e6a6e7 a2e081e1 e9a982e2 0020e8a8` (the pre-A650 sequence).
- PDC sequence memory (`0xb480000`) = `febea1e1 a5a4a3a2 8382a6e0 bce3e284 002081fc`.
- PDC (`0xb280000`): TCS1 (+0x55c8: CONTROL 0, ENABLE_BANK 7, WAIT 0) commands, each MSGID 0x10108:
  `0x30010` ← 1, `0x30000` ← 0, `0x30080` ← 0 (sleep); TCS3 (+0x5758): `0x30010` ← 2, `0x30000` ← 3,
  `0x30080` ← 3 (wake). Then SEQ_START_ADDR (+0x4520) = 0, ENABLE_PDC (+0x4500) = `0x80000001`.
  The third address is `0x30080` for A615 (A618/A640 use 0x30090, A619 0x300a0). These are RPMh ARC addresses
  written as constants (sdm845's layout), not looked up in cmd-db.

### 3. GMU bring-up (Linux `a6xx_gmu_resume`, legacy path) and what our kernel has

GMU registers (physical):

| Register | Phys | Register | Phys |
|---|---|---|---|
| GX_SPTPRAC_CLOCK_CONTROL | `0x506a200` | GX_SPTPRAC_POWER_CONTROL | `0x506a204` |
| CM3_ITCM_START (16 KB) | `0x506d000` | CM3_DTCM_START (16 KB) | `0x5071000` |
| BOOT_SLUMBER_OPTION / GX_VOTE_IDX / MX_VOTE_IDX | `0x5072fe0` / `fe4` / `fe8` | DCVS ACK_OPTION / PERF / BW / RETURN | `0x5072ff0`–`ffc` |
| CORE_FW_VERSION (DTCM) | `0x5074fe0` | ICACHE / DCACHE / SYS_BUS_CONFIG | `0x507d000` / `004` / `03c` |
| CM3_SYSRESET / BOOT_CONFIG | `0x507e000` / `004` | CM3_FW_INIT_RESULT / CM3_CFG | `0x507e070` / `0b4` |
| POWER_COUNTER_ENABLE / SELECT_0 | `0x507e100` / `104` | PWR_COL_INTER_FRAME_CTRL | `0x507e300` |
| SPTPRAC_PWR_CLK_STATUS | `0x507e340` | RPMH_CTRL / RPMH_POWER_STATE | `0x507e3a0` / `3b0` |
| PWR_COL_CP_MSG / CP_RESP | `0x507e400` / `404` | HFI_CTRL_STATUS / SFR_ADDR | `0x507e600` / `608` |
| HFI_QTBL_INFO / QTBL_ADDR / CTRL_INIT | `0x507e610` / `614` / `618` | GMU2HOST_INTR SET/CLR/INFO/MASK | `0x507e640`–`64c` |
| HOST2GMU_INTR_SET | `0x507e650` | GENERAL_7 | `0x507e730` |
| AO_HOST_INTERRUPT CLR / STATUS / MASK | `0x508ec10` / `14` / `18` | RSCC_CONTROL_REQ / ACK | `0x508ec1c` / `20` |
| AO_GMU_CGC MODE / DELAY / HYST | `0x508ec24` / `28` / `2c` | GPU_CX_BUSY_STATUS / MASK | `0x508ec30` / `38` |
| AO_AHB_FENCE_CTRL / RANGE_0 / STATUS | `0x508ec40` / `44` / `4c` | GMU_RBBM_INT_UNMASKED_STATUS | `0x508ec54` |

Interrupt bits: GMU2HOST_INTR_INFO bit 0 MSGQ (an HFI reply), bit 23 CM3_FAULT (the `hfi` IRQ's mask);
AO_HOST_INTERRUPT bits 0 WDOG_BITE, 3 FENCE_ERR, 5 HOST_AHB_BUS_ERROR (the `gmu` IRQ's mask).
Legacy OOB bits (HOST2GMU set / GMU2HOST ack): GPU_SET 16/24, PERFCOUNTER 17/25, BOOT_SLUMBER 22/30, DCVS 23/31;
clear = write the ack bit to HOST2GMU_INTR_SET.

GMU memory (its own SMMU context, SID 5; Linux VM 0–0x80000000, write-combined): `dummy` 4 KB at fixed IOVA
`0x60000000`; `debug` 16 KB, `log` 16 KB, `hfi` 16 KB anywhere in 0x60001000–0x7fffffff. No icache/dcache buffers
for the a630 family. HFI layout: table header (6 words) + 3 queue headers (12 words) at +0; command queue at +4 KB,
response (id 4) at +8 KB, debug (id 5) at +12 KB, each 4 KB (`size` 1024 words, `type` = 10 << 8 | id, `status` 1,
`rx_request` 1). A message: header = `seq << 20 | 0 << 16 | dwords << 8 | id`, then HOST2GMU_INTR_SET = 1; the
reply (F2H 126, error 100) raises MSGQ.

| Step | Linux | Our kernel |
|---|---|---|
| 0 (probe) | GPU_CC: PLL1 config, CX_GMU CBCR wake/sleep; `a6xx_gmu_rpmh_init` (RSCC + PDC, §2); HFI table built | no GPU_CC/PDC code; registers not in bonito's I/O table |
| 1 | CX GDSC on (votable: SW_COLLAPSE off, poll `0x5091540` bit 31) | `GdscOn` in `qcom_venus.cpp` is file-static and polls CFG bit 16: needs a votable variant |
| 2 | GMU clock source 200 MHz (CFG `0x602`), enable `gmu`, `cxo`, `axi`, `memnoc` (+ GPLL0 div tap vote bit 16) | `Branch`/`Rcg` in `qcom_venus.cpp` (file-static); GCC `0x171000`, `0x144000` not mapped (`0x152000` is) |
| 3 | `gfx-mem` vote at the start level's peak kBps | `Bcm_Vote` (SH0/MC0 only: replaces the CPUs' votes; ACV can't be expressed) |
| 4 | AO_HOST_INTERRUPT_CLR = ~0, MASK = ~0x29; IRQ 337 on | GIC: `Interrupt::Bind` as Venus |
| 5 | warm if GENERAL_7 == 1, else cold | — |
| 6 | GENERAL_7 = 1 (TCM retention); RSC wake only after a stop (RSCC_CONTROL_REQ bit 1, ack, SEQ_BUSY 0) | — |
| 7 | cold: the 32 KB file from ITCM_START on (ITCM + DTCM), word by word | — (file from `vendor_a` through the user side, like VENUSD) |
| 8 | FW_INIT_RESULT = 0; BOOT_CONFIG = 2; HFI_QTBL_ADDR = hfi IOVA, QTBL_INFO = 1; AHB_FENCE_RANGE_0 = `0x802800a0`; CM3_CFG = `0x4052`; HFI_SFR_ADDR = GMU chip id `0x06015000`; PWR_COL_CP_MSG = log IOVA \| 3 | — |
| 9 | power config: SYS_BUS/ICACHE/DCACHE_CONFIG = 1; PWR_COL_INTER_FRAME_CTRL = `0x9c40400`; idle level ACTIVE (no IFPC quirk for A615); RPMH_CTRL \|= `0xf11` (interface, LLC, DDR, MX, CX, GFX votes) | — |
| 10 | CM3_SYSRESET = 1, CP_RESP = 0, SYSRESET = 0; poll FW_INIT_RESULT for `0xbabeface` (100 ms) | — |
| 11 | GX on: BOOT_SLUMBER_OPTION = 0, GX_VOTE_IDX / MX_VOTE_IDX = the top level's indices, OOB BOOT_SLUMBER (bit 22, ack 30) | — (the GMU then votes GFX/MX and powers GX) |
| 12 | SPTPRAC: GX_SPTPRAC_POWER_CONTROL = `0x778000`, poll status `& 0x38 == 0x28` | — |
| 13 | HFI_CTRL_INIT = 1, poll HFI_CTRL_STATUS bit 0 | — |
| 14 | HFI v1: INIT (debug IOVA/size, boot state), FW_VERSION, PERF_TABLE (v1), BW_TABLE, TEST | — (a user-side driver, as VENUSD's `hfi`) |
| 15 | GMU2HOST_INTR_CLR = ~0, MASK = ~bit 23; IRQ 336 on | — |
| 16 | start frequency (legacy DCVS, §6), then the OPP's bandwidth | — |
| 17 | LLC: activate slice 12 (GPU); CX_MISC SYSTEM_CACHE_CNTL_1 (`0x509e008`) = `0xc6318c` (SCID 12 in five 5-bit fields), CNTL_0 (`0x509e004`) low nibble = 3. SDM670 has no GPUHTW slice | `qcom_llcc.cpp` programs slice 12 but doesn't activate it, and has no activate call |

GMU stop (slumber, legacy): POWER_COUNTER_ENABLE = 0, SPTPRAC off (GX GDSCR bit 11 retain, POWER_CONTROL `0x778001`,
status bit 2), BOOT_SLUMBER_OPTION = 1 + OOB BOOT_SLUMBER, RPMH_POWER_STATE must read 0x0f, AO_AHB_FENCE_CTRL = 0;
then the RSC sleep (RSCC_CONTROL_REQ = 1, STATUS0_DRV0 bit 16), clocks off, CX GDSC vote off.

### 4. CP bring-up (Linux `hw_init` for A615)

Before: the SQE copied to a read-only GPU buffer (file + 4), a 32 KB ring (one ring: no preemption on A615),
`memptrs` (`rptr`, `fence`, …, `ttbr0`), and a privileged shadow word for `CP_WHERE_AM_I`.

| Step | What (phys) |
|---|---|
| 1 | OOB GPU_SET (bit 16, ack 24): the GMU keeps GX on |
| 2 | GBIF_HALT `0x500f114` = 0, RBBM_GBIF_HALT `0x5000058` = 0 (A615 has a GBIF; only A630 has VBIF) |
| 3 | RBBM_SECVID_TSB_CNTL = 0; TSB_TRUSTED_BASE/SIZE = 0 |
| 4 | the 12 `*_ADDR_MODE_CNTL` = 1 (64-bit addresses; CP's at `0x5002108`) |
| 5 | HWCG: GMU AO CGC MODE `0x222`, DELAY `0x10111`, HYST `0x5555` (`adreno_is_a615_family` covers only A618/A619, so A615 gets the generic values); SPTPRAC clock off, **`a615_hwcg` (63 registers)**, SPTPRAC clock on, RBBM_CLOCK_CNTL (`0x50002b8`) = `0x8aa8aa82` |
| 6 | RBBM_VBIF_CLIENT_QOS_CNTL (`0x5000040`) = 3 (Linux's else-branch, though A615 has a GBIF) |
| 7 | RBBM_PERFCTR_GPU_BUSY_MASKED = ~0 |
| 8 | UCHE: WRITE_RANGE_MAX = trap + 0xfc0, TRAP_BASE = WRITE_THRU_BASE = `0x1fffffffff000`; GMEM_RANGE `0x100000`–`0x17ffff` (512 KB GMEM); FILTER_CNTL `0x804`, CACHE_WAYS 4 |
| 9 | CP_ROQ_THRESHOLDS_2/1 = `0x010000c0` / `0x8040362c`; CP_MEM_POOL_SIZE 128; PC_DBG_ECO_CNTL = `0x18000` (prim FIFO) |
| 10 | CP_AHB_CNTL = 1; RBBM_PERFCTR_CNTL = 1; CP perf counter 0 = always count |
| 11 | UBWC config: SDM670 = UBWC 2.0, highest bank bit 14 |
| 12 | RBBM_INTERFACE_HANG_INT_CNTL = `1 << 30 \| 0x1fffff`; UCHE_CLIENT_PF = `0x81` |
| 13 | GMU: CX_BUSY_MASK = `0xff000000`; power counter select 0 \|= bit 5, enable 1 |
| 14 | CP protect: CP_PROTECT_CNTL (`0x500213c`) = `0xb`; **`a630_protect`: 32 entries** into CP_PROTECT(0–31) (`0x5002140`+), the last (`0x11c00`) "to the end" |
| 15 | RBBM_INT_0_MASK (`0x50000e0`) = **`0x3d0e242`** |
| 16 | `adreno_hw_init`: the aperture SCM call (§1); ring pointers reset |
| 17 | CP_SQE_INSTR_BASE (`0x50020c0`, 64-bit) = SQE IOVA; CP_RB_BASE (`0x5002000`) = ring; CP_RB_CNTL (`0x5002008`) = `0x0800020c` (32 KB, block 32 B, NO_UPDATE: A615 has no hardware rptr shadow); CP_RB_RPTR_ADDR (`0x5002010`) = the shadow |
| 18 | CP_SQE_CNTL (`0x5002020`) = 1: the CP starts |
| 19 | CP_ME_INIT (opcode 0x48), 8 words: `0x2f, 0x3, 0x20000000, 0, 0, 0, 0, 0`; flush (WHERE_AM_I, then CP_RB_WPTR `0x500201c` through the GMU fence); wait idle |
| 20 | zap (PAS 13, once); then `CP_SET_SECURE_MODE` (0x66) 0, flush, idle. No zap: RBBM_SECVID_TRUST_CNTL (`0x503d000`) = 0 |
| 21 | clear OOB GPU_SET; legacy: clear OOB BOOT_SLUMBER (the GMU leaves its boot mode) |

Interrupt bits in `0x3d0e242`: 1 CP_AHB_ERROR, 6 ATB_ASYNCFIFO_OVERFLOW, 9 CP_HW_ERROR, 13 CP_IB2, 14 CP_IB1, 15 CP_RB,
20 CP_CACHE_FLUSH_TS (the retire), 22 ATB_BUS_OVERFLOW, 23 HANG_DETECT, 24 UCHE_OOB_ACCESS, 25 UCHE_TRAP.
The ISR: wait for AO_AHB_FENCE_CTRL to read 0 (100 µs), read RBBM_INT_0_STATUS (`0x5000804`), write it to
RBBM_INT_CLEAR_CMD (`0x50000dc`). CP_HW_ERROR → CP_INTERRUPT_STATUS (`0x500208c`), CP_HW_FAULT (`0x5002084`).

**Fence retire.** Each submit ends with CP_SCRATCH(2) (`0x5002214`) = seqno, then `CP_EVENT_WRITE` CACHE_FLUSH_TS with
`memptrs->fence` and the seqno: the CP writes the fence and raises bit 20. rptr: `CP_WHERE_AM_I` (0x62) writes it to
the shadow before each WPTR write.

**WPTR through the fence.** CP_RB_WPTR is behind the GMU's AHB fence: write, then poll AHB_FENCE_STATUS
(`0x508ec4c`) bit 0 (write dropped) and rewrite, up to 2 ms.

**Per-process pagetables.** Linux's `a6xx_set_pagetable`, on a context switch: `CP_SET_PROTECTED_MODE 0`;
RBBM_PERFCTR_SRAM_INIT_CMD = 1; **`CP_SMMU_TABLE_UPDATE`** (0x53): TTBR0 lo, TTBR0 hi | ASID << 16, CONTEXTIDR 0,
CONTEXTBANK 0; `CP_MEM_WRITE` of TTBR0 + seqno to `memptrs->ttbr0`; `CP_EVENT_WRITE CACHE_INVALIDATE`;
`CP_WAIT_REG_MEM` on SRAM_INIT_STATUS; `CP_SET_PROTECTED_MODE 1`. Requirements:
- the GPU on SMMU context bank **0** (SID 0), with **TTBR1 split**: the global/kernel table in TTBR1 (upper VAs),
  per-process tables in TTBR0 (enabled later by `set_ttbr0_cfg`: EPD0/EPD1 cleared, same ASID);
- the CP able to write CB0 (the aperture: TZ's default, or the SCM call above);
- A615 per-process VM: 4 GB (ADRENO_QUIRK_4GB_VA); the kernel VM starts at `max(16 MB, aperture start)`.
Fallback (no adreno-smmu private data): every context shares the global VM in TTBR0, no `CP_SMMU_TABLE_UPDATE`,
no isolation between processes.

### 5. The Adreno SMMU (`0x5040000`)

| Item | Adreno SMMU | Our apps SMMU (`qcom_smmu.cpp`) |
|---|---|---|
| Kind | Qualcomm SMMU-v2 (`qcom,smmu-v2`), Linux `qcom_adreno_smmu_v2_impl` | Arm MMU-500 |
| Size | 64 KB: with 4 KB pages, 8 global pages + 8 context banks (CB n at `0x5048000 + n × 0x1000`: confirm from IDR1) | 512 KB |
| Contexts | 8 context IRQs in the DTB → expect 8 banks | many |
| Clocks/power | GCC_GPU_CFG_AHB + GCC_GPU_MEMNOC_GFX, **GPU_CX_GDSC on** | always on |
| Bank choice | SID 0 (GPU) **always CB0**; others (GMU SID 5) from CB1 up | highest free bank |
| SCTLR | HUPCF (bit 8) always; CFCFG (stall, bit 7) when stall is enabled (Linux enables it at GPU init) | M, TRE, AFE, CFRE |
| ACTLR | not written (Linux's ACTLR table is MMU-500-only) | 1 (MMU-500 prefetch off) |
| TTBR1 | split enabled for the GPU context (not on msm8996) | EPD1 |
| Formats | 16 KB granule hidden (said not to work) | — |

The register map (GR0 sCR0/IDR/SMR `0x800`/S2CR `0xc00`, GR1 CBAR/CBA2R, the context bank layout) is the SMMUv2
architecture's, as on MMU-500: `qcom_smmu.cpp`'s offsets apply. Its base (`KSmmu`), statics and the ACTLR write are
MMU-500-only: it needs a second instance.

### 6. Speed bin and DCVS

**Fuse.** QFPROM `0x784000` + 0x1a2 (16 bits), bits 5..12: as a 32-bit peek, `bin = (peek(0x7841a0) >> 21) & 0xff`.
Linux maps it to an OPP mask bit:

| Fuse | supported-hw | Top OPP |
|---|---|---|
| 0 (unfused) or 90 | bit 0 | 430 MHz |
| 105 | bit 1 | 504 MHz |
| 146 | bit 2 | 700 MHz |
| 163 | bit 3 | 780 MHz |
| anything else | bit 0 + an error | 430 MHz |

**The GMU's tables** (HFI v1): `PERF_TABLE` (id 4) = number of GPU levels (the enabled OPPs + an "off" level 0,
ascending), number of GMU levels (2: off, 200 MHz), then per level {vote word, frequency in kHz} for GX (≤ 16) and
CX (≤ 4). `BW_TABLE` (id 3): the "GMU doesn't scale the bus" table: 1 level; DDR commands at RPMh addresses
`0x50000`, `0x5005c`, `0x5000c` = `0x40000000` each (wait mask 7); CNOC commands at `0x50034`, `0x5007c`,
`0x5004c` = `0x40000000, 0, 0x40000000` (level 0) and `0x60000001, 0x20000001, 0x60000001` (level 1), wait mask 5
(constants for sdm845's cmd-db).

**A frequency change** (legacy): DCVS_ACK_OPTION = 0, DCVS_PERF_SETTING = `3 << 28 | level index`, DCVS_BW_SETTING =
0xff ("firmware decides"), OOB DCVS set + clear (bit 23 / ack 31), read DCVS_RETURN (0 = done), then the CPU's
`gfx-mem` vote for the OPP. Linux starts at the top level.

### 7. Phone read list (`peek`)

`peek` maps any physical page on demand (`a64_dbgmon.cpp` `Map`: the I/O table, else a 4 KB `DPlatChunkHw`, fully
blocking) and catches a synchronous abort (XTRAP). It cannot catch a bus that never answers (an unclocked or
collapsed block): that is a hang or an asynchronous SError. **None of these addresses is in bonito's
`A64_IoRegions` except the GCC vote page `0x152000`.** Read top to bottom; stop at a RISKY line whose condition
isn't met.

| # | Read | What it tells | Safety |
|---|---|---|---|
| 1 | `peek 0x171004` | GPU_CFG_AHB CBCR: bit 31 clear = running | SAFE (GCC) |
| 2 | `peek 0x17100c`, `peek 0x144038` | MEMNOC_GFX / DDRSS_GPU_AXI: enable bit 0, bit 31 (voted: hint only) | SAFE |
| 3 | `peek 0x152004` | GPLL0 GPU taps voted (bits 15, 16) | SAFE (mapped) |
| 4 | `peek 0x7841a0` | the speed bin: `(v >> 21) & 0xff` | SAFE (QFPROM, read by Linux without a clock in this DTB) |
| 5 | `scm pas 13` | TZ supports the zap PAS | SAFE (existing command) |
| 6 | `peek 0xb284500 2`, `peek 0xb284520` | GPU PDC enabled? sequence start (ABL's PDC state) | SAFE: AOSS, always on (as PDC global `0xb2e0000`, already used) |
| 7 | `peek 0x509106c`, `peek 0x5091540` | CX GDSC: GDSCR (bit 31 on, bit 0 SW collapse) and its hardware status (bit 31) | SAFE **if #1 shows CFG_AHB running** (GPU_CC sits on CX, always powered) |
| 8 | `peek 0x509100c 2` | GX GDSC + its CFG (bit 16 up, bit 15 down) | as #7 |
| 9 | `peek 0x5091098 2`, `peek 0x5091120 2` | CX_GMU and CXO CBCRs; the GMU RCG's CMD/CFG | as #7 |
| 10 | `peek 0x5040000`, `peek 0x5040020 3` | sCR0, IDR0–2 (SMR count, bank count, page size) | **RISKY**: only if #7 shows CX on and #2 MEMNOC_GFX enabled |
| 11 | `peek 0x5040800 16`, `peek 0x5040c00 16`, `peek 0x5041000 8` | SMRs, S2CRs, CBARs (who routed SID 0/5 where; TZ-held banks) | RISKY, as #10 |
| 12 | `peek 0x5074fe0`, `peek 0x507e070`, `peek 0x507e730` | the GMU's firmware version (if ABL ran it), init result, GENERAL_7 (warm-boot flag) | RISKY: CX GDSC + GMU clock (#9 CX_GMU bit 31 clear) |
| 13 | `peek 0x508ec14`, `peek 0x508ec30` | AO interrupt status, CX busy | RISKY, as #12 |
| — | `0x5000000`–`0x503ffff` (RBBM, CP) | — | **Don't**: GX domain, almost surely collapsed |
| — | `0x509e004`, `0x97a15000` | CX_MISC; the zap carve-out | Don't: CX-gated; TZ may lock the carve-out (xPU violation) |

Also wanted, no command yet: `Scm_IsAvailable(0x0c, 0x1b)` (the aperture call) and a lookup-only cmd-db dump of
`gfx.lvl`, `mx.lvl`, `cx.lvl` (addresses + level lists) and `SH0`, `MC0`, `ACV`, `CN0` (addresses). The monitor's
`rpmh <name>` **votes** (it isn't a lookup) except for `ldo*`.

### Phone reads (2026-12-16)

RAM boot of `2026-12-16-quokkabat-test.img` (kernel `77416d54`), monitor `peek`, the SAFE lines of the list above.
Logs: `private/gpu-w0/gx0-reads.log`.

| Read | Value | Meaning |
|---|---|---|
| GCC `GPU_CFG_AHB` `0x171004` | `00000001` | running: GPU_CC registers are reachable |
| GCC `GPU_MEMNOC_GFX` `0x17100c` | `80004220` | off |
| GCC `DDRSS_GPU_AXI` `0x144038` | `00000000` | not enabled |
| GCC vote `0x152004` | `01623d7b` | GPLL0's GPU taps (bits 15, 16) not voted |
| QFPROM `0x7841a0` | `0b588620` | **speed bin 90: the GPU's top level is 430 MHz** (OPPs 180, 267, 355, 430) |
| `scm pas 13` | `0`, result 0 | the same answer as PAS 1 (ADSP) and 9 (Venus), which both load; PAS 15 errors. Proven only by GX3's load |
| GPU PDC `0xb284500`, `0xb284520` | `0` | ABL left the GPU PDC unprogrammed |
| GPU_CC CX GDSCR `0x509106c` / status `0x5091540` | `00222001` / `00005ff4` | CX collapsed (SW_COLLAPSE set, status bit 31 clear) |
| GX GDSCR `0x509100c` | `00222001` | GX collapsed |
| CX_GMU / CXO CBCR `0x5091098` | `80004220` / `80000001` | off; the GMU RCG `0x5091120` is off |

ABL never powers the GPU, so the RISKY reads (Adreno SMMU, GMU) were skipped: their conditions (CX on, MEMNOC_GFX
on) don't hold. They become safe after GX1 powers CX.

### 8. Open questions and risks

1. **sdm845 constants on an sdm670.** The PDC TCS addresses (`0x30000`, `0x30010`, `0x30080`) and the BW table's
   addresses (`0x50000`, `0x5005c`, `0x5000c`, `0x50034`, `0x5007c`, `0x5004c`) are written as constants, not
   looked up. If sdm670's cmd-db places `gfx.lvl`/`mx.lvl`/`cx.lvl` or the BCMs elsewhere, the GMU votes the wrong
   resource. Check against our `CmdDb_Find` before step 0.
2. **DDR votes.** The GPU has no BCM of its own; our `Bcm_Vote` on SH0/MC0 replaces the CPUs' votes (the IPA lesson)
   and ACV can't be expressed. Bring-up can live on the CPUs' DDR votes; full speed can't.
3. **Who owns the Adreno SMMU.** On the apps SMMU the hypervisor routes only exact matches. Unknown whether it traps
   this one at all, whether TZ keeps banks (as on sdm630), and whether ABL left SID 0/5 routed (#11).
4. **The CP's aperture.** Unknown whether this TZ has svc 0x0c cmd 0x1b. Without it, does `CP_SMMU_TABLE_UPDATE`
   reach CB0 on sdm670? Start with the shared-VM fallback (no per-process tables).
5. **The GMU firmware's version** is only known once it runs (the `FW_VERSION` reply). A cold boot waits for
   `0xbabeface` (the version word is 0 after the load); a warm boot reads what the firmware left there.
6. **Zap.** PAS 13 must be supported (#5) and TZ must accept our `.mdt` + segment at `0x97a15000` (our RAM bank must
   leave the 8 KB alone, as it does Venus's carve-out). We have one PAS loader: ADSP, Venus and the zap load one at
   a time. If TZ refuses, Linux's fallback (write SECVID_TRUST_CNTL) faults on a secure device.
7. **The speed bin** is unread: 430, 504, 700 or 780 MHz top (#4).
8. **Linux quirks for A615** to keep or question: the generic CGC delay/hysteresis (A615 is outside
   `adreno_is_a615_family`), RBBM_VBIF_CLIENT_QOS_CNTL written on a GBIF part, no IFPC.
9. **Addresses.** GPU VAs are 48/49-bit (TTBR1 split, UCHE trap at `0x1fffffffff000`); `qcom_smmu.cpp`'s API takes
   32-bit IOVAs over the low 4 GB. Fine for the shared-VM fallback; not for the split.
10. **Unclocked reads hang**: an SMMU/GMU/RBBM read with CX or GX off can stop the phone (§7).

## The 30-minute mixed soak (2026-12-18)

Program acceptance item 6. **Passed.**
- **Image:** the boot-repin image, kernel 1d8a93f8, browser engine gl12.
- **Load:** 20 cycles over 45 minutes, each: Wikipedia flings in the browser, a 720p video in Files in portrait and in
  landscape, back to the browser.
- **Result:** 0 resets, 0 SMMU faults, 0 GPU faults; the browser's handles stayed flat at 4690–4869; `stdtest smp`
  7 ok three times after.
- **Finding:** the browser kept painting while it was in the background and cut Files' video to 10–27 fps. Fixed in
  engine gl13 with protocol 1.13 Visible (the engine stops painting while hidden); Files is back to 29.9 fps, 0 dropped.

## The release (2026-12-18)

The program's work is in the named build **2026-12-18-yakquill** (build `releases/2026-12-18-yakquill.txt`,
kernel 7eb50a3f, engine gl18 on C:), installed on the Pixel's slot a on 2026-12-18; slot b keeps 2026-12-16-quokkabat.
The GPU comes up by itself at boot (GX11): the shell, Files' video and the browser use it with no manual steps.

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| GX0 | Facts: firmware on `vendor_a`, the speed-bin fuse, GPU_CC, the GMU bring-up and HFI version, PDC/RSC, the Adreno SMMU's state after ABL, the SCM aperture call, PAS 13 | done | 2026-12-16 | firmware a630_sqe 0x19a, a630_gmu, a615_zap.mdt; speed bin 90 (430 MHz); GPU off after ABL; aperture SCM and cmd-db addresses checked in GX1 |
| GX1 | Power + GMU: GPU_CC CX GDSC and clocks, GCC GPU branches, the bandwidth vote, GMU firmware load and boot, HFI init, GX on | done | 2026-12-17 | Pixel: chip id 06010500, GMU cold boot (babeface), HFI answers, GX on, speed bin 90 → 430 MHz (kernel#68) |
| GX2 | The Adreno SMMU: `qcom_smmu.cpp` as instances; TTBR1 global, TTBR0 per address space; fault logging | done | 2026-12-17 | Pixel: TTBR1 global + TTBR0 per address space; `gpu selftest` maps both spaces, the only fault is its deliberate cross-space write (kernel#68) |
| GX3 | The CP: SQE, ring, `CP_ME_INIT`, hwcg, protect, zap via PAS 13, `CP_SET_SECURE_MODE 0`; the RBBM interrupt and fences; `CP_SMMU_TABLE_UPDATE` per submit | done | 2026-12-17 | Pixel: SQE 0x19a, ME_INIT, zap accepted (PAS 13), aperture SCM 0; `gpu selftest` 4/4: fences by IRQ in 1 ms, the CP switches TTBR0, spaces isolated (kernel#68) |
| GX4 | The `d_gpu` LDD (uAPI v1), per-process TTBR0, process-death cleanup, the `virt` stub PDD, `e32::gpu`, `GPUINIT.EXE` | done | 2026-12-17 | Pixel: NEOGPU1 15/15 on the Adreno, incl. `hw_write` (two channels' CP_MEM_WRITEs isolated) and process death (kernel#68, e32-rs#24); `virt` CI: NEOGPU1 + NEODISP1 ok on e32-rs main (run 50034734808); GPUINIT.EXE in neohw#37 |
| GX5 | Robustness: hang detection, GMU/CP recovery, the guilty fence fails; idle power collapse and resume | done | 2026-12-17 | Pixel: `gpu hang` recovered 1014 ms after the submit (recovery 2 ms), selftest 4/4 after; 30-min soak 899988 submits, 0 bad, 0 hangs, NEOGPU1 alongside; stdtest smp 7 ok ×3; idle collapse wakes in 1 ms (off by default) (kernel#69) |
| GX6 | DCVS: GMU performance levels from the OPPs and the speed bin; bandwidth by load; a thermal hook | done | 2026-12-17 | Pixel (kernel#71): legacy GMU DCVS OOB (return 0), levels 180/267/355/430 MHz from bin 90; busy from GMU counter XOCLK_0, 50 ms governor; `gpu stress 30 load` → 430 MHz at 85 % busy, 0 hangs; light load stays 180; idle → 180; gfx PLL L 18/44 confirms; thermal cap from DTB gpu0/gpu1 zones (TSENS 0 sensors 11/12, 95 °C); DDR vote off by default (needs RPMh aggregation); param `CurFreq` 0x100 |
| GX7 | `neogpu`: register tables, PM4 builder, r2d operations, fixed r3d shaders, host golden tests | done | 2026-12-17 | Pixel: NEOGPUT 9/9 three runs (r2d fill/copy/scaled copy; compute kernels for blend, NV12→RGB, rotate 90/180/270, bit-exact against the CPU references; scaled copy ≤ 2), 0 faults (neogpu#1); compute instead of r3d draws: a tenth of the state, after Mesa computerator; kernels in ir3 asm via `tools/ir3asm` |
| GX8 | neoui on the GPU: what the planes can't hold, scroll shifts, copies; the CPU path as the fallback | done | 2026-12-18 | Pixel (kernel#75, neoui#91, #92, #93, #95): the shell's catch-up copies and list scroll shifts run on the Adreno inside the cached display buffers (GEM_IMPORT of display chunks, GEM_SYNC row cache ops). Apps-menu drags (round 7): every 18-frame window whole max 12.8–17.8 ms (the over-16.7 reads include the vsync-pacing wait, no missed vsync), shifted CPU avg 6.3–7.6 ms (CPU path ≈ 15–17 ms); the finger-lift frame is shifted now (was a 19–29 ms full redraw). Scroll-end repair in ≤512-row bands, whole max ≤ 15.6 ms (was one 23–31 ms frame). Menu→home Card peek on the GPU (page scaled into the card, round 5) with pipelined presents (round 6): 24–25 card frames, 0 missed, avg ~12 ms; its first frame 24–37 ms (Slint's full home render 13–24 ms + layer upload; accepted by the owner 2026-12-18, see known issues). Slides and the menu open stay on planes (25–26 frames, 0 missed). Left: app-damage copies need 64-byte app strides (protocol) |
| GX9 | Files video through the GPU (zero copy from Venus after VN5) | done | 2026-12-18 | Pixel boot15 (kernel#76, neoui#94, files#25, neohw#39): landscape NV12 → neogpu `nv12_to_xrgb` + quarter turn into the shell's XRGB video buffer, scaled by the DPU plane; steady play 29.5–29.9 fps, 0–1 dropped (≤ 0.7 %), gpu 15–17 ms, zero copy every picture, conversion CPU 0; the controls drawn by Files with alpha over the video plane (protocol 1.27 `VIDEO_APP_OVER`, as Android SurfaceView). Open: the ~3 s after a tap while the controls show drop 4–6 pictures per 5 s (3–4 %), accepted by the owner 2026-12-18, see known issues |
| GX10 | The Adreno 630 (OnePlus 6T) through the per-chip table | parked | — | later, outside the program's acceptance |
| GX11 | The GPU starts at boot by itself: SYSSTART starts `GPUINIT.EXE`; after its LOAD_FIRMWARE the kernel starts the CP and turns DCVS and bandwidth voting on (until now `sh gpuinit` and the monitor's `gpu cp`, `gpu dcvs on`, `gpu dcvs bw on` by hand, so an installed phone had no GPU) | done | 2026-12-18 | Pixel (kernel#78 7eb50a3f, neoui#96, neohw#40, build#104): the zap load is busy while the ADSP loads, GPUINIT retries, `cp running`, the GPU is up ~18 s after boot with DCVS and bandwidth voting on; no manual commands. In the release 2026-12-18-yakquill (installed on slot a 2026-12-18); the monitor commands stay for debugging. Since 2026-12-19 (kernel#79, release 2026-12-19-owlshell) the firmware loader takes one load per peripheral, several at once, so the zap no longer waits for the ADSP's 17 MB load: `cp running` 983, 1034 and 1033 ms after boot on 3 Pixel boots (was ~18 s) |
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
