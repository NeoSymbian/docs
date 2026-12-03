<!-- SPDX-License-Identifier: Apache-2.0 -->
# Kernel issue register

Part of [Kernel](README.md) · Status: active · Updated: 2026-11-28

Baseline: kernel 792d36ef1a9169b3fc9084fcc494b209501a7487, reviewed 2026-11-09.
Read [assessment and scope](audits/2026-11-09/assessment.md) before interpreting these findings.
Implementation order, owners, dependencies and release gates are in [modernization.md](modernization.md).

## Reading and maintaining this register

P0 means investigate or fix first, before personal data or untrusted use. P1 means required for the supported
release scope. P2 means measured optimization or debt; it may be deferred with a clear reason and boundary.
These are work priorities, not CVSS scores or claims of demonstrated exploitation. A P0 hypothesis requires a
bounded reproduction/closure decision; it is not a confirmed vulnerability.

Evidence classes: **Defect** = a concrete static contract/error-path failure; **Configuration** = intentional
current behavior unsuitable for the stated release scope; **Risk** = a plausible path still needing proof;
**Gap** = missing implementation or acceptance evidence; **Reported** = existing historical observation;
**Optimization/Debt** = improvement requiring measurements/design; **Resolved** = retain as a regression.
No runtime kernel reproduction was performed in this audit. The runner probe is explicitly identified below.

**Status (re-synced 2026-11-27).** One page owns each status. For issues that came from
[known-issues.md](../known-issues.md) (KRN-018, KRN-027–032, KRN-035–037), that page holds the disposition (open, or
fixed with date and fix); the entry here keeps its finding and a one-line **Status** link. The audit's own findings
stay open here until a fix meets the closure rule below. Resolved and kept as regressions: KRN-029, KRN-031, KRN-032,
KRN-036; KRN-037 is fixed with three follow-ups open. KRN-019's FP/NEON part is done; KRN-003 is partly addressed.
Every other item is open.

A future fix needs a commit, affected configurations, regression evidence and closure rationale; adding code or
finding a passing older log does not close it. Do not renumber IDs. Split newly distinct defects into new IDs, and
link duplicates.

| ID | Priority | Origin | Class | Subject | Primary acceptance gate |
|---|---|---|---|---|---|
| KRN-001 | P0 | Build/integration | Configuration | ROM capability policy | KM2 |
| KRN-002 | P0 | Port | Configuration | Privileged USB debug monitor | KM2 |
| KRN-003 | P0 | Legacy/port | Gap | Secure RNG entropy integration | KM2 |
| KRN-004 | P1 | Legacy | Defect | Entropy publication/reset race | KM2 |
| KRN-005 | P1 | Legacy | Defect | Entropy initialization failure | KM2 |
| KRN-006 | P1 | Legacy | Gap | DRBG conformance and failure policy | KM2 |
| KRN-007 | P0 | Legacy/port | Configuration | Automatic formatting of corruption | KM1 |
| KRN-008 | P1 | Legacy | Defect | ESTART ignores recovery errors | KM1 |
| KRN-009 | P1 | Legacy | Defect | ScanDrive hides internal errors | KM1 |
| KRN-010 | P1 | Legacy | Risk | Directory cycle-check gaps | KM1 |
| KRN-011 | P0 | Legacy/port | Risk | User-copy versus privileged IPC alias | KM2 |
| KRN-012 | P2 | Legacy ABI | Debt | Kernel pointers as message handles | KM2 |
| KRN-013 | P1 | Legacy/port | Gap | ROM privilege separation and PAN | KM2 |
| KRN-014 | P0 | Port/drivers | Configuration | DMA isolation | KM2 |
| KRN-015 | P0 | Boot/update | Gap | Authenticity and rollback prevention | KM2 |
| KRN-016 | P0 | Storage/product | Gap | Encryption and secret lifecycle | KM2 |
| KRN-017 | P1 | Legacy/port | Defect | Delayed IRQ loses timer ticks | KM3 |
| KRN-018 | P1 | Scheduler/emulator | Reported | Protected-buffer failures | KM3 |
| KRN-019 | P1 | Legacy ABI/port | Gap | Register and FP context support | KM3 |
| KRN-020 | P1 | Port | Gap | SMP crash containment and diagnostics | KM3 |
| KRN-021 | P1 | Build | Gap | Diagnostics and compiler hardening | KM2 |
| KRN-022 | P0 | Build/tests | Defect | False-success runner and acceptance gaps | KM0 |
| KRN-023 | P1 | Legacy/dependencies | Gap | Unfinished parser/driver/advisory audits | KM6 |
| KRN-024 | P1 | Port/hardware | Gap | Power, thermal and interrupt lifecycle | KM4 |
| KRN-025 | P2 | Legacy/port | Optimization | IPC, allocator, storage and CPU costs | KM5 |
| KRN-026 | P2 | Port/build | Debt | Driver wiring and layering | KM5 |
| KRN-027 | P1 | Hardware | Reported | USB fails on normal cold boot | KM4 |
| KRN-028 | P2 | Input | Reported | Monitor typing drops characters | KM5 |
| KRN-029 | Regression | Modem | Resolved | Connected call stays on 3G | KM4 |
| KRN-030 | P1 | Audio | Reported | No audio calibration/protection coverage | KM4 |
| KRN-031 | Regression | Emulator/display | Resolved | Odd-width framebuffer shear | KM5 |
| KRN-032 | Regression | Boot/update | Resolved | ABL slot retries and image mismatch | KM4 |
| KRN-033 | P1 | Legacy ABI/VM | Gap | Address widths and resource limits | KM3 |
| KRN-034 | P1 | Product/services | Gap | Maintained firmware and system support | KM6 |
| KRN-035 | P2 | Port/USB | Reported | USB debug serial: backpressure and restart | KM5 |
| KRN-036 | Regression | Port/VM | Resolved | TLB maintenance for global pages | KM3 |
| KRN-037 | P1 | Port/remote processors | Reported | Modem restart and Wi-Fi data path | KM4 |

## Legacy security and boundary findings

### KRN-001: ROM capability policy

The ROFS builder grants every executable capability=All. XIP image construction has a fallback that gives all
capabilities to an EXE whose header declares none; capability overrides are conditional on a capability map.
This undermines least privilege even though EKA2's enforcement is active. An ordinary privileged ROM application
can reach operations that would correctly reject a least-capability client. It is not evidence that every disk
application gets these capabilities.
[ROFS builder](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/build-userrom.sh#L80-L88),
[header/fallback policy](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/rombuild.py#L74-L104),
[XIP section](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/rombuild.py#L1298-L1305).

**Fix/close:** declare required EXE/DLL capabilities and SID ownership per image, default missing declarations to
failure or none, and separate development overrides from release manifests. Preserve loader DLL-capability
compatibility. **Acceptance:** inspect emitted core/ROFS/disk image headers; least-capability clients must fail
privileged HAL, protected-server, filesystem and driver operations; intended servers still start. Recheck
effective forced security flags and prove no unlocked build define slipped into the release.

### KRN-002: Privileged USB debug monitor

The USB DFC passes received lines to A64Mon_Line without an authentication stage. The monitor supports mapped
memory reads/writes, input injection, storage and reboot operations; it is started by the common extension.
The screen-console default is not a security boundary for this transport. A connected USB host is a privileged
actor whenever this gadget is active. Normal-boot USB trouble (KRN-027) is not a dependable mitigation.
[USB dispatch](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/sdm670_assp/qcom_dwc3_acm.cpp#L424-L464),
[monitor](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/specific/a64_dbgmon.cpp#L543-L621),
[startup](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/specific/a64_variant.cpp#L328-L341).

**Fix/close:** omit privileged monitor handlers/transports from release images, or design an explicitly enabled,
authenticated development mode with scoped access. Keep a recoverable service path. **Acceptance:** check linked
symbols and USB descriptors on release builds; a hostile host cannot read logs/memory, write storage, inject input,
or change power/slot state. Development tooling must have its own positive tests.

### KRN-003: Secure RNG entropy integration

**Status:** open, partly addressed 2026-11-17 (kernel `c2b9c6e7`, browser WB1): interrupt timing feeds DSecureRNG once
the variant's extension starts, and on SDM670 the SoC PRNG seeds it with 512 bits at boot. The acceptance tests below
have not been run.

A committed-tree search finds no RandomSalt/AddTimingEntropy caller in the arm64 board, kernel or nanokernel
adapters. The inherited generator initially mixes time but remains unready; credited entropy is what changes its
secure state. This is a source integration gap, not a measured installed-image state or a demonstrated key leak.
The working-tree PRNG is not a validated replacement for this contract.
[initial state](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/securerng.cpp#L26-L51),
[secure transition](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/securerng.cpp#L341-L374),
[API readiness](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/random.cpp#L34-L74).

**Fix/close:** integrate a characterized source, health checks, conservative entropy credit, reseeding and
early-boot/resume policy; keep QEMU test entropy distinct. Resolve KRN-004/005 before enabling collectors.
**Acceptance:** adapt t_securerng and t_entropysources; inject absent/stuck/repeated/failing sources; prove
SecureRandom readiness transitions and refusal of key/session-secret generation on NotReady. Audit all consumers;
this review did not establish which, if any, misuse unready output.

### KRN-004: Entropy publication/reset race

The inherited SMP producer disables local IRQs, reads the published count N, writes buffer[N], then atomically
adds count/entropy. A drainer on another CPU can copy [0,N) and reset status N to zero between those producer
steps. The producer then publishes count 1 for a sample stored at N; the next drain hashes stale buffer[0] while
crediting the new sample's entropy. Atomic publication does not reserve the slot across a consumer reset.
This is a concrete permitted interleaving; target occurrence/cryptographic impact are unmeasured and the path is
latent if the platform has no collectors.
[producers](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/srandombuff.cpp#L55-L132),
[drainer](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/srandombuff.cpp#L154-L182).

**Fix/close:** establish an IRQ-safe per-CPU ownership/handoff protocol so every credited sample is consumed
exactly once. Pool mutexes remain in DFC/thread context. **Acceptance:** force every producer/reset interleaving,
track sample IDs and credited bits, then stress mixed 32/64-bit collectors on all CPUs, including full buffers,
disable and resume. Preserve the entropy-pool/RNG lock order.

### KRN-005: Entropy initialization failure

InitialiseEntropyBuffers does not check Kern::Alloc before deriving per-CPU pointers and returns KErrNone
unconditionally. Its caller checks an error result that cannot report that allocation failure.
[allocation](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/srandombuff.cpp#L187-L203),
[caller](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/sinit.cpp#L469-L480).

**Fix/close:** check allocation before publication, propagate failure, and audit RNG object/mutex construction.
**Acceptance:** inject failure at every initialization allocation; no invalid pointer or queued collector/DFC
uses partial state, readiness remains false, and boot takes its documented error path. This is not a demonstrated
post-boot unprivileged OOM exploit.

### KRN-006: DRBG conformance and failure policy

HashDf hashes the native-memory representation of the value 440; on this target that is B8 01 00 00. Compare its
encoding and complete algorithm to independent vectors for the intended Hash_DRBG, including NIST 800-90A
section 10.3.1. Continuous-test/reseed-limit failures also fault the kernel. Conformance and availability policy
need explicit validation; neither fact alone establishes a cryptographic break.
[HashDf](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/securerng.cpp#L235-L263),
[generation failures](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/securerng.cpp#L74-L87),
[continuous test](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/securerng.cpp#L199-L212).

**Fix/close:** document intended algorithm/encoding and failure transitions; correct mismatches found by independent
known-answer tests. **Acceptance:** instantiate/generate/reseed/derivation vectors, exhaustion and health-test
fault injection, serialized concurrency, and no insecure consumer fallback. SHA-256 vectors alone are insufficient.

### KRN-011: User-copy versus privileged IPC alias

CopyFromUser/CopyToUser/SetUser choose privileged memcpy/memset when the starting pointer is in KIPCAlias, without
checking the whole interval or proving provenance at that point. Legitimate Alias rejects remote user pointers
in that region, limits returned extents, makes mappings EL1-only and removes them afterward. These guards mean
the helper code alone does not prove an exploitable syscall schedule.
[copy helpers](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/arm64/a64e_exc.cpp#L141-L195),
[alias guards](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/memmodel/epoc/flexible/mmu/arm64/xmmu.cpp#L698-L762),
[mapping/extent](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/memmodel/epoc/flexible/mmu/arm64/xmmu.cpp#L779-L833).

**Fix/close:** first prove or rule out attacker-controlled selection of a live privileged alias, including another
thread in the server process. If reachable, separate internal alias copy from untrusted user copy and bind
ownership, full range/overflow checks and fault cleanup to the operation. **Acceptance:** forged alias pointers,
cross-boundary sizes, read-only pages, client death/unmap, preemption/migration and simultaneous copies; port
t_ipcsafety/t_ipccpy. Record a reviewed reachability proof if no reproduction is possible.

### KRN-012: Kernel pointers as message handles

RMessageU2 receives the kernel RMessageK address. Use validates bounds, state and server ownership, so this is an
address-disclosure/ABI debt, not an authorization bypass demonstrated here.
[handle export](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/sipc.cpp#L53-L94),
[validation](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/sipc.cpp#L232-L254).

**Fix/close:** evaluate a compatible opaque per-server index/generation token before address randomization work.
**Acceptance:** forged, stale, reused, cross-server and concurrently completed handles, disconnect/cancel/death,
wraparound and 2010/Rust server compatibility; measure lookup latency. A constant pointer mask is insufficient.

## Persistent data and filesystem recovery

### KRN-007: Automatic formatting of corruption

**2026-11-28 source finding, checked 2026-12-03 at kernel `b6e11f53`.** An earlier write happens below ESTART.
`DMediaDriverBlk::Layout()` accepts sector 0 only as an MBR whose used entries are all FAT32 (0x0b/0x0c) and in
range. Anything else is replaced with a new two-partition FAT layout once the window holds at least C:'s start plus
`KEMin` (about 68 MiB): a GPT protective MBR (0xEE), Linux 0x83, an ext4 or other superblock, the old FAT
superfloppy. If that write fails the driver reports no drives (it still returns `KErrNone`), so the loss is the
overwrite, not a bad layout. The window is the whole `userdata` partition on bonito and the whole `DISK=` file on
QEMU; on sdm845 it is `system_b`, and only once `HeadIsOurs` passes. So an ext4 volume (NEK6) placed in a window
before NEK1 lands loses its sector 0 at the next boot. Changing the ESTART flag alone leaves that path reachable. Require zero writes during probing in both the boot image and every eligible
recovery/fallback image. Test an existing ext4 layout, corrupt FAT and blank media separately. Only explicit
provisioning may create a partition table. [Pinned block driver](https://github.com/NeoSymbian/kernel/blob/563d7a77bf298e921421d9deb1a693c71cc6b438/baseport/arm64/common/specific/a64_medblk.cpp#L96-L157)

Both C: and E: enable FS_FORMAT_CORRUPT. ESTART invokes FormatDrive on KErrCorrupt, covering damaged initialized
media as well as blank media. The configuration's comment describing a fresh drive does not restrict this behavior.
[configuration](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/estart.txt#L1-L7),
[format branch](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/estart/estart.cpp#L1454-L1460).

**Fix/close:** separate explicit provisioning from ordinary boot; preserve damaged personal volumes and expose
bounded repair/read-only recovery. Keep RAM-drive initialization separate. **Acceptance:** corrupt disposable
boot sectors, FAT copies, FSInfo and directory data; normal boot never formats an initialized volume. Capture
before/after bytes and recovery outcome; only an explicitly selected provisioning path initializes blank media.

### KRN-008: ESTART ignores recovery errors

ESTART deliberately requests ScanDrive for rugged FAT but discards its result. Rugged rename recovery depends
on this repair succeeding, so mount success alone cannot establish a healthy writable volume.
[ignored result](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/estart/estart.cpp#L1463-L1486),
[recovery dependency](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_mnt.cpp#L1147-L1172).

**Fix/close:** propagate/interpret scan status and prevent ordinary writable use after required recovery fails;
do not turn that failure into KRN-007's format path. **Acceptance:** inject OOM, corruption, in-use and media errors
after successful mount; assert visible status and safe access policy. Include clean volumes and successful repair.

### KRN-009: ScanDrive hides internal errors

The sfat32 scan path traps remount into nRes but returns only the earlier scan error. It later traps
FinaliseMountL into nRes, uses an assertion and returns KErrNone. Finalization includes FAT/FSInfo/clean-bit writes.
The runtime consequences of each failed remount remain to be measured.
[suppressed errors](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_mnt.cpp#L4271-L4307),
[finalization](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_mnt.cpp#L565-L605).

**Fix/close:** preserve the first error, stop using failed reconstruction state, and leave the volume unvalidated.
**Acceptance:** fault allocations and I/O through repair/dismount/remount/finalization; verify status reaches both
FSY and ESTART and a failed finalization is not treated as clean. Test KRN-008 and KRN-009 independently.

### KRN-010: Directory cycle-check gaps

Normal FAT search has a cycle detector, but DoFindL skips it on the first MRU scan-ahead pass. MoveToDosEntryL and
FindShortNameL also walk entries without the same explicit bound. A cyclic FAT32 directory without a terminator
is a candidate hang; a public-operation/runtime reproduction is still required.
[MRU pass](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_mnt.cpp#L2554-L2584),
[conditional detector](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_mnt.cpp#L2766-L2771),
[VFAT walk](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_mnt.cpp#L3173-L3187),
[short-name walk](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/userlibandfileserver/fileserver/sfat32/sl_vfat.cpp#L413-L435).

**Fix/close:** bound every untrusted link walk using the existing detector or a common volume-derived iterator.
**Acceptance:** self/multiple-cluster cycles, all-VFAT entries, missing terminators and invalid links; test cold
and cached lookup, enumeration, alias generation, rename and delete. Bound CPU/I/O work and keep other drives
responsive. Start with t_fatcorrupt, t_scan and t_vfat; preserve valid-volume behavior.

## Kernel and device trust

### KRN-013: ROM privilege separation and PAN

The bootstrap maps the ROM readable/executable by both EL0 and EL1; it contains kernel and user code. PAN is
explicitly cleared and WXN disabled. Other mappings already set PXN/UXN, so this is a mapping-design/hardening gap,
not a claim that all memory is writable/executable or that a particular data leak was demonstrated.
[ROM permissions](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/arm64/a64boot.cpp#L111-L121),
[control state](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/arm64/a64boot.cpp#L424-L439),
[runtime permissions](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/memmodel/epoc/flexible/mmu/arm64/xmmu.cpp#L358-L380).

**Fix/close:** map kernel text/constants privileged, separate legacy user XIP access, inventory all writable
aliases and executable transitions, then evaluate PAN/W^X with the existing descriptor/user-copy design.
**Acceptance:** page-table audit plus EL0 read/write/execute negative probes for each mapping class; kernel data
never executes, code cannot be modified, and IPC/loader/cache/fault-recovery regressions pass. Do not simply flip
PAN/WXN and assume the legacy shared-ROM design remains compatible.

### KRN-014: DMA isolation

The IPA SMMU bank maps the entire low 4 GB with four 1 GB blocks instead of only assigned buffers. Hypervisor
stage-2 permissions may further constrain access, so an unrestricted modem-to-CPU-memory exploit is not established.
The in-tree stage-1 policy still grants much more than a buffer contract requires.
[mapping](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/sdm670_assp/qcom_smmu.cpp#L45-L85).

**Fix/close:** define per-device domains, permitted buffers/directions, map/unmap lifetime, DMA/cache synchronization,
fault reporting and teardown/reset ownership. **Acceptance:** a test device/controlled driver cannot DMA outside
assigned pages; unmap/reset revokes access, stale mappings fault, timeout/fault recovery works, and normal IPA/USB/
storage traffic retains correct cache behavior. Audit remoteproc carve-outs separately.

### KRN-015: Authenticity and rollback prevention

ROFS block hashes ride in boot.img; the code explicitly notes ABL does not verify that image while unlocked.
Hashes detect changed blocks relative to the supplied boot image, and A/B recovers failed boots; neither alone
authenticates an update or rejects an older signed vulnerable version.
[documented trust shortcut](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/specific/a64_medverity.cpp#L16-L23),
[hash packaging](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/build-ekern.sh#L94-L102).

**Fix/close:** design authenticated boot/update metadata, key provisioning/rotation/revocation, version rollback
policy, protected rollback state, boot+ROFS binding, power-safe installation and recovery. Research the device's
actual supported trust path before any lock-state change. **Acceptance:** wrong key, tampered images/metadata,
mixed pairs, truncated update, replay/downgrade and power interruption fail safely; good updates and authorized
recovery work. No bootloader locking or device writes are authorized by this documentation.

### KRN-016: Encryption and secret lifecycle

The current filesystem plan puts userdata encryption in future work; no at-rest protection acceptance is
available for C:/E: in this assessment. Capability isolation and ROFS integrity do not protect removed/stolen
userdata. A PIN-derived key without an offline-attack/rate-limit design is not a complete solution.
[current plan](../storage/filesystem.md#later-daily-phone-stage).

**Fix/close:** specify encrypted volume/metadata scope, authenticated key wrapping, KDF and hardware-backed
rate limiting where available, unlock/recovery, backup/restore, secure deletion limits and crash-log privacy.
**Acceptance:** copied media does not reveal protected files/keys, weak credentials cannot bypass the chosen
rate-limit model, power loss preserves recoverability, logs/crash dumps contain no raw secrets, and key/source
failure blocks access safely. Depends on KRN-003/006/015; use disposable data for earlier stages.

## Correctness, compatibility and acceptance

### KRN-017: Delayed IRQ loses timer ticks

TimerIrq advances iNextTick past every elapsed deadline, then invokes the hook once. CPU0's hook calls Tick once;
the inherited queue increments its millisecond count once. Delayed IRQs can therefore lose elapsed software
ticks. The magnitude on real workloads was not measured.
[IRQ adapter](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64_platform.cpp#L92-L106),
[baseline hook](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/specific/a64_variant.cpp#L202-L206),
[legacy increment](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/nk_timer.cpp#L736-L746).

**Fix/close:** account monotonic elapsed intervals and deliver due callbacks exactly once with bounded catch-up.
NTimerQ::Advance assumes no timer expires; using it blindly would skip expiries.
[Advance contract](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/nk_timer.cpp#L911-L925).
**Acceptance:** instrument IRQ masking for 5/20/100 ms; compare counter time, TickCount, NTimer/RTimer deadlines
and callback counts under SMP/I/O load and later suspend/resume. Correct this before tickless optimization.

### KRN-018: Protected-buffer failures

**Status:** open, parked 2026-11-06; see [known issues](../known-issues.md#qemu-only-rare-half-written-protected-buffers-in-dorwtest-nkernsa-suspendkillmigrate).

[Known issues](../known-issues.md) records QEMU TCG interlocked suspend/kill/migrate failures and a separate phone
pass. The cause remains unknown. The older reschedule handshake defect was fixed; the proposed iCsCount ordering
explanation is a hypothesis, not a demonstrated root cause.
[current handshake](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64s_ncsched.cpp#L119-L159).

**Fix/close:** preserve/reproduce exact image and emulator hashes/configuration with RWTRACE, then establish which
implementation/test/emulator invariant fails. **Acceptance:** serial and skmpar repeated soak with 1/2/8 CPUs,
forced migration/kill/suspend and DFC/tied-event activity, zero protected-buffer errors and a causal explanation/
regression. A hardware pass alone does not close the supported-emulator failure.

### KRN-019: Register and FP context support

**Status:** FP/NEON part done 2026-11-17 (kernel#19, browser WB1): per-thread eager save/restore of
Q0–Q15/FPSR/FPCR, FPEN on, the SHA path preserves the thread's state; preemption and migration tested on QEMU and the
Pixel (`NEOWB1.EXE`). Get/SetUserContext and the remote context accessor remain open. The finding below is as of
2026-11-09.

NThread Get/SetUserContext are empty, CompleteContextSave is empty, and the generic context accessor can report a
stale frame for a thread running on another CPU. FP save/restore hooks default to no-ops. Existing S4 work remains
open; enabling user FP/NEON before complete ownership/save/restore would be unsafe.
[empty methods](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64s_ncsched.cpp#L560-L562),
[FP defaults](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64s_ncsched.cpp#L34-L41),
[context accessor](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64e_nkern.cpp#L165-L183).

**Fix/close:** define supported context/debug APIs and precise unavailable-register results; implement synchronization
for live remote contexts. Add complete per-thread FP/NEON/FPSR/FPCR ownership and exception paths before enabling
it, including interaction with kernel SHA instructions. Preserve the soft-float calling ABI.
**Acceptance:** distinct register/FP patterns across preemption, migration, blocking, exceptions and thread death;
no state leaks; C++/Rust exec, SWP/alignment and descriptor compatibility suites. Unsupported legacy VFP short
vectors need an explicit contract or implementation and tests.

### KRN-020: SMP crash containment and diagnostics

NotifyCrash disables local interrupts, reports state and asks for reset, without a crash IPI to freeze peers.
The log ring also documents racing saved-head stores; project instructions document a 256-byte formatted-output
limit. These can reduce crash containment/evidence, but are not proof of corrupt storage after every panic.
[crash path](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64e_nkern.cpp#L76-L88),
[log publication](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/specific/a64_dbgmon.cpp#L47-L68).

**Fix/close:** bounded peer-stop protocol, panic-safe output, consistent per-CPU crash records and deterministic
watchdog fallback; trace the formatting limit before claiming a formatter overflow. **Acceptance:** faults on
each CPU during I/O/locks, a nonresponsive peer, long/truncated log records, ring wrap and reset persistence;
surviving records identify the build/CPU/reason and exclude secrets. Formatting failure must not recursively panic.

### KRN-021: Diagnostics and compiler hardening

The inherited build uses -fpermissive and -w; stack protection is disabled. Some aliasing/lifetime/null-check flags
deliberately preserve old compiler assumptions. These are review gaps rather than evidence every warning is a bug.
An RWX ELF-segment warning also does not prove runtime PTEs are RWX.
[census flags](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/ekern-census.sh#L32-L39),
[adapter flags](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/build-ekern.sh#L28-L40).

**Fix/close:** capture a warning baseline by subsystem, enable diagnostics first for changed code and reduce
exceptions deliberately. Add freestanding canary initialization/failure handling and stack guards where supported;
use host sanitizer/fuzz harnesses for parsers and target-appropriate instrumentation. **Acceptance:** reviewed
warning dispositions, no new diagnostics, guard/canary fault injection, artifact mapping inspection, and unchanged
ABI/boot/interrupt behavior. Do not change compiler/toolchain versions merely to silence old code.

### KRN-022: False-success runner and acceptance gaps

**Status:** open. Since 2026-11-25 `run-qemu.sh` lives in NeoSymbian/neoqemu (`tools/run-qemu.sh`); it now fails when
QEMU itself fails, but with no expected line it still exits 0. The Syborg CI job below was replaced by QEMU `virt`
runs (build's `build` workflow runs fshell on `virt`; e32-rs's `virt` workflow); the kernel still has no workflow.

At the original audit revision, the runner returned the empty-expectation test result. A controlled probe
substituted a timeout launcher exiting 42 and observed exit 0 without a marker and 1 with a missing marker.
The current runner propagates that launcher failure but accepts both exit 0 and the timeout (124). With no
expected line a timed-out guest passes. With one, `grep -q` matches it anywhere in the serial log as a regex, so a
guest that prints the marker and then panics or hangs still passes. [Current runner](https://github.com/NeoSymbian/neoqemu/blob/f9e2369a4bb108e430c965878ef695743afb9983/tools/run-qemu.sh#L40-L46)
[runner](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/tools/run-qemu.sh#L57-L59),
[front end](https://github.com/NeoSymbian/build/blob/82be8e7a3a006bdf21325e374fa8b9b8299a12f0/neo#L44-L50).

The inspected build CI checks a Syborg user-side boot and screen content, not the full arm64 kernel security/
filesystem suites. No tracked kernel .github workflow exists at the baseline.
[build workflow](https://github.com/NeoSymbian/build/blob/82be8e7a3a006bdf21325e374fa8b9b8299a12f0/.github/workflows/build.yml#L10-L39).

**Fix/close:** distinguish interactive smoke runs from assertive gates; require completion/failure records,
validate emulator launch/exit, and fail on panic, timeout-before-completion, missing tests or unexpected skips.
Pin source/image/test manifests together. **Acceptance:** launcher failure, missing binary, crash, stalled guest,
partial suite and known-bad fixture all fail the gate; positive controls pass. Add reproducible legacy-test ROM
selection and per-test statuses. Artifact hashes and raw logs, not exit 0 alone, establish a result.

### KRN-023: Unfinished parser, driver and advisory audits

Generic channel creation/marshalling cannot establish each driver's per-operation policy or buffer lifetime.
Complete the linked-driver inventory and legacy F32/ROFS/E32/descriptor/heap review, with capability/SID, size/
overflow, async cancel/close/death, pinning and OOM checks.
[channel dispatch](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/device.cpp#L652-L676),
[DFC request path](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/device.cpp#L872-L935).

Known-advisory candidate: the tree contains a stripped crash-logger zlib 1.2.3, with the older overlaid distance/
literal buffers associated with upstream CVE-2018-25032. Compare the maintainer fix cited in
[the assessment](audits/2026-11-09/assessment.md#external-known-issues-and-references); reproduction against this modified
copy is pending. Its original exmon MMPs list it, but the reviewed arm64 census/build lists do not compile those
zlib/crash-logger files. Treat this as dormant legacy-source applicability work, not an active arm64 CVE finding.
The header says deflatePrime and several other APIs were removed; do not assign advisories for absent APIs.
[version/removals](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/zlib/zlib.h#L1-L32),
[overlay](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/zlib/deflate.cpp#L278-L295),
[MMP inclusion](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/kernel/exmonlog.mmp#L29-L34).

**Fix/close:** maintain a component/SBOM and advisory ledger with source modification, linkage and reachability
dispositions; patch/backport or remove affected paths before enabling them. Audit the actually fetched security/
network stacks separately. **Acceptance:** hostile input and lifetime/OOM harnesses for every release-reachable
parser/privileged driver, independent review, and regression fixtures for confirmed defects. Dormant components
are explicitly excluded or covered before use; no blanket statement that all 2010 CVEs are fixed.

### KRN-033: Address widths and resource limits

**Boot allocator clamp.** The active ARM64 MMU calls `Mmu::Init2FinalCommon()`. It reserves fixed
pages until fewer than 2 GiB remain free, then clamps an overflowed signed total. This limits system-wide
allocatable RAM independently of the 4 GiB physical-address ceiling and the 2 GiB Classic process-local
map. NEK3 requires separate proof of more than 2 GiB allocatable across the system and successful use of
physical frames at or above 4 GiB. Preserve the signed Classic RAM reporting layout with saturation.
[ARM64 call site](https://github.com/NeoSymbian/kernel/blob/563d7a77bf298e921421d9deb1a693c71cc6b438/kernel/eka/memmodel/epoc/flexible/mmu/arm64/xmmu.cpp#L308-L312) ·
[Allocator clamp](https://github.com/NeoSymbian/kernel/blob/563d7a77bf298e921421d9deb1a693c71cc6b438/kernel/eka/memmodel/epoc/flexible/mmu/mmu.cpp#L515-L539) ·
[Accounting and acceptance](design/memory-and-abi.md)

**2026-11-28 source finding.** The flexible MMU sizes frame metadata for a 32-bit physical address space.
It also encodes a contiguous physical address in a tagged pointer. Widening the typedef on ILP32 would
lose address bits at that conversion. Replace this representation and qualify bank-based metadata before
admitting high frames. Write distinct patterns to two live frames with equal low 32 bits and read both back
after reclaim pressure and DMA activity. [Metadata bound](https://github.com/NeoSymbian/kernel/blob/563d7a77bf298e921421d9deb1a693c71cc6b438/kernel/eka/memmodel/epoc/flexible/mmu/mmu.cpp#L35) ·
[Contiguous allocation](https://github.com/NeoSymbian/kernel/blob/563d7a77bf298e921421d9deb1a693c71cc6b438/kernel/eka/memmodel/epoc/flexible/mmu/mmu.cpp#L965)

TPhysAddr remains 32-bit. The ARM64 layout reserves 256 ASIDs including the kernel. Verify physical RAM
and carve-outs before widening address types or enabling extra memory and paging.
[physical type](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/include/kernel/kernel.h#L51-L55),
[ASIDs](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/include/memmodel/epoc/flexible/arm64/mmboot.h#L125-L129).

Usable memory (2026-11-15): the boot stub reads the bootloader's DTB. On the Pixel, the RAM below 4 GB minus the
`/reserved-memory` regions gives 1687 MB in 8 banks. The other 2 GB lie above 4 GB and need a 64-bit `TPhysAddr`.

**Fix/close:** document usable memory and reserved ranges, pointer/physical/size conversions, process/thread/handle/
shared-memory budgets, time-width/wrap behavior and paging configuration. Widen only with a versioned kernel/
driver/DMA migration plan. **Acceptance:** ASID exhaustion/reuse, process churn, page pin/unmap/death, high physical
addresses in simulated maps, oversized lengths, OOM recovery, counter/RTC wrap and time changes. Never truncate an
unsupported address silently. PAC/BTI/MTE and speculative-execution mitigations require a target/EL2 feature and
errata inventory; do not assume an older CPU implements newer architectural features.

## Hardware lifecycle, optimization and existing issues

### KRN-024: Power, thermal and interrupt lifecycle

Keys/touch/USB/storage rely on polling; RPMh votes are active-only and never dropped, core retirement is absent,
and cpufreq has no governor/thermal driver. Existing touch boost/capacity balancing already work.
[power votes](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/sdm670_assp/qcom_rpmh.cpp#L1-L15),
[clock policy](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/sdm670_assp/qcom_cpufreq.cpp#L1-L15),
[core retirement limit](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/kernel/eka/nkernsmp/arm64/a64s_ncutils.cpp#L106-L118).

**Fix/close:** define IRQ/DFC/device state machines, suspend/wake/reset, vote aggregation, battery/charger and thermal
policy. Replace polling where wake/latency measurements justify it. **Acceptance:** repeated suspend/resume and
hot/cold starts, screen/key wake, stalled devices, thermal/battery faults and overnight power measurements with
documented conditions. Timer correctness and DMA/reset ownership are prerequisites.

### KRN-025: Measured IPC, allocator, storage and CPU costs

The media adapter is synchronous/serialized, and virtio/eMMC have limited request concurrency. Legacy IPC,
allocation, SWP emulation and recurring timer/DFC work are candidates for measurement, not presumed bottlenecks.
[media limit](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/common/specific/a64_medblk.cpp#L8-L9).

**Fix/close:** benchmark first, then choose bounded request queues, cancellation, merging/read-ahead/cache policy,
allocator contention changes, tickless idle, or feature-detected atomics. Keep existing LL/SC fallbacks, soft-float
ABI and rugged metadata ordering. **Acceptance:** matched before/after workload/image/clock/thermal conditions;
report throughput and p50/p95/p99 latency, CPU/memory/energy and regressions. No optimization is complete without
correctness, crash-recovery and resource bounds; demand paging needs its own backing-store/trust acceptance.

### KRN-026: Driver wiring and layering

The [baseport debt list](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/README.md#L105-L148)
records weak start/monitor defaults, silent missing drivers, implicit bus order, board-owned SoC lists, basename
object collisions, duplicate GPT parsers, SoC/board policy mixing, repeated hardware constants and omitted hooks.
The [Neo EPOC architecture](architecture.md) supersedes the historical tree proposal.

**Fix/close:** fix source selection and object identity first. Move each component once to its final owner
and share the duplicate Qualcomm controller code in separate changes. **Acceptance:** unique object checks,
expected-driver/start order manifest, no silent fallback, symbol/link-map comparisons and equal boot/driver
behavior on QEMU and bonito. Record a disposition for each debt. [Migration and rollback](architecture.md#migration-and-rollback)

### KRN-027: USB fails on normal boot

**Status:** open. Installed cold-boot USB gates NEK6. The original raw-disk export milestone remains parked.
[Earlier finding](../known-issues.md#phone-usb-power-on-a-normal-boot-doesnt-work-yet-parked-2026-11-08) ·
[USB acceptance](../developer-tools/usb-modes.md#acceptance-on-an-installed-bonito)

[Known issues](../known-issues.md) records PHY registers reading zero after attempted power-up, with RPMh votes
surviving warm reset. Debug/FS6 use works only in the reported fastboot RAM-boot state. Not reproduced here.
**Fix/close:** establish independent clock/rail/PHY/reset ownership and a cold-start sequence with bounded errors.
**Acceptance:** normal installed cold boot, warm boot, unplug/replug and failed-start recovery; prove data transfer
without inherited ABL USB state. Retain KRN-002's release access policy.

### KRN-028: Monitor typing drops characters

**Status:** open; see [known issues](../known-issues.md#phone-the-monitors-type-can-drop-the-end-of-a-line).

[Known issues](../known-issues.md) reports a 29-character command truncated on the phone; short lines are the current
workaround. Queue saturation/pacing remain hypotheses. **Fix/close:** instrument enqueue/dequeue/drop counts and
apply backpressure or acknowledged injection. **Acceptance:** long/spaced command bursts under UI/I/O load on phone
and QEMU, exact received bytes and no silent truncation. Development tooling still needs reliable input.

### KRN-029: Connected call stays on 3G

**Status:** fixed 2026-11-12 (kernel `69bb4cd3`, the codec rails voted on PM660L), see
[known issues](../history/known-issues-fixed.md#phone-the-modem-stays-on-3g-after-a-connected-call-seen-2026-11-09). Keep the acceptance below as a regression.

The original report recorded LTE return after ringing and a failure to return after a connected call.
[Modem report](../hardware/modem.md#c7-complete-calls)
**Regression:** repeated incoming/outgoing connected/declined/cancelled calls return to the expected network,
including remote hangup, weak signal and modem restart; no remote-processor crash or leaked resource.

### KRN-030: Audio calibration and protection

**Status:** open (a known limit); see [known issues](../known-issues.md#phone-call-audio-has-no-calibration-2026-11-09).

[Known issues](../known-issues.md) documents uncalibrated call audio; the board driver also states amplifier protection
errors are only logged at start.
[driver limits](https://github.com/NeoSymbian/kernel/blob/792d36ef1a9169b3fc9084fcc494b209501a7487/baseport/arm64/bonito_variant/specific/a64_audio.cpp#L1-L16).
**Fix/close:** define supported calibration/provenance, safe gain limits, route ownership and amplifier fault/
shutdown handling. **Acceptance:** documented earpiece/speaker/headset levels and echo, route changes, thermal/
protection faults and long calls without resource leakage. Loopback feedback alone is not evidence of a kernel bug.

### KRN-031: Odd-width framebuffer shear

**Status:** fixed 2026-11-25 (QEMU's `ppm_save` row length, fixed in NeoSymbian/neoqemu; the guest frame was right),
see [known issues](../history/known-issues-fixed.md#syborg-an-odd-screen-width-shears-the-picture-seen-2026-11-08). Keep the acceptance below as a regression.

The original report showed shear at 539×1079 and correct output at 540×1080.
**Regression:** deterministic pixel patterns at odd/even widths, guest-visible stride, host capture and
rendered screenshots agree. Keep emulator display evidence separate from phone display acceptance.

### KRN-032: ABL slot retries and image mismatch

**Status:** fixed 2026-11-08 (FS5b, kernel `5b0ba6b`), see [known issues](../history/known-issues-fixed.md#phone-slot-a-runs-out-of-retries-abl-switches-to-slot-b-test-images-may-die-with-a-black-screen).

Historically resolved by FS5b per [known issues](../known-issues.md); not revalidated here. Keep the corrected ABL
RAM-boot retry behavior and matched boot/ROFS checks as regressions. **Acceptance:** successful/failed boot,
retry exhaustion/fallback, good-boot marking, interrupted inactive-slot update and mismatched ROFS rejection on
disposable/approved test slots. Do not revive the superseded cold-reset explanation or mark this unresolved.

### KRN-034: Maintained firmware and system support

Kernel modernization alone cannot establish a supported phone. Pinned user-side networking/TLS/installers and
privileged services need audit; modem/DSP/TEE/bootloader firmware need exact versions, provenance and a patch
strategy. Google lists this hardware outside Android/security update support
([primary support statement](https://support.google.com/pixelphone/answer/4457705?hl=en)).
This is an external lifecycle risk, not a finding that a particular proprietary firmware is exploitable.

**Fix/close:** define supported hardware/use cases, service ownership/restart/isolation, networking/certificate/
update trust, disclosure/patch process, supported lifetime and firmware advisory dispositions. Keep private
firmware/device identifiers outside public artifacts. **Acceptance:** published release manifest and recovery/
patch process, service crash/restart/DoS and network negative tests, and an explicit firmware-support go/no-go.
If required firmware cannot be maintained to the chosen threat model, keep bonito as a development target and
select supportable hardware for the supported product.

### KRN-035: USB debug serial: backpressure and restart

**Status:** open; see [the flood and full C:](../known-issues.md#phone-fshell-over-usb-a-typed-flood-and-a-full-c-seen-2026-11-11-debug-access-t11) (2026-11-11), [fshell after a USB debugging
switch](../known-issues.md#phone-fshell-doesnt-come-back-after-usb-debugging-is-switched-off-and-on-2026-11-25) (2026-11-25), and possibly [the Run checks freeze](../known-issues.md#phone-dev-tools-run-checks-can-freeze-the-phone-2026-11-18) (2026-11-18, cause not
confirmed).

Three reports on the bonito debug ACM function (`a64_usb_acm_debug.cpp`, ECOMM unit 1) that the 2026-11-09 audit did
not cover. About 8 KB typed while fshell is busy overflows ECOMM's receive ring (`KErrCommsOverrun`): a USB PDD has no
RTS, so it must hand ECOMM only what its ring holds and keep the rest queued. After USB debugging is switched off and
on, the port returns but fshell exits -18 (KErrNotReady) at every restart until a reboot. Twice the phone froze a few
minutes after Dev tools ran its checks; the suspect is the `serial1` check opening the same ECOMM unit.

**Fix/close:** flow control from the PDD's queue into ECOMM's ring; a defined teardown and re-add of the ACM function
that leaves the ECOMM channel openable. **Acceptance:** a typed flood larger than the ring reaches fshell intact;
repeated USB debugging switches each give a working fshell; the `serial1` check alone, with the console captured,
neither freezes nor stalls the console.

### KRN-036: TLB maintenance for global pages

**Status:** fixed 2026-11-21 (kernel#36, `c788e0af`), see [known issues](../history/known-issues-fixed.md#phone-the-modem-crashes-under-cpu-load-at-boot-restarts-fail-wi-fi-doesnt-come-back-2026-11-21). Keep as a regression.

Found under CPU load while the modem booted: an L3 translation fault in HWHUB's `memclr`. TLB maintenance for global
pages was ASID-0 only, so a user thread's walk cache kept a freed page table. The fix invalidates global pages for all
ASIDs (VAAE1), flushes before freeing page tables, and makes the completion barrier a DSB. **Acceptance:** KM3's
unmap/reuse tests (no stale translations) and stressed modem boots (8 busy threads while the modem boots).

### KRN-037: Modem restart and Wi-Fi data path

**Status:** fixed 2026-11-19/22 with three follow-ups open; see [modem under load](../history/known-issues-fixed.md#phone-the-modem-crashes-under-cpu-load-at-boot-restarts-fail-wi-fi-doesnt-come-back-2026-11-21),
[Wi-Fi reason 4](../history/known-issues-fixed.md#phone-wi-fi-drops-after-a-few-minutes-reason-4-2026-11-18) and [restart after a WLAN assert](../history/known-issues-fixed.md#phone-a-modem-restarted-after-a-wlan-firmware-assert-crashes-again-2026-11-19); the follow-ups are in
[hardware/modem.md](../hardware/modem.md).

Remote-processor faults the audit did not cover: too few HTT receive buffers stalled Wi-Fi's receive path (128 → 1024,
kernel#25); SMP2P reported a stopped modem's stale bits as the restarted one's (kernel#26); blocking GLINK sends and the
TFTP window starved the modem's WLAN process (kernel#37, neohw#13); restarts did not recover until the Linux-grade
SSR (kernel#38, neohw#14: 8/8 forced faults recover). Open: one AXI port logs "failed to halt" after a clean
stop-ack, a real ADSP restart is avoided, and Linux's `ipa_modem_crashed` teardown is not ported (needed for mobile
data, C10). **Fix/close:** the three follow-ups, under KM4's modem restart policy. **Acceptance:** KM4's modem
restart tests, with Wi-Fi and calls checked after each restart.

## Existing known-issues coverage

No historical issue has been silently closed or re-diagnosed by this audit. Re-synced 2026-11-27: fixed sections
now live in [history/known-issues-fixed.md](../history/known-issues-fixed.md).

| Section of known-issues | Register |
|---|---|
| [Slot retries / black screen / ROFS mismatch](../history/known-issues-fixed.md#phone-slot-a-runs-out-of-retries-abl-switches-to-slot-b-test-images-may-die-with-a-black-screen) | KRN-032 (fixed; regression) |
| [QEMU DoRWTest protected buffers](../known-issues.md#qemu-only-rare-half-written-protected-buffers-in-dorwtest-nkernsa-suspendkillmigrate) | KRN-018 |
| [Monitor type drops a line ending](../known-issues.md#phone-the-monitors-type-can-drop-the-end-of-a-line) | KRN-028 |
| [Modem stays on 3G after a connected call](../history/known-issues-fixed.md#phone-the-modem-stays-on-3g-after-a-connected-call-seen-2026-11-09) | KRN-029 (fixed; regression) |
| [Call audio calibration](../known-issues.md#phone-call-audio-has-no-calibration-2026-11-09) | KRN-030 |
| [USB power on a normal boot](../known-issues.md#phone-usb-power-on-a-normal-boot-doesnt-work-yet-parked-2026-11-08) | KRN-027 |
| [Odd-width shear](../history/known-issues-fixed.md#syborg-an-odd-screen-width-shears-the-picture-seen-2026-11-08) | KRN-031 (fixed; regression) |
| [fshell over USB: typed flood, full C:](../known-issues.md#phone-fshell-over-usb-a-typed-flood-and-a-full-c-seen-2026-11-11-debug-access-t11) | KRN-035 |
| [fshell after a USB debugging switch](../known-issues.md#phone-fshell-doesnt-come-back-after-usb-debugging-is-switched-off-and-on-2026-11-25) | KRN-035 |
| [Dev tools Run checks freeze](../known-issues.md#phone-dev-tools-run-checks-can-freeze-the-phone-2026-11-18) | KRN-035 (suspected, not confirmed) |
| [Modem crashes under load; restarts fail](../history/known-issues-fixed.md#phone-the-modem-crashes-under-cpu-load-at-boot-restarts-fail-wi-fi-doesnt-come-back-2026-11-21) | KRN-036 (TLB), KRN-037 (restart) |
| [Wi-Fi drops, reason 4](../history/known-issues-fixed.md#phone-wi-fi-drops-after-a-few-minutes-reason-4-2026-11-18) | KRN-037 |
| [Modem restart after a WLAN assert](../history/known-issues-fixed.md#phone-a-modem-restarted-after-a-wlan-firmware-assert-crashes-again-2026-11-19) | KRN-037 |
| [X-plore `EUSRNIMP`](../known-issues.md#phone-x-plore-closes-with-eusrnimp-after-a-menu-tap-2026-11-22) | not kernel: the legacy user side ([user-side/legacy.md](../user-side/legacy.md)) |
| [ESock_DIP crash](../history/known-issues-fixed.md#phone-esock_dip-crashes-and-the-phone-reboots-cross-thread-sockets-2026-11-20) | not kernel: ESock (commsfw#1) |
| [TFTP `/readwrite/`](../history/known-issues-fixed.md#phone-tftp-readwrite-writes-are-kept-but-not-readable-2026-11-19) | not kernel: HWHUB (neohw#13) |
| [2.4 GHz BSSID pings](../known-issues.md#phone-the-24-ghz-bssid-of-the-home-ap-doesnt-answer-unicast-pings-from-the-lan-2026-11-19) | not kernel: not investigated, likely the AP |
| [CI: neoui's `syborg` check](../history/known-issues-fixed.md#ci-neouis-syborg-check-is-red-seen-2026-11-11) | not kernel: obsolete CI |

Broader existing plans map to KRN-019 (smooth-ui S4), KRN-024 (H3), KRN-025 (M4/S5/S6 and storage concurrency),
KRN-026 (all baseport layout debts), KRN-015/016 (filesystem trust/encryption), and KRN-034 (modem/system
support). These mappings add release acceptance requirements without rewriting earlier milestone history.
