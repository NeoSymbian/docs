<!-- SPDX-License-Identifier: Apache-2.0 -->
# Venus: hardware video decode

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-08 · Neighbours: [audio](audio.md), the browser's media (WB7)

Started 2026-12-08 (the owner: "Venus in parallel now", beside the browser's WB7).
Software decode (Files' `neo-format-media`) stays the fallback: it reaches 720p H.264, VP9 720p only at
~18 fps, 1080p H.264 at ~23 fps, and has no AV1. Venus decodes H.264, HEVC and VP9 up to 4K. It has no AV1.

## What there is

- **Kernel** (branch `vn`): `sdm670_assp/qcom_venus.cpp` powers Venus and loads its firmware through TrustZone
  (VN1, VN2). HAL `0x4e2c` drives it. Nothing runs at boot.
- **User side** (neohw branch `vn`): `VENUSD.EXE` (0xE0003005) streams the firmware from `vendor_a` and exits.
- Neither has run on the phone yet: the [phone test](#the-phone-test) is the next step.

**What is still missing:**
- video PLL0 (Fabia): the core clock stays on XO (19.2 MHz) until VN5;
- an SMMU context for Venus's stream IDs (`qcom_smmu.cpp` has one identity context, for IPA): VN3;
- a buffer API with physical addresses and cache maintenance (hardware README D1, "device DMA open"): VN4;
- the HFI queue protocol: VN4;
- linear NV12 output (Venus defaults to UBWC): VN5.

## VN0 facts

Sources: the phone's DTB (`private/bonito.dtb`), the factory image's `vendor.img` (SP2A.220505.008, read in a
scratch folder, never copied), and Linux (GPL-2.0, **facts only**): `videocc-sdm845.c`, `gdsc.c`, `gcc-sdm845.c`,
`venus/{core.c,firmware.c,pm_helpers.c,hfi_venus.c,hfi_venus_io.h}`, `interconnect/qcom/sdm670.c`, `qcom_scm.c`.

### The DTB

| Item | Value |
|---|---|
| Node | `video-codec@aa00000`, `qcom,sdm845-venus-v2` (Venus v4, AR50, HFI 4xx) |
| Registers | `0xaa00000` + `0xff000`: CPU_CS at +0xd2000, the wrapper at +0xe0000, VBIF at +0x80000 |
| Interrupt | GIC SPI 174 (INTID 206), level high |
| Power domains | `venus`, `vcodec0`, `vcodec1` (VIDEO_CC GDSCs 0, 1, 2); `cx` (rpmhpd SDM670_CX) |
| Clocks | VIDEO_CC: core = `venus_ctl_core`, iface = `venus_ahb`, bus = `venus_ctl_axi`, `vcodec0_core`/`_bus`, `vcodec1_core`/`_bus` |
| OPPs | 100, 200, 320, 380, 444, 533 MHz; CX levels 0x30 (LOW_SVS) at 100 MHz up to 0x180 at 533 MHz |
| SMMU streams | `iommus = <0x10a0 0x8>, <0x10b0 0x0>`: streams 0x10a0, 0x10a8 and 0x10b0 |
| Carve-out | `memory-region` = `venus@94800000`, 5 MB (`0x94800000`–`0x94cfffff`), `no-map` |
| Interconnects | `video-mem`: mmss_noc `MASTER_VIDEO_P0` (7) → mem_noc `SLAVE_EBI_CH0` (14); `cpu-cfg`: gladiator `MASTER_AMPSS_M0` (0) → config_noc `SLAVE_VENUS_CFG` (37) |
| Firmware name | `qcom/sdm670/sargo/venus.mbn` (a mainline path; the phone's own files are below) |
| VIDEO_CC | `clock-controller@ab00000`, `qcom,sdm845-videocc`, parent `bi_tcxo` |

### The firmware on `vendor_a`

`firmware/venus.mdt` + `venus.b00`–`venus.b04`, and the same image whole as `firmware/venus.mbn` (902704 bytes).
Version `VIDEO.VE.5.2-00074-PROD-1` (Linux's `qcom/venus-5.2`). The image is **relocatable**: it fits the 5 MB
carve-out exactly.

| Header | Type | File size | Memory size | Physical (link) | Note |
|---|---|---|---|---|---|
| 0 | null | 0xd4 | 0 | 0 | the ELF headers (`.b00`) |
| 1 | null | 0x19c8 | 0x2000 | 0x0fa00000 | the hash segment (`.b01`) |
| 2 | load | 0xd12a0 | 0xd12a0 | 0x0f500000 | code, relocatable (`.b02`) |
| 3 | load | 0x8370 | 0x3f4000 | 0x0f600000 | data + 4 MB zeroed (`.b03`) |
| 4 | load | 0x20 | 0x20 | 0x0f9ff000 | (`.b04`) |

The `.mdt` is 6812 bytes: the headers (0xd4) + the hash segment. 890416 bytes stream as segments.

### TrustZone

- **PAS id 9** (Linux `VENUS_PAS_ID`). The calls are ours already (`qcom_pas.cpp`): init_image, mem_setup
  (relocatable), the segments, auth_and_reset. `Pas_Begin` logs `is_supported` for it.
- After auth_and_reset Linux declares the content-protection ranges: `mem_protect_video_var` (SCM service 0x0c,
  command 8, four values) with sdm845_res_v2's `cp_start 0`, `cp_size 0x70800000`, `cp_nonpixel_start 0x01000000`,
  `cp_nonpixel_size 0x24800000`. If it fails, Linux shuts the PAS down.
- Linux keeps device addresses below `0xe0000000` (`dma_mask`) and reserves `[0, 0x25800000)`: non-secure buffers
  live above the protected range.

### Clocks and power domains

VIDEO_CC (`0xab00000`):

| Block | Offset | Note |
|---|---|---|
| `venus_gdsc` | 0x814 (CFG 0x818) | SW controlled; polled through CFG bit 16 (POWER_UP_COMPLETE); retains 0x850, 0x910 |
| `vcodec0_gdsc` | 0x874 (CFG 0x878) | HW-trigger: on in SW, clocks on, then handed to the firmware (HW_CONTROL, bit 1); retains 0x890, 0x930 |
| `vcodec1_gdsc` | 0x8b4 (CFG 0x8b8) | as vcodec0; retains 0x8d0, 0x950 |
| `venus_clk_src` (RCG) | 0x7f0 | parent 0 XO, 1 PLL0; 100 MHz = PLL0 / 4 … 533 MHz = PLL0 / 1 |
| `video_pll0` (Fabia) | 0x42c | Linux configures L 0x10, alpha 0xaaab at probe |
| `venus_ctl_core` / `venus_ahb` / `venus_ctl_axi` | 0x850 / 0x9b0 / 0x910 | core, iface, bus |
| `vcodec0_core` / `vcodec0_axi` | 0x890 / 0x930 | |
| `vcodec1_core` / `vcodec1_axi` | 0x8d0 / 0x950 | |

GDSCR bits (`gdsc.c`): 31 PWR_ON, 2 SW_OVERRIDE, 1 HW_CONTROL, 0 SW_COLLAPSE, and the waits EN_REST 2 (23:20),
EN_FEW 8 (19:16), CLK_DIS 2 (15:12). A CBCR's bits 14/13 keep the domain's memories across a collapse.

GCC (`0x100000`): `video_ahb` 0xb004 and `video_xo` 0xb028 (Linux keeps both always on), `video_axi` 0xb01c
(a voted branch).

Linux v4 never sets the core rate at probe (`core_clks_enable` sets rates only for v6 and AR50_LITE): the
firmware boots on the RCG's reset source, XO. A rate comes with the first session.

### Interconnects

`video-mem` crosses `qxm_venus0` (BCM **MM3**, 32-byte port) → `qns2_mem_noc` (**MM2**, 32 bytes) → mem_noc
`qnm_mnoc_sf` → `qns_llcc` (SH0) → `ebi` (MC0, ACV). Linux votes 20000 kbps at runtime resume, then per-session
tables (1080p30 decode: 530000 kbps average, 659000 peak). `cpu-cfg` is `qhs_venus_cfg` on CN0, 1000 kbps.

### The bring-up order (Linux `venus_probe`) and what the kernel had

| Step | Linux | Our kernel before VN1 |
|---|---|---|
| 1 | interconnect votes (`video-mem`, `cpu-cfg`) | `Bcm_Vote` (MM2/MM3 work; ACV can't be expressed) |
| 2 | the venus GDSC on (`pm_runtime` of the `venus` domain); CX performance state | no GDSC code for VIDEO_CC; `Arc_Vote` for CX |
| 3 | core, iface, bus clocks | no VIDEO_CC code (register writes, as `qcom_usbpower.cpp`) |
| 4 | PAS 9: init_image, mem_setup, segments, auth_and_reset | `qcom_pas.cpp` (IPA, ADSP) |
| 5 | `mem_protect_video_var` | `Scm_Call` (any service) |
| 6 | HFI: queue table in shared memory, `UC_REGION_ADDR/SIZE`, `SCIACMDARG1/2`, `SFR_ADDR`, `VIDC_CTRL_INIT = 1`, poll `CPU_CS_SCIACMDARG0` (error 4 = bad UC_REGION) | no SMMU context, no buffers, no HFI |
| 7 | HFI `SYS_INIT`, codec enumeration | — |
| per session | vcodec0 GDSC + clocks, then HW control; clock rate and bandwidth from the load | — |

## VN1–VN2: what was built

**Kernel** (`kernel` branch `vn`): `sdm670_assp/qcom_venus.cpp`, compiled for bonito only; HAL `0x4e2c`
(`ENeoHalVenus`, `a64_variant.cpp`, CommDD; `KErrNotSupported` on other boards). The Io is
`{ op | segment << 8; offset; len; buf }`:

| Op | What |
|---|---|
| 0 | the `.mdt` in `buf`: power on, then PAS 9 init_image + mem_setup |
| 1 | `len` bytes (≤ 64 KB) of program header `segment` at `offset` |
| 2 | auth_and_reset, then `mem_protect_video_var` |
| 3 | state, written back into the Io: step (0 off, 1 loading, 2 running), error, `WRAPPER_HW_VERSION`, `CPU_CS_SCIACMDARG0` |
| 4 | stop: PAS shutdown, clocks off, GDSCs collapsed, bandwidth back to the minimum |
| 5 | vcodec0 power: `offset` 1 on, 0 off |

Power on (op 0) follows Linux: MM3 + MM2 at 2500 kBps (Linux's 20000 kbps), the GCC video branches, the venus
GDSC, `venus_clk_src` on XO, then core, iface and bus. It logs the wrapper's version once the clocks report on.
The registers are mapped in bonito's I/O table (GCC `0x10b000`, VIDEO_CC `0xab00000`, Venus `0xaa00000`).
The device list shows `venus` (Dev tools).

**Decisions (2026-12-08):**
- No PLL yet: XO is what Linux boots on, and it avoids Fabia programming before anything decodes.
- No CX vote: the CPUs and the display keep CX above LOW_SVS; one comes with VN5's clock rates.
- Only Venus's own BCMs (MM3, MM2): our apps-RSC vote replaces, not adds to, the CPUs' votes for SH0/MC0/CN0
  (the IPA lesson, C5b).
- One HAL number with ops, as ADSP's `AdspLoad`, but its own driver file and weak default (like CellLink), so
  `qcom_telhal.cpp` is untouched.
- A one-shot EXE, not HWHUB: nothing changes at boot. HWHUB's `.mdt` parser moved to `neohw-sys` (`sys::mdt`) for both.
- The kernel has one PAS loader. VENUSD waits while the ADSP is loading (AdspState step 1) and retries on
  `KErrInUse`. Run it after HWHUB logs `adsp: running`.

**User side** (`neohw` branch `vn`): `VENUSD.EXE` (0xE0003005, `symbian/venusd`, in `exes.txt`). It stops a previous
load, streams `venus.mdt` and `venus.b02`–`b04` in 64 KB steps, starts Venus, logs the state, then turns vcodec0
on and off once. It grows into the HFI driver in VN4.

## The phone test

**Run on the Pixel on 2026-12-08** (the wb7-int RAM image, kernel `vn` `e44968df`): VN1 and VN2 pass.
```
[venus] gcc: ahb 80000003 axi 00000001 xo 00000001
[venus] powered: gdsc f8282000 rcg 00000000/00000000; wrapper version 4044040a
[venus] mem_protect_video_var -> 0 (x1 0, tz 0)
[venus] running: wrapper version 4044040a cpu status 00000000 ctrl status 00000000
[venusd] 890416 bytes loaded, authenticated and started in 689 ms
[venus] vcodec0 on: gdsc 00282002    /    [venus] vcodec0 off: gdsc 00282001
```
The first run stopped at `clock gcc video ahb stays off (cbcr 80000003)`: that branch is under hardware control
(bit 1), so CLK_OFF only says it is idle. `Branch()` now skips the check for such branches, as Linux's
`clk_branch_in_hwcg_mode` does.

The steps:

1. **Build.** neohw `vn`: `cd symbian && cargo arm --workspace`; copy `exes.txt`'s `VENUSD.EXE` line and
   `libvenusd.a` into build's `rust/` (with the usual HWHUB/MODEMD/AUDIOD/… lines). Then `neo fetch` with kernel
   `vn` checked out (or `KERNEL=…` pointing at it), `neo rom`, and
   `ROFS=ramdisk ROFS_CORE='\.dll$' DISK_C=1 USBDEBUG=1 AUTOFASTBOOT=900 DTB=… neo kernel bonito`.
2. **Boot.** `phone.py --device 0x1100000 run boot.img --stay --log venus.log` (RAM boot only).
3. **Wait** for `[hwhub] adsp: running` in the log, then `phone.py --device 0x1100000 sh venusd`.
4. **Expected log** (kernel lines through the monitor):
   ```
   [rpmh] MM3: addr … vote 6000xxxx -> 0          (and MM2)
   [venus] gcc: ahb …1 axi …1 xo …1                (bit 31 clear = running)
   [venus] powered: gdsc 8……… rcg …; wrapper version 4………   (Venus v4)
   [pas] 9: is_supported -> …
   [pas] 9: init_image, metadata 6812 bytes at …
   [pas] 9: mem_setup 94800000 + 500000
   [pas] 9: segments copied; auth_and_reset
   [pas] 9: in 94800000 -> 0
   [venus] mem_protect_video_var -> 0 (x1 0, tz 0)
   [venus] running: wrapper version … cpu status … ctrl status …
   [venusd] 890416 bytes loaded, authenticated and started in … ms
   [venus] vcodec0 on: gdsc …   /   [venus] vcodec0 off: gdsc …
   ```
   VN1 is done at `in 94800000 -> 0`; VN2 at `powered` + `vcodec0 on` without a timeout. `ctrl status` stays 0
   until the host gives the firmware its queues (VN4).
5. **Run it twice:** the second run logs `stop: PAS shutdown (step 2) -> 0` and loads again.

**How failures look:**

| Log | Meaning |
|---|---|
| `[venus] gdsc 814: no power-up` | the domain didn't come up: its CX parent, or the GDSC needs its clocks' parent first |
| `[venus] clock core stays off` | the RCG or a GCC video branch is off (`venus_clk_src`'s source) |
| `[pas] init_image failed: -… (x0 …)` | TrustZone refuses PAS 9 or the metadata (`Scm_LastError` = TZ's code) |
| `[pas] mem_setup failed` | TZ doesn't accept the carve-out (`0x94800000` + 5 MB) |
| `[pas] auth_and_reset failed` | a segment doesn't match the hash, or Venus's clocks are off when TZ resets it |
| `mem_protect_video_var -> -…` | TZ refuses the ranges; the PAS is shut down again, as in Linux |
| `load failed (-14)` | another PAS load holds the loader (the ADSP's): run it again once the ADSP is up |
| a hang after `[venus] gcc:` | a Venus/VIDEO_CC register read stalled: a clock reported on but isn't |

## VN3: an SMMU context for Venus (design)

- **Streams:** 0x10a0, 0x10a8, 0x10b0, one stream-match register each. The hypervisor honours only exact
  matches (C5b, `qcom_smmu.cpp`), so mask 0x8 can't be used. First read what is there: the monitor's `smmu probe`
  shows whether ABL or the hypervisor already matched them.
- **Not identity:** Venus uses 32-bit addresses below `0xe0000000`, and `[0, 0x70800000)` is content-protected.
  The phone's RAM starts at `0x80000000` and goes past 4 GB. So a real page table, with Venus's window at
  `0x80000000`–`0xdfffffff` (1.5 GB), 4 KB pages.
- **Code:** `qcom_smmu.cpp` grows from one context to a few: `Smmu_Attach(streams[], n)` → a context bank with
  its own stage-1 tables (the level-0 start that worked for IPA, T0SZ 16), `Smmu_Map(ctx, iova, phys, size)` /
  `Smmu_Unmap` with TLBIVA + sync. IPA keeps its identity context.
- **Fault logging:** the context's FSR/FAR in `venus` state and the monitor, as IPA's.
- **Risk:** the hypervisor may own these streams (secure video uses neighbouring stream IDs). If SMR writes are
  ignored, look at what ABL leaves, before anything else.

## VN4: buffers and the HFI driver (design)

**Kernel: buffers.** A shared chunk per buffer (`Kern::ChunkCreate` + `Kern::ChunkCommitContiguous`), mapped
into VENUSD (`Kern::MakeHandleAndOpen`), and into Venus's SMMU window. HAL ops on `0x4e2c`:
- alloc `{size, cached}` → `{handle, iova}`;
- free;
- sync `{handle, offset, len, direction}` → `Cache::SyncMemoryBeforeDmaWrite` / `AfterDmaRead`.

The HFI queues and the SFR are uncached (a 1 MB `SHARED_QSIZE` block at a fixed IOVA). Bitstream and frame
buffers are cached, with syncs.

**Kernel: the interrupt.** SPI 174 → an ISR that reads and clears `WRAPPER_INTR_STATUS`/`CLEAR` (A2H bit 2,
watchdog bit 4) and completes VENUSD's waiting `TRequestStatus` (a wait/cancel op, as CellLink's).

**User side: `VENUSD.EXE`** (0xE0003005) becomes the driver, on host-tested crates:
- `crates/hfi` (no_std, Apache): the queue table header and three queue headers (cmd, msg, debug; Linux's
  layout), ring read/write, HFI 4xx packets (`SYS_INIT`, properties, session init, buffers, empty/fill buffer
  done), all host-tested;
- the boot: queue table → `UC_REGION_ADDR`/`SIZE`, `SCIACMDARG2` = the table's IOVA, `SCIACMDARG1` = 1,
  `SFR_ADDR`, `VIDC_CTRL_INIT` = 1, poll `SCIACMDARG0` (error 4 = bad UC_REGION), then `SYS_INIT`;
- a NeoVideo server (`video-ipc`, a later crate) for VN6's `VideoDecode` in `neo-format-media`.

VN5 adds the PLL, rates from the load (sdm845's table: 244800 macroblocks/s → 100 MHz for 1080p30), the per-session
bandwidth, CX, and linear NV12.

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| VN0 | Facts: TrustZone PAS id, `venus.mdt` on `vendor_a`, DTB clocks, GDSCs, SMMU stream IDs, the Linux driver's bring-up order | done | 2026-12-08 | PAS 9; `venus.mdt` + `b00`–`b04` (VIDEO.VE.5.2, relocatable, 5 MB); streams 0x10a0/0x10a8/0x10b0 (VN0 facts below) |
| VN1 | Firmware load through `qcom_pas.cpp` + ext4ro; Venus out of reset | done | 2026-12-08 | kernel `vn` (`qcom_venus.cpp`, HAL 0x4e2c), neohw `vn` (VENUSD.EXE); on the Pixel: 890 KB authenticated and started in 689 ms |
| VN2 | VIDEO_CC clocks and GDSCs; an RPMh bandwidth vote | done | 2026-12-08 | venus + vcodec0 GDSCs, XO core clock, MM3/MM2; on the Pixel after the HW-gated branch fix (`e44968df`) |
| VN3 | An SMMU context for Venus | open | — | designed (VN3 below) |
| VN4 | A kernel buffer API (physical pages, cache maintenance) and an HFI queue driver in a new neohw EXE (UID from the 0xE0003xxx block) | open | — | designed (VN4 below); the EXE is VENUSD (0xE0003005) |
| VN5 | H.264 and VP9 decode to linear NV12; 1080p30 on the Pixel | open | — | |
| VN6 | A `VideoDecode` implementation in `neo-format-media`: the browser and Files pick Venus, with software as the fallback | open | — | |
<!-- /stages -->

## Risks

- TrustZone may refuse PAS 9 or `mem_protect_video_var`; the phone test shows both.
- The hypervisor may refuse Venus's stream matches (VN3); IPA needed exact matches.
- Venus's power and clock order is strict. Linux's `venus` driver (`core.c`, `pm_helpers.c`) is the reference for
  facts only, not for code: it is GPL-2.0.
- The kernel has one PAS loader, shared with HWHUB's ADSP and IPA loads.
