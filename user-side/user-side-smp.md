<!-- SPDX-License-Identifier: Apache-2.0 -->
# The user side on modern cores: SMP-safe, one ARMv8-A AArch32 flavour (US0–US6)

Part of [User side](README.md) · Status: done · Updated: 2026-11-26

Written 2026-11-20 (browser WB4c session). It extends [smooth-ui.md](../neoui-shell/smooth-ui.md) S4 (the Rust ARMv7 target) to
the whole user side, and puts one urgent fix in front. Revised 2026-11-21 after US1: the owner chose one user-side
flavour, 32-bit ARMv8-A; the stages below follow a Codex (`gpt-6.2-astra`) research pass, checked against the code.

## Why

- **Two worlds (2026-11-20, before US0).**
  - The kernel is AArch64 SMP on 8 cores.
  - The user side is the 2010 code built for one ARMv5TE core.
- **Already modern:**
  - the kernel saves NEON per thread (WB1);
  - the browser's Rust and C/C++ (`armv7a-symbian-eabi`, WB2a) are ARMv7 with NEON;
  - euser's assembly files (`.cia`) are built as ARMv7 for LDREX/STREX (`build_euser_device.py`).
- **Still ARMv5TE:**
  - every other user-side binary: euser's C++, efsrv, P.I.P.S., the window server stack, legacy apps;
  - all no_std Rust (`armv5te-none-eabi`: neoui, phone, files, neohw).
- **Since US5 (2026-11-25)** every user-side image is ARMv8-A AArch32 ([stages](#stages)); only the GNU helpers
  libgcc/libsupc++ stay ARMv5TE.

### Finding (2026-11-20): user-side locks have no memory barriers

- euser's `.cia` files are compiled for `__CPU_CORTEX_A8N__` without `__SMP__`.
- In `uc_utl.cia`, `uc_exec.cia` and `atomics.cia` the barriers exist only `#ifdef __SMP__`.
- So the built euser has **no DMB** in:
  - `RFastLock::Wait`/`Signal`;
  - `__e32_atomic_*_acq/_rel/_ord`;
  - the release path in `uc_exec.cia`.

  Checked by disassembling `euser0.elf`: LDREX/STREX loops, then `mov pc, lr`.
- **Impact:** on the Pixel's weakly ordered cores, a lock doesn't order the data it guards. RHybridHeap's lock is an
  RFastLock, so every multithreaded process can corrupt its heap.
- **Seen:** NEOWEBE (Servo, about 30 threads) dies after 1–2 minutes:
  - in `RHybridHeap::SlabFree`/`DlFree`;
  - with garbage strings and jumps to data.
- **Fix:** in those three files, `__SMP__` only adds barriers (`cpudefs.h` selects `DMB` for ARMv7). It is a build-flag
  change. Cortex-A8 (QEMU Syborg, then still a target) ran DMB too.

## What "modern" means here

- **Instruction set: ARMv8-A AArch32** (owner's decision, 2026-11-20: as current as the hardware allows). The Pixel's
  A55/A75 are ARMv8.2-A. In AArch32 that adds to ARMv7: acquire/release loads and stores (`LDA`/`STL`, cheaper locks
  than LDREX + DMB), CRC32, AES/SHA (TLS, zip), and the ARMv8 NEON/VFP additions. Flags: `-march=armv8-a+crc+crypto`
  (C/C++), an ARMv8 AArch32 Rust target.
  - **One flavour, no ARMv5/v6/v7 builds** (owner, 2026-11-21). The CI runs on QEMU `virt` under our AArch64
    kernel, which boots the same user payload as the phone (US6a/US6b).
  - **Syborg is no longer a target** (owner, 2026-11-21: "why we need syborg, ignore it"). Its 2010 ARM kernel has
    no VFP support and doesn't keep the user-side thread data, so the ARMv8 user side doesn't run there (efile dies on
    its first `vldr d16`; with VFP off, E32USER-CBase 66). build's, e32-rs's, the browser's and neoui's CI boot `virt` only (neoui's UI checks since US6b);
    `neo boot`, `neo live` and `boot.sh` were removed in US5 (2026-11-25); `VNC=:0 neo qemu` shows and drives `virt` (US6b).
  - **32-bit, not 64-bit:** the kernel is AArch64; the user side stays AArch32. A 64-bit user side is
    [parked](#parked-a-64-bit-user-side).
- **Calling convention: soft-float stays.**
  - New code may use VFP/NEON inside a function, but floats still pass in core registers.
  - Never `eabihf`: it breaks every call into the 2010 libraries.
- **Locks and atomics:** LDREX/STREX with DMB (SMP semantics), with no SWP and no kernel-assisted atomics.
  - The kernel's SWP emulation (`a64e_a32fix.cpp`) stays for old binaries.
- **Code:** Thumb-2 where it's smaller, NEON for the hot loops.
- **Old S60 apps still run.** They are frozen ARMv5/v6 binaries; ARMv8 AArch32 executes them as they are. The kernel
  keeps 32-bit EL0, the SWP emulation and the CP15 barriers (`CP15BEN`), and the rebuilt libraries keep the E32
  `ECpuArmV5` header value, the frozen `.def` ordinals and `EKernelConfigSMPUnsafeCompat`.

## Stages

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| US0 | Barriers in euser's `.cia` locks | done | 2026-11-21 | build#41; 3.5 min browsing, no crash; installed finchmane |
| US1 | Audit user-side sync for single-core assumptions | done | 2026-11-21 | kernel#32, ossrv#4, e32-rs#8; `smp` 3/3 on the Pixel |
| US2 | euser, efsrv, hal as ARMv8-A AArch32 | done | 2026-11-21 | build#46; NeoTrapFp keeps d8–d15 across a leave |
| US3 | The rest of the 2010 ROM as ARMv8 | done | 2026-11-22 | build#52, ossrv#6; 276/276 accepted, boot median 15.1 s |
| US4 | Rust and the browser on one ARMv8 target | done | 2026-11-25 | e32-rs#12 and seven repos; native atomics, `Arc`; neoui 32 ms home frame |
| US5 | Clean-up: one user-side ABI | done | 2026-11-25 | build#56 #58 #59; CI and phone build the same 286 E32 images |
| US6a | CI baseline on QEMU `virt` | done | 2026-11-25 | e32-rs#13, browser#17; NEOCPU, `smp` ×3, MIXTEST in CI |
| US6b | UI CI parity on `virt` | done | 2026-11-25 | kernel#40, legacy#8, build#60, neoui#36; `virt-taps` green |
| ARMv8 profile | `__CPU_ARMV8A__`: CRC32, LDA/STL measured | done | 2026-11-26 | kernel#43; CRC32 ships (8–11×), LDA/STL under the 10 % bar, not used |
| A0–A3 | A 64-bit (ILP32) user side | parked | 2026-11-21 | studied; revisit for cores without AArch32 EL0 |
<!-- /stages -->

What each stage did, where, and its exit check:

- **US0**: euser `.cia` built with `-D__CPU_CORTEX_A9__ -D__SMP__` (A8N + `__SMP__` is a `cpudefs.h` `#error`): 133 DMBs, none before. *Where:* build `emitter/build_euser_device.py` (`_extra_flags_tu`), **build#41**. **Exit:** **Pixel 2026-11-20:** 3.5 min of browsing with no crash, against 3/3 crashes within 2 min before; the 15-min browser soak passed with US3 (2026-11-22). **Done**.
- **US1**: The user side's other synchronisation, audited for single-core assumptions; [list below](#us1-the-audit). Fixes: `RReadWriteLock` order and the SWP emulation's barrier (kernel), 11 P.I.P.S. races (ossrv), a barrier after a polled `TRequestStatus` (e32-rs). *Where:* kernel#32, ossrv#4, e32-rs#8 (merged 2026-11-21). **Exit:** Every site fixed or marked safe; STDTEST's `smp` checks fail before and pass after on the Pixel.
- **US6a**: CI baseline on QEMU `virt` (our kernel, 4 × Cortex-A55): C: fixture, R0–R3, the seven named `smp` checks, PASS markers. Record the US1 baseline: E32 hashes, sizes, 5 Pixel boot medians, AArch32 CRC/AES/SHA known-answer tests on both clusters. A time-boxed Syborg `-cpu max,has_el2=off` spike. *Where:* build `.github/workflows/build.yml`, kernel `tools/test-fshell-qemu.py`, e32-rs#13, browser#17. **Exit:** The US1 payload is green on `virt`; baseline numbers below. **Done 2026-11-25, [results below](#us6a-results-2026-11-25)**.
- **US2**: euser, efsrv, hal as ARMv8-A AArch32 (`-march=armv8-a+crc+crypto -mfloat-abi=softfp`, A9 + `__SMP__` profile), through one target setting; [three blockers first](#us2-what-to-fix-first). *Where:* build `toolchain/symcc`, `emitter/*.py`; kernel euser; build#46 (**merged 2026-11-21**). **Exit:** Pixel RAM boot and `virt`; export/ordinal/stub/layout diff clean; TLS and nested-TRAP FP tests; R0–R3, `smp` 3/3; X-plore and Frozen Bubble; size and boot time against the baseline.
- **US6b**: UI CI parity: neoui's Syborg tap, gesture, app-switch and old-app assertions ported to `virt` (pointer input, 539×1079). *Where:* neoui `syborg.yml`, `symbian/taps.sh`, kernel `qemu_variant`; kernel#40, legacy#8, build#60, neoui#36. **Exit:** Same assertions and screenshots on `virt`; then the Syborg user-side jobs retire. **Done 2026-11-25, [results below](#us6b-results-2026-11-25)**.
- **US3**: The rest of the 2010 ROM (P.I.P.S., ESOCK, graphics, middleware, old-app providers) through the same setting; rebuild the reachable GNU runtime members. *Where:* build#52, ossrv#6 (**merged 2026-11-22**). **Exit:** Fresh full build: no rejected relocations, lost ordinals or new stubs; full UI, old apps, 15-min browser soak, R0–R3, `smp`, CI. **Done, [results below](#us3-results-2026-11-22)**.
- **US4**: Rust and the browser on one `armv8a-symbian-eabi.json` (`llvm-target armv8a-none-eabi`, `llvm-floatabi soft`, `max-atomic-width 64`, `+v8,+thumb2,+neon,+crc,…`, `c-enum-min-bits 32`, ARM state): real atomics, `Arc`, NEON. `e32` picks its runtime by feature, not `target_os`; `e32-sys` uses `fence(Acquire)`; NEOWB1's FP test fixed first. *Where:* e32-rs, neoui, phone, files, neohw, browser. **Exit:** Both build-std modes; R0–R3, NEOWB1 6/6, MIXTEST 225, 64-bit atomic stress, `smp` 3/3, browser soak; neoui ns/px before/after (smooth-ui S4 exit). **Done 2026-11-25, [results below](#us4-results-2026-11-25)**.
- **US5**: Clean-up: drop the ARMv5TE paths and aliases; docs (rust-integration, port-map, CLAUDE.md ABI rules). *Where:* build, docs. **Exit:** One user-side ABI; phone and CI run identical user E32 hashes. **Done 2026-11-25, [results below](#us5-results-2026-11-25)**.

US0 and US1 are done (merged 2026-11-21, installed as `2026-11-20-finchmane`); US2 (2026-11-21), US3
(2026-11-22), US4 and US5 (2026-11-25) are merged: every 2010 C++ and every Rust user-side image is ARMv8-A AArch32,
and CI and the phone build the same E32 bytes; US6a and US6b (2026-11-25) put the CPU known-answer tests, the `smp`
checks and neoui's UI checks into CI on QEMU `virt`: every stage is done. The order was US6a → US2 → US6b → US3 →
US4 → US5; about 18–32 working days. Each stage builds one user payload and boots it with `neo kernel qemu` and
`neo kernel bonito` from the same volume (`SIS=xplore,frozenbubble`, `ROFS_CORE='\.dll$'`); budgets against the US1
baseline: size +5 %, boot median +10 %. Afterwards, only with a measured gain: an ARMv8 CPU profile in `cpudefs.h`
(`LDA`/`STL` in `atomic_32_v6.h`/`uc_utl.cia`, `CRC32` in `Mem::Crc32`). Measured 2026-11-26: CRC32 ships, LDA/STL
doesn't ([results below](#armv8-profile-results-2026-11-26)).

The seven checks, run three times, must each print `7 ok, 0 failed` (`stdtest smp` alone selects nothing):

```text
stdtest smp_printf_g smp_condvar_timeout smp_static_init smp_once smp_stdio smp_shared_fd smp_sem_timeout
```

## ARMv8 profile: results (2026-11-26)

kernel `armv8-profile`, build `armv8-profile`, e32-rs#15 (NEOBENCH).
- **The profile:** `cpudefs.h` gets `__CPU_ARMV8A__`, which symcc now selects in place of `__CPU_CORTEX_A9__`. It
  defines everything ARMv7 has, and `__CPU_ARM_HAS_CRC32` under `-march=…+crc`. `Mem::Crc32` uses `crc32b`/`crc32w`;
  the table it replaces is the reflected IEEE polynomial with no inversion, which is exactly the instructions' update.
- **The yardstick:** NEOBENCH.EXE (e32-rs `symbian/neobench.cpp`, merged; it runs in e32-rs's virt CI for its checks).
  - It pins itself to each CPU and gives the median of 5 runs of: `RFastLock` Wait+Signal, `__e32_atomic_*32`, a
    64-byte alloc+free, and `Mem::Crc32`. It also runs one thread per CPU on a shared lock and on the shared heap.
  - It checks `Mem::Crc32` against a bitwise reference: the check value, plus every length 0–64 at every alignment.
- **The Pixel A/B** (RAM boots of one image each from one volume, `ROFS_CORE='\.dll$|NEOBENCH'`, 5 boots each):
  - A: main, the A9 profile;
  - B: the ARMv8 profile with LDA/STL (load-acquire, store-release, the acquire/release RMWs and `RFastLock`) plus
    CRC32.
  - The bar (owner): ≥10 % on both clusters for the part's own euser function, and no regression in the boot median,
    `smp` ×3 or MIXTEST.

| ns per call (median) | A55 A | A55 B | A75 A | A75 B |
|---|---|---|---|---|
| `Mem::Crc32` 16 B | 80.8 | 14.2 (−82 %) | 494 | 56.7 (−89 %) |
| `Mem::Crc32` 156 B (an E32 header) | 741 | 85.9 (−88 %) | 4700 | 444 (−91 %) |
| `Mem::Crc32` 4 KB | 19,197 | 1,813 (−91 %) | 123,057 | 6,928 (−94 %) |
| `RFastLock` Wait+Signal | 38.6 | 35.7 (−8 %) | 219 | 174 (−21 %) |
| `User::Alloc`+`Free` 64 B | 183 | 175 (−4 %) | 648 | 485 (−25 %) |
| `load_acq32` / `store_rel32` | 8.7 / 9.9 | 8.1 / 9.9 | 50.0 / 60.0 | 13.3 / 16.6 |
| `add_acq32` / `add_rel32` / `add_rlx32` | 17.5 / 19.3 / 16.9 | 16.9 / 17.5 / 16.9 | 110 / 100 / 84.5 | 84.5 / 84.5 / 84.5 |
| contended lock / heap, 8 threads (kops/s) | 94 / 47 | 94 / 48 | | |

- **What the table shows:**
  - On the A55, a DMB costs under 1 ns uncontended (`add_acq` against `add_rlx`). Contended, the semaphore path
    dominates.
  - The A75 numbers ran with the gold cluster unboosted (fa12, 2026-11-26: it sits at 300 MHz unless touched), so
    there a DMB is 15–25 ns.
- **Boot median** (fastboot boot to `neoui: boot OK`, 5 boots each): 14.8 s A, 14.8 s B. `smp` 7/7 three times and
  MIXTEST all ok on both.
- **Verdict:**
  - **CRC32 ships**: 8–11× faster.
  - **LDA/STL doesn't**: the lock is −8 % and the heap −4 % on the A55, under the bar. The atomics and `RFastLock`
    stay as on main.
  - Re-measure LDA/STL once the gold cluster has a held boost; on the A75 it gained 16–25 %.
- **The Codex review** of the LDA/STL code (kept on the branch's history) found two contract breaks. Both were fixed
  before the verdict, and they are recorded here for a future attempt:
  - Symbian's `acq` orders the whole RMW, write included, before later accesses, and LDAEX orders only the read: the
    acquire RMWs need their DMB.
  - A release CAS whose compare fails stores nothing, so it has no STLEX: it needs its leading DMB.
  - Only `load_acq`/`store_rel` (LDA/STL), the release RMWs that always store (STLEX) and `RFastLock` are valid
    without DMBs.

## US6a: results so far (2026-11-21)

- **The driver:** kernel#33 gives `test-fshell-qemu.py` `--cdrive` (pushes the build's drive=c EXEs to C:) and
  `--run` (runs a program in fshell, prints its exit status).
- **CI:** e32-rs#9 boots the same ROM on `virt` after Syborg and checks R0–R3 and NEOWB1 there. First run: neohello 0,
  neor1 42, neopanic `Panic RUST`, neotest 12/12, neor1c 42 (pushed to C:), neocli 9/9, **NEOWB1 6/6** (it needs our
  kernel, so it never ran in CI before).
- **SMP on virt** (atlas, the `2026-11-20-finchmane` user side with the eshell console): the seven `smp` checks print
  `7 ok, 0 failed, 0 skipped`. QEMU on an x86 host orders memory more strongly than the Pixel, so the phone stays the
  real test of ordering; `virt` catches crashes, hangs and lost wake-ups.
- **Syborg with an ARMv8 CPU:** the 2010 Syborg ROM (ARMv5 user side) boots with `-cpu max,has_el2=off` as on the
  Cortex-A8 (symbian-qemu#1, build#45), but the ARMv8 user side doesn't (above): Syborg is dropped.
- **Size baseline** (`2026-11-20-finchmane`, bonito flash image): core ROM 255 E32 images, 13,903,220 bytes
  (`romsect.bin` 13,337,812); ROFS 48 E32 images, 41,433,068 bytes (`rofs.img` 50,278,808); `boot.img` 6,569,984.
  `euser.dll` 431,648, `efsrv.dll` 60,436, `hal.dll` 4,960. Per-image list with SHA-256: atlas task `us1`,
  `logs/baseline-e32.txt`.
- **Boot time** (2026-11-22, `fastboot boot` to neoui's `boot OK`, 5 RAM boots each): `2026-11-22-tapirtail` test image
  15.2 s median (15.2, 15.2, 15.2, 15.2, 15.5).
- **Done 2026-11-25:** the CPU known-answer tests and the `smp` checks in CI, [below](#us6a-results-2026-11-25).

## US6a: results (2026-11-25)

e32-rs#13 and browser#17:
- **NEOCPU.EXE** (e32-rs `crates/neocpu`) pins its thread to each CPU in turn (`EKernelHalLockThreadToCpu`; new
  `e32::thread::{cpu_count, lock_to_cpu, unlock_cpu}`). On each CPU it runs the AArch32 instructions through the
  `core::arch` intrinsics and checks known answers:
  - CRC32/CRC32C (`crc32{,c}{b,w}`, "123456789");
  - AES-128 (FIPS-197 B and C.1, `aese`/`aesmc`/`aesd`/`aesimc`, both ways);
  - SHA-1 and SHA-256 (FIPS 180-2 "abc" and the 448-bit message).

  It prints each CPU's line while still pinned, and the console's `N:` prefix (the CPU that wrote the line) shows
  the pin held. The same code is a host unit test on Apple silicon (AArch64).
- **Pixel** (CPUs 0–5 A55 `0x803`, 6–7 A75 `0x802`, monitor `cpus`): `cpu 0` … `cpu 7: crc32 ok aes ok sha1 ok sha256
  ok`, `neocpu: 8 cpus, 32 passed, 0 failed`, each line from its own CPU. On `virt` (4 × A55) it gets 16/16, and
  e32-rs's CI checks that.
- **The `smp` checks in CI:** browser's new `virt` workflow builds STDTEST and MIXTEST with the `neosymbian`
  toolchain (a sparse clone of NeoSymbian/rust's `library/`, the workspace narrowed to the two crates). It runs the
  seven checks three times (`stdtest: 7 ok, 0 failed, 0 skipped`, about 3 min each under TCG) and MIXTEST
  (`mixtest: all ok`) on `virt`.
- **The Pixel, same day** (the US6b kernel, US5 Rust set + NEOCPU, 26,169,344-byte RAM boot): `smp` `7 ok, 0 failed`
  three times, UI up, LTE registered, Wi-Fi connected, no faults.

## US6b: results (2026-11-25)

kernel#40, legacy#8, build#60, neoui#36 (the kernel diff reviewed with Codex `gpt-6.2-astra`):
- **`virt` has a screen, touch and keys:**
  - The framebuffer is 539x1079 (half the Pixel), shown on QEMU's `ramfb` through fw_cfg DMA (`virt_assp/a64_ramfb.cpp`),
    so QMP `screendump` and VNC see it.
  - `virt_assp/virtio_input.cpp` drives the virtio tablet and keyboard. The tablet's 0..0x7fff becomes screen pixels
    with Syborg's `v * size / 0x8000`; the events go through `Kern::AddEvent` as the Pixel's touch and keys do.
  - `VNC=:0 neo qemu 3600` opens it on `127.0.0.1:5900`.
  - Known limit: QEMU's VNC scales X against its 16-pixel-padded surface (544), so a mouse click near the right edge
    lands up to about 5 px left. Scripted taps (QMP) hit every pixel exactly.
- **The runner:** `ui-qemu.py` takes over from symbian-qemu's `run-syborg` (in the kernel's `tools/` at first, in
  NeoSymbian/neoqemu with `run-qemu.sh` since 2026-11-25). It reads the same
  script language, `abs X Y` positions the tablet, and it saves a PNG.
  - An `expect` matches from where its action began, in any order: with 4 CPUs, an app's reaction and neoui's
    `tap from` line come in either order.
  - QEMU 11.1's `ppm_save` pads odd-width rows to pixman's 4-byte stride (1620 for 1617 bytes); the runner reads
    them that way.
- **neoui's `virt-taps` CI:** the three Syborg boots with the same assertions (the screen check on `fb.png`), green on
  atlas. The spec had drifted since it last ran on Syborg:
  - the AArch64 kernel logs `[proc] NAME[uid]0001 starts`;
  - neotest's `fs_share` needs NEOSRV;
  - the legacy bridge had stopped logging `legacy: raw` with the key pads (restored, legacy#8);
  - old apps draw their own title bar, so Back is the left-edge swipe;
  - NEOPHONE v2 opens on its dial pad (two Backs);
  - the Thumb map has no `menu` gesture.
- **The eshell ROM is unaffected:** `test-fshell-qemu.py` PASS and neotest 13/13 with the new devices.

## US5: results (2026-11-25)

build#56 #58 #59, kernel#39, legacy#7, neoui#35, neohw#16, files#13, phone#9, browser#16, NeoSymbian/mozjs#4
(designed and reviewed with Codex `gpt-6.2-astra`):

- **Same bytes, checked:** every build writes `out/e32-hashes.txt` (sha256, size, name of each E32 image) and
  `tools/e32_hashes.py compare` checks two builds; `neo kernel` writes the board's `user/e32-manifest.txt` (each E32
  its Z: gets, core or ROFS). A clean GitHub CI build and a clean atlas build of one commit made the same 286 images,
  byte for byte. `fshell.exe` no longer embeds the build clock (its version names the pinned source), the one
  difference between two builds before.
- **ARMv5 leftovers:** the stubs, import veneers and DLL entry assemble as ARMv8-A (`USER_ASM`; the DLL entry's
  padding is `mov r0, r0`, the ARMv5 nop word); one `GNU_ARCH` names the kept GNU helper multilib (libgcc/libsupc++
  and the final links stay ARMv5, owner 2026-11-22); the duplicate `V8_FLAGS` and euser's `-D__MARM_ARMV7__` are gone.
  Cold builds before and after: all 286 images identical.
- **Syborg is gone from the build:** `neo rom` no longer builds the 2010 Syborg kernel and `minigui.rom`
  (`scripts/build-user-manifest.sh` writes the same `.ekern-build/rombuild.args`, identical, 888 lines); deleted:
  the Syborg kernel scripts and glue, the bootstrap translator, the whole-ROM writer, `boot.sh`, `neo boot`,
  `neo live`, `symcc -k` (its user flags unchanged). legacy's `mif.py` takes `uid_checksum` from
  `emitter/e32image.py` (legacy#7). neoui's Syborg tap job became the `virt-taps` workflow (`.github/workflows/virt-taps.yml` running `symbian/taps.sh`, US6b).
- **Rust:** the "Arc needs compare-and-swap" workarounds are `Arc` now (neoui Wi-Fi and USB debugging, neohw GNSSD
  and WIFID, Files' job slot); the browser SDK's wrappers are `armv8-symbian-*` (regenerate with
  `tools/symbian-sdk.sh`); Settings > About says ARMv8-A.
- **Kept on purpose:** the ARMv5 GNU helpers (and cxxrt's libstdc++ members), `ECpuArmV5` in E32 headers,
  `__MARM_ARMV5__` (sources and frozen `.def`s), `R_ARM_V4BX`, the SWP emulation and the ARMv5 `a32test`.
- **Pixel** (RAM boot, 27,975,680-byte image, 307 E32 images in its manifest): UI, LTE, Wi-Fi with the internet
  check, `stdtest smp…` `7 ok, 0 failed` ×3, MIXTEST all ok (225), About, a Files copy, the browser, a call, an SMS,
  X-plore and Frozen Bubble; no panic. CI (build#59's run) and the phone's build: the same 286 C++ E32 images; the phone adds its 20 Rust EXEs.
- **Seen, not US5:** after USB debugging is switched off and on, fshell keeps exiting -18 (the US4 image does the
  same; known-issues).

## US4: results (2026-11-25)

e32-rs#12, neohw#15, neoui#34, phone#8, files#12, browser#15, NeoSymbian/mozjs#3, build#55:

- **Targets:** e32-rs `targets/armv8a-neosymbian-eabi.json` (no_std) and its std twin `armv8a-symbian-eabi.json`
  (`os symbian`, `target-family unix`, `has-thread-local false`), identical codegen: `llvm-target armv8a-none-eabi`,
  ARM state, `+v8,+thumb2,+neon,+fp-armv8,+d32,+crc,+aes,+sha2,-soft-float,+strict-align,+no-movt`,
  `llvm-floatabi soft`, `c-enum-min-bits 32`, `max-atomic-width 64`. Two names, because e32 picks its runtime by
  `target_os` and no_std dependencies (Slint's) must not see `unix`. Each repo keeps a byte-identical copy; `cargo
  arm` builds it everywhere (`cargo clippy-arm` for clippy); the `armv5te-none-eabi` and ARMv7 `arm7` builds are gone.
  Every EXE links one e32 (206b6c2).
- **Checked in the output:** only R_ARM_ABS32/CALL/JUMP24/PREL31 (+ TARGET1 in `.init_array`, V4BX) relocations, no
  GOT/TLS (NEOWEBE's second-pass ELF too); ARM-state `svc`; `ldrexd`/`strexd` for 64-bit atomics; a Rust
  `extern "C" fn(f64, i32, f32) -> f64` takes r0:r1, r2, r3 and returns r0:r1 (GCC softfp).
- **e32 fixes for real threads** (Codex review): the heap takes its kernel mutex before forming `&mut State` and
  publishes its lock after init; `sync::Mutex` refuses re-entry with `Exec::MutexIsHeld` (the kernel mutex is
  recursive) and its guard is `!Send`; `acquire_barrier` is `fence(Acquire)`. portable-atomic now uses native atomics;
  `cs.rs` stays for `once_cell::sync`; the heap keeps one kernel-mutex round trip per alloc (a fast lock only with a
  profile).
- **Tests:** NEOWB1 `fp_threads` keeps fill/spin/blocking wait/dump in one asm block; neotest `atomics` (8 threads x
  `Arc`, `AtomicU64` across 2^32, a CAS lock). e32-rs CI on QEMU `virt`: neotest 13/13, NEOWB1 6/6, NEOTRAP 4/4 (its
  `.fpu vfpv2` had broken the nightly since US3: fixed with `general-regs-only`).
- **Browser:** the SDK wrappers take symcc's flags (`-march=armv8-a+crc+crypto -mfloat-abi=softfp -marm`, A9 + SMP
  defines) and headers refreshed from the US3 build (the `setjmp` fix reaches FreeType & co.); cxxrt keeps the ARMv5
  libstdc++ pieces (MOVW/MOVT in the v8 multilib); mozjs matches any `-symbian-eabi` target.
- **Pixel** (RAM boot, `boot.img` 26,157,056 bytes; NEOWEBE on C:): UI, LTE, Wi-Fi; STDTEST `smp…` `7 ok, 0 failed,
  0 skipped` x6; MIXTEST `all ok` (225 layout checks; std threads → C++ TRAP → Rust); NEOGET fetched the 61.7 MB
  engine over Wi-Fi; the owner browsed (ARMv8 NEOWEBE), took a call, sent an SMS (delivery report), opened apps.
  Boot median 15.1 s (unchanged). **neoui's home screen (2,332,800 px) renders in 32 ms instead of 68–72 ms**
  (13.8 vs 29–31 ns/px; the copy, ~5 ms, is unchanged).
- **Not on the phone:** the neotest `atomics` test and NEOWB1 (not in the UI ROM; they ran on `virt`).

## US3: results (2026-11-22)

build#52 (`ad7f8807`) and ossrv#6 (`4337f805`), compared with `2026-11-22-tapirtail` (the same sources, ARMv5TE):

- **One setting:** `toolchain/symcc` builds all user-side C++ as `-march=armv8-a+crc+crypto -mfloat-abi=softfp
  -mword-relocations -mno-unaligned-access`, A9 + `__SMP__` profile: the 276 step-19 components plus efile, estart,
  eshell and elocal. The 2010 Syborg kernel build (`symcc -k`) stayed ARMv5 (deleted in US5).
- **FP registers across a leave or `longjmp`** (d8–d15 are callee-saved; TTrap and `jmp_buf` are frozen):
  - TRAP/TRAPD/TRAP_IGNORE: `NeoTrapFp` (US2, overlay `e32cmn.h`).
  - `__ASSERT_ALWAYS_NO_LEAVE` (`e32std.h`, a hand-expanded TRAP; its leave path panics): overlay `e32std.h`.
  - stlport `_STLP_TRY` (a hand-expanded TRAP; unused in the ROM today): `NeoTrapFp` under `NEO_TRAP_FP`.
  - P.I.P.S. `setjmp`: `<setjmp.h>` wraps it in a statement that tells GCC its return clobbers d8–d15, so the caller
    saves them in its prologue (checked in the code: `vpush {d8-d15}` / `vldm`); `jmp_marm.cia` undefines the macro.
  - `build_mmp` prints `! VFP code calls TTrap::Trap` for any image with a hand-expanded TRAP left (none) and
    `. calls setjmp` for setjmp callers.
- **Build:** 276/276 ACCEPTED; per-image export counts, link stubs and the 157 panic stubs identical to tapirtail; no
  rejected relocation. `romsect.bin` 13,176,612 bytes (−1.2 %), `rofs.img` 54,584,252 (−0.02 %).
- **Pixel** (RAM boots): UI, LTE, Wi-Fi; `stdtest smp…` `7 ok, 0 failed` every run (4 runs); X-plore and Frozen
  Bubble; NEOWEB browsing; an incoming call and an SMS (delivery report back). Boot median 15.1 s (15.1, 15.1, 15.2,
  15.1, 15.2) against tapirtail's 15.2 s. CI (`build`) green.
- **The GNU helpers stay ARMv5** (owner 2026-11-22): the links take the root libgcc/libsupc++. Measured, the C++
  images link only the EHABI unwinder (`unwind-arm`, 279 images), `operator new/delete`, `__cxa_pure_virtual`,
  64-bit division and int64↔double conversion (`__aeabi_l2d` etc.; ARMv8's VFP has no such instruction); 32-bit
  division and FP arithmetic are inline. The toolchain's v8 multilib is Thumb and carries MOVW/MOVT in exactly those
  members (`unwind-arm` 14, `new_op`/`pure`/`guard`/`eh_*`), so moving needs a GCC-source rebuild with
  `-mword-relocations`: worth it only if a profile shows 64-bit division or the unwinder hot. Soft-float and 32-bit
  divide helpers are linked only by the Rust EXEs (ARMv5 until US4) and by drtaeabi/dfpaeabi (they provide them to
  RVCT-built apps).
- **Seen, not US3:** X-plore panics `EUSRNIMP` (a legacy panic stub) after a menu tap, the same on tapirtail
  (known-issues).

## US2: what to fix first

1. **Runtime library relocations.** The v8 multilib (`thumb/v8-a+simd/softfp`) has `libgcc.a`/`libsupc++.a`, but
   their members carry `R_ARM_THM_MOVW_ABS_NC`/`MOVT_ABS` relocations (10 + 10 and 170 + 170), which the E32 writer
   rejects (`build/emitter/elf.py:269`); some stay reachable from `__cxa_throw`. Rebuild the reachable members with
   `-mword-relocations -mno-unaligned-access` (as the browser SDK, `browser/tools/symbian-sdk.sh`); the root
   (ARMv5) members only as a bridge. Check `Tag_ABI_VFP_args`, enum and `wchar_t` attributes on what is linked.
2. **TLS.** The A9 profile turns on `TLocalThreadData` (`u32std.h:763`) and moves heap, active scheduler, trap handler
   and DLL TLS to it. The emitter's euser source list lacks `euser/epoc/arm/uc_data.cpp` (`DllTls`, `DllSetTls`,
   `DllFreeTls`): add it and reject any new panic stub.
3. **FP registers across a leave.** With softfp, GCC keeps live values in `d8`–`d15` (callee-saved). `Trap`
   (`uc_trp.cia:44/90`) and P.I.P.S. `setjmp`/`longjmp` (`jmp_marm.cia`) save only core registers, so a leave can return
   with clobbered FP registers. Preserve them without growing the frozen `TTrap`/`jmp_buf`, with nested sentinel tests
   through TRAP, `longjmp` and the RVCT/EHABI leave path.

Also, measured: no exported struct changes with `__SMP__` (`RFastLock` 8, `RReadWriteLock` 40, `CActive` 28,
`RHybridHeap` 744 bytes under v5, v8 UP and v8 SMP). The MMP parser keeps its `MARM_ARMV5`/`EABI` macros
(`emitter/mmp.py:41`): they select sources and `.def` files, not the CPU. The 16 `-march=armv5te` sites in
`emitter/*.py` and the `.cia` override in `build_euser_device.py` become one `USER_TARGET_FLAGS` in `toolchain/symcc`.

**Old apps, still to test** (kernel side is set: `CP15BEN=1`, `A`/`ITD`/`SED` clear, FP on, `a64boot.cpp:612`):
SWP byte/word/contention on the phone (QEMU executes SWP itself, so only the Pixel tests the trap path); VFP short
vectors (`FPSCR.LEN`/`STRIDE`) are gone in ARMv8 and not emulated; the alignment fix-ups ignore `SETEND`. Act on these
only with a failing app or fixture.

## US1: the audit

Checked: euser and the kernel's user-visible paths, every `.cia` the emitter builds, the pinned 2010 packages (grep for
hand-written locks, `__e32_atomic`, `LockedInc`, `__sync`), P.I.P.S. (libpthread, backend, libc), and the Rust crates.

**Fixed** (branches `user-side-smp-us1`; test: STDTEST's `smp` group, browser `std/stdtest/src/smp.rs`):

| # | Where | What was wrong |
|---|---|---|
| K1 | kernel `euser/us_rwlock.cpp` | `RReadWriteLock` took the lock with a release CAS and gave it up with an acquire CAS (upstream 2010 bug) |
| K2 | kernel `arm64/a64e_a32fix.cpp` | SWP emulation had only a trailing DMB; old binaries use SWP to release locks too |
| P1 | ossrv `backend` `fdesc.h`/`fdesc.cpp` | Descriptor dup count `++`/`--` on every read/write, from any thread |
| P2 | ossrv `backend` `ftable.cpp` | fd-table lookups, dup and detach without `iFidLock` (CArrayPtrSeg lookups even write its cache) |
| P3 | ossrv `libpthread` `condvar.cpp` | A timed wait that timed out after a signal took its node freed the node under the signaller |
| P4–P6 | ossrv `libpthread` `mutex.cpp`, `condvar.cpp`, `pthread_once.cpp` | Static initializers and `pthread_once` published and tested state without acquire/release |
| P7 | ossrv `libc` `stdio/findfp.c` | `__sfp()` had an empty lock: two threads could take one FILE |
| P8 | ossrv `libc` `gdtoa/misc.c` | `pow5mult`'s cache was published before it was complete |
| P9–P10 | ossrv `libpthread` `sem_*.cpp` | A post racing `sem_timedwait`'s timeout left a token too many; error paths kept the mutex |
| P11 | ossrv `libc` `clock_funcs.cpp` | No ISB before the generic-timer read |
| P12 | ossrv `libc` `localeinfo.cpp`, `lnumeric.cpp`, `lmonetary.cpp`, `timelocal.cpp`, `setlocale.cpp` | Without `setlocale`, every `snprintf` reloads the system locale into 20/50-byte shared buffers, moving global pointers as cursors: two threads overflowed them into the backend heap (a TLS key node's `next` became garbage). Now one recursive lock |
| P13 | ossrv `libc` `neo_posix.cpp` (ours) | `pread`/`pwrite` emulation (seek, transfer, seek back) interleaved between threads on one fd |
| P14 | ossrv `libc` `stdio/fclose.c` | `fclose` released the FILE slot before destroying its mutex; another thread's `fopen` locked the mutex being destroyed |
| R1 | e32-rs `e32-sys` `TRequestStatus::get` | A completed status seen by polling had no acquire barrier |

**Before the fixes, on the Pixel** (main `dd7e573`): `smp_printf_g` killed threads (KERN-EXEC 0 and 3),
`smp_static_init` had 13,494 error returns, and `smp_shared_fd` aborted (KERN-EXEC 3, jumps to address 0) and hung
STDTEST. P12–P14 were found by these checks, after the audit.

**After** (build `0ae7e94`: kernel `d13d70ee`, ossrv `00d888e`, the Rust apps of every repo's main): all seven `smp`
checks pass 3 runs of 3 on the Pixel, no aborts; the UI ROM boots on Syborg; the modem stays on LTE.

**Old apps (K2, the SWP path), the same build with `SIS=xplore,frozenbubble` and the installed `ROFS_CORE='\.dll$'`
split, on the Pixel:** Frozen Bubble, X-plore and PerfMon run, with no panics or kernel faults. eshell quits with -1, as
it did before US1. (Without `ROFS_CORE` the old-apps launcher fails with -5 and X-plore panics in `aknskins.dll`: a
recipe mistake, not US1.)

**Found, not US1 (it happens on main too):** the first sockets of a process, made by 3 threads at once while ESock
starts, crash `c32exe.exe::ESock_DIP` (KERN-EXEC 3, null read) and C32Start reboots the phone (STDTEST
`smp_cross_thread_fd`). Probably what made NEOWEBE see EBADF on connect and on `/dev/urandom` in one session.

**Safe, nothing to do:** the rest of euser's sync now that its atomics have barriers (`LockedInc`/`SafeInc`,
`RCriticalSection`, `RHybridHeap`, TLS, the active scheduler); efsrv and hal have no `.cia`; the other 2010 packages only
call euser's atomics (gdi/textbase `hextree.cpp`, commsfw `User::LockedInc`); CP15 barriers are enabled at EL0; no
`__sync_*` anywhere. ARMv5TE Rust had no atomics at all (until US4) (`critical-section` is a kernel `RMutex`), and every hand-off
between threads goes through a kernel object.

**Left, recorded:** libstdcpp is built with `_STLP_NO_THREADS` (the browser doesn't link it); the backend's
signal-handler flag (`localif.cpp:607`, only with `SYMBIAN_OE_POSIX_SIGNALS`); `-fno-threadsafe-statics` in the mmp
components (as the 2010 build); the SWP emulation checks access and then accesses (`a64e_a32fix.cpp:38-59`).

## US0 recipe (done: build#41)

1. In `build/emitter/build_euser_device.py`, `_extra_flags_tu`, give the `.cia` files `-D__CPU_CORTEX_A9__ -D__SMP__`
   in place of `__CPU_CORTEX_A8N__`. Leave the C++ flags alone (`__SMP__` may change structs there; that's for US2).
2. Rebuild euser. Check that `armv8-symbian-objdump -d euser0.elf` shows `dmb` in `RFastLock::Wait`, `RFastLock::Signal`
   and `__e32_atomic_add_acq32`.
3. Test on the Pixel, RAM boot only: a UI ROM with `ROFS=1 EMMC_C=1 USBDEBUG=1 AUTOFASTBOOT=…`.
   - Browse with NEOWEB/NEOWEBE for 15 minutes, **without** `C:\neowebe.check`. Its whole-heap check runs on every
     command (300–600 ms each), so the browser crawls; keep it for finding where a corruption happens.
   - Pass: no KERN-EXEC 3 in RHybridHeap, and no abort or panic in a neowebe thread.
4. Check that nothing else broke: neotest and the neoui Syborg CI.
5. Merge, re-pin `build`, and install it on slot a (the owner's call). Every multithreaded process benefits.

## Parked: a 64-bit user side

This study considered AArch64 **ILP32** programs. The Neo EPOC release instead specifies native **LP64**
ELF64 and a separate Classic E32 ABI. The original investigation is retained below.
[Current dual-ABI design](../kernel/design/memory-and-abi.md)

Investigated 2026-11-21 (owner's question): AArch64 user code next to the old AArch32 apps.

- **Possible.** The CPUs pick AArch32 or AArch64 per thread on each return to EL0, so one process is one ISA. With
  32-bit pointers (ILP32, like the kernel), every struct, descriptor, IPC message and exec call keeps its layout, and
  both kinds of process talk to the same servers.
- **Found:** the kernel's vectors already save the same frame for AArch64 EL0, but `a64e_exc.cpp:369` rejects it
  ("there is no AArch64 user code"); exec calls come only from AArch32 SVC (ESR EC 0x11); the E32 CPU field
  (`f32image.h:37`) knows ARMv4/5/6 only. A Rust no_std ILP32 build works with a custom target spec
  (`llvm-target aarch64-unknown-linux-gnu_ilp32`, `ldaddal` atomics). GCC 14 `-mabi=ilp32` compiles, but the toolchain
  image has no ILP32 `libgcc`/`libsupc++`, GCC has no large code model with ILP32, and GCC 15 deprecated ILP32.
- **Why parked:** every library an old app uses stays AArch32 while 64-bit processes need their own copies; code
  reaches its data with PC-relative `ADRP`, but Symbian loads code and data apart (new E32 relocation types or a GOT
  in the code segment); euser's assembly needs rewriting. On the Pixel the gain over 32-bit ARMv8 is small.
- **When to revisit:** a target phone whose cores lack AArch32 EL0 (recent big cores). Old apps would then need a
  translator anyway. Stages if so: A0 kernel + loader proof with one Rust test EXE, A1 toolchain and relocations,
  A2 euser/efsrv/hal and Rust apps, A3 P.I.P.S., browser and servers.

## Risks

- **Kernel and user side out of step:** `__SMP__` on euser's C++ arrived with US2 (2026-11-21). Measured: no exported struct
  changes; `TLocalThreadData` comes with the A9 CPU profile, and the kernel already sets it up (`a64e_exec.cpp:162`).
- **Code size** grows a little with Thumb-2 + NEON and barriers. The ROFS limit is 256 MB (kernel `wb4-rofs`).
- **Old binaries:** apps built for ARMv5 keep their own inline SWP. They stay correct only while the kernel emulation
  is atomic (it is: an LDXR/STXR loop plus DMB).
