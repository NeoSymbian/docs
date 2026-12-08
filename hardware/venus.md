<!-- SPDX-License-Identifier: Apache-2.0 -->
# Venus: hardware video decode

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-08 · Neighbours: [audio](audio.md), [the browser's media](../apps/browser/wb7-media.md)

Started 2026-12-08 (the owner: "Venus in parallel now", beside the browser's [WB7](../apps/browser/wb7-media.md)).
Software decode (Files' `neo-format-media`) stays the fallback: it reaches 720p H.264, VP9 720p only at
~18 fps, 1080p H.264 at ~23 fps, and has no AV1. Venus decodes H.264, HEVC and VP9 up to 4K. It has no AV1.

## What there is

Nothing drives Venus yet. The DTB (`private/bonito.dtb`) describes:
- a `venus` node (`qcom,sdm845-venus-v2`);
- the firmware `qcom/sdm670/sargo/venus.mbn`.

**What can be reused:**
- `qcom_pas.cpp`: TrustZone PAS loading, streamed segment by segment (the 17 MB ADSP);
- neohw `crates/ext4ro`, which reads `vendor_a/firmware`;
- SCM calls;
- the Rust driver pattern of HWHUB, AUDIOD and WIFID.

**What is missing:**
- VIDEO_CC clocks and GDSCs (there is no clock framework);
- interconnect bandwidth votes (`qcom_rpmh.cpp` can't express ACV);
- an SMMU context for Venus's stream IDs (`qcom_smmu.cpp` has one identity context, for IPA);
- a buffer API with physical addresses and cache maintenance (hardware README D1, "device DMA open");
- the HFI queue protocol;
- linear NV12 output (Venus defaults to UBWC).

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| VN0 | Facts: TrustZone PAS id, `venus.mdt` on `vendor_a`, DTB clocks, GDSCs, SMMU stream IDs, the Linux driver's bring-up order | active | 2026-12-08 | started |
| VN1 | Firmware load through `qcom_pas.cpp` + ext4ro; Venus out of reset | open | — | |
| VN2 | VIDEO_CC clocks and GDSCs; an RPMh bandwidth vote | open | — | |
| VN3 | An SMMU context for Venus | open | — | |
| VN4 | A kernel buffer API (physical pages, cache maintenance) and an HFI queue driver in a new neohw EXE (UID from the 0xE0003xxx block) | open | — | |
| VN5 | H.264 and VP9 decode to linear NV12; 1080p30 on the Pixel | open | — | |
| VN6 | A `VideoDecode` implementation in `neo-format-media`: the browser and Files pick Venus, with software as the fallback | open | — | |
<!-- /stages -->

## Risks

- TrustZone may refuse the PAS id or the SMMU mappings; VN0 checks both first.
- Venus's power and clock order is strict. Linux's `venus` driver (`core.c`, `pm_helpers.c`) is the reference for
  facts only, not for code: it is GPL-2.0.
