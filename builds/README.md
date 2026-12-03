<!-- SPDX-License-Identifier: Apache-2.0 -->
# Neo Builder

Part of [the docs](../README.md) · Status: plan · Updated: 2026-12-03

Neo Builder will let a developer install one command, enter a kernel, app or full OS checkout, and build the targets that project declares. CI will run the same command. First the existing `neo` and build repo get CI, reproducible stamps, a `neo rust` step, a pin check and arm64 images ([NB1–NB5](migration.md), owner 2026-12-03). The later destination is `NeoSymbian/neo-builder`, a separate Rust project that will take over the recipes and source pins from `NeoSymbian/build`. Today the working entry point is still `./neo` inside the existing build checkout. [Current quick start](https://github.com/NeoSymbian/build/blob/fb57917/README.md#quick-start)

| Document | Use it for | Status |
|---|---|---|
| [Current build](current-build.md) | Trace the launcher, compiler, ROM contents, pins and downstream jobs before moving code | Source inventory |
| [Architecture](architecture.md) | Implement the installed CLI, project format, recipes, caches and compatibility tools | Design |
| [Kernel releases](kernel-releases.md) | Prepare a tagged source archive, verify a rebuilt image and publish eligible assets | Planned procedure |
| [Migration](migration.md) | Find the owner, next deliverable, acceptance evidence and rollback point for each stage | Plan |

## Installation targets

The native CLI will run on the host. Its compiler and legacy host tools will run in the pinned Linux container. Every row below is a qualification target. Record OS version, CPU architecture, Docker engine and image digest alongside each passing test before advertising support.

| Host | Installation target | Qualification on that host |
|---|---|---|
| macOS | Native binary for the host architecture or Cargo from the builder tag | On Apple Silicon, exercise the Linux amd64 toolchain and guest boot through the local container runtime. Qualify Intel separately before listing it. |
| Linux | Native binary for the qualified architecture or Cargo from the builder tag | Start on x86-64. Build and boot with an empty cache and check host ownership of output files. |
| Windows via WSL2 | Linux binary or Cargo inside the distribution | From a WSL2 shell, verify Docker integration, project paths with spaces, and the same QEMU result. |

## Planned developer workflow

These examples describe the proposed CLI. Once binaries are published, choose the asset for the host, verify its checksum and release attestation, then put the extracted executable on `PATH`. For example, run `install -m 0755 neo "$HOME/.local/bin/neo"` with that directory present and on `PATH`. The source installation equivalent from the verified **builder** tag is `cargo install --locked --git https://github.com/NeoSymbian/neo-builder --tag "$BUILDER_TAG" neo-builder`. Its executable is named `neo`.

```sh
neo --version
neo doctor

# From an extracted kernel release containing neo.toml and neo.lock
neo plan --board qemu --profile kernel-only
neo build --board qemu --profile kernel-only
neo qemu --profile kernel-only

# From a full OS workspace, build the Classic user side into the QEMU image
neo build --board qemu --profile classic
```

The kernel-only build should produce a bootable QEMU `Image` without fetching Classic packages. For that first smoke test require the guest line `[user] PASS: exec gate, EL0 preemption, SWP and LDRD fix-ups`. The full Classic image has a different acceptance test that opens fshell and exercises file transfer. The build report gives the artifact paths and hashes for the selected project, board and profile. [Kernel smoke program](https://github.com/NeoSymbian/kernel/blob/a83641ae/kerneltest/e32test/arm64/a32test.S) · [Classic fshell job](https://github.com/NeoSymbian/build/blob/fb57917/.github/workflows/build.yml#L43-L60)

For a kernel maintainer, the CLI uses the selected **kernel** tag independently of the installed builder version. Prepare locally, use the bundle directory printed by the command for verification, and publish that verified bundle from the kernel release workflow.

```sh
neo release prepare --project ./kernel --tag "$KERNEL_TAG"
neo release verify --bundle "$BUNDLE"
neo release publish --bundle "$BUNDLE"
```

The first public target is kernel source plus a kernel-only QEMU image. Phone builds can take an owner-supplied DTB locally. Each downloadable board image needs redistribution clearance and evidence for that exact board and configuration. [Release procedure](kernel-releases.md)
