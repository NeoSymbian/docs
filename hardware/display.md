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
  - **Protocol 1.26** ([protocol.md](../neoui-shell/protocol.md)): SURFACE with a buffer count and format;
    PRESENT(index, damage) → RELEASED(index) replaces the DAMAGE copy; VIDEO_PLANE (a buffer, a rectangle, a
    transform).
- **Video:** Venus NV12 goes to a VIG pipe, which scales and converts colour. That needs Venus's linear NV12
  ([venus.md](venus.md) VN5).

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| DP0 | Facts: the SDM670 DPU catalog, ABL's live pipeline (SSPP, LM, CTL, PP, INTF, autorefresh, source address), the MDSS interrupts, the TE source, the display SMMU path (without S2CR reads) | active | 2026-12-16 | facts being gathered |
| DP1 | Buffers the DPU can read: our own context bank for streams 0x880/0xc80 (the splash identity-mapped first); fallback: a swapchain in the splash carve-out | open | — | exit: the monitor flips scanout between two new buffers without a glitch |
| DP2 | Vsync and a swapchain: TE/pingpong-done interrupts, a kick per frame, the `d_display` LDD, the `virt` PDD, `e32::display`; neoui paces on vsync | open | — | exit: no tearing in a scroll test; a full-screen copy under 3 ms |
| DP3 | Planes: several SSPPs, alpha, z, crop, position | open | — | exit: a 4-plane commit matches the CPU reference |
| DP4 | The neoui compositor on planes and protocol 1.26 (zero-copy app buffers, PRESENT/RELEASED) | open | — | exit: fades and slides at 60 fps with no render frames; smooth-ui's S2 table ≤ 16.7 ms |
| DP5 | A video plane: VIG NV12 scaling and colour conversion; Files full screen (after VN5) | open | — | exit: 1080p30 from Venus, conversion CPU ≈ 0, ≤ 1 % dropped |
<!-- /stages -->

## Risks

- **The display SMMU (DP1):** taking streams 0x880/0xc80 over is the riskiest step, because reading S2CR hangs the
  phone. The fallback keeps every scanout buffer inside the splash carve-out, which holds three full screens.
- **Command mode:** each frame is a kick. A missed TE or a wrong kick order freezes the screen, not the phone.
- **Licences:** Linux's `dpu1` is GPL-2.0, read for facts only.
