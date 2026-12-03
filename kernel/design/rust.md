<!-- SPDX-License-Identifier: Apache-2.0 -->
# Rust adoption in the runtime and kernel

Part of [Neo EPOC architecture](../architecture.md) · Status: plan · Updated: 2026-12-03

Rust replacement follows subsystem ownership. A file-format parser belongs to the filesystem, a queue to its driver, and a user service to its owning repository. Every replacement has a named C or C++ boundary, a comparison implementation and a qualification workload. The [modernization roadmap](../modernization.md) owns delivery and release status.

## Three different targets

| Target | Evidence and first deliverable |
|---|---|
| Classic user process, AArch32 | Existing project target, Rust services and C++ IPC clients. Keep this SDK and its tests as a compatibility fixture. Use it immediately for user-side FAT migration tooling, filesystem logic and service implementations behind existing interfaces. [Rust on Symbian](../../user-side/rust-integration.md) |
| Existing ILP32 EKERN | The project toolchain investigation records AArch64 ILP32 object generation. Current EKERN uses a freestanding ILP32 GNU build, general-register-only C++ and a static linker script. Producing an object proves only its format. A `no_std` Rust build works through a custom spec derived from `aarch64-unknown-linux-gnu_ilp32` (tier 3), but GCC 15 deprecated ILP32 and the image has no ILP32 `libgcc`/`libsupc++`, so the production kernel Rust qualification target is LP64 (owner, 2026-11-28). [User-side target investigation](../../user-side/user-side-smp.md#parked-a-64-bit-user-side) · [EKERN flags and link](https://github.com/NeoSymbian/kernel/blob/a83641aedc987154522818a749218742bdd43aac/baseport/arm64/tools/build-ekern.sh#L29) |
| LP64 kernel and native user processes | Qualify `aarch64-unknown-none-softfloat` as the starting point for privileged `no_std` code. Native user programs need separate startup, ELF identity metadata and runtime bindings to the native executive. The Classic target remains available alongside both. [Rust bare-metal Arm targets](https://doc.rust-lang.org/rustc/platform-support/aarch64-unknown-none.html) · [Native loader contract](memory-and-abi.md) |

**Why not the Rust fork's Symbian target for the kernel.** [`fork/rust`](https://github.com/NeoSymbian/rust/tree/neosymbian)
adds `target_os = "symbian"` and its `std` (on P.I.P.S., in the unix family) for AArch32 user programs; the targets
themselves are JSON files such as the browser's `armv8a-symbian-eabi.json`. Kernel code is the opposite: AArch64,
`no_std` (`core`, and `alloc` where allowed), no OS underneath, and no FP/SIMD registers, because the kernel saves FP
state lazily per thread. `aarch64-unknown-none-softfloat` is exactly that, and it is tier 2, so `core` and `alloc`
come prebuilt and tested upstream. If the kernel needs settings it lacks (code or relocation model, BTI and pointer
authentication, flags matching the C++ kernel), derive a JSON target from it, e.g. `aarch64-neosymbian-kernel.json`,
the same pattern as the user side's `armv8a-neosymbian-eabi.json`: a target file, not a fork change. The fork is the
home for NEK5's native programs instead: an AArch64 `target_os = "symbian"` target with `std` on the native libc
extends its existing `std/symbian` work from AArch32 to AArch64.

## Start in user space

Implement the F32 ext4 plugin as a filesystem core with explicit block I/O, error and flush interfaces and a C++ adapter for the F32 virtual classes. Keep the adapter responsible for Symbian leaves and translating errors. Exercise read-only traversal, supported feature checks, journal replay and writable transactions in that order. The current Rust `ext4ro` crate can read firmware; its `Disk` trait exposes a read method. Compare its reader against fixtures before reusing code. The writable path is new code; `ext4ro` contributes only the on-disk structures and fixtures. A writable provider also needs ordering, replay, cache invalidation, allocation and durable flush semantics. Preserve both internal volumes during upgrade and fallback. [Existing reader](https://github.com/NeoSymbian/neohw/blob/f7c6481c8b8edcde1cc55429dc4f24dd9987a4f2/crates/ext4ro/src/lib.rs#L15) · [Storage design and acceptance](../../storage/filesystem.md)

## Qualify the privileged boundary

1. Build the Rust leaf, dependencies and C ABI shim together with the selected LP64 EKERN profile using the pinned toolchain. Inspect target layout, ELF relocations, map, undefined symbols and generated instructions. Check that the shim and Rust dependency closure introduce no unwinder, TLS access, implicit allocator, out-of-line atomic helpers, or kernel-forbidden FP/SIMD instructions. Bring up one deterministic call in a QEMU kernel and record its result before admitting device code.
2. Pass fixed-width scalars, explicit lengths and opaque handles at `extern "C"` boundaries. Assert size, alignment and field offsets on both sides. An adapter validates pointer ranges and lifetime before constructing Rust slices. Document ownership of outputs on each error return. Catch leaves on the C++ side. Set a defined non-unwinding kernel panic path for violated internal invariants. Return errors for malformed media, exhausted buffers and unavailable devices.
3. For each entry point record caller context, lock order, allocation permission and buffer lifetime. Interrupt handlers acknowledge hardware and enqueue bounded work. DFC or thread code completes requests in an allowed context. Represent DMA ownership explicitly through submission, completion, cancellation and reset. Review each unsafe block against these contracts.

## Qualify the NEK1 partition classifier

NEK1 extracts bounded, read-only classification from `DMediaDriverBlk::Layout` as part of making discovery safe. Qualify privileged Rust by reusing that contract and the same fixture corpus. Run the reference and Rust versions against identical inputs and compare partition facts, range errors and unsupported layouts. Verify zero writes during discovery at the block interface. Explicit provisioning owns the write path. [NEK1 storage work](../../storage/filesystem.md#filesystem-and-recovery-implementation-order) · [Current layout and fallback](https://github.com/NeoSymbian/kernel/blob/a83641aedc987154522818a749218742bdd43aac/baseport/arm64/common/specific/a64_medblk.cpp#L96)

Select one implementation at build time. Keep the reference selectable until host parity, QEMU tests and relevant device gates pass. Preserve the ELF, map, disassembly, test inputs, image hashes, raw results and an independent unsafe-code review with the change. A Rust implementation that fails qualification stays out of the release image. Apply the same procedure before admitting larger replacements. Scheduling, vectors, barriers and VM retain their demonstrated implementation while LP64 and Classic compatibility stabilize.

Revisit the QEMU virtio block queue only when a measured workload justifies it. The current path uses one synchronous request and a bounce buffer. Compare CPU cost, throughput and tail latency against that baseline. If a change proceeds, qualify descriptor and ring handling, DMA ownership, wraparound, delayed completion, cancellation and reset with I/O in flight. Require exactly-once completion and wait for device ownership to end before reusing DMA memory. [Current transfer path](https://github.com/NeoSymbian/kernel/blob/a83641aedc987154522818a749218742bdd43aac/baseport/arm64/virt_assp/virtio_blk.cpp#L88-L112)
