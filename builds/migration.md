<!-- SPDX-License-Identifier: Apache-2.0 -->
# Migrating from build to Neo Builder

Part of [Builds](README.md) · Status: plan · Updated: 2026-11-29

Each stage ends with evidence that the next maintainer can rerun. This page owns the builder stages. The kernel roadmap owns kernel qualification and hardware support claims. Keep the exact kernel, recipe and builder revisions with each run so both tracks can use the same results. [Kernel baseline and release criteria](../kernel/modernization.md)

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| BLD0 | Record the existing build | open | 2026-11-29 | Freeze matched inputs, capture cold and warm inventories and enumerate consumers |
| BLD1 | Install neo and build a standalone kernel | open | 2026-11-29 | Boot a QEMU kernel-only image from an extracted source tree on every advertised host |
| BLD2 | Reproduce the full Classic image | open | 2026-11-29 | Match E32 and ROM inventories and run fshell with clean, warm and prebuilt inputs |
| BLD3 | Release kernel source and the QEMU image | open | 2026-11-29 | Rebuild the tagged archive twice, check guest results and verify published artifact identity |
| BLD4 | Migrate downstream projects | open | 2026-11-29 | Pin the builder and recipes in consuming jobs and exercise the cold fallback |
| BLD5 | Archive the original build repo | open | 2026-11-29 | Complete two matched release-candidate cycles, reproduce a named build and rehearse rollback |
<!-- /stages -->

## BLD0 — Freeze the comparison inputs

**Owner:** build maintainer. Start with the [current-build inventory](current-build.md). Record each command, input repo and full revision, resolved toolchain digest, board, profile, effective switches, optional Rust/SIS inputs and existing outputs. The source review used `build fb57917` with `kernel a83641ae`. The cached newer pair `cb958a2` / `563d7a77` includes different board and storage support. Compare like with like.

Build on clean and reused volumes. Retain generated headers, E32 names, hashes and ordinals, final ROM paths, selected kernel objects, ELF, census output, linker diagnostic log, image hashes and serial/test logs. The baseline linker emits no map. Record that gap and add map generation for BLD3. Record the actual differences caused by timestamps and filesystem enumeration. Search workflows, scripts, and operator runbooks for `NeoSymbian/build`, `./neo`, the GHCR image names and volume paths. Record a contact and rollback revision for each consumer. An unavailable tool, host, or original asset is an open item.

## BLD1 — Install the CLI and boot the first image

**Owner:** builder maintainer, after BLD0. Create the Rust project and move just the recipes necessary for the standalone kernel path. Ship a candidate binary and tagged Cargo installation. On each proposed host install each way and check version/help from an empty directory. Build from an extracted kernel tree without Git metadata in a path containing spaces. Verify the recipe resolves its pinned tool image and makes zero Classic source fetches.

Boot the resulting `Image` under QEMU and capture the AArch32 PASS marker. Repeat from another directory with `--project`. Exercise a missing runtime, a bad digest, and an interrupted build. Each failure must identify the failed operation and a retry must produce a complete output. Reusing an old image after a failed build invalidates the result. [Worked example](README.md#planned-developer-workflow)

## BLD2 — Match the full image

**Owner:** build and Classic user-side maintainers, after BLD1. Import the existing Python emitters, compiler shims, host-tool recipes, source aliases and required runtime adapters with licence provenance. Compare identical pins, boards and enabled components. Cover the current commands for fetching, ROM/kernel/nkernsa builds, QEMU, build names and diffs, and explicit RAM boot on the relevant device. Preserve optional payload and ROFS behavior.

For clean, warm and prebuilt runs, compare the **exact set** of E32 binaries, their identities and exports, every ROM destination and its content, and the selected board objects. Include the c-drive image or ROFS partition image when the profile requests it. Compare normalized legacy timestamps only with a recorded field-level explanation. Retain raw hashes. A cache hit using a different kernel, recipe, ABI, component or flag must fail the test. Require the existing fshell session and its transfer checks to complete. Rust rewrites of individual format tools can follow after matching fixtures and guest behavior. [Existing build workflow](https://github.com/NeoSymbian/build/blob/fb57917/.github/workflows/build.yml#L24-L69)

## BLD3 — Prove a release from exported source

**Owner:** kernel release maintainer with builder support, after BLD2. Follow the [release procedure](kernel-releases.md). Run two independent cold builds at different locations and times with the same release epoch. Verify the archive outside Git, compare the public image bytes and retain the test evidence. Inject a changed source archive, missing guest completion, and an ineligible board input. Each case must block promotion. Record exact SHA-256 values for what was published. A product release claiming physical support also needs the kernel roadmap's board-specific evidence. [Kernel acceptance criteria](../kernel/modernization.md#km0-reproducible-baseline-and-trustworthy-gates)

## BLD4 — Switch consumers one at a time

**Owner:** each consuming repo's maintainer, coordinated by the builder maintainer after BLD3. Begin with `e32-rs` (Rust static libraries and Symbian EXEs), then `neoui` (UI image and input tests) and `browser` (P.I.P.S. integration). Apply the BLD0 inventory to remaining CI and operator jobs. Each PR pins the CLI, recipes and base digest and exercises both the cached route and a full build when the cache is absent. Compare the original and replacement job's guest results before switching the required check. Preserve access to named manifests and their diff history.

If a job regresses, revert its builder/recipe change together, select its previous pinned base, and rerun the old check. Capture the failing case as a fixture before retrying the migration. Keep the existing image names/digests available for historical consumers. [Example downstream base and fallback](https://github.com/NeoSymbian/e32-rs/blob/907084b/.github/workflows/virt.yml)

## BLD5 — Retire the original repository

**Owner:** build maintainer and downstream owners, after BLD4. For each of **two distinct release candidates**, run the original and replacement paths on matched kernel and user-side revisions with isolated caches. Keep both manifests, artifact comparisons, guest logs, and the board qualification matrix. Resolve every unexplained difference and re-run the affected candidate. Count the cycle only after independent review of its raw results.

Select an earlier named build, resolve its abbreviated revisions, recover the pinned tools and any permitted local inputs, and rebuild it. Compare with the available historical record and document the limits of that record. Missing inputs or mismatches keep archival open until another verified historical reproduction meets the gate. Rehearse rollback to the prior builder and recipe with a downstream maintainer. When both cycles, historical reproduction and rollback pass, publish migration instructions, preserve tags, release records, licences and required assets, then mark `NeoSymbian/build` read-only. [Historical build record](https://github.com/NeoSymbian/build/blob/fb57917/releases/2026-11-27-yaktusk.txt)
