<!-- SPDX-License-Identifier: Apache-2.0 -->
# Display: the SDM670 display processor (DPU)

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-16 · Neighbours: [gpu](gpu.md),
[smooth-ui](../neoui-shell/smooth-ui.md) (S5 moved here)

Started 2026-12-16 as the display lane of the [GPU program](gpu.md). It replaces smooth-ui's S5.

## Today

- The kernel scans out ABL's splash: `simple-framebuffer` at `0x9c000000`, 1080×2160 a8r8g8b8, stride 4320, in a
  36 MB carve-out (`0x2400000`). It is mapped uncached (`EMapAttrBufferedC`) and costs about 3.5 ns a pixel to write.
- No DPU register is written. The panel (Samsung `sofef00`, DSI0) runs in **command mode**; ABL leaves the DPU
  pushing frames. `qcom_dsi.cpp` sends DCS through ABL's command DMA (brightness, on and off).
- The DSI DMA reads through apps-SMMU stream 0x880 (SMR index 5 = `0x80080880`). Reading the S2CR table at
  `0x15000c00` **hangs the phone**.

## Design

- **Kernel:**
  - `sdm670_assp/qcom_dpu.cpp` takes over ABL's pipeline. It kicks command-mode frames, takes the tearing-effect
    (TE) and pingpong-done interrupts (MDSS, SPI 83), and commits a plane list at the next vsync. A plane is an
    SSPP: source address, crop, rectangle, format, alpha, z.
  - `common/specific/d_display.cpp` is an exclusive channel for SYSSTART: capabilities, IMPORT (a buffer by chunk
    handle, from the GPU or an app), COMMIT (→ a present fence), WAIT_VSYNC.
- **QEMU `virt`:** its PDD copies the committed plane stack to ramfb with the CPU, so neoui has one code path.
- **neoui:**
  - The shell's layers become planes: the status bar, the body or the front app's buffer, the keyboard, the
    incoming screen during a transition, video. Fades and slides are plane alpha and position at each vsync.
  - Back buffers are cacheable and cleaned before a commit.
  - **Protocol 1.26** (approved 2026-12-16, numbered in DP4; [protocol.md](../neoui-shell/protocol.md#protocol-126-app-buffers)): opcodes 48 SURFACE_BUFFERS, 49 PRESENT, 50 VIDEO_PLANE, event 30 Released: 1–3 buffers per app and a format;
    PRESENT(index, damage) → Released(index) replaces the DAMAGE copy; VIDEO_PLANE (a buffer, rectangles, a flip).
    Old clients keep SURFACE + DAMAGE.
- **Refresh policy (the owner, 2026-12-16):** autorefresh stays on (as ABL leaves it) until SYSSTART opens
  `d_display`, and stays on after: DP1 showed that a flip (SRC0_ADDR + CTL_FLUSH) latches at the next autorefresh
  frame, so no per-frame kick is needed. When SYSSTART closes the channel, the driver points VIG0 back at the
  splash buffer, so the kernel console and direct-draw clients keep working.
- **Video:** Venus NV12 goes to a VIG pipe, which scales and converts colour. Venus's linear NV12 pictures come
  by chunk handle, importable as they are ([venus.md](venus.md#vn5-pictures-for-the-display-and-the-gpu)).

## DP0 facts: the SDM670 display processor

Stage DP0 collects facts only: no code, no phone runs. Everything below was read, not copied, from:
- Linux master (sparse checkout, 2026-12): `drivers/gpu/drm/msm/disp/dpu1/` (catalog `dpu_4_1_sdm670.h`, which reuses
  `dpu_4_0_sdm845.h`'s CTLs, pingpongs, INTFs, VBIF and caps), `msm_mdss.c`, `registers/display/{mdss,dsi}.xml`,
  `disp/mdp_format.c`, `clk/qcom/dispcc-sdm845.c`, `gcc-sdm845.c`, `iommu/arm/arm-smmu/arm-smmu{,-qcom}.c`,
  `soc/qcom/ubwc_config.c`;
- the phone's DTB (`private/bonito.dtb`, "Pixel 3a XL (with SDC panel)");
- our own evidence: `private/display/B0`–`B4`, `kernel` `qcom_dsi.cpp`, `qcom_smmu.cpp`, `qcom_telmon.cpp`,
  `pixel_bonito.cpp`, `a64_dbgmon.cpp`.

Linux is GPL-2.0: register offsets and bit positions are facts; no code or comments leave it.

### What runs today

- ABL leaves a **command-mode** pipeline running (B0): DSI0 CTRL `0x1f5`, STATUS0 `0x5` (the DPU's command stream
  busy), INTR_CTRL `0x500` = CMD_MDP_DONE (bit 8) set, every DSI interrupt mask off.
- The kernel scans out ABL's splash at `0x9c000000` (1080×2160 a8r8g8b8, stride 4320, `0x8e6000` bytes) and never
  writes a DPU register. CPU writes show up without any kick, so **ABL's pipeline must refresh by itself**
  (pingpong autorefresh, most likely; DP0 read list item P1 checks it).
- The DTB says: MDSS `0x0ae00000` (+0x1000), DPU "mdp" `0x0ae01000` (+0x8f000), VBIF `0x0aeb0000` (+0x3000),
  MDSS interrupt **SPI 83** (`<0 0x53 4>`, level high, GIC INTID 115); DPU = MDSS hwirq 0, DSI0 = hwirq 4;
  `iommus = <apps_smmu 0x880 0x8>, <apps_smmu 0xc80 0x8>`; TE pin **gpio10** (function `mdp_vsync`); DSI0
  `data-lanes 0 1 2 3`; dispcc `0x0af00000` (`qcom,sdm845-dispcc`); vsync clock assigned **19.2 MHz**.

### 1. The catalog (DPU 4.1)

Physical address = `0x0ae01000` + the catalog offset. All blocks below `0x0ae90000` sit inside
`pixel_bonito.cpp`'s I/O region `{0x0ae00000, 0x90000}`.

| Block | Offset | Physical | Notes |
|---|---|---|---|
| MDP top | 0x0 | `0ae01000` | interrupts, VSYNC_SEL, clock control; `+0x0` = DPU HW revision |
| CTL_0 … CTL_4 | 0x1000 + 0x200·n | `0ae02000` … `0ae02800` | CTL_0/1 can do split display; start IRQ = INTR2 bit 9+n |
| VIG0 (sspp_0) | 0x4000 | `0ae05000` | xin 0 |
| VIG1 (sspp_1) | 0x6000 | `0ae07000` | xin 4 |
| DMA0 (sspp_8) | 0x24000 | `0ae25000` | xin 1 |
| DMA1 (sspp_9) | 0x26000 | `0ae27000` | xin 5, cursor-capable |
| DMA2 (sspp_10) | 0x28000 | `0ae29000` | xin 9, cursor-capable |
| LM_0 / LM_1 | 0x44000 / 0x45000 | `0ae45000` / `0ae46000` | a pair; → PP_0/PP_1, DSPP_0/DSPP_1 |
| LM_2 / LM_5 | 0x46000 / 0x49000 | `0ae47000` / `0ae4a000` | a pair; → PP_2/PP_3, no DSPP |
| DSPP_0 / DSPP_1 | 0x54000 / 0x56000 | `0ae55000` / `0ae57000` | PCC at +0x1700, GC at +0x17c0 |
| INTF_0 (DP) | 0x6a000 | `0ae6b000` | underrun/vsync IRQ bits 24/25 |
| **INTF_1 (DSI0)** | 0x6a800 | `0ae6b800` | underrun/vsync IRQ bits 26/27 |
| INTF_2 (DSI1) | 0x6b000 | `0ae6c000` | bits 28/29 |
| INTF_3 (DP) | 0x6b800 | `0ae6c800` | bits 30/31 |
| PP_0 … PP_3 | 0x70000 + 0x800·n | `0ae71000` … `0ae72800` | tear check + autorefresh; dither at +0x30e0 |
| CDM | 0x79200 | `0ae7a200` | RGB→YUV for writeback (unused) |
| DSC_0 / DSC_1 | 0x80000 / 0x80400 | `0ae81000` / `0ae81400` | our panel doesn't use DSC |
| VBIF | own range | `0aeb0000` | **outside** the I/O table |

- **No merge-3D block, no writeback** in the 4.1 catalog. The 3D mux is a CTL_TOP field (bits 19–21).
- **Caps (sdm845's):** max mixer width 2560, max line width 2560, 11 blend stages + the base per LM, source split
  (2 pipes per stage), dim layer, idle power collapse, pixel RAM 50 KB. One LM covers 1080 px: Linux uses LM_0 →
  PP_0 → INTF_1 for a single DSI panel.

**Pipes:**

| | VIG0/VIG1 | DMA0 | DMA1/DMA2 |
|---|---|---|---|
| Scaler | QSEED3 v1.3 at +0xa00 | none | none |
| CSC | 10-bit CSC at +0x1a00 (YUV → RGB) | none | none |
| Formats | RGB (8888, 2101010, 888, 565, 1555, 4444 in every order) + NV12, NV21, NV16, NV61, YUYV family, YUV420, YVU420, P010 | RGB only | RGB only |
| UBWC (compressed) | ARGB/XRGB/ABGR/XBGR 8888, 2101010, BGR565, NV12, P010 | the RGB ones | the RGB ones |
| Rotation | H/V flip only (SRC_OP_MODE bits 13/14; 180° = both); **no 90°** (inline rotation is 7.x) | same | same |
| Smart DMA 2.0 | yes (2 rects per pipe, REC1 registers at +0x160…) | yes | yes |

- **UBWC on SDM670:** version 2.0, highest bank bit 14 (`ubwc_config.c`); MDSS `UBWC_STATIC` at `0x0ae00144`.
- Venus's NV12 output can go straight to a VIG plane (scale + YUV→RGB in hardware).
- **Max planes per LM:** 11 stages × 2 pipes (source split), limited in practice by the 5 pipes (10 rects with
  smart DMA).
- Linux's catalog gives VIG1 VIG0's clock-control slot (`dpu_4_1_sdm670.h`); harmless for us, we don't force clocks.

### 2. Register recipe

Offsets are relative to each block's base. Sizes and positions pack `height << 16 | width` and `y << 16 | x`.

**SSPP (one RGB plane, `dpu_hw_sspp.c`):**

| Reg | Off | Value for the 1080×2160 a8r8g8b8 splash |
|---|---|---|
| SRC_SIZE | 0x00 | `0x08700438` |
| SRC_XY | 0x08 | `0` |
| OUT_SIZE / OUT_XY | 0x0c / 0x10 | `0x08700438` / `0` (position inside the LM) |
| SRC0_ADDR … SRC3_ADDR | 0x14 … 0x20 | plane 0 address (IOVA as the SMMU sees it); NV12: Y in SRC0, UV in SRC1 |
| SRC_YSTRIDE0 | 0x24 | `pitch1 << 16 | pitch0` = `4320` |
| SRC_YSTRIDE1 | 0x28 | `pitch3 << 16 | pitch2` |
| SRC_FORMAT | 0x30 | ARGB8888 `0x000237ff`, XRGB8888 `0x000236ff` |
| SRC_UNPACK_PATTERN | 0x34 | `0x03020001` (both) |
| SRC_OP_MODE | 0x38 | bit 31 (PE override, Linux always sets it); flips bits 13/14; bit 0 UBWC |
| SRC_CONSTANT_COLOR | 0x3c | solid fill (SRC_FORMAT bit 22) |
| UBWC_STATIC_CTRL / FETCH_CONFIG | 0x44 / 0x48 | only for UBWC |
| DANGER/SAFE/CREQ LUT, QOS_CTRL | 0x60–0x6c | ABL's values: keep |
| CDP_CNTL, TRAFFIC_SHAPER | 0x134, 0x130 | ABL's values: keep |

SRC_FORMAT fields (from `dpu_hw_setup_format_impl`): bits 0–7 = bpc of G, B, R, A (2 bits each, 3 = 8 bit); bit 8
alpha present; 9–10 bytes per pixel − 1; 12–13 unpack count − 1; 15 YUV (CSC on); 17 tight; 18 MSB-aligned; 19–20
fetch type (0 interleaved, 1 planar, 2 pseudo-planar); 23–24 chroma subsampling; 30–31 UBWC frame format. UNPACK
holds the component in memory byte order: C0 = G/Y, C1 = B/Cb, C2 = R/Cr, C3 = A.

**LM (`dpu_hw_lm.c`, DPU ≥ 4 uses the "combined alpha" layout):**

| Reg | Off | Meaning |
|---|---|---|
| LM_OP_MODE | 0x00 | bit 31 right mixer of a pair; low bits = stages whose alpha goes out (`color3`) |
| LM_OUT_SIZE | 0x04 | `0x08700438` |
| LM_BORDER_COLOR_0/1 | 0x08 / 0x10 | the base (stage 0) colour, 12 bits per component |
| BLENDn_OP | stage base + 0x00 | stage bases: 0x20, 0x38, 0x50, 0x68, 0x80, 0x98, 0xb0, 0xc8, 0xe0, 0xf8, 0x110 |
| BLENDn_CONST_ALPHA | stage base + 0x04 | `fg_alpha << 16 | bg_alpha` (8 bits each) |

- BLENDn_OP bits: FG alpha source 0–1 (0 FG const, 1 BG const, 2 FG pixel, 3 BG pixel), FG inv 2, FG mod 3, FG inv
  mod 4, FG transparent 5; BG the same at 8–13.
- Opaque plane (Linux's default when the format has no alpha): `BLEND_OP 0x100`, `CONST_ALPHA 0x00ff0000`.
- Premultiplied alpha, plane opaque: `0x600` (BG alpha = FG pixel, inverted); coverage adds the mod bits.

**CTL (`dpu_hw_ctl.c`, the pre-5.x layout):**

| Reg | Off | Meaning |
|---|---|---|
| CTL_LAYER(LM_0/1/2/5) | 0x00 / 0x04 / 0x08 / 0x24 | 3-bit stage per pipe: VIG0 bits 0–2, VIG1 3–5, DMA0 18–20, DMA1 21–23; bit 24 BORDER_OUT |
| CTL_LAYER_EXT / EXT2 / EXT3 | 0x40 / 0x70 / 0xa0 + 4·(lm−LM_0) | EXT: the 4th stage bit (VIG0 0, VIG1 2, DMA0 16, DMA1 18); EXT2: DMA2 in bits 0–3 |
| CTL_TOP | 0x14 | bits 4–7 INTF (INTF_1 = 2), bit 17 command mode, 15–16 stream, 19–21 3D mux |
| CTL_FLUSH | 0x18 | the double-buffer flush mask (below); reads back pending bits |
| CTL_START | 0x1c | write 1: kick one command-mode frame; bit 0 reads "started" |
| CTL_SW_RESET | 0x30 | bit 0, self-clearing (~30 µs) |
| CTL_PREPARE | 0xd0 | Linux writes 1 at the start of every command-mode commit |

- A stage field holds **stage index + 1**, index 0 = the base. Linux stages its bottom plane at index 1 (field value
  2, blend registers at 0x20). Example: DMA0 as the only plane on LM_0 → `CTL_LAYER(LM_0) = 0x01080000`.
- **Flush bits:** VIG0 0, VIG1 1, LM_0 6, LM_1 7, LM_2 8, DMA0 11, DMA1 12, DSPP_0 13, DSPP_1 14, **CTL 17**, LM_5
  20, DMA2 24, INTF_3 28, INTF_2 29, **INTF_1 30**, INTF_0 31. Any LM change also sets bit 17.

**Command-mode frame kick (Linux's order per commit, `dpu_crtc.c`, `dpu_encoder.c`, `dpu_encoder_phys_cmd.c`):**
1. CTL_PREPARE = 1.
2. LM blend setup, CTL_LAYER, SSPP registers; collect the flush bits (SSPP, LM, CTL).
3. Wait until the previous frame is done (pp_done), at most 84 ms (`KICKOFF_TIMEOUT_MS`).
4. If autorefresh is on: turn it off (below).
5. CTL_FLUSH = mask, then **CTL_START = 1**.
6. Wait for the CTL start interrupt (INTR2 bit 9 + ctl), or for pp_done if already started.
7. Reconnect the external TE.

**TE and vsync (pingpong, `dpu_hw_pingpong.c`):**

| Reg | Off | Linux's value |
|---|---|---|
| PP_TEAR_CHECK_EN | 0x000 | 1 |
| PP_SYNC_CONFIG_VSYNC | 0x004 | bits 0–18 vsync_count = 19.2 MHz / (vtotal × fps); bit 19 counter enable; **bit 20 external TE** |
| PP_SYNC_CONFIG_HEIGHT | 0x008 | 2 × vtotal (a lost TE doesn't stall at once) |
| PP_SYNC_WRCOUNT | 0x00c | start_pos + sync_threshold_start + 1 |
| PP_VSYNC_INIT_VAL | 0x010 | vdisplay |
| PP_INT_COUNT_VAL | 0x014 | read: frame count << 16 \| read-pointer line |
| PP_SYNC_THRESH | 0x018 | `4 << 16 | 4` |
| PP_START_POS | 0x01c | vdisplay |
| PP_RD_PTR_IRQ | 0x020 | vdisplay + 1: the rd_ptr interrupt line |
| PP_WR_PTR_IRQ / PP_OUT_LINE_COUNT | 0x024 / 0x028 | |
| PP_LINE_COUNT | 0x02c | read: write-pointer line |
| PP_AUTOREFRESH_CONFIG | 0x030 | bit 31 enable, bits 0–15 = one frame every N vsyncs |

- **TE source** (DPU < 5): MDP_VSYNC_SEL at `0x0ae01414`, a 4-bit field per PP (PP_0 bits 12–15, PP_1 8–11, PP_2
  4–7, PP_3 19–22). 0 = `mdp_vsync_p` (GPIO_0, Linux's default without `qcom,te-source`), 1/2 = the other GPIOs,
  0xb…0xf = watchdog timers 4…0.
- **Turning autorefresh off** (Linux's order): clear PP_SYNC_CONFIG_VSYNC bit 20, write PP_AUTOREFRESH_CONFIG 0, poll
  PP_LINE_COUNT every 2 ms until it is 0 or ≥ vdisplay (the frame in flight is done), set bit 20 again.

**Interrupts (`dpu_hw_interrupts.c`, legacy set; `msm_mdss.c`):**

| Register | Physical | Use |
|---|---|---|
| MDSS HW_INTR_STATUS | `0x0ae00010` | bit 0 DPU, bit 4 DSI0, bit 5 DSI1, 8 HDMI, 12 eDP; no enable/clear here |
| INTR2_EN / STATUS / CLEAR | `0x0ae01008` / `100c` / `102c` | bits 9–13 = CTL_0…4 start done |
| INTR_EN / STATUS / CLEAR | `0x0ae01010` / `1014` / `1018` | below |
| HIST_INTR_EN / STATUS / CLEAR | `0x0ae0101c` / `1020` / `1024` | histogram, unused |

INTR bits: **PP_0…3 done 8–11** (frame transfer finished), **PP_0…3 rd_ptr 12–15** (once per TE at PP_RD_PTR_IRQ:
the command-mode vblank), INTF_0…3 underrun 24/26/28/30, vsync 25/27/29/31 (video mode only). Linux's handler reads
STATUS and EN, writes STATUS to CLEAR, then handles STATUS & EN. Our pipeline: SPI 83 → HW_INTR_STATUS bit 0 → INTR
bits 8 (pp_done), 12 (rd_ptr), 26 (underrun); INTR2 bit 9+n (start). DSI0 can't raise SPI 83 today: its INTR_CTRL
masks are all off.

### 3. A page flip in command mode

- Every SSPP, LM and CTL register written above is **double-buffered**. Linux calls the flush + start "a double
  buffer flip of the ctl path": CTL_FLUSH arms the new values, and they latch when the next frame starts.
- In command mode a frame starts only at a **kick**: CTL_START, or an autorefresh trigger. The DPU fetches the
  buffer only while that frame transfers; the panel then refreshes itself from its own RAM. **With autorefresh off,
  the old buffer is free as soon as the next frame's pp_done arrives** (no scanout keeps reading it).
- The tear check holds the transfer behind the panel's read pointer (TE on gpio10), so a kicked frame doesn't tear.

Minimal flip (autorefresh off, same format and size):
1. Wait for pp_done of the previous kick (INTR bit 8).
2. Clean the new buffer to the point of coherency (MDSS has no `dma-coherent` in the DTB; the SMMU has).
3. SSPP SRC0_ADDR = new address.
4. CTL_FLUSH = the SSPP's bit (Linux flushes SSPP + LM + bit 17 on every commit; the SSPP bit alone should do,
   DP1 checks).
5. CTL_START = 1. The frame goes out at the next TE; pp_done ~one frame later.

With autorefresh left on, an armed flush should latch at the next autorefresh frame without CTL_START. Linux never
does this (it turns autorefresh off before every kick), so it is unverified.

### 4. Phone read list (owner runs it; RAM boot, splash pipeline running)

Monitor: `peek <phys> [n]` reads n words (≤ 256). It uses the board I/O table (`A64_Io`) or, failing that, maps the
page itself (`DPlatChunkHw`, fully blocking) under an XTRAP: **every address is reachable**, an abort is caught,
a bus stall is not. "I/O" = covered by `pixel_bonito.cpp`'s table. Reads are SAFE while ABL's pipeline runs: the
MDSS GDSC and the AHB/core clocks are on (DSI STATUS0 `0x5`). None of these registers clears on read.

| # | Command | What it tells | Safety | I/O |
|---|---|---|---|---|
| M1 | `peek 0xae00000 1`, `peek 0xae00010 1`, `peek 0xae00144 1` | MDSS version (4.1 expected), pending sources, UBWC_STATIC | SAFE | yes |
| M2 | `peek 0xae01000 12` | DPU revision; INTR2_EN/STATUS, INTR_EN/STATUS (+0x8…0x14): which interrupts ABL left on | SAFE | yes |
| M3 | `peek 0xae01414 1`; `peek 0xae012ac 5` | VSYNC_SEL (TE source per PP); clock control | SAFE | yes |
| C1 | `peek 0xae02000 64` and the same at `0xae02200`, `…2400`, `…2600`, `…2800` | each CTL: LAYER per LM, TOP (INTF + cmd bit), FLUSH, START, EXT layers, PREPARE (+0xd0): **which CTL drives INTF_1 and which pipe/LM it stages** | SAFE | yes |
| L1 | `peek 0xae45000 72` (LM_0); then LM_1 `0xae46000`, LM_2 `0xae47000`, LM_5 `0xae4a000` if a CTL stages them | OUT_SIZE, border, blend ops per stage | SAFE | yes |
| S1 | `peek 0xae25000 32`, `0xae27000 32`, `0xae29000 32`, `0xae05000 32`, `0xae07000 32` | each pipe's sizes, **SRC0_ADDR** (= `0x9c000000`, or an IOVA if ABL translates), stride, format, unpack, op mode, QoS | SAFE | yes |
| P1 | `peek 0xae71000 13` (twice, a second apart); PP_1…3 at `0xae71800`, `0xae72000`, `0xae72800` | tear check on?, vsync_count (gives vtotal × fps), external TE bit, rd_ptr line, **AUTOREFRESH_CONFIG**, frame counter moving? | SAFE | yes |
| I1 | `peek 0xae6b800 2`; `peek 0xae6b890 1`; `peek 0xae6b8a8 3`; `peek 0xae6b9c0 3` | INTF_1 timing engine (expect off in command mode), config, panel format, frame/line counts, INTF interrupt regs | SAFE | yes |
| D1 | `peek 0xae55000 1`; `peek 0xae56700 1`; `peek 0xae567c0 1` | DSPP_0 in the path? PCC/GC on? | SAFE | yes |
| V1 | `peek 0xaeb0000 1`; `peek 0xaeb0190 2`; `peek 0xaeb0200 2` | VBIF version; XIN_PND_ERR/XIN_SRC_ERR (bus or SMMU errors per client); halt control | SAFE while fetching (AXI clock on), RISKY after any display clock change | **no** |
| K1 | `peek 0xaf02004 12`; `peek 0xaf02038 1`; `peek 0xaf03000 1`; `peek 0xaf04004 2` | dispcc branches (pclk0, mdp, rot, mdp_lut, vsync, byte0, byte0_intf, esc0), MDSS GDSC, AHB/AXI: bit 31 = clock off | SAFE | **no** |
| K2 | `peek 0xaf02088 2`, `0xaf020b8 2`, `0xaf02058 2`, `0xaf020d0 2`, `0xaf02108 2` | RCG CMD/CFG for mdp, vsync, pclk0, byte0, esc0: source and divider ABL chose | SAFE | **no** |
| K3 | `peek 0x10b00c 1`; `peek 0x10b024 1` | GCC_DISP_AHB, GCC_DISP_AXI branches | SAFE | yes (the video GCC page) |
| X1 | `peek 0xae94008 1`, `peek 0xae94110 1` (as B0) | DSI still streaming, CMD_MDP_DONE | SAFE | yes |

Not on the list:
- **S2CR (`0x15000c00…`)**: never peeked (B0 hang).
- The display RSC (`sde_rscc`, `0x0af20000`): a separate power domain, nothing needs it.
- DSC: not in our path.

**Contradiction to settle:** B0's hang was a monitor peek of S2CR **index 0**. The kernel reads S2CR for **every
valid SMR** on every IPA or Venus attach (`qcom_smmu.cpp` `FreeBank` and `Route`), and the monitor's `smmu all`
(`qcom_telmon.cpp`) prints it. The display's SMR 5 is valid, so S2CR[5] (`0x15000c14`) has been read on every boot
that started IPA, and by `smmu all` on 2026-12-09, without a hang. That log line (SMR 5 → S2CR type and context bank,
that bank's CBAR, SCTLR, TTBR0, TCR) answers question 5 below in one step. Whether to run `smmu all` again is the
owner's call.

### Phone reads (2026-12-16)

The same RAM boot; logs `private/gpu-w0/dp0-reads*.log`. Nothing hung; the VBIF shows no errors.

| Block | Values | Meaning |
|---|---|---|
| MDSS / DPU revision | `40010000` | DPU 4.1, as the catalog says |
| DPU interrupts | EN `0`; status `00101100` | ABL enables none; PP0 done (8), PP0 rd_ptr (12) and bit 20 sit pending |
| VSYNC_SEL `0xae01414` | `0` | PP0 takes TE source 0 |
| CTL_0 | LAYER(LM_0) `01000005`, TOP `00020020` | **CTL_0 → INTF_1, command mode**; one pipe on LM_0, the border colour out; CTL_1–4 idle |
| LM_0 | OUT_SIZE `08700438`; stages `BLEND_OP 0x400`, `CONST_ALPHA 0x00ff0000` | 1080×2160 |
| **VIG0** `0xae05000` | SRC_SIZE `08700438`, **SRC0_ADDR `9c000000`**, stride `10e0`, format `000237ff`, unpack `03020001`, op mode `80000000` | **the splash pipe is VIG0, with a physical address**; VIG1 and DMA0–2 are unprogrammed (QoS defaults only) |
| PP_0 `0xae71000` | TE `1`, SYNC_CONFIG `00180094`, height `0870`, line counter `0896` → `0a28`, **AUTOREFRESH `80000001`** | tear check on; 148 vsync ticks a line at 19.2 MHz = 60 Hz (vtotal ≈ 2162); **autorefresh every frame** |
| INTF_1 | timing engine off, `0x890 = 00002100` | command mode, as expected |
| DSPP_0 | `0` | not in the path |
| VBIF | version `10000000`, XIN errors `0` | no bus or SMMU errors |
| dispcc | MDSS GDSC `f8222000` (on); branches pclk0, mdp, vsync, byte0, esc0 on | ABL's clocks: keep |
| DSI0 | STATUS0 `5`, INTR_CTRL `500` | still streaming (as B0) |

**The display SMMU** (`smmu all`, apps SMMU): SMR 5 (`0x880` mask 8) and SMR 6 (`0xc80` mask 8) → S2CR type 0,
**context bank 3**: CBAR `00010003`, SCTLR `3b35e110` (**M = 0**: no translation), TTBR0 and TCR hold junk. So ABL's
display context passes physical addresses through, which explains the physical SRC0_ADDR. The B1 packet at
`0x9c8f0000` failing is then not an SMMU limit. **DP1's first test is direct:** point VIG0 (or DMA0) at a new
buffer outside the splash and kick; if it shows, no SMMU work is needed for scanout.

### 5. The display SMMU

**What we know:**
- The apps SMMU is an MMU-500 under the hypervisor: SMR/S2CR accesses are trapped and emulated. Only **exact** SMRs
  we write are routed (a masked one was ignored: C5b). Unmatched streams fault (sCR0.USFCFG = 1).
- ABL's display SMR: index 5 = `0x80080880` (stream 0x880, mask 0x8: covers 0x880 and 0x888). Unknown: S2CR[5],
  and whether anything covers 0xc80 (the DTB's second display stream; MDSS votes two memory paths, `mdp0-mem` and
  `mdp1-mem`).
- B1: the DSI command DMA read `0x9a027000` (ABL's own packet page) but not `0x9c8f0000`. The splash pixels end at
  `0x9c8e6000`. **Likely ABL maps exactly the splash buffer and its packet page** (a translating context, or a
  hypervisor stage-2 window), not the whole 36 MB region. The DMA "completed with no effect": a fault there ended
  the read, it didn't stall the bus.

**What Linux does** (`arm-smmu-qcom.c`, `arm-smmu.c`):
- `qcom,sdm670-smmu-500` matches the generic `qcom,smmu-500` entry: no display ACTLR (the ACTLR client list has no
  sdm670), reset = the plain MMU-500 reset (no SCM wait-for-safe call; that is sdm845-only).
- **Handoff:** at probe it keeps every valid SMR it finds (id and mask as found) and marks its S2CR "bypass", so
  ABL's streams keep flowing. It never reads those S2CRs.
- **Bypass quirk:** it writes BYPASS to the **last** S2CR and reads it back. If the firmware turned it into FAULT,
  it reserves the last context bank as a fake bypass: CBAR = stage 1 translate + stage 2 bypass, **SCTLR = 0**
  (MMU off = no translation), and routes every "bypass" stream there as TRANS → that bank.
- At reset it rewrites every SMR and S2CR (writes only).
- `qcom,sdm670-mdss` gets an **identity** default domain: Linux never translates display traffic on this SoC.

**DP1 proposal:**

(a) Our own context for the display streams, Linux's way. No S2CR read; each step on a RAM boot; stop at the first
surprise.
1. **Look, don't touch:** read list S1 (is SRC0_ADDR `0x9c000000` or an IOVA?) and, if the owner agrees, the
   `smmu all` line for SMR 5.
2. **Map without the SMMU:** a DCS packet (brightness, as B1) from the splash's last page `0x9c8e5000` (inside the
   pixels: one row of noise at the bottom), then from `0x9c8e7000` (just past). The first works and the second
   doesn't → the exact-window theory holds.
3. **A bypass bank:** take a free bank (`FreeBank`, as IPA and Venus do; proven safe) and program it as Linux's fake
   bypass (CBAR S1-trans/S2-bypass, SCTLR 0). Or reuse the existing identity bank (IPA's, 1 GB blocks), which gives
   the same result through a table.
4. **Route SMR 5 there:** write S2CR[5] (`0x15000c14`) = type 0 (TRANS) | bank, without reading it first, then
   TLBIALLNSNH + sync. Keep SMR 5 as it is (a new exact SMR for 0x880 would overlap it: `Route` refuses).
   - If the hypervisor ignores the write: nothing changes (safe).
   - If it takes it: the splash keeps showing (identity = the same addresses).
   - Proof: B1's `0x9c8f0000` packet now works.
5. **0xc80:** if no SMR covers it, add an exact SMR for 0xc80 (and 0x888/0xc88 if needed) to the same bank.
6. **Then the DPU:** point the active pipe's SRC0_ADDR at a RAM buffer outside the splash, flush, kick.

What could hang or break:
- Step 4 routes live scanout. A wrong bank makes the DPU fault: underrun colour or a frozen frame (the panel keeps
  its last image in command mode), not a CPU hang. We can't restore ABL's S2CR without having read it: a reboot
  recovers.
- A bank set to stall on faults (SCTLR.CFCFG = 1) would stall the DPU's AXI port. Program ours to terminate
  (CFCFG 0), as `Program()` does.
- An S2CR read of an index that hangs (index 0 did). Step 4 only writes.

(b) Fallback: a swapchain inside the 36 MB carve-out `0x9c000000`–`0x9e400000`.
- Four 1080×2160×4 buffers fit: `0x9c000000`, `0x9c8e6000`, `0x9d1cc000`, `0x9dab2000`. They end at `0x9e398000`,
  below the lastlog ring at `0x9e3e0000`.
- Needs: the I/O table and the MMU's NC block to cover them (today the I/O table maps `0x900000`); the DPU reaching
  past `0x9c8e6000`. Step 2 above says whether it can. If ABL's window is just the splash, (b) has only one buffer.
- With one buffer: autorefresh off, CPU draws between pp_done and the next kick. No tearing, but ~30 fps at best
  (a ~15 ms transfer + the 4 ms copy miss the next TE).

### 6. Clocks and power ABL leaves on

All of these must stay on; our kernel touches none of them today. DP0 read list K1–K3 says which are on and at
what rate.

| Clock / domain | Register | Role |
|---|---|---|
| MDSS GDSC (`mdss_gdsc`) | dispcc +0x3000 | power for MDSS, DPU, DSI |
| `disp_cc_mdss_ahb_clk`, `axi_clk` | +0x4004, +0x4008 | register access; the DPU's memory port |
| `gcc_disp_ahb_clk`, `gcc_disp_axi_clk` | GCC `0x10b00c`, `0x10b024` | the GCC side of the same |
| `disp_cc_mdss_mdp_clk` (+ `mdp_lut`) | +0x200c (+0x201c), RCG +0x2088 | DPU core; Linux's OPPs 19.2/171/358/430 MHz |
| **`disp_cc_mdss_vsync_clk`** | +0x2024, RCG +0x20b8 | **19.2 MHz**: the tear check's line counter |
| `byte0`, `byte0_intf`, `pclk0`, `esc0` | +0x2028, +0x202c, +0x2004, +0x2038 | DSI0, fed by the DSI0 PHY PLL |
| RPMh: MMCX level, `mdp0/mdp1-mem` bandwidth | ABL's votes | the mdp clock's voltage; fetch bandwidth |

- **The vsync clock's role:** PP_SYNC_CONFIG_VSYNC's count is vsync-clock ticks per panel line (19.2 MHz ÷ (vtotal
  × fps)). The PP counts lines with it, re-synchronised at every TE edge (external TE, bit 20). The counter makes the
  rd_ptr interrupt and holds a kicked frame behind the panel's read pointer. Without it: no rd_ptr interrupt, and
  kicks wait on a TE that never comes (Linux's pp_done timeout path).
- Command mode needs no pixel clock between frames, but ABL's autorefresh keeps the whole path busy: about 560 MB/s
  of DDR reads (1080 × 2160 × 4 × 60) even when nothing changes.

### 7. Open questions and risks

Open (each closes with a read-list item):
- Which CTL, pipe and LM ABL uses (C1, S1, L1), and **whether autorefresh is on** (P1). The design assumes it.
- Is TE (tear check + external TE) set up (P1), or does ABL's autorefresh tear?
- vtotal and fps: from vsync_count (P1) and the RCGs (K2).
- **SRC0_ADDR:** a physical address, or an IOVA (S1)? The SMMU plan depends on it.
- **S2CR[5]:** bypass, or a translating bank? 0xc80: covered at all (`smmu all`)?
- Does an armed CTL_FLUSH latch under autorefresh without CTL_START? Not in Linux; test in DP1.

Risks:
- **Turning autorefresh off breaks every direct-to-screen writer.** The 2010 wserv/scdv stack, legacy apps and the
  kernel console draw into the framebuffer with no update call. Keep autorefresh as the default mode; kick per frame
  only for clients that flip (neoui), or kick on a timer for the rest.
- **Page flipping breaks the display HAL contract.** It promises one fixed `iVideoAddress`. Flips need a new
  interface (smooth-ui S5). The kernel console could get its own overlay pipe instead of drawing into the UI's buffer.
- **The hypervisor:** a refused S2CR write is harmless; an accepted wrong one blanks the display until reboot.
  `smmu all` already showed that reading valid S2CRs is safe, but the B0 rule stands until the owner lifts it.
- **Bandwidth and power votes:** an RPMh vote we send on a shared BCM replaces the AP's whole vote (C5b: a data
  abort). Voting MM/memory BCMs, or the coming suspend work (H3), could starve or power off the DPU (underruns,
  black screen).
- **Cache coherency:** the DPU doesn't snoop. Cacheable back buffers need a clean before every kick.
- **The stage-2 window:** if the hypervisor, not ABL's bank, limits the display to the splash, (a) can't widen it
  and (b) has one buffer. Step 2 tells which.

## DP3 facts: planes

Read, not copied, from Linux master `dpu1/` (`dpu_hw_ctl.c`, `dpu_hw_lm.c`, `dpu_hw_sspp.{c,h}`, `dpu_hw_mdss.h`,
`dpu_crtc.c`, `dpu_plane.c`, catalog `dpu_4_1_sdm670.h`), 2026-12-17. Code: kernel `qcom_dpu.cpp`
(`NeoDisplayHw_Commit`), `d_display.cpp` (the CPU composer, `dpu planetest`).

**The pipes on LM_0** (CTL_0; a stage field holds stage + 1, 1 = the base, 0 = not staged):

| Pipe | SSPP base | xin | Stage field | 4th stage bit (stage ≥ 7) | Flush bit |
|---|---|---|---|---|---|
| VIG0 | `0ae05000` | 0 | CTL_LAYER(LM_0) `+0x00` bits 0–2 | CTL_LAYER_EXT `+0x40` bit 0 | 0 |
| VIG1 | `0ae07000` | 4 | bits 3–5 | EXT bit 2 | 1 |
| DMA0 | `0ae25000` | 1 | bits 18–20 | EXT bit 16 | 11 |
| DMA1 | `0ae27000` | 5 | bits 21–23 | EXT bit 18 | 12 |
| DMA2 | `0ae29000` | 9 | **CTL_LAYER_EXT2 `+0x70` bits 0–3** (4-bit field) | — | 24 |

- CTL_LAYER bit 24 BORDER_OUT: Linux always sets it; the base under stage 1 is LM_BORDER_COLOR (0 = black).
  CTL_LAYER_EXT3 `+0xa0` holds the smart-DMA second rectangles (cleared). Flush LM_0 = bit 6, the CTL = bit 17.
- Linux puts a plane at stage `1 + normalized zpos` (bottom plane: stage 1, field value 2); two pipes may share a
  stage only with source split (left/right halves). ABL's VIG0 sits at stage 4 (field 5).
- **LM_0 blend registers** per stage 1…11 at `0x20, 0x38, 0x50, 0x68, 0x80, 0x98, 0xb0, 0xc8, 0xe0, 0xf8, 0x110`:
  BLENDn_OP, then BLENDn_CONST_ALPHA (`fg << 16 | bg`, 8 bits each on DPU 4.x). Linux's ops (`dpu_crtc.c`):

| Plane | BLEND_OP | CONST fg / bg |
|---|---|---|
| Opaque format (XRGB), plane alpha a | `0x100` (FG const, BG const) | a / 255 − a |
| ARGB coverage, a = 255 | `0x602` (FG pixel, BG = FG pixel inverted) | 255 / 0 |
| ARGB coverage, a < 255 | `0x1a1a` (+ FG mod, FG inv-mod, BG mod, BG inv-mod) | a / a |
| ARGB premultiplied, a = 255 | `0x600` (FG const, BG = FG pixel inverted) | 255 / 0 |
| ARGB premultiplied, a < 255 | `0x1a00` (+ BG mod, BG inv-mod) | a / a |

- LM_OP_MODE's low bits (which stages' alpha goes out) are left as ABL set them: the panel doesn't take alpha.
- **SSPP rectangles (no scaling):** SRC_XY `+0x08` = crop origin `y << 16 | x` inside the buffer at SRC0_ADDR (the
  buffer's first pixel, not the crop's); SRC_SIZE `+0x00` = crop size; OUT_SIZE `+0x0c` = the same; OUT_XY `+0x10`
  = position inside the LM. With SRC_OP_MODE bit 31 (pixel-extension override, Linux always) the pixel-extension
  registers must say "none": C0 `+0x100/104/108`, C1C2 `+0x110/114/118`, C3 `+0x120/124/128` = LR 0, TB 0, REQ_PIXELS
  = the crop's `h << 16 | w`. MULTIRECT_OPMODE `+0x170` = 0 (one rectangle). DMA pipes have no scaler; VIG pipes have
  QSEED3 at `+0xa00` (OP_MODE `+0xa04`, bit 0 enable).
- Formats: SRC_FORMAT ARGB8888 `0x000237ff` (bit 8 = use the alpha), XRGB8888 `0x000236ff`, UNPACK `0x03020001`.
- **VIG pipes' 10-bit CSC** op mode at `+0x1a00`: bit 0 enable, bit 1 source data is YUV (`dpu_hw_sspp.c`); Linux
  writes both bits for YUV formats and clears both for RGB. ABL leaves VIG0 at `0x2` (Pixel, 2026-12-17), and its
  coefficients are BT.601 limited-range YUV→RGB. With `0x2` the Pixel's VIG0 output of RGB differs from DMA2's for
  every colour but white (a full red and a full black screen gave the same LM_0 MISR), so DP3's commits write 0 there
  and restore ABL's value with the rest.
- The display has **no writeback** on DPU 4.1 and INTF_1's MISR reads 0 in command mode (DP1). The check is LM_0's
  MISR: two pictures are equal when the CRCs are.

**What DP3 does** (kernel `dp3`): `NeoDisplayHw_Commit(planes, n)` puts up to 4 planes, bottom first, on VIG0, DMA2,
DMA1, DMA0 at stages 1–4 (pipe order ≠ stage order, so the test shows the stage fields set z). It writes the SSPP,
LM and CTL registers, then one CTL_FLUSH (`0x01021841`: the 4 pipes, LM_0, the CTL), which the next autorefresh
frame latches, as a flip. `Commit(NULL, 0)` writes ABL's saved CTL_0, LM_0 and VIG0 registers back. Limits:
VIG0 must show a full-screen crop 1:1 (its QSEED3 stays as ABL set it); VIG1 is unused. QEMU `virt` composes the
list with the CPU into ramfb (`NeoDisplay_Compose`, DRM's blend rules). The uAPI (`neo_display.h`) keeps one plane:
the plane list reaches the user side with DP4.

**The exit check, `dpu planetest`:** four buffers with position-coded patterns (a grid + per-pixel gradients, so a
wrong crop or position changes the picture): a full-screen background (VIG0), a cropped opaque card (DMA2), an ARGB
checker with alpha 0/255 holes, cropped on both sides (DMA1, coverage), a cropped card on top (DMA0); planes 1–3
overlap. Then:
1. The **exact tier**: commit the 4 planes, read LM_0's MISR; compose the same picture with the CPU, commit it as
   one VIG0 plane, read the MISR. With alpha only 0 or 255 the result can't depend on rounding: the CRCs must match.
2. **A control:** the same 4 planes with plane 1's crop 1 px off must give another CRC (the check can see a crop
   error).
3. **The blend tier** (information): the top card at plane alpha 0x80; the CPU composes it with four roundings
   (`/255` rounded or truncated, `>>8` with `a + (a >> 7)` truncated or rounded); the line says which matches (or
   −1: none, e.g. if LM_0 blends at 10 bits).
4. `Commit(NULL, 0)`: ABL's splash pipeline back.

Phone recipe (RAM boot of `private/display/dp3/boot.img`, no other display client open: `dpu` shows `channel
closed`): `dpu planetest` (add `kick` to commit the command-mode way if the autorefresh latch times out; a number
holds each picture that many seconds; `dpu planetest steps` is the diagnosis: 14 commits, each against its own CPU
picture: the planes added one at a time, one opaque card on each DMA pipe, the card as ARGB, cropped, at an odd
position, the 4 planes with the pipes in z order, with LM_OP_MODE's low bits 0, with the checker as XRGB). Pass: the last line reads `dpu planetest: PASS (exact tier matches, control
ok; 0); boot framebuffer back: 0`.

**What DP4 does** (kernel, neoui and docs branches `dp4`):
- **uAPI:** `ENeoDisplayCommit` (op 7, `KNeoDisplayCapPlanes`): `TNeoDisplayCommit { iCount, iSerial, iPlanes[4] }`,
  each `TNeoDisplayPlane { iBuffer, iFormat, iSrc, iX, iY, iAlpha, iFlags, iClean }`. Plane 0 is full screen; the
  others go on DMA2, DMA1, DMA0 (VIG1 stays free for video). `iClean` is what the CPU wrote into that buffer since it
  was last shown: the driver cleans it from the caches, as a PRESENT's damage. One present or commit in flight; a
  PRESENT after a stack shows its buffer alone again. 8 buffers per channel (the shell's 2 + imported app buffers).
- **DP4a, the shell:** SYSSTART opens `d_display` (`scanout.rs`), draws into 2 cached display buffers and presents
  the damage at the next loop turn after waiting for the last present (vsync pacing; the perf line's `display
  wait`). A fade (home ↔ menu, the shade) renders the new screen once into the back buffer and commits a stack per
  vsync: the old screen, then the new one in pieces at the fade's alpha with the body lifted. A home page slide is
  two planes moving. Without `d_display`, or when a call fails, the boot frame buffer and the CPU path come back.
  The perf line counts `layer frames … (N on planes)`. The Back-edge peek scales a card: still CPU (DMA pipes don't
  scale).
- **DP4b, apps:** protocol 1.26. The front app's display buffer is a plane over the shell's while nothing of the
  shell's covers it (`neoui: app buffer on a plane (no copy)` / `app plane off`).

## DP5 facts: the video plane

Built 2026-12-18 (kernel `dp5`, neoui `dp5`, files `dp5`), first on frames from Files' software decoder (owner,
2026-12-18); Venus's linear NV12 (VN5) plugs in at Files' `plane::fill_nv12`. Not yet run on the Pixel.

- **The pipe:** VIG1 (`0x0ae07000`, CTL flush bit 1, CTL_LAYER bits 3–5, VBIF xin 4) carries the one video plane
  of a stack; plane 0 stays on VIG0, the other planes on DMA0–2.
- **NV12 fetch:** SRC_FORMAT `0x0192923f` (2 planes, chroma 4:2:0, 8 bits), UNPACK `0x0201`, SRC0 = Y, SRC1 = Cb Cr,
  YSTRIDE0 = Y stride | UV stride << 16. The pixel extension (REQ_PIXELS) is the crop's size, halved for C1C2.
- **Scaling, QSEED3 v1.3 at +0xa00:** phase step = 2^21 × src / dst (Cb Cr half of it), initial phases 0, preload
  `0x03040304`, sizes at +0xa40/+0xa44/+0xa48; bilinear (Linux's defaults, as facts). The driver allows 1/4 to 20×
  and lines up to 2560 pixels.
- **Colour, 10-bit CSC at +0x1a00:** BT.601 or BT.709 limited range (plane flag), pre-bias −64/−512/−512,
  pre-clamp 64–940 / 64–960, post-clamp 0–1023; the matrix is S4.9.
- **The interface (`neo_display.h`):** `KNeoDisplayCapVideo` (0x40); `KNeoDisplayFormatNv12`; a buffer may have its
  own height (`iHeight`) and be write-combined (`KNeoDisplayBufferWc`: no cache cleaning at commit);
  `TNeoDisplayPlane` gains `iDstWidth`/`iDstHeight`, read when Commit's a2 is the plane's size (64; 0 = DP4's 56).
- **Diagnosis:** the monitor's `dpu pipes` (read-only while the LDD drives) prints the flush, underruns, VBIF errors
  and both VIGs' scaler and CSC registers.
- **Protocol 1.26 `VIDEO_PLANE`** ([protocol.md](../neoui-shell/protocol.md#protocol-126-app-buffers)): the shell
  makes three write-combined buffers per app and shows one over the app while nothing of the shell's is over it.
- **Files:** portrait playback with the controls hidden goes NV12 → the plane (the CPU only copies the planes); a
  refusal (`KErrNotReady`: a toast, the shade, a transition) puts the CPU back for a second. Its 5 s log gains
  `files: video path plane (DP5, NV12 on VIG1): fill … ms, gpu … ms, show … ms`.
- **Pixel run 1 (2026-12-18, boot2):** 720p portrait on the plane 29.5–29.9 fps with 0–3 dropped per 5 s, the
  picture right; 1080p portrait failed (6–14 fps): Files copied each picture three times on the CPU (VENUSD's
  PICTURE into its heap, the Cb Cr split for the software path, then `fill_nv12` into the write-combined buffer,
  whose two-byte Cb Cr stores took 14 ms at 720p).
- **Zero copy (VN5, round 2):** a Venus picture (NeoVideo 1.1 `SHARED`) goes to the plane where Venus wrote it:
  `VIDEO_SHARE` hands its chunk to the shell, which imports it (`ENeoDisplayBufferImport`, NV12, `iHeight` = the CbCr
  offset / stride: 1088 at 1080p) and shows the crop; no kernel change. The picture goes back to VENUSD (`RELEASE`)
  once the shell's `Released` comes (the next picture on screen). Files holds at most 6 Venus pictures (VENUSD has
  about 7 at 720p, 9 at 1080p) so a DECODE never waits on its own RELEASE. The copy stays for the software decoders
  and a VENUSD 1.0, with whole-row stores into the write-combined buffer. The 5 s line gains `zero copy N of M`.
- **Pixel run 3 (2026-12-18, boot3):** GX9's import works (`gpu 3-11 ms`, no `GPU failed`), but no picture was
  zero copy: VENUSD allocated exactly the firmware's minimum of pictures, Files held 3 in the pre-roll and the
  DECODE waited for ever; Files' 2 s watchdog started a second decoder thread, and the old one, failed over to
  software once VENUSD gave Venus to the new session, kept feeding the queue. Fixed by VENUSD from neohw gl6 (6
  pictures beyond the minimum), a replaced worker stopping at its next turn, and 10 s of patience before a clip's
  first picture. `plane refused (-18)` after `video plane off` was the volume overlay: the expected transient.
- **Pixel run 4 (2026-12-18, boot4):** 720p portrait zero copy 151 of 151 at 29.9–30.0 fps, 0 dropped. Landscape
  showed no `path` line, but the GPU path most likely ran: the shell logged `video plane off` at the pause (only a
  shown video picture turns it on), and `convert 12 ms (own 3)` is the GPU path's shape (the CPU's landscape path
  is `own` ≈ `convert`); the debug output lost lines there (one cut mid-line), `video plane on` and the set's lines
  among them. Its 3 ms of CPU were the import and unmap of Venus's chunk per picture: the GPU now keeps each chunk
  imported until its session closes. 1080p portrait was zero copy for only about two thirds of the pictures: the
  likely cause is the shell holding all three video buffers (one on screen, one asked for, one until the next frame),
  when Files drew the picture on the CPU; the picture now waits up to 100 ms for a buffer. Boot5's lines carry the
  path in the fps line (`raw Plane`, `raw Gpu`), a `files: video path now …` line with the reason at each change,
  and `copied: cpu path N, no free buffer N, not shared N` per window.
- **Pixel run 5 (2026-12-18, boot5):** 720p portrait zero copy 150 of 150, 0 dropped; 1080p landscape on the GPU path
  zero copy 147 of 147 at 29.3 fps with `own 0`, but `gpu 22 ms` a picture (the GPU at 180 MHz, DCVS off), and the
  window of the switch dropped 41 pictures: the shell's 3 × 8 MB XRGB set stalled the UI thread 413 ms and the GPU's
  setup came with the first picture. Turning to landscape now makes the set and the GPU ready (files `6ae730b`).
  Left: the convert and the turn are two passes through an 8 MB upright buffer; one fused shader would halve the
  GPU's memory traffic (neogpu).
- **Pixel run 6 (2026-12-18, boot6):** steady state passes with DCVS on: portrait 720p and 1080p on the plane 29.9–30.0
  fps, 0 dropped, all zero copy; landscape on the GPU 29.9–30.1 fps, 0 dropped, all zero copy, `own 0`, `gpu` 16–19
  ms. The start still dropped 45–48 pictures: the set made at the turn failed (`-4`): the channel holds 8 buffers
  (the shell's 2, the app's 3) and the clip's last NV12 set waited for a later frame to be freed. The shell now frees
  a set off screen at once (neoui `0c3f8e1`), and Files makes the GPU's set ready whenever landscape waits on the CPU
  (the controls, a pause, the end), trying again a second after a refusal (files `437b639`).
- **Pixel run 7 (2026-12-18, boot7):** the turn's warm-up works, but the controls forced the CPU path (~14 fps under
  them: Slint drew the picture under the controls, which the video plane would hide), and a clip's end left the view
  black (a picture not yet due when the clock stopped; files `b8604cd`). The owner chose an **overlay**: the shell
  copies the front app's pixels in the video's rectangle into two write-combined buffers (only where the app's damage
  touches it) and commits them as an ARGB plane over the video plane, black see-through (neoui `c7e356e`; kernel
  `69ed964c`: 12 buffers a channel, for the shell's 2, an app's 3, a video set's 3 and the overlay's 2). Files keeps
  the plane or the GPU while the controls show; the CPU draws only when paused, after a refusal and on GPU failure
  (files `522faf0`).
- **Pixel run 8 (2026-12-18, boot10):** portrait passes with the overlay (29.7 fps, 0 dropped, a tap mid-window,
  zero copy 149 of 149) and a clip's end keeps its picture under the controls. Landscape regressed: 20.5 and 18.9 fps
  (34 and 55 dropped), `gpu` 16–20 ms, `present` 3–4 ms: the overlay was a fourth full-screen plane (1080×1920) all
  the time, and a fill waited on the UI thread for its buffer to leave the screen (Files' VIDEO_SHOW waited with it).
  The shell now counts the app's opaque pixels per row and commits only bands of such rows as planes (none while the
  controls hide), and puts a fill off to a later frame instead of waiting (neoui `f0ff1b6`).
- **Pixel run 9 (2026-12-18, boot11):** landscape still dropped (22.1 and 20.3 fps, 37 and 48 dropped): turned, the
  controls cross every panel row (the header and the bottom bar are strips down the panel's edges), so the row bands
  were one 1080×1920 band, and a redraw's damage at two edges made one bounding box: 46 fills of 2 MP in 5 s, 899 ms
  of the UI thread. The overlay now works in 32-pixel tiles: a redraw recounts and copies only its tiles (see-through
  tiles into clear ones not at all), the planes are rectangles around the opaque tiles' groups (the cheapest merged
  down to the planes left), and its screen-sized buffers stay 10 s after the video plane goes, so a turn makes none
  (neoui `4b38cde`).
- **Pixel run 10 (2026-12-18, boot12):** the rectangles were right (`[(32,0,608,1920), (928,0,1056,1920)]`), but filling
  them cost 1–2 s of every 5 on the UI thread (2–14 Mpx at 2–8 px/µs: the CPU reading the app's uncached display
  buffer), and landscape dropped 16–56 pictures a window. **Redone the Android way (the owner's decision), as
  SurfaceView under its window:** the app's own buffer, already scanned out on its plane, goes *over* the video plane
  as premultiplied ARGB8888 (protocol 1.27 `VIDEO_APP_OVER`); Files' window is see-through while the plane shows,
  so only the controls (with their translucent backgrounds) are drawn over the picture. Nothing is copied, read or
  keyed; the overlay buffers, tiles and bands are gone (neoui `f0aa51c`, files `dp5`). The 12-buffer cap stays: a
  turn makes the GPU's set while the last set may still be on screen (2 + 3 + 3 + 3).
- **Pixel run 13 (2026-12-18, boot13):** portrait passes (29.7 fps, 0 dropped, zero copy 149/149, the controls'
  translucent rounds over the moving picture). Landscape with the controls up on the GPU path showed a white field
  under them, and its tap window dropped 5 of ~150. Slint turned through neoapp's writer leaves the view see-through
  (files' `see_through` test), so the white was either the app's buffer or the GPU's video set: a probe logged both
  (neoui `8c051bb`).
- **Pixel run 14 (2026-12-18, boot14):** the white field didn't come back in the same sequence (the probe read
  `app 00000000` over the picture every time, controls up or hidden); likely a one-off of the first GPU import of
  pictures the display had imported. Deferring a plane-only flush while the last commit was in flight (instead of
  waiting) starved landscape's GPU path (7.1 and 13.5 fps, 58 and 81 dropped): reverted with the probe (neoui
  `f3a358f`, the sources of `f0aa51c`). boot13's 3–5 drops in a landscape tap window stay open.
- **Open:** VIG1's clock and QoS stay as ABL left them; the colour and scaler setup is unverified on the panel.

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| DP0 | Facts: the SDM670 DPU catalog, ABL's live pipeline (SSPP, LM, CTL, PP, INTF, autorefresh, source address), the MDSS interrupts, the TE source, the display SMMU path (without S2CR reads) | done | 2026-12-16 | VIG0 → LM_0 → CTL_0 → PP_0 → INTF_1, autorefresh on, physical 0x9c000000; display SMMU bank 3 has M=0 (pass-through) |
| DP1 | Buffers the DPU can read: our own context bank for streams 0x880/0xc80 (the splash identity-mapped first); fallback: a swapchain in the splash carve-out | done | 2026-12-16 | no SMMU work needed (bank 3 M=0): any RAM scans out; a flip latches under autorefresh in 1 frame; fliptest 120/120, MISR CRCs (kernel#66) |
| DP2 | Vsync and a swapchain: the frame interrupt, flips under autorefresh, the `d_display` LDD, the `virt` PDD, `e32::display`; neoui paces on vsync | done | 2026-12-17 | Pixel: NEODISP1 9/9, vsync 16.70 ms (0 outliers), presents 120/120 at 15.6 ms; frame IRQ = pp_done (kernel#68, e32-rs#24); neoui paces on vsync since DP4 (neoui#87, #88) |
| DP3 | Planes: several SSPPs, alpha, z, crop, position | done | 2026-12-17 | Pixel: 4 planes (VIG0 + DMA0–2: z, crop, position, alpha) latch under autorefresh, no underruns; the owner's photos of the hardware and CPU pictures match. LM_0's MISR differs across pipe types (bits not on the panel): an exact check needs an INTF/DSI MISR or writeback (kernel#70) |
| DP4 | The neoui compositor on planes and protocol 1.26 (zero-copy app buffers, PRESENT/RELEASED) | done | 2026-12-17 | Pixel (kernel#72 #73, neoui#87 #88): fades, home slides and the shade as plane stacks, 0 render frames during them; with the commit queue armed from pp_done (the latch is at rd_ptr, ~3 ms later) 13 scripted transition windows had **0 missed vsyncs**, build+commit avg 0.1–0.6 ms; protocol 1.26 apps (Settings) scanned out with no copy; the owner saw no glitches. Left: the back-edge peek is still drawn by the CPU (GX8) |
| DP5 | A video plane: VIG NV12 scaling and colour conversion; Files full screen (software decoder first, Venus after VN5) | done | 2026-12-18 | Pixel boot15 (kernel#76, neoui#94, files#25): Venus NV12 straight onto VIG1 (zero copy, the DPU scales and converts); portrait gate720 29.7 fps, 0 dropped, also with the controls up; h264-1080 29.9 fps, 0 dropped (boot6); the controls drawn by Files with alpha on its own plane above the video (protocol 1.27 `VIDEO_APP_OVER`); the clip end keeps its last picture. Landscape goes through the GPU: GX9 |
<!-- /stages -->

## Risks

- **The display SMMU (DP1):** taking streams 0x880/0xc80 over is the riskiest step, because reading S2CR hangs the
  phone. The fallback keeps every scanout buffer inside the splash carve-out, which holds three full screens.
- **Command mode:** each frame is a kick. A missed TE or a wrong kick order freezes the screen, not the phone.
- **Licences:** Linux's `dpu1` is GPL-2.0, read for facts only.
