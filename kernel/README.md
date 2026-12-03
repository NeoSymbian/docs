<!-- SPDX-License-Identifier: Apache-2.0 -->
# Kernel

Part of [the docs](../README.md) · Status: active · Updated: 2026-11-28

**Running today.** The port of the 2010 SMP EKA2 kernel (kernelhwsrv `201043_12`) runs AArch64 code with
32-bit pointers (ILP32). Its C++ and assembly kernel hosts AArch32 Symbian programs. Rust already runs in
user space. No Rust runs in the kernel yet: ILP32 Rust builds with a custom target (the 2026-11-21
[study](../user-side/user-side-smp.md#parked-a-64-bit-user-side)), but that target is tier 3, GCC 15 deprecated
ILP32 and the image has no ILP32 libgcc/libsupc++. The owner chose LP64 (2026-11-28, confirmed 2026-12-03).

**Neo EPOC release target.** Evolve EKA2 into an LP64 kernel that runs native ELF64 and unchanged Classic E32
programs together. Users get one Phone storage location, large-file support, selectable USB modes and a native
POSIX shell. Each kernel Rust replacement goes through its own qualification.
Start with the [architecture](architecture.md), [interactive folder comparison](structure.html) and
[implementation milestones](modernization.md#neo-epoc-delivery).

| Target | Recorded baseline | Neo EPOC acceptance |
|---|---|---|
| QEMU `virt` | Full ILP32 kernel and Classic user side | Required for dual ABI, high-memory and repeatable failure tests |
| Pixel 3a XL (bonito) | Full ILP32 kernel and applications on the phone | Required for installed storage, USB, power and dual-ABI acceptance |
| Pixel 3a (sargo) | Community board configuration | Report hardware results separately |
| OnePlus 6T (fajita) | SDM845 port: full kernel and apps, panel, battery and charging, LTE calls and SMS (OP8–OP10, kernel#50–#53) | Report hardware results separately |

See the [device inventory](../hardware/devices/README.md) and [fajita run records](../hardware/devices/fajita.md).

## Where the port lives

[NeoSymbian/kernel](https://github.com/NeoSymbian/kernel) is the SymbianSource kernelhwsrv fork (renamed
2026-11-06); the build scripts still check it out as `oss.FCL.sf.os.kernelhwsrv`. The AArch64 port sits in Symbian's
own layout, beside the `arm/` and `x86/` folders; changes to Symbian files are made in place and marked `NeoSymbian`. NEK2b (before the LP64 work) moves the tree to the [Neo EPOC layout](structure.html); until then this rule stands.

| Path in the kernel repo | What |
|---|---|
| `kernel/eka/nkernsmp/arm64` | The SMP nanokernel backend: scheduler, context switch, IRQs, IPIs, timers |
| `kernel/eka/kernel/arm64` | ekern's arch code: bootstrap, exec gate, exceptions, user copies, AArch32 fix-ups |
| `kernel/eka/memmodel/epoc/flexible/arm64`, `…/flexible/mmu/arm64` | The flexible memory model on VMSAv8 (ASIDs, the IPC alias) |
| `kernel/eka/common/arm64` | Shared arch code (`a64s_atomics.cpp`) |
| `kernel/eka/include/{kernel,nkern,nkernsmp,memmodel/epoc/flexible}/arm64` | The arch headers |
| `kerneltest/e32test/arm64`, `kerneltest/e32test/nkernsa/arm64` | Kernel tests and the standalone nanokernel (nkernsa) glue |
| `baseport/arm64/common` | Board-independent drivers and the user-side board config (`common/user`) |
| `baseport/arm64/<soc>_assp` | SoC support, e.g. `sdm670_assp` (Pixel), `virt_assp` (QEMU) |
| `baseport/arm64/<board>_variant` | One board each, with its `variant.conf`, e.g. `bonito_variant`, `qemu_variant` |
| `baseport/arm64/tools` | `build-ekern.sh`, `phone.py`, `test-fshell-qemu.py` and the other build and test tools |

The baseport's own [README](https://github.com/NeoSymbian/kernel/blob/main/baseport/arm64/README.md) describes the
board layout. Builds: `neo kernel qemu|bonito` and `neo nkernsa qemu` from a `build` checkout; after a kernel commit,
re-pin `build/sources.lock`.

The [Neo Builder plan](../builds/README.md) covers the installed command that will build this checkout.
The [kernel release procedure](../builds/kernel-releases.md) defines how an exported source archive earns a verified QEMU image.

## Stages

These are the original Track K milestones. Roadmap M2 maps to steps M4.2–M4.7 in the
[ekern backend](ekern-backend.md). Roadmap M4 covers performance. NEK0–NEK7 track the Neo EPOC upgrade,
with acceptance criteria in KM0–KM6. [Delivery and acceptance](modernization.md)

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| M1 | nkernsa clean on the phone | done | 2026-11-06 | Pixel: whole suite failures 0x0, skmpar too; rare QEMU-only failures are KRN-018 |
| M2 | Full kernel (ekern) on QEMU and the phone | done | 2026-11-06 | ekern-backend M4.2–M4.7: 8 CPUs, user mode, 2010 user side; NEK0 qualifies e32test groups |
| M3 | The 2010 user side boots | done | 2026-11-06 | eshell on the phone screen (7f63ec2), then neoui as the shell (366f63d) |
| M4 | Performance | active | 2026-11-26 | done: big.LITTLE balancing, DTB RAM map, CPU boost HAL (kernel#44); open: tickless idle, governor (64-bit TPhysAddr moved to NEK3) |
<!-- /stages -->

## Documents

| Doc | What | Status |
|---|---|---|
| [architecture.md](architecture.md) and [structure.html](structure.html) | Current-to-target layout, component ownership and driver integration | design |
| [design/memory-and-abi.md](design/memory-and-abi.md) | High physical RAM, kernel LP64, Classic and native programs | design |
| [design/rust.md](design/rust.md) | Kernel toolchain qualification and staged C++ replacement | design |
| [design/posix.md](design/posix.md) | Native process model, shell and compatibility profile | design |
| [port-map.md](port-map.md) | The 2026-11-05 map of EKA2's arch code to AArch64 ILP32, from the x86-64 and ARMv8 templates | reference |
| [ekern-backend.md](ekern-backend.md) | The full kernel's arch backend, step by step (M4.2–M4.7) | done |
| [issues.md](issues.md) | The kernel issue register, KRN-001 onwards: findings, closure rules, acceptance | active |
| [modernization.md](modernization.md) | The supported-release gates, ordered, and the legacy test matrix | plan |
| [audits/2026-11-09/assessment.md](audits/2026-11-09/assessment.md) | The 2026-11-09 source audit behind the register | record |
| [audits/2026-11-09/verification.md](audits/2026-11-09/verification.md) | What that audit checked, command by command | record |

Open problems and their status are in [known-issues.md](../known-issues.md).

## Kernel work recorded elsewhere

- **Drivers** (modem, Wi-Fi, audio, battery, USB, display and the rest): [hardware/](../hardware/README.md).
- **Storage** (eMMC, FAT32 `C:`/`E:`, ROFS `Z:`, A/B slots, verity): [storage/filesystem.md](../storage/filesystem.md).
- **The debug monitor, USB serial and fshell over USB:** [developer-tools/](../developer-tools/README.md).
- **FP/NEON for user code, bigger stacks, a seeded RNG** (WB1): [apps/browser/wb1-kernel.md](../apps/browser/wb1-kernel.md).
- **CPU placement and clocks, user FP, the display processor:** [smooth-ui.md](../neoui-shell/smooth-ui.md) S3–S5.
- **User-side SMP and the ARMv8 user side** (euser's locks, `NeoTrapFp`, the CPU profile):
  [user-side/user-side-smp.md](../user-side/user-side-smp.md).
