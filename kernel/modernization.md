<!-- SPDX-License-Identifier: Apache-2.0 -->
# Kernel modernization roadmap

Part of [Kernel](README.md) · Status: plan · Updated: 2026-12-03

Plan date: 2026-11-09. A proposed implementation program based on the
[source assessment](audits/2026-11-09/assessment.md) and the [issue register](issues.md) (34 items then).
NEK0–NEK7 track delivery of the LP64 upgrade with native and Classic processes and feed the
[product roadmap](../roadmap.md). KM0–KM6 define acceptance criteria and retain their original links.
Each change has one delivery owner. Its evidence can satisfy multiple criteria and be linked from each
applicable KRN issue. The [issue register](issues.md) records fixes and remaining work.

## Neo EPOC delivery

The release target is QEMU virt and physical bonito. Every row below is planned. NEK0 records the baseline
pair; at the time of writing build main `6353a4d2` pins kernel `b530091e`. Line links in these docs are pinned
to the commit they were checked at (`a83641ae`, `563d7a77`, `b6e11f53`). Record the actual pair used in each
run. Sargo and fajita keep independent build and device evidence.

The build-side work is in [builds/migration.md](../builds/migration.md): NB1 (kernel CI, honest runner) and NB2
(reproducible stamps, link map, unique object names) are NEK0's deliverables, and NB4 (the pin check) lands
before NEK2 moves any path.

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| NEK0 | Reproducible baseline | open | 2026-11-28 | KM0, KRN-022. Delivered by NB1 (runner, kernel CI), NB2 (stamps, map, object names) and BLD0 (inventory); closes when those are done and the Classic workload, image hashes, expected counts and negative runner controls are captured |
| NEK1 | Read-only disk discovery and durable I/O | open | 2026-11-28 | KM1, KRN-007–010. Extract one MBR classifier. Verify zero probe writes and device flush errors through existing F32 APIs |
| NEK2a | Layout prep, no file moves | open | 2026-12-03 | KM4/5, KRN-026. After NB2. Per-board source manifest and `-MMD` dependency files in both builds (CI fails on a built file the layout drops), path-derived object names, one kernel path map for build, legacy, e32-rs and browser, the 25 identical Qualcomm files shared; boot parity |
| NEK2b | Move to the Neo EPOC layout | open | 2026-12-03 | KM5. After NB4, before NEK4. Tag `pre-layout-v2`, delete what the dependency files prove unused, then move one component per commit to the Neo EPOC layout (`kernel/structure.html`); unify the 18 per-SoC Qualcomm pairs; `board.toml` last. Identical build inputs at every step |
| NEK3a | High physical frames on the ILP32 kernel | open | 2026-12-03 | KM2/3, KRN-014. Frames above 4 GiB usable, total still under the 2 GiB clamp; gate: patterns hold in frames above 4 GiB, bonito reports about 2,047 MB |
| NEK3b | Retire the 2 GiB clamp | open | 2026-12-03 | KM2/3, KRN-033. 64-bit RAM accounting and Classic saturation; gate: more than 2 GiB committed |
| NEK4a | LP64 nanokernel | open | 2026-12-03 | KM3. nkernsa at SMP 1/2/8 on QEMU prints `failures: 0x0` and QEMU exits 0; then on bonito |
| NEK4b | LP64 ekern, no user side | open | 2026-12-03 | KM2/3, KRN-011/012. The `USERSIDE=0` image prints the a32test `[user] PASS` line at SMP 1/2/8 |
| NEK4c | LP64 ekern with the unchanged Classic ROM | open | 2026-12-03 | KM2/3, KRN-019/033. `test-fshell-qemu: PASS`, STDTEST 7 ok ×3, `e32-hashes.txt` identical to the ILP32 build's; boot time, free RAM and IPC round trip within budget of the NEK0 baseline |
| NEK4d | LP64 on bonito | open | 2026-12-03 | KM4. RAM boot: UI up, modem registers, Frozen Bubble and X-plore run, cancelled IPC |
| NEK4e | Kernel in the upper half (TTBR1) | open | 2026-12-03 | KM2/3, KRN-013. NEK4's exit: the kernel links and runs from TTBR1, TTBR0 is per process, then NEK4a–d pass again so any truncated kernel pointer faults |
| NEK5 | Native ELF64 alongside Classic | open | 2026-11-28 | KM2/3. Prove image identity, shared libraries, mixed-ABI IPC, native pointers above 4 GiB and Rust linkage. Decide and record the native libc base (an LP64 EUSER + EFSRV + P.I.P.S. port, or a new libc over the native executive and F32/ESOCK IPC) before NEK6c starts |
| NEK6p | POSIX suite on Classic first | open | 2026-12-03 | KM3. On the ILP32 kernel, before NEK5: the NEK6c test suite and a spawn-only shell run on today's P.I.P.S. in NeoTerm; fix the process-group and signal stubs where they are used today |
| NEK6a | ext4 and known folders | open | 2026-12-03 | KM1. Migrate and restore both volumes, a file above 4 GiB; gate: the storage release evidence in filesystem.md |
| NEK6b | USB modes | open | 2026-12-03 | KM4, KRN-027. First step can start now: the host enumerates ACM on 20 consecutive installed cold boots; then usb-modes.md acceptance |
| NEK6c | Native spawn, exec, wait, signals and job control | open | 2026-12-03 | KM3. A native `sh` with pipelines and job control from NeoTerm, on spawn only (no fork in pipelines, subshells or command substitution) |
| NEK6d | fork with copy-on-write | open | 2026-12-03 | KM3. The fork scenarios in posix.md |
| NEK7 | Supported release | open | 2026-11-28 | KM0–6. Independent review of release manifests, board-specific results, soaks, power, trust and recovery |
| NEK8 | Native system services | parked | 2026-12-03 | After the first release. EFILE/F32, ESTART and the UI server as ELF64, so SoCs without AArch32 EL0 can boot; until then a new board must report AArch32 EL0 on at least one core |
<!-- /stages -->

**Dependencies and parallel work**

- Start with NEK0. Capture per-board paths before the first move. NEK1 is the prerequisite for writable ext4
  tests. Rehearse recovery on disposable images before making phone changes. Namespace and picker development
  can start on the existing FAT-backed kernel. [Storage and migration](../storage/filesystem.md#neo-epoc-storage)
- NEK2 fixes source selection and object identity, then moves each component directly to its final owner.
  Capture build and ABI parity for each move. Share Qualcomm SMMU and DWC3 code before extending USB modes.
  Require explicit IRQ, CPU readiness and DMA dependencies. [Repository and driver architecture](architecture.md)
- NEK3 qualifies allocator capacity and high physical addresses independently of user pointer width. Land it on
  the ILP32 kernel first: the flexible memory model already reaches pages through temporary mappings, and a
  64-bit `TPhysAddr` with bank-indexed metadata gives bonito its other 2 GB without waiting for NEK4. NEK4 first runs Classic on
  LP64, then NEK5 introduces native ELF64. Compare both ABIs at service boundaries and qualify each Rust
  replacement separately. [Memory and ABI](design/memory-and-abi.md) · [Rust](design/rust.md)
- NEK6 joins three independently evidenced deliverables. F32 exposes the same personal files to Classic, Files
  and native callers. Installed bonito supports charge, MTP, PTP and authorized debug. Native processes can
  fork, exec and control foreground jobs from the phone. [USB modes](../developer-tools/usb-modes.md) ·
  [POSIX contracts](design/posix.md)
- For NEK7, retain raw logs, counts, board and firmware IDs, link maps, hashes, mount/migration records and
  recovery outcomes with the candidate image. Independent review checks the specification, exact baseline,
  incremental changes and raw results. A build-only board is identified as such in the release matrix.

## Release acceptance criteria

The target is a supported system whose ordinary applications cannot cross trust boundaries, whose data survives
failures, whose time/concurrency contracts hold, and whose builds, updates and support can be reproduced. A
booting phone, working calls or a fast UI are valuable milestones; release readiness also requires the gates here.

Start with trustworthy test results and data preservation. Restore least privilege, randomness and trust
boundaries next; run timing/concurrency/compatibility work against those foundations. Add device lifecycle and
measured optimization afterward. Full legacy-component coverage and an operable patch/recovery process close the
release. Small inherited fixes belong in place, marked/licensed according to the kernel rules. The NEK stages
link the subsystem designs for the new ABI, storage migration and selective Rust replacements.

```mermaid
flowchart LR
  KM0["KM0: reproducible gates"] --> KM1["KM1: preserve data"]
  KM0 --> KM2["KM2: trust boundaries"]
  KM1 --> KM3["KM3: time, SMP and ABI"]
  KM2 --> KM3
  KM3 --> KM4["KM4: device lifecycle"]
  KM4 --> KM5["KM5: measured performance"]
  KM2 --> KM6["KM6: complete audits and release"]
  KM4 --> KM6
  KM5 -. "chosen performance targets" .-> KM6
```

The dependencies below order acceptance evidence. The delivery milestones own implementation status and
record the owner and evidence for each change. Independent source review can proceed in parallel.

## KM0: Reproducible baseline and trustworthy gates

Done so far (from the roadmap board before NEK): KRN-022 still open (no marker exits 0); Syborg CI gone, `virt` CI runs the user-side tests.

**Owner:** build/test infrastructure, with kernel reviewer. **Primary issue:** KRN-022.
**Dependencies:** none. Blocks acceptance claims for later work.

- [ ] Capture source commits, dirty-state/diff identity, source lock, image digests, toolchain, board/DTB identity,
  ROM/executable manifest, QEMU version, CPU count, test selection and persistent-image identity per run.
- [ ] Fix runner outcome semantics: distinguish interactive smoke from assertive tests; require a completion
  marker, zero failures, expected test count, and explicit handling of emulator errors and timeouts.
- [ ] Add negative gate controls: missing emulator, launcher error, guest panic, hang, incomplete output,
  deliberate failed test and unexpected skip. A known-bad image must fail.
- [ ] Add a manifest/build route for legacy e32test/f32test groups with per-test pass/fail/skip reasons. Existing
  source files and user-side smoke tests do not substitute for this.
- [ ] Run full-kernel and nkernsa jobs for QEMU virt, with 1/2/8-CPU coverage. Keep the user-side compatibility
  jobs separate (Syborg's until US5, 2026-11-25; QEMU `virt` since). Reconcile the kernel pin with the actual
  selected checkout and ROM; do not repin over another session's uncommitted work.

**Exit:** a clean checkout produces an identifiable candidate and a machine-readable result. Every injected
gate failure fails; a real completed suite passes only after its failure/skip counts are checked. Preserve ELF,
link map, build/census logs, serial log, test manifest/results and image hashes together.

## KM1: Preserve persistent data and repair honestly

Done so far (from the roadmap board before NEK): nothing yet; KRN-007–010 open, C: and E: still `FS_FORMAT_CORRUPT` in `estart.txt`.

**Owner:** legacy F32/filesystem and media integration. **Primary issues:** KRN-007, KRN-008, KRN-009, KRN-010.
**Dependencies:** KM0 for result recording; source proofs/fixtures can start immediately.

- [ ] Separate first provisioning and RAM-drive initialization from normal persistent-volume boot. Remove
  automatic formatting as an ordinary corruption-recovery action.
- [ ] Fix ESTART ScanDrive result handling and sfat32's internal remount/finalization errors as separate patches.
  Specify what a failed-recovery volume exposes: unavailable or bounded read-only recovery, never false healthy.
- [ ] Reproduce each directory-cycle candidate through public operations, extend bounds consistently, and retain
  existing rugged FAT ordering/cache behavior.
- [ ] Build disposable media fixtures for corrupt boot/backup sectors, FAT/FSInfo/directories, cyclic chains,
  interrupted rename/replace/create/delete and repair-time OOM/I/O faults.
- [ ] Verify durable writes through F32's existing flush API, locmedia, the block window and the device cache.
  Check arithmetic and partition bounds at every layer and preserve the write allow-list.
  [Storage implementation and fixtures](../storage/filesystem.md#filesystem-and-recovery-implementation-order)

**Exit:** required recovery never reports false success; damaged initialized media is not silently formatted;
every malformed-media operation terminates within the manifest's CPU/I/O budget. On disposable emulator images,
run at least 100 recorded interruptions spread across metadata/update stages with an oracle for acknowledged
data, allowed partial operations and volume recovery. This is a proposed minimum, not an already-passed test.
Phone write/power-cut work follows the existing [filesystem gates](../storage/filesystem.md#safety-gates) and disposable-data
constraints; keep its acceptance evidence separate.

## KM2: Restore least privilege and end-to-end trust

Done so far (from the roadmap board before NEK): KRN-003 in part: seeded secure RNG (kernel c2b9c6e7).

**Owner:** kernel security/IPC, crypto, build/release and DMA specialists.
**Primary issues:** KRN-001–006, KRN-011–016, KRN-021.
**Dependencies:** KM0; storage policy from KM1 before any personal-data use.

- [ ] Publish release/development build profiles and per-image capability/SID manifests. Remove blanket capability
  fallbacks for release; validate core, ROFS and writable-drive binaries and DLL dependency capabilities.
- [ ] Exclude privileged monitor transports/handlers from release, or implement a reviewed development-mode access
  design. USB enumeration and kernel HAL policy must agree.
- [ ] Fix legacy entropy handoff and allocation failures before enabling sources; add characterized entropy,
  source health tests, conservative credit, readiness/reseed behavior and independent DRBG vectors.
- [ ] Close the IPC alias investigation with a demonstrated safe ownership/range argument or a fix and regression.
  Audit forged/stale/reused handles, bad descriptors, integer lengths and request lifetimes. Evaluate opaque
  message tokens as P2 hardening without weakening current ownership checks.
- [ ] Separate privileged ROM mappings and user XIP needs; audit page-table transitions and writable aliases;
  introduce PAN/W^X only with compatibility and negative-access tests.
- [ ] Replace broad DMA mapping with per-device buffer domains and revocation/fault/reset contracts. Verify
  cache maintenance, barriers and lifetime rules for storage, USB and remote processors.
- [ ] Design authenticated boot and update metadata, key lifecycle, rollback state, matching boot/ROFS and safe
  inactive-slot updates. Test actual platform support before proposing any bootloader lock-state change.
- [ ] Design encrypted userdata and secret/key lifecycle, including credential attack resistance, backup/recovery,
  crash-log privacy and hardware trust assumptions.
- [ ] Establish warning baselines and freestanding hardening support; constrain compiler exceptions and add
  target/host instrumentation where useful. Preserve toolchain and ABI assumptions unless separately changed.

**Exit:** unprivileged negative clients fail every privileged operation under the release image; invalid pointers
and protocol lengths cannot panic or corrupt the kernel; entropy failure cannot yield accepted secrets; DMA
outside assigned buffers is rejected; altered/replayed/mixed updates are rejected; protected userdata and keys
remain protected in copied-media and recovery scenarios. All tests have positive controls and raw evidence.
Risk items must be proven closed or corrected, not silently relabeled as fixed. P2 message-token hardening can
remain deferred with its residual address exposure documented.

## KM3: Time, concurrency, VM and legacy ABI correctness

Done so far (from the roadmap board before NEK): user FP/NEON (kernel#19), global-page TLB fix (kernel#36); KRN-017/018/020/033 open.

**Owner:** scheduler/VM/architecture maintainers. **Primary issues:** KRN-017–020, KRN-033, KRN-036.
**Dependencies:** KM0; coordinated boundary contracts from KM2. Timer work precedes tickless/power changes.

- [ ] Fix elapsed-tick accounting with bounded expiry delivery; test delayed IRQs, long critical sections and
  callback ordering. Preserve the inherited Advance precondition.
- [ ] Reproduce/explain QEMU's protected-buffer failure with full hashes and RWTRACE. Retain its status until the
  violating implementation/test/emulator invariant is known.
- [ ] Complete or explicitly reject unsupported context APIs. Synchronize live remote CPU register snapshots.
- [ ] Retain the delivered Classic FP/NEON support as a regression. Validate ownership, fault handling, kernel
  SHA use and remote context snapshots, then test native register state, including process switches between ABIs.
- [ ] Audit SMP memory ordering, lock/context rules, DFC cancellation/death, IPC migration, process exit/unmapping,
  ASID reuse/exhaustion, pinned/shared chunks and OOM paths.
- [ ] Publish actual memory/carve-out maps, physical/pointer conversions, process/thread/handle quotas, time-width/
  wrap behavior and demand-paging support. Verify removal of the boot-time free-RAM clamp, use of high
  physical frames, and Classic reporting saturation. [Memory acceptance](design/memory-and-abi.md#ram-reporting-and-acceptance)
- [ ] Add bounded peer-stop/crash records, panic-safe logs and reset fallback; test crashes during writes and locks.
  Inventory CPU errata, speculative-execution exposure, EL2 restrictions and available mitigation features.

**Exit:** zero unexplained protected-buffer failures; monotonic/software timers account elapsed time and deliver
each expiry once; no register/FP leakage across threads; no stale translations after tested unmap/reuse; resource
exhaustion follows specified errors. Proposed minimum soak is 24 hours per supported candidate configuration
with mixed SMP/IPC/VM/I/O and all skips counted. A shorter focused run is development evidence, not this acceptance.

## KM4: Independent hardware lifecycle and recovery

Done so far (from the roadmap board before NEK): KRN-029 fixed; modem restart fixed with follow-ups (KRN-037); USB after an installed cold boot open (KRN-027).

**Owner:** board/SoC drivers and modem/audio services.
**Primary issues:** KRN-024, KRN-027, KRN-029, KRN-030, KRN-032, KRN-037.
**Dependencies:** KM1–KM3, particularly timer, DMA, trust and crash contracts.

- [ ] Verify installed cold-boot USB and peripheral startup independent of ABL state. Check clocks, rails,
  reset, IRQ/DFC ownership, timeouts, teardown and failed-start retry. [USB release tests](../developer-tools/usb-modes.md#acceptance-on-an-installed-bonito)
- [ ] Add charger/battery/thermal policy, sleep/wake vote aggregation, key/touch wake and CPU suspend/retirement
  with explicit timer and retained-state contracts.
- [ ] Repeat the connected-call LTE regression (KRN-029). Qualify modem/DSP/service restart and the
  persistent-data policy for the remaining KRN-037 follow-ups.
- [ ] Add audio calibration/provenance, safe gain limits and amplifier/protection fault handling.
- [ ] Retain FS5b slot retry, good-boot marking, fallback and mismatched-ROM rejection as regressions, without
  conflating A/B recovery with authenticated rollback prevention.

**Exit:** proposed minima are 20 consecutive installed cold/warm boot cycles and 100 suspend/resume cycles,
plus USB reconnect, peripheral failure, modem restart and repeated call-route tests. Each must identify the
tested firmware/build and startup state. Establish measured overnight idle/charger/thermal behavior and an
explicit daily-use power budget before claiming a daily phone. These are future acceptance targets; this audit
did not access or write the phone. Existing filesystem/modem write gates remain applicable.

## KM5: Measured performance and maintainable board support

Done so far (from the roadmap board before NEK): KRN-031 fixed (QEMU screenshot); KRN-025/026/028/035 open.

**Owner:** subsystem maintainers with performance/test support.
**Primary issues:** KRN-025, KRN-026, KRN-028, KRN-031, KRN-035.
**Dependencies:** correctness gates for each affected subsystem; power baselines from KM4.

- [ ] Measure context-switch/exec/IPC costs, SWP traps, allocator contention, IRQ/DFC latency, memory pressure,
  file-server/cache/storage stalls, boot time, CPU placement and idle energy.
- [ ] Prioritize application-visible p95/p99 delay and power, then test bounded asynchronous media queues, interrupt
  I/O, merging/read-ahead, tickless idle, feature-detected atomics or cache/allocator changes as indicated.
- [ ] Close input loss with counters and backpressure. Retain odd-width QEMU capture as a regression (KRN-031).
- [ ] Verify NEK2 source-selection and move parity, including unique objects and explicit driver presence and
  startup order. Record which layering debts the change resolves. [Migration and rollback](architecture.md#migration-and-rollback)

**Exit:** every adopted optimization has matched before/after evidence, resource bounds and a correctness/power
regression result. Record median/tail latency, throughput, memory and energy, with clock/thermal conditions.
Frame latency should meet the existing [smooth UI budget](../neoui-shell/smooth-ui.md#goal-and-budget); kernel changes alone
do not establish that result. Leave unmeasured optimizations deferred. None of these items authorizes weakening
metadata flushes, validation, fairness, isolation or failure handling to improve a benchmark.

## KM6: Complete legacy audits and operate a supported release

Done so far (from the roadmap board before NEK): nothing yet; KRN-023/034 open.

**Owner:** release/security, legacy subsystem owners and product maintainers.
**Primary issues:** KRN-023, KRN-034. **Dependencies:** applicable KM0–KM4 gates and chosen performance targets.

- [ ] Finish every release-reachable legacy surface in the assessment coverage matrix: parsers/loaders, descriptors/
  heap, filesystem/ROFS, LDD/PDD requests, shared memory/VM, IPC and scheduling. Record reviewer, exact source,
  operations, tests, findings and exclusions; absence of findings is not a blanket security guarantee.
- [ ] Fetch the pinned security/networking/user services and inventory versions, patches, algorithms, certificate/
  time validation, authentication and privileged installer/update paths. Provide host parser/fuzz harnesses and
  a negative-test client for each exposed boundary.
- [ ] Maintain an SBOM/advisory ledger: applicability requires modified-code/link/input-path evidence. Resolve the
  crash-logger zlib candidate before enabling it; review dormant legacy components when release scope changes.
- [ ] Decide firmware maintainability for modem/DSP/TEE/bootloader. If the target cannot meet the declared threat/
  patch model, use supportable hardware for the product and retain bonito's development status.
- [ ] Publish release manifests, supported hardware/configurations, known limitations, recovery/backup instructions,
  vulnerability reporting, triage/patch ownership and a support lifetime. Respect existing license and image-
  distribution constraints, including the current UI renderer decision.
- [ ] Run a fresh independent review using the specification, baseline, incremental diff and raw test results.
  Resolve findings before changing an issue to closed.

**Exit:** no open P0/P1 in the declared supported scope; no unexplained failing required test or hidden skip;
all dormant/out-of-scope components are demonstrably excluded; update/recovery and security response have an
owner and exercised runbook. P2 deferrals carry a reason, remaining risk and revisit trigger. A supported-release
claim must name its exact image/firmware/hardware matrix rather than the project in general.

## Legacy test restoration matrix

All paths below are relative to the kernel repository. These are existing source candidates, not commands that
already build/run through neo. KM0 must establish eligibility, ROM inclusion and result collection. Preserve test
intent; record incompatible assumptions and replacements instead of turning failures into skips.

| Contract | Existing source starting points | Additional cases needed | Phase |
|---|---|---|---|
| Capabilities/IPC/user copies | kerneltest/e32test/secure/t_platsecconfig.cpp; secure/t_ipcsafety.cpp; misc/t_ipccpy.cpp | Least-capability HAL/driver clients, alias/range overflow, cancel/death/migration | KM2 |
| Entropy/DRBG | kerneltest/e32test/random/t_securerng.cpp; random/t_entropysources.cpp | Forced publication race, initialization OOM, source health/readiness, independent vectors | KM2 |
| Timer and DFC | kerneltest/e32test/prime/t_timer.cpp; active/t_timerduration.cpp; nkernsa/testdfc.cpp | Delayed IRQ catch-up, bounded expiry, cancel/close/death, later sleep/resume | KM3 |
| Suspend/kill/SMP | kerneltest/e32test/nkernsa/fastmutex.cpp; nkernsa/threadbasic.cpp; nkernsa/tiedevents.cpp; smpsoak/t_smpsoak.cpp | Exact skmpar reproduction, 1/2/8 CPUs, repeated mixed load | KM3 |
| VM and sharing | kerneltest/e32test/mmu/t_sharedchunk.cpp; mmu/t_sharedio.cpp; mmu/t_shbuf.cpp; mmu/t_codepaging.cpp; demandpaging/t_datapaging.cpp | ASID reuse, pinned close/unmap, OOM, stale translations, enabled paging only | KM3 |
| FAT/recovery | kerneltest/f32test/filesystem/fat/t_fatcorrupt.cpp; server/t_scan.cpp; server/t_vfat.cpp | Corrupt cyclic images, recovery failures, no-autoformat, metadata interruption oracle | KM1 |
| Storage/cache performance | kerneltest/f32test/server/t_filecache.cpp; bench/t_fat_perf.cpp | Queue cancellation, fairness, durability, mixed tail latency | KM5 |

## Existing commands and result handling

These commands are available today, run from the build checkout on the documented build host with its mounted
user-side volume and pinned images. They were not executed for this documentation audit.

```sh
./neo nkernsa qemu
./neo qemu 600 kernel
./neo kernel qemu
./neo qemu 60
NKSA_MAIN=select NKSA_TESTS=skmpar NKSA_RWTRACE=1 ./neo nkernsa qemu
./neo qemu 600 kernel
```

Until KRN-022 is fixed, these runner exit codes alone are not acceptance. Inspect kernel/out/kernel-qemu/serial.log
or kernel/out/ekern-qemu/serial.log, require the intended completion record and zero failures, and reject faults,
unexpected skips and missing output. The nkernsa completion prefix is
`EKA2/arm64: nkernsa finished, failures:`; parse the full numeric value and test selection.

The current neo wrapper does not forward SMP or an expected marker to its qemu invocation. For explicit CPU
counts/markers use the existing script inside the toolchain container, from the kernel checkout, for example:

```sh
OUT=out/kernel-qemu SMP=8 run-qemu.sh 600 'EKA2/arm64: nkernsa finished, failures:'
```

The toolchain image supplies the [neoqemu runner](https://github.com/NeoSymbian/neoqemu/blob/f9e2369a4bb108e430c965878ef695743afb9983/tools/run-qemu.sh#L18-L46).
That prefix check still does not assert a zero failure count. KM0 must provide the complete parser and negative
controls before this becomes a gate. Full-kernel phone builds use the established
`DTB=../private/bonito.dtb ./neo kernel bonito` path; actual RAM boot/installation and storage tests follow their
existing device-state, retry and write-approval rules. Kernel source fixes require the documented QEMU/full-kernel
and applicable phone gates, then an intentional build/source pin update after the kernel commit.

For every result retain the exact command and environment, exit status, raw output, candidate/test hashes,
expected/actual counts, skips and reason, artifact paths, and reviewer. Redact device identifiers and secrets
before publication without discarding private diagnostic evidence.

## First implementation batch

1. Fix runner outcome validation and establish a clean, pinned test candidate (KRN-022; NB1, NB2). Capture the per-board
   source and binary manifests before moving files.
2. Extract one read-only MBR classifier with disposable fixtures and separate explicit provisioning.
   Remove automatic formatting from ordinary persistent boot, fix both recovery error layers (KRN-007/008/009)
   and reproduce the directory-cycle cases (KRN-010).
3. Fix the two small inherited entropy defects before connecting collectors (KRN-004/005), then validate the
   entropy/readiness/DRBG chain (KRN-003/006).
4. Establish capability manifests and release debug policy (KRN-001/002); resolve the alias investigation
   (KRN-011). Advance the remaining KM2 trust work with explicit dependencies.
5. Fix timer accounting and close the scheduler reproduction before sleep/tickless/performance changes
   (KRN-017/018).

This order produces bounded, independently reviewable changes without waiting for a wholesale kernel rewrite.
