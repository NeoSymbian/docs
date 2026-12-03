<!-- SPDX-License-Identifier: Apache-2.0 -->
# Neo EPOC kernel architecture

Part of [Kernel](README.md) · Status: plan · Updated: 2026-11-28

Neo EPOC extends the EKA2 executive and nanokernel. The release target is an AArch64 LP64 kernel hosting
native ELF64 processes alongside unchanged Classic AArch32 E32 binaries. The reference configurations are QEMU
`virt` and the Pixel 3a XL (`bonito`). The shipping port still uses an ILP32 kernel. Board support and release
evidence are tracked separately in the [modernization roadmap](modernization.md) and [hardware register](../hardware/README.md).

## Source tree and ownership

Open the [interactive directory comparison](structure.html) locally in a browser. Its left panel lists all
596 directories tracked at kernel `563d7a77`, plus the root files. The right panel combines proposed component boundaries with retained source directories, root files and
subtrees that have a single destination. Mixed by-file rules stay annotated on the source side until the build
manifest resolves individual inputs. Each source directory has a target, a component split, or a retain-in-place disposition. The most
specific rule applies. An entry marked for retention stays at its source path until a component manifest
identifies its consumers. This includes inherited tools, tests, headers, package definitions and dormant ports.
The snapshot comes from cached build `cb958a2c`. Local build `fb57917a` pins kernel `a83641ae`, which predates
the fajita variant. Record the actual build and kernel pins with every comparison. [Pinned build manifest](https://github.com/NeoSymbian/build/blob/cb958a2c/sources.lock) · [Pinned kernel tree](https://github.com/NeoSymbian/kernel/tree/563d7a77bf298e921421d9deb1a693c71cc6b438)

| Source in the kernel repository | Target | Responsibility |
|---|---|---|
| Portable portions of `kernel/eka/{kernel,nkernsmp,memmodel}` | `kernel/eka/` | Process and thread objects, IPC, scheduling policy, portable VM and locking contracts |
| ARM64 implementations and internal architecture headers | `arch/arm64/{boot,cpu,mmu,compat32}/` | Entry and bootstrap, exceptions, context switch, CPU admission, address translation, Classic execution |
| `baseport/arm64/*_variant`, shared Pixel wiring | `boards/{qemu,bonito,sargo,fajita,pixel3a-common}/` | Board manifest, keymap and wiring, required devices, permitted partitions and startup policy |
| Qualcomm ASSPs and board-local controller implementations | `platform/qcom/{common,sdm670,sdm845}/` and `drivers/` | SoC resource descriptions and quirks. Subsystem drivers implement the controller |
| `virt_assp` and shared controller code | `boards/qemu/` and `drivers/{irqchip,iommu,storage,usb,virtio,serial,input,display,clk,power,remoteproc}/` | QEMU resources, reusable controller behavior, DMA and device lifecycle |
| `kernel/eka/{euser,compsupp}`, `halservices/hal` | `runtime/classic/{euser,compiler-support}/`, `runtime/hal/` | AArch32 DLLs, compiler ABI and user-side HAL. New LP64 startup and executive bindings belong in `runtime/native/` |
| `userlibandfileserver/` | `services/files/`, `services/domain-manager/`, `user/shells/eshell/` | File access and image loading, lifecycle coordination, and Classic command shell |
| `kerneltest/`, baseport tools, `kernelhwsrv_info/` | `kerneltest/{e32test,f32test,e32utils}/`, `tools/`, `kernelhwsrv_info/` | Regression suites, kernel helpers and package metadata. The build entry point remains `build/neo` |

### Breaking up User Library and File Server

Symbian used “User Library and File Server” as a framework *collection*. Its declaration includes EUSER and
compiler support from `kernel/eka/`, the file server, automounter, ESTART and Domain Manager. The adjacent
File Systems collection points back into that same source directory. This explains why directory names alone
cannot identify build inputs or process boundaries. [Original collection manifest](https://github.com/NeoSymbian/kernel/blob/563d7a77/package_definition.xml#L88-L141)

| Current component | New owner | Runtime contract to preserve |
|---|---|---|
| `fileserver/sfsrv` | `services/files/client` | EFSRV.DLL, RFs, RFile and RFile64, SDK headers and ordinal exports |
| `fileserver/sfile` | `services/files/{server,loader/classic,namespace}` | EFILE.EXE, sessions, mount lifecycle, cancellation, notifications, path enforcement and the E32 loader. Add the ELF64 loader in `loader/native` |
| `estart`, `automounter` | `services/files/startup` | Boot and mount order, discovery and explicit provisioning |
| `srom`, `srofs`, `scomp`, `sfat32`, `sfat` | `services/files/filesystems/{rom,rofs,composite,fat}` | Keep each provider and its packaging identifiable. Add journaled ext4 as a user-side plugin under `ext4/` |
| `smassstorage`, `shostmassstorage` | `services/files/usb-storage` | Distinct inherited device-export and host-storage components |
| `domainmgr`, `fileserver/etshell` | `services/domain-manager`, `user/shells/eshell` | Power and system-state transitions in the domain service, Classic shell launch conventions in ESHELL |

EFILE compiles client-side translation units, ARM byte-pair assembly and ROMFS, starts its loader and exports
the plugin framework ABI. The move must reproduce the selected source set for **each binary**, its installed
headers, names, UIDs, DLL imports and export ordinals. Keep historical DEF and MMP inputs associated with
their targets. Change the package XML, build emitter paths, ROM packaging and source lock in coordinated
revisions. [EFILE inputs](https://github.com/NeoSymbian/kernel/blob/563d7a77/userlibandfileserver/fileserver/sfile/efile.mmh#L24-L82) · [Emitter import libraries](https://github.com/NeoSymbian/build/blob/cb958a2c/emitter/devlink.py#L30-L56)

### Execution and trust boundaries

- **EL1** owns context switches, memory mappings, handle validation and privileged device access. CPUs enter
  through architecture code. The nanokernel owns hard IRQ admission, interprocessor interrupts and scheduling.
  Interrupt handlers acknowledge hardware and queue bounded deferred work. DMA buffers stay pinned and mapped
  until completion or confirmed device quiescence.
- **EL0** hosts the loader and F32, including its filesystem plugins. Both Classic paths and native known-folder
  lookups pass through F32 access checks under the caller's identity. Files, save pickers, USB file transfer and
  the native shell refer to the same file. The presentation, filesystem format and physical volume layout have
  independent owners. [Storage](../storage/filesystem.md) · [Files app](../apps/files/README.md)
- **USB** splits controller and endpoint operations in `drivers/usb/` from transfer sessions in a user-side
  service and the connection chooser in Settings. MTP and PTP use F32 while the volumes remain mounted.
  Developer debugging requires explicit authorization. The release profile separates that channel from
  privileged bring-up monitoring. [Debug access](../developer-tools/debug-access.md)
- **Other repositories** retain their existing contracts. P.I.P.S. belongs in `ossrv`, Rust client bindings in
  `e32-rs`, Files in `files`, hardware services in `neohw` and the terminal in `neoterm`. Qualified Rust
  replacements inside this repository live beside their subsystem. [User-side integration](../user-side/rust-integration.md)

## Driver and CPU integration

A board declares required and optional devices, provider dependencies, MMIO and interrupts, DMA address
limits, and storage windows. The SoC supplies reusable resource descriptions. Each driver owns acquisition,
startup, cancellation, reset and teardown. Initialization reports a concrete failure and unwinds the resources
already acquired. An optional failure marks that device unavailable. A required dependency failure stops
its consumers before they can issue transfers. Extend the existing `A64_DEVICE` registry in `.a64dev` to
report these results (today it is a pull-only status list with no init hook: a failed driver shows as
`EA64DevError` only through HAL 0x4e19 or the monitor's `drivers` command, and nothing stops the boot) and preserve HAL identifiers used by older clients. Use the pinned fajita USB path,
which calls SMMU initialization and then starts the controller, for the failed-provider regression.
[Device registry](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/common/inc/a64_device.h#L2-L36) · [Fajita DWC3 initialization](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/sdm845_assp/qcom_dwc3.cpp#L950-L979)

At cached kernel `563d7a77`, the SDM670 and SDM845 `qcom_smmu.cpp` files share blob
`92674d7b06ea0bb524bfaad2f3acbe44ae0634a9`. The SDM845 `qcom_dwc3.cpp` adds 56 lines and deletes two
compared with the SDM670 copy. They are not alone: 25 files (2,567 lines) are byte-identical in both
`sdm670_assp` and `sdm845_assp` at `b6e11f53` (`qcom_adsp.h`, `qcom_dsi.h`, `qcom_glink.{cpp,h}`, `qcom_ipa.h`,
`qcom_llcc.h`, `qcom_mss.h`, `qcom_pas.{cpp,h}`, `qcom_qmp.{cpp,h}`, `qcom_rpmh.h`, `qcom_scm.{cpp,h}`,
`qcom_smem.{cpp,h}`, `qcom_smmu.{cpp,h}`, `qcom_smp2p.{cpp,h}`, `qcom_spmi.h`, `qcom_telhal.h`, `qcom_telmon.cpp`,
`qcom_tsens.h`, `qcom_wcn3990.h`), and 17 more exist in both with differences (18 after kernel#54 added `qcom_wcn3990.cpp`). Move the identical ones to
`platform/qcom/common` first, as a path-only change. Consolidate one SMMU core and one DWC3 core in `drivers/iommu/smmu/`
and `drivers/usb/dwc3/`. Keep SoC-specific resources, PHY and clock setup, interconnect votes, and stream
configuration with their platforms. Check the selected providers on both SoCs. Validate available hardware
separately before claiming parity. [SDM670 SMMU](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/sdm670_assp/qcom_smmu.cpp) · [SDM845 SMMU](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/sdm845_assp/qcom_smmu.cpp) · [SDM670 DWC3](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/sdm670_assp/qcom_dwc3.cpp) · [SDM845 DWC3](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/sdm845_assp/qcom_dwc3.cpp)

Use the shared DWC3 controller before adding USB modes. Extend its existing `SwitchFunctions()` path and
reuse NeoUI's `fshell` supervisor. Add the effective-mode acknowledgement, authorization and MTP/PTP
behavior defined in the USB design, including its installed cold-boot tests.
[USB switching](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/sdm670_assp/qcom_dwc3.cpp#L692-L707) · [NeoUI debug supervisor](https://github.com/NeoSymbian/neoui/blob/c2c95d5fd4785c37bd550b69ebf76383eb75969d/symbian/src/usb_debug.rs#L175-L220) · [USB modes](../developer-tools/usb-modes.md)

Discover CPU affinity, topology and per-core AArch32 EL0 capability before marking a core schedulable. Until native system services exist (NEK8), the file server, loader and UI are Classic, so a new board must report AArch32 EL0 on at least one core. A
secondary CPU must acknowledge its interrupt controller and timer setup before the nanokernel admits it.
Early GIC and timer initialization precede ordinary device startup. The scheduler may run a Classic thread
only on a compatible core. A board without eligible cores cannot report native Classic execution. Test a
missing CPU acknowledgment, a missing required provider, an optional peripheral failure, DMA cancellation
and device restart. [Port map](port-map.md) · [Driver issue KRN-026](issues.md#krn-026-driver-wiring-and-layering)

## Migration and rollback

Two stages ([roadmap](modernization.md#neo-epoc-delivery)): NEK2a prepares without moving files (steps 1 below, plus one kernel path map that build, legacy, e32-rs and browser read instead of hard-coded paths); NEK2b moves, after the NB4 pin check and before the LP64 work (NEK4), so LP64 is written in the new tree. Until NEK2b lands the rule "the port sits beside `arm/` and `x86/`" stands. Every drop is recoverable from the tag `pre-layout-v2`.

1. At the selected build pin, capture every board's translation-unit paths, include roots, compiler flags,
   provider symbols, E32 image list, exported ordinals and startup dependencies. Resolve ARM64 overrides from
   an explicit source manifest and replace basename-derived object names with unique path-derived names before
   moving files. Verify that each board selects the same inputs. In a disposable checkout, remove a mapped
   override and require the build to fail with the missing path. [Build census](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/tools/ekern-census.sh#L47-L69) · [Driver object naming](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/tools/build-ekern.sh#L83)
2. Move each coherent component once, directly to its target path. Preserve `neo kernel` board names and
   compare normalized link maps, selected implementations, exported APIs and ROM manifests with the baseline.
   Move the F32 client, server and plugins one build target at a time. Land path-only changes separately
   from behavior, ABI and language changes.
3. Require selected E32/F32 tests and QEMU full-kernel and standalone nanokernel results at 1, 2 and 8 CPUs.
   RAM-boot bonito before promoting a target as hardware-tested. Record actual runs on sargo and fajita
   independently. A missing test count, variant or required startup record blocks promotion.
4. If a move changes a provider, loader export or boot outcome, keep the last passing kernel/build pin pair
   available and restore the pair together. Retirement of an inherited implementation requires an inventory
   of build, SDK, test, package and recovery consumers plus a reproducible exclusion check. For example, both
   the EFILE assembly input and the public Classic headers still have consumers.

All tests above are implementation gates. Stage status and release evidence belong to the
[modernization roadmap](modernization.md).

The earlier baseport README layout records the original directory proposal and its debt list. Use the target
paths and migration sequence in this document for NEK2. [Earlier baseport proposal](https://github.com/NeoSymbian/kernel/blob/563d7a77/baseport/arm64/README.md#L119-L155)
