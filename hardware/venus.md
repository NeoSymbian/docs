<!-- SPDX-License-Identifier: Apache-2.0 -->
# Venus: hardware video decode

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-09 · Neighbours: [audio](audio.md), the browser's media (WB7)

Started 2026-12-08 (the owner: "Venus in parallel now", beside the browser's WB7).
Software decode (Files' `neo-format-media`) stays the fallback: it reaches 720p H.264, VP9 720p only at
~18 fps, 1080p H.264 at ~23 fps, and has no AV1. Venus decodes H.264, HEVC and VP9 up to 4K. It has no AV1.

## What there is

- **Kernel** (branch `vn`): `sdm670_assp/qcom_venus.cpp` powers Venus and loads its firmware through TrustZone
  (VN1, VN2). It also gives Venus an SMMU context, DMA buffers, its interrupt and register access (VN3, VN4).
  HAL `0x4e2c` drives it. Nothing runs at boot.
- **User side** (neohw branch `vn`): `VENUSD.EXE` (0xE0003005) streams the firmware from `vendor_a`, gives the
  firmware its HFI queues, sends `SYS_INIT` and exits (VN4). The `hfi` crate has the queues and packets.
- VN3 and VN4 passed on the Pixel on 2026-12-09: `SYS_INIT` done and the firmware's version string ([the VN3–VN4 phone test](#the-vn3vn4-phone-test)).

**What is still missing:**
- video PLL0 (Fabia): the core clock stays on XO (19.2 MHz) until VN5;
- sessions, buffers per session and decoding (VN5): the packets are in `hfi`, VENUSD doesn't use them yet;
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

## VN3: an SMMU context for Venus (built)

- **Streams:** 0x10a0, 0x10a8, 0x10b0, one stream-match register each. The hypervisor honours only exact
  matches (C5b, `qcom_smmu.cpp`), so mask 0x8 can't be used. The monitor's `smmu` now lists the matches for
  Venus's streams beside IPA's (`smmu all` lists every valid one): it shows whether ABL or the hypervisor matched
  them already.
- **Not identity:** Venus uses 32-bit addresses below `0xe0000000`, and `[0, 0x70800000)` is content-protected.
  So a real page table, with Venus's window at `0x80000000`–`0xdfffffff` (1.5 GB), 4 KB pages. The window's IOVAs
  are not physical addresses (the kernel's RAM is below 4 GB too: `TPhysAddr` is 32 bits).
- **Code** (`qcom_smmu.cpp`): `Smmu_Attach(streams, n)` takes a free bank and gives it its own stage-1 table,
  programmed like IPA's identity context (level-0 start, T0SZ 16, the same TCR2/MAIR, faults reported, not
  interrupting). Then each stream gets an exact SMR match. `Smmu_Map(ctx, iova, phys, size)` writes 4 KB pages; it
  makes level-3 tables when it needs them, one per 2 MB. `Smmu_Unmap` clears them, then invalidates with TLBIVA
  (TLBIALL past 64 pages) and a sync. IPA, Wi-Fi and audio keep the identity context. The SMR scan and its writes
  are shared and run under a lock.
- **Fault logging:** `Smmu_CtxFault` reads the bank's FSR/FAR/FSYNR. The `venus` device line and the monitor's
  `venus` show them when FSR isn't 0.
- **Risk:** the hypervisor may own these streams (secure video uses neighbouring stream IDs). If an SMR is taken,
  `Smmu_Attach` logs `[smmu] attach: stream 10a0 -> -14` and VENUSD's alloc fails.

## VN4: buffers and the HFI driver (built)

**Kernel: buffers** (HAL `0x4e2c`, the Io as for VN1):

| Op | What |
|---|---|
| 6 | alloc: `len` bytes, `segment` bit 0 = cached. Returns `{handle, IOVA, size}`. |
| 7 | free the buffer at IOVA `offset` |
| 8 | sync `len` bytes at IOVA `offset` of a cached buffer. `segment` is the direction: 0 = the CPU wrote, Venus reads; 1 = Venus will write; 2 = Venus wrote, the CPU reads. |
| 9 | wait: `a2` = a `TRequestStatus`, completed with the interrupt status bits (A2H `0x4`, watchdog `0x10`) |
| 10 | cancel the wait (`KErrCancel`) |
| 11, 12 | read or write the Venus register at `offset` (below `0xff000`), while Venus is powered |

- **Alloc:** a shared chunk per buffer, uncached or cached. `Kern::ChunkCreate` + `ChunkCommitContiguous`, zeroed;
  the handle goes into the caller's process; then mapped into Venus's window. IOVAs are first fit, so the first
  buffer (the queues) gets `0x80000000`. The first alloc attaches the SMMU context.
- **Free:** unmapped first; the pages go when VENUSD's handle closes too.
- **Stop:** op 4 ends a wait with `KErrAbort` and frees every buffer, so a second VENUSD run starts clean.

**Kernel: the interrupt.** SPI 174 (INTID 206) is bound at the first wait. The ISR reads `WRAPPER_INTR_STATUS`,
clears it (`CPU_CS_A2HSOFTINTCLR`, `WRAPPER_INTR_CLEAR`, as Linux `venus_isr`), gathers the bits and masks the line.
A DFC completes the waiting request; the next wait unmasks the line, so a stuck line can't storm.

**User side:**
- `crates/hfi` (no_std, Apache, host-tested) has:
  - the shared memory's layout: the queue table, the cmd/msg/debug queue headers and rings, the SFR;
  - ring reads and writes with Linux's `rx_req`/`tx_req` rules;
  - HFI 4xx command packets (`SYS_INIT`, properties, session init and commands, set buffers, empty/fill buffer);
  - message parsing (`SYS_INIT` done, property info, debug, events, session replies, empty/fill buffer done).
- `VENUSD.EXE`, after the firmware load:
  1. a 3 MB uncached buffer for the table, the rings and the SFR;
  2. `UC_REGION_ADDR`/`SIZE`, `SCIACMDARG2` = the table's IOVA, `SCIACMDARG1` = 1 and `SFR_ADDR`;
  3. `WRAPPER_INTR_MASK` = A2HVCODEC (bit 3, so the CPU's and the watchdog's interrupts are open), then
     `VIDC_CTRL_INIT` = 1;
  4. a poll of `SCIACMDARG0` for 200 ms (`& 0xfe == 4`: bad UC_REGION);
  5. `SYS_INIT`, the image version, the debug level (errors and fatal) and a doorbell (`CPU_IC_SOFTINT` bit 15)
     when the cmd queue asks for one;
  6. it waits on the interrupt (polling the queues every 500 ms as well) and logs `SYS_INIT done`, the firmware
     string, the firmware's debug lines and the SFR.

**Found while building (Linux `hfi_venus.c`, `core.c`):**
- `SHARED_QSIZE` is **3 MB**, not 1 MB: each ring is 800 KB (1024-byte packets × 50 × 16 clients). The uncached
  region also covers the SFR, at +`0x259000`.
- sdm845 v2 has no register presets (`reg_tbl`): `venus_run` writes only the queue registers.
- On v4 the interrupt mask is just A2HVCODEC.
- Linux also turns on codec power collapse (`SYS_CODEC_POWER_PLANE_CTRL`) at init. VENUSD doesn't yet, so the
  firmware stays awake.

VN5 adds:
- the PLL, and rates from the load (sdm845's table: 244800 macroblocks/s → 100 MHz for 1080p30);
- the per-session bandwidth and the CX vote;
- linear NV12;
- a NeoVideo server (`video-ipc`) for VN6's `VideoDecode`.

## The VN3–VN4 phone test

**Passed on 2026-12-09** (the wb9b RAM image: kernel `vn` `c0f47d49`, neohw `vn` `e366877`):
- `smmu all` before VENUSD: 10 valid SMRs, none for 0x10a0/0x10a8/0x10b0, so ABL left Venus's streams free.
- VENUSD: firmware loaded, authenticated and started in 682 ms; `[smmu] context 0 (bank 45, table 82775000): 3 streams
  from 10a0, SMR 67..65`; queues at iova 0x80000000; `ctrl init: status 0x40000001 after 55 ms`;
  **`SYS_INIT done: error 0x0, 81 properties, 15 ms`**; `firmware: 14:VIDEO.VE.5.2-00074-PROD-1`; 2 interrupts.
- A second VENUSD run (the firmware already up): the same, `SYS_INIT done` in 17 ms.
- `venus` after the first run: step 2, 1 buffer (3072 KB), 2 interrupts, and one SMMU fault record `fsr 00000400 far
  20305620 fsynr 00080116`. FSR 0x400 sets no fault bit (only the format field), and FAR is outside Venus's window, so
  it's likely a stale record. VN5 checks it with real decode traffic.

The steps, for the next image: RAM-boot it and wait for `[hwhub] adsp: running`.

1. **The SMMU first:** `phone.py --device 0x1100000 cmd smmu`. Read off what ABL left:
   - no SMR line for 0x10a0/0x10a8/0x10b0: they're free, and VN3 can take them;
   - an SMR line for one of them: someone matched it already. Note its type and context bank, then run `smmu all`.
2. `phone.py --device 0x1100000 sh venusd`.
3. **Expected:**
   ```
   [venus] running: …                                   (VN1-VN2, as before)
   [smmu] context 0 (bank N, table …): 3 streams from 10a0, SMR a..b; smr 800010a0 s2cr 0000000N sctlr 00000027
   [venusd] queues at iova 0x80000000 (3072 KB), sfr at +0x259000
   [venusd] ctrl init: status 0x00000001 after … ms
   [venusd] SYS_INIT done: error 0x0, N properties, … ms
   [venusd] firmware: 14:VIDEO.VE.5.2-00074-PROD-1 …
   [venusd] hfi: init true version true; N interrupts (a2h N), ctrl status …
   ```
4. `phone.py --device 0x1100000 cmd venus`. It shows the step, the interrupt status, the buffers (1, 3072 KB), the
   interrupt counts and an SMMU fault, if there was one.

**How failures look:**

| Log | Meaning |
|---|---|
| `[smmu] attach: stream 10a0 -> -14` | an SMR already covers the stream (ABL or the hypervisor): see `smmu all` |
| `ctrl init: status 0x00000000` and a timeout | the firmware never started its control loop. Look at `venus` for an SMMU fault (the queue table unreadable) |
| `the firmware refused UC_REGION` | the region's address or size is wrong for this firmware |
| `ctrl init` fine, then `init false`, `0 interrupts` | `SYS_INIT` not read: the doorbell, or the firmware faults on the cmd ring. The SFR line and `venus`'s FSR/FAR say which. |
| replies but `0 interrupts` | SPI 174 doesn't arrive: the GIC line or the wrapper mask |
| `venus: … smmu fault fsr … far …` | Venus touched an unmapped IOVA (FAR) |

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| VN0 | Facts: TrustZone PAS id, `venus.mdt` on `vendor_a`, DTB clocks, GDSCs, SMMU stream IDs, the Linux driver's bring-up order | done | 2026-12-08 | PAS 9; `venus.mdt` + `b00`–`b04` (VIDEO.VE.5.2, relocatable, 5 MB); streams 0x10a0/0x10a8/0x10b0 (VN0 facts below) |
| VN1 | Firmware load through `qcom_pas.cpp` + ext4ro; Venus out of reset | done | 2026-12-08 | kernel `vn` (`qcom_venus.cpp`, HAL 0x4e2c), neohw `vn` (VENUSD.EXE); on the Pixel: 890 KB authenticated and started in 689 ms |
| VN2 | VIDEO_CC clocks and GDSCs; an RPMh bandwidth vote | done | 2026-12-08 | venus + vcodec0 GDSCs, XO core clock, MM3/MM2; on the Pixel after the HW-gated branch fix (`e44968df`) |
| VN3 | An SMMU context for Venus | done | 2026-12-09 | kernel `vn` (`Smmu_Attach`/`Map`/`Unmap`, streams 0x10a0/0x10a8/0x10b0 on bank 45, window 0x80000000–0xdfffffff): Pixel 2026-12-09 |
| VN4 | A kernel buffer API (physical pages, cache maintenance) and an HFI queue driver in a new neohw EXE (UID from the 0xE0003xxx block) | done | 2026-12-09 | HAL 0x4e2c ops 6–12, SPI 174; neohw `crates/hfi` + VENUSD: `SYS_INIT done`, firmware `VIDEO.VE.5.2-00074-PROD-1` on the Pixel 2026-12-09 |
| VN5 | H.264 and VP9 decode to linear NV12; 1080p30 on the Pixel | open | — | |
| VN6 | A `VideoDecode` implementation in `neo-format-media`: the browser and Files pick Venus, with software as the fallback | open | — | |
<!-- /stages -->

## Risks

- TrustZone may refuse PAS 9 or `mem_protect_video_var`; the phone test shows both.
- The hypervisor may refuse Venus's stream matches (VN3); IPA needed exact matches.
- Shared kernel chunks (VN4's buffers) haven't been used on this kernel before.
- Venus's power and clock order is strict. Linux's `venus` driver (`core.c`, `pm_helpers.c`) is the reference for
  facts only, not for code: it is GPL-2.0.
- The kernel has one PAS loader, shared with HWHUB's ADSP and IPA loads.
