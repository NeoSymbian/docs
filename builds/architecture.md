<!-- SPDX-License-Identifier: Apache-2.0 -->
# Neo Builder architecture

Part of [Builds](README.md) · Status: later (after NB1–NB5) · Updated: 2026-12-03

**Later, after NB1–NB5** ([migration](migration.md)): the design for the successor repository. The commands and formats here are proposed interfaces. The [current baseline](current-build.md) describes the working shell and Python implementation.

## Repository and language boundaries

The new repository `NeoSymbian/neo-builder` owns the installable Rust package `neo-builder`, its `neo` executable, and the platform recipes and pins. Keeping them together lets a maintainer test a recipe change with the exact planner and compatibility tools it requires. Projects record the recipe revision independently of their own source version. A newer CLI must recognize the locked recipe format or report the required builder version before executing a build.

```text
neo-builder/
  Cargo.toml       Rust workspace and neo-builder package configuration
  Cargo.lock       dependencies used to build the installed tool
  crates/          command line, planner, executor and release code
  recipes/         NeoSymbian targets, profiles, source pins and artifact lists
  toolchains/      OCI image definitions and host-tool source locks
  compat/          Classic MMP, E32 and ROM adapters, shims and runtime inputs
```

Each kernel checkout owns its board descriptions, kernel source selection, compilation and link rules, and board packaging. A recipe invokes those rules from the selected kernel revision. Each app or component owns its code, Cargo or Classic inputs, target identity and tests. The planner orders their work and records its inputs and products. This also allows the [kernel folder migration](../kernel/architecture.md) to change board paths through a recipe revision without teaching the CLI a path for each handset.

Rust handles project discovery, typed options, plan construction, content identity, subprocess execution, and release verification. Cargo builds Rust components. Existing Python handles Classic metadata, generated resources, E32 conversion and ROM integration while the outputs can be checked against the original pipeline. Shell remains suitable for a short bootstrap or an existing kernel invocation. A port to Rust starts with an independent reader and known fixtures, then replaces a writer after binary-format and guest parity. The first release can ship with the existing cross-compilers and file-format tools.

## From a checkout to an executable plan

| Input or interface | Contract |
|---|---|
| `neo.toml` | A tracked project manifest declares its format version, kind (kernel, OS workspace or component), recipe and supported targets/profiles. Use the nearest manifest walking up from the working directory. `--project DIR` selects the manifest in that directory explicitly. Manifest-relative paths work when the checkout moves. Help and version require no checkout. |
| `neo.lock` | A project lock records the recipe revision, resolved source identities (origin, full commit and logical checkout name) and toolchain image digest. A project release includes the manifest and lock. A verified source archive supplies its own full revision from release metadata, so a kernel archive need not embed its own commit ID in a tracked file. |
| `neo plan --project DIR --board qemu --profile kernel-only` | Read the manifest and lock to list concrete inputs, stage dependencies, commands and expected artifacts. Planning does not fetch or compile. Missing inputs appear with the stage that needs them. `neo explain` traces a selected package, artifact or generated header back to the profile, rule and consumer that selected it. |
| `neo build` | Execute the same resolved plan locally or in CI. A kernel-only build compiles the selected kernel and embedded AArch32 test. The `classic` OS profile adds the pinned Classic user side, its generated headers, resources, E32 components and ROM handoff. An app build adds its declared component inputs to a compatible base. |
| `neo qemu --profile kernel-only` and compatibility commands | Boot the QEMU image recorded for the selected project and profile. Report a missing artifact if that build has not completed. Preserve the old launcher’s fetch, ROM, kernel, nanokernel, run, name, diff and explicit RAM-boot commands through cutover. Fetching, preparing a release and compiling an image each end without operating a connected handset. |
| `neo release` | Prepare from a tag, verify from extracted sources and promote the verified bundle with an explicit publish command. The [release contract](kernel-releases.md) defines source identity, evidence and artifacts. |

For a kernel-only QEMU build, the planner selects the kernel revision, board rules and pinned toolchain. The executor compiles the kernel and its AArch32 test, links the ELF and emits the bootable `Image`. The kernel recipe declares these as separate outputs so the release verifier can retain symbols and run the exact shipped image. The Classic path first produces the user-side binaries and ROM manifest, then hands those to the kernel recipe. An app can use the same handoff with its additional executables. A phone build that needs a private DTB takes an explicit local input, binds it read-only and records its identity for verification. [Kernel packaging](https://github.com/NeoSymbian/kernel/blob/a83641ae/baseport/arm64/tools/build-ekern.sh) · [Hardware input policy](../hardware/README.md)

## Execution, cache and portability

The native command runs on macOS or Linux, including Linux inside WSL2. Initial compilation runs in the pinned Linux/amd64 image that contains both cross-toolchains and the QEMU runner. A fresh-host `neo doctor` checks the selected container runtime, image architecture and ability to execute a tool in that image. A host becomes supported after an image build and guest test using each promised installation route. Deliver versioned, verifiable binaries and an installation from tagged source with `Cargo.lock`. [Toolchain baseline](https://github.com/NeoSymbian/build/blob/fb57917/docker/toolchain/Dockerfile)

- **Source ownership.** Managed fetches live outside user checkouts. A supplied working tree may contain local edits. Record the actual input identity for development and use clean, verifiable inputs for release. Legacy scripts that generate files in their source tree receive a private working copy. Pass host paths as individual subprocess arguments, including paths with spaces.
- **Cache identity.** Hash the recipe and adapter contents, toolchain digest, declared sources (including local changes), target ABI, board, profile, flags and additional file hashes. Cache shared stages by their actual inputs. A private DTB changes the board package identity. Changes confined to an app can reuse the verified Classic base.
- **Fresh, warm and prebuilt builds.** On a miss, run the stage from declared inputs. Resolve a prebuilt base by digest and verify its inventory against the expected stage and inputs. If absent or mismatched, rebuild the base and record that decision. Work in isolated scratch paths and publish completed cache entries atomically so a failed or concurrent job cannot supply partial output.
- **Artifacts and errors.** Give each successful build its own manifest, outputs and logs. Report the resolved paths and hashes for the ELF, image, applicable drive/ROFS images, and test evidence. Build failure returns nonzero and identifies the failing stage and retained log. Release verification requires the manifest and all declared outputs and evidence. The [migration tests](migration.md) compare these results across installation, execution and cache paths.
