<!-- SPDX-License-Identifier: Apache-2.0 -->
# Roadmap: EKA2 on the Pixel 3a XL, to a daily phone with a Rust UI

Part of [the docs](README.md) · Status: active · Updated: 2026-12-18

**Goal:** a daily phone: calls, SMS, mobile data, Wi-Fi, a touch UI, and a battery that lasts a day.

How this page works:
- **Priorities** (hand-written) says what matters now and what blocks it. Each row links the stage that owns the work.
- **The board** (generated) lists every stage of every area. Each stage document owns its status in a `stages` block;
  `tools/roadmap.py` copies the blocks here, and the docs CI fails when this page is out of date. Change a status in
  the stage document, then run `python3 tools/roadmap.py`.
- The story of how the port got here (M1–M4, H0–H6, U1–U4, P1–P5, 2026-11-05 to 2026-11-27) is in
  [history/roadmap-log-2026-11.md](history/roadmap-log-2026-11.md).

## Fixed decisions

| Decision | Made by | Choice |
|---|---|---|
| Kernel | owner, 2026-11-28 (confirmed 2026-12-03) | Current EKA2 runs AArch64 ILP32. Neo EPOC targets LP64 with Classic E32 and native ELF64 on QEMU and bonito: GCC 15 deprecated ILP32, Rust ILP32 is tier 3 only, and cores from 2022 on have no AArch32 EL0. High RAM (NEK3) comes first, on ILP32. Through NEK7 the file server, loader and UI stay Classic, so a board still needs AArch32 EL0 on one core; SoCs without it wait for native system services (NEK8). [Delivery milestones](kernel/modernization.md#neo-epoc-delivery) |
| User side | owner | The 2010 Symbian user side at AArch32 EL0, built as one ARMv8-A AArch32 softfp flavour ([user-side/](user-side/README.md), US2–US5); old ARMv5/v6 S60 apps run unchanged. |
| UI | owner | A new Rust UI server (neoui, Slint software renderer) replaces the window server; system apps are Rust ([neoui-shell/](neoui-shell/README.md)). |
| Old apps | owner (2026-11-14) | Unmodified S60 `.sis` apps run in one guest window server inside neoui ([user-side/legacy.md](user-side/legacy.md)). |
| Driver language | owner, 2026-11-28 (confirmed 2026-12-03) | Current privileged drivers use C++ and assembly; user-side services use Rust. Kernel Rust is qualified on LP64 (`aarch64-unknown-none-softfloat`, tier 2), then replaces bounded kernel components after parity and timing tests. ILP32 Rust works through a custom target (2026-11-21 study) but is not the plan. [Rust design](kernel/design/rust.md) |
| Hardware reference | lead | Mainline Linux, postmarketOS and freedreno are read for register layouts and behaviour only; no code is copied (GPL vs EPL/Apache). |
| Release gates | audit (2026-11-09) | A supported release also needs the modernization gates KM0–KM6 ([kernel/modernization.md](kernel/modernization.md)). |

## Priorities

Ordered by the goal. The owner's working order (2026-12-07) is: the W7 UI closeout, then mobile data (C10 with D13), then USB on installed builds (with host authorization), then a day on battery. State is copied by hand from the
board below, so check the board when they differ.

| # | Outcome | Owning stage | State | Next gate / blocker |
|---|---|---|---|---|
| 1 | Mobile data over LTE | [C10a–C10e](hardware/modem.md#c10-mobile-data), [D13](neoui-shell/settings-data.md) | active | C10a–C10d done 2026-12-08 (NEONET + rmnet, IPv4 and IPv6, all of D13); C10e's SIM run passed on IPv4, IPv6 and call/SMS during data left (needs a SIM); C11 (VoLTE) is go/no-go after it |
| 2 | A day on battery | [D8](hardware/README.md), [D2](hardware/README.md), [C12](hardware/modem.md) | open / active | Suspend and resume, overnight idle (D8); fuel policy and thermal shutdown (D2) |
| 3 | Calls that hold up | [C7](hardware/modem.md) | done | Its exit test, a 24-hour run, was never done |
| 4 | Install a big system image | [FS7](storage/filesystem.md) | active | Step 2: `fastboot flash system_b` on the inactive slot (owner's OK) |
| 5 | USB on installed bonito for charging, files, photos and authorized debugging | [USB modes](developer-tools/usb-modes.md), [NEK6](kernel/modernization.md#neo-epoc-delivery) | open | Qualify enumeration after installed cold boot (KRN-027). Raw disk export (FS6) is parked |
| 6 | Top panel: control centre, lock screen | [TP7–TP9](neoui-shell/top-panel.md) | done | Built in the finishing plan's W1–W2, Pixel-verified 2026-12-02 |
| 7 | Settings complete | [LG0–LG2, V3](neoui-shell/settings.md), [D11](neoui-shell/settings-data.md) | active | LG0–LG3 done (W4–W6); left: V3 canvas sync, the SIM PIN change test on a spare SIM (owner) |
| 8 | Media: background play, video | [TP3](neoui-shell/top-panel.md), [FA9 M1b, FA12, FA12b](apps/files/README.md) | active (TP3, FA9 M1b done) | FA12b step 1: check files `fb90512` on the Pixel ([video-sync.md](apps/files/video-sync.md)) |
| 9 | Browser services | [WB6](apps/browser/README.md), [WB10](apps/browser/wb10-round.md) | active | Certificate store, cookie rule, saved passwords; WB10b/d/e/f/k left; the engine's address-bar crash and handle growth ([known issues](known-issues.md)) |
| 10 | Old S60 apps | [L1, L2, L5](user-side/legacy.md) | active | The explicit guest handshake; X-plore copy and rename |
| 11 | Smoothness | [DP0–DP5](hardware/display.md), [GX0–GX11](hardware/gpu.md), [GL0–GL4](hardware/gpu-mesa.md), [M4](kernel/README.md) | done / active | GPU + display program done 2026-12-18 (release 2026-12-18-yakquill): vsync and planes, the shell on planes and the GPU, video with no copy, the browser on OpenGL ES at ~30 fps, the GPU starting at boot. Left: tickless idle and a CPU governor (M4) |
| 11a | GPU follow-ups | [GL5](hardware/gpu-mesa.md), [GX10](hardware/gpu.md) | open / parked | GL5: 60 fps browser scrolling, CSS animations on the compositor, no animation of off-screen images; cached-coherent GPU buffers; GX10 (the 6T's Adreno 630) parked |
| 12 | Bluetooth | [B0](hardware/bluetooth.md) | open | GENI UART and HCI: a valid version answer after a cold boot |
| 13 | GNSS first fix | [GN3, GN5](hardware/gnss.md) | parked | Paused by the owner; GN3's phone re-test first |
| 14 | The OnePlus 6T | [OP14](hardware/devices/fajita.md) | open | OP0–OP13 done: installed in slot b (2026-12-05), Sailfish kept on slot a; left: OP14 (USB-C headphones) |
| 15 | Release readiness | [NEK0–NEK7](kernel/modernization.md#neo-epoc-delivery) | open | NEK0 qualifies test gates that fail when a guest omits results (KRN-022) |
| 16 | NeoStore | [ST0–ST11](apps/store.md), [ST12–ST16](apps/store-system-apps.md), [ST17–ST19](apps/store-ci-publishing.md) | active | Done by 2026-12-17: ST0, ST2, ST7–ST10 (the NeoStore app installs and rates apps on the phone, SisRegistry, links from Files and Settings), ST12, ST14, ST16 (all 13 built-in apps signed on Dev). Next: ST13 + ST15 (system updates in NeoStore), ST3–ST5 (`.npk`), ST17–ST19 (publishing from CI), ST11 |

## The board

<!-- board -->
### Kernel

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| M1 | nkernsa clean on the phone | ✅ done | 2026-11-06 | Pixel: whole suite failures 0x0, skmpar too; rare QEMU-only failures are KRN-018 | [kernel/](kernel/README.md) |
| M2 | Full kernel (ekern) on QEMU and the phone | ✅ done | 2026-11-06 | ekern-backend M4.2–M4.7: 8 CPUs, user mode, 2010 user side; NEK0 qualifies e32test groups | [kernel/](kernel/README.md) |
| M3 | The 2010 user side boots | ✅ done | 2026-11-06 | eshell on the phone screen (7f63ec2), then neoui as the shell (366f63d) | [kernel/](kernel/README.md) |
| M4 | Performance | 🔵 active | 2026-11-26 | done: big.LITTLE balancing, DTB RAM map, CPU boost HAL (kernel#44); open: tickless idle, governor (64-bit TPhysAddr moved to NEK3) | [kernel/](kernel/README.md) |
| NEK0 | Reproducible baseline | ⬜ open | 2026-11-28 | KM0, KRN-022. Delivered by NB1 (runner, kernel CI), NB2 (stamps, map, object names) and BLD0 (inventory); closes when those are done and the Classic workload, image hashes, expected counts and negative runner controls are captured | [kernel/modernization](kernel/modernization.md) |
| NEK1 | Read-only disk discovery and durable I/O | ⬜ open | 2026-11-28 | KM1, KRN-007–010. Extract one MBR classifier. Verify zero probe writes and device flush errors through existing F32 APIs | [kernel/modernization](kernel/modernization.md) |
| NEK2a | Layout prep, no file moves | ⬜ open | 2026-12-03 | KM4/5, KRN-026. After NB2. Per-board source manifest and `-MMD` dependency files in both builds (CI fails on a built file the layout drops), path-derived object names, one kernel path map for build, legacy, e32-rs and browser, the 25 identical Qualcomm files shared; boot parity | [kernel/modernization](kernel/modernization.md) |
| NEK2b | Move to the Neo EPOC layout | ⬜ open | 2026-12-03 | KM5. After NB4, before NEK4. Tag `pre-layout-v2`, delete what the dependency files prove unused, then move one component per commit to the Neo EPOC layout (`kernel/structure.html`); unify the 18 per-SoC Qualcomm pairs; `board.toml` last. Identical build inputs at every step | [kernel/modernization](kernel/modernization.md) |
| NEK3a | High physical frames on the ILP32 kernel | ⬜ open | 2026-12-03 | KM2/3, KRN-014. Frames above 4 GiB usable, total still under the 2 GiB clamp; gate: patterns hold in frames above 4 GiB, bonito reports about 2,047 MB | [kernel/modernization](kernel/modernization.md) |
| NEK3b | Retire the 2 GiB clamp | ⬜ open | 2026-12-03 | KM2/3, KRN-033. 64-bit RAM accounting and Classic saturation; gate: more than 2 GiB committed | [kernel/modernization](kernel/modernization.md) |
| NEK4a | LP64 nanokernel | ⬜ open | 2026-12-03 | KM3. nkernsa at SMP 1/2/8 on QEMU prints `failures: 0x0` and QEMU exits 0; then on bonito | [kernel/modernization](kernel/modernization.md) |
| NEK4b | LP64 ekern, no user side | ⬜ open | 2026-12-03 | KM2/3, KRN-011/012. The `USERSIDE=0` image prints the a32test `[user] PASS` line at SMP 1/2/8 | [kernel/modernization](kernel/modernization.md) |
| NEK4c | LP64 ekern with the unchanged Classic ROM | ⬜ open | 2026-12-03 | KM2/3, KRN-019/033. `test-fshell-qemu: PASS`, STDTEST 7 ok ×3, `e32-hashes.txt` identical to the ILP32 build's; boot time, free RAM and IPC round trip within budget of the NEK0 baseline | [kernel/modernization](kernel/modernization.md) |
| NEK4d | LP64 on bonito | ⬜ open | 2026-12-03 | KM4. RAM boot: UI up, modem registers, Frozen Bubble and X-plore run, cancelled IPC | [kernel/modernization](kernel/modernization.md) |
| NEK4e | Kernel in the upper half (TTBR1) | ⬜ open | 2026-12-03 | KM2/3, KRN-013. NEK4's exit: the kernel links and runs from TTBR1, TTBR0 is per process, then NEK4a–d pass again so any truncated kernel pointer faults | [kernel/modernization](kernel/modernization.md) |
| NEK5 | Native ELF64 alongside Classic | ⬜ open | 2026-11-28 | KM2/3. Prove image identity, shared libraries, mixed-ABI IPC, native pointers above 4 GiB and Rust linkage. Decide and record the native libc base (an LP64 EUSER + EFSRV + P.I.P.S. port, or a new libc over the native executive and F32/ESOCK IPC) before NEK6c starts | [kernel/modernization](kernel/modernization.md) |
| NEK6p | POSIX suite on Classic first | ⬜ open | 2026-12-03 | KM3. On the ILP32 kernel, before NEK5: the NEK6c test suite and a spawn-only shell run on today's P.I.P.S. in NeoTerm; fix the process-group and signal stubs where they are used today | [kernel/modernization](kernel/modernization.md) |
| NEK6a | ext4 and known folders | ⬜ open | 2026-12-03 | KM1. Migrate and restore both volumes, a file above 4 GiB; gate: the storage release evidence in filesystem.md | [kernel/modernization](kernel/modernization.md) |
| NEK6b | USB modes | ⬜ open | 2026-12-03 | KM4, KRN-027. First step can start now: the host enumerates ACM on 20 consecutive installed cold boots; then usb-modes.md acceptance | [kernel/modernization](kernel/modernization.md) |
| NEK6c | Native spawn, exec, wait, signals and job control | ⬜ open | 2026-12-03 | KM3. A native `sh` with pipelines and job control from NeoTerm, on spawn only (no fork in pipelines, subshells or command substitution) | [kernel/modernization](kernel/modernization.md) |
| NEK6d | fork with copy-on-write | ⬜ open | 2026-12-03 | KM3. The fork scenarios in posix.md | [kernel/modernization](kernel/modernization.md) |
| NEK7 | Supported release | ⬜ open | 2026-11-28 | KM0–6. Independent review of release manifests, board-specific results, soaks, power, trust and recovery | [kernel/modernization](kernel/modernization.md) |
| NEK8 | Native system services | ⏸ parked | 2026-12-03 | After the first release. EFILE/F32, ESTART and the UI server as ELF64, so SoCs without AArch32 EL0 can boot; until then a new board must report AArch32 EL0 on at least one core | [kernel/modernization](kernel/modernization.md) |

### Builds

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| NB1 | Kernel CI and an honest runner | ⬜ open | 2026-12-03 | kernel `.github/workflows` (none today) runs nkernsa and `USERSIDE=0` at SMP 1/2/8 plus KM0's negative controls in the toolchain image. neoqemu `run-qemu.sh`: `EXPECT` must be the last matching line class, `EXIT=poweroff` requires QEMU exit 0 (nkernsa powers off when done, so a timeout fails), a fixed fault string from the kernel's fault path fails the run, `MEM=` replaces the hard-coded `-m 512` (NEK3 needs at least 5 GiB). `neo qemu SECS [what] [EXPECT]` forwards `SMP`, `MEM`, `EXIT`. nkernsa must print `failures: 0x0`. Ships through the neoqemu image → toolchain digest → `images.sh` re-pin | [builds/migration](builds/migration.md) |
| NB2 | Reproducible stamps, link map, unique objects | ⬜ open | 2026-12-03 | `SOURCE_DATE_EPOCH` replaces the UTC minute in `build-ekern.sh`'s `NEO_BUILD` and the file times and volume serial in `mkfat.py`; `-Map` on the kernel link; path-derived object names instead of basenames | [builds/migration](builds/migration.md) |
| NB3 | `neo rust`: Rust EXEs without the hand copy | ⬜ open | 2026-12-03 | runs `cargo arm` in each app repo and gathers its `symbian/exes.txt` lines and `lib*.a` into `rust/`; the three CI consumers use it instead of their own copy steps | [builds/migration](builds/migration.md) |
| NB4 | Cross-repo pin check | ⬜ open | 2026-12-03 | one check that e32, neoui and Slint revisions and the target-JSON hash agree across e32-rs (the canonical target JSON), neoui, phone, files, datetime, neoterm, neohw, browser and legacy; consumers pin build by ref instead of `main` | [builds/migration](builds/migration.md) |
| NB5 | arm64 build hosts | ⬜ open | 2026-12-03 | port rcomp, rofsbuild and readimage off `-m32` (`hosttools/build.sh`), then build the toolchain and neoqemu images for amd64 and arm64 so Apple Silicon builds natively | [builds/migration](builds/migration.md) |
| BLD0 | Record the existing build | ⬜ open | 2026-11-29 | Freeze matched inputs, capture cold and warm inventories and enumerate consumers | [builds/migration](builds/migration.md) |
| BLD1 | Install neo and build a standalone kernel | ⏸ parked | 2026-12-03 | after NB1–NB5. Boot a QEMU kernel-only image from an extracted source tree on every advertised host | [builds/migration](builds/migration.md) |
| BLD2 | Reproduce the full Classic image | ⏸ parked | 2026-12-03 | after NB1–NB5. Match E32 and ROM inventories and run fshell with clean, warm and prebuilt inputs | [builds/migration](builds/migration.md) |
| BLD3 | Release kernel source and the QEMU image | ⏸ parked | 2026-12-03 | after NB1–NB5. Rebuild the tagged archive twice, check guest results and verify published artifact identity | [builds/migration](builds/migration.md) |
| BLD4 | Migrate downstream projects | ⏸ parked | 2026-12-03 | after NB1–NB5. Pin the builder and recipes in consuming jobs and exercise the cold fallback | [builds/migration](builds/migration.md) |
| BLD5 | Archive the original build repo | ⏸ parked | 2026-12-03 | after NB1–NB5. Complete two matched release-candidate cycles, reproduce a named build and rehearse rollback | [builds/migration](builds/migration.md) |

### User side

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| L0 | Ownership and inventory | ✅ done | 2026-11-14 | the legacy repo, the runtime in compsupp, honest audit reports | [user-side/legacy](user-side/legacy.md) |
| L0.5 | The AppArc launcher and the grid (now Classic apps) | ✅ done | — | X-plore and Frozen Bubble listed with their icons, protocol 1.6 | [user-side/legacy](user-side/legacy.md) |
| L1 | A stable runtime and desktop | 🔵 active | 2026-11-20 | desktop persists, AknCapServer first; open: the explicit guest handshake | [user-side/legacy](user-side/legacy.md) |
| L2 | Two usable apps | 🔵 active | 2026-11-20 | Frozen Bubble done (legacy#4, #5); X-plore copy, rename, kept settings open | [user-side/legacy](user-side/legacy.md) |
| L3 | Shell integration, several apps at once | ⬜ open | — | not started: damage-based drawing, a task protocol | [user-side/legacy](user-side/legacy.md) |
| L4 | Runtime SIS install | ✖ dropped | 2026-11-18 | moved to NeoStore ST6 (apps/store.md): a Rust SIS installer in NEOINST; designed, not built | [user-side/legacy](user-side/legacy.md) |
| L5 | Breadth: modes, FEP, media, a corpus | 🔵 active | 2026-12-16 | key pads, sound, sockets done; open: AknFep, rotation, IAP records, a corpus (now NeoStore ST22 in apps/store-classic.md: archive.org packages graded on the Pixel) | [user-side/legacy](user-side/legacy.md) |
| R0 | Toolchain spike: Rust in a C++ EXE | ✅ done | 2026-11-06 | NEOHELLO prints on Syborg; symbian-2010 `3167456` | [user-side/rust-integration](user-side/rust-integration.md) |
| R1 | An EXE written only in Rust | ✅ done | 2026-11-06 | NEOR1 exits 42, NEOPANIC panics RUST; e32-rs `8b903c1` | [user-side/rust-integration](user-side/rust-integration.md) |
| R2 | The `e32` core: heap, threads, fs | ✅ done | 2026-11-06 | NEOTEST 6/6; C: loading fixed, symbian-2010 `c6b0b10` | [user-side/rust-integration](user-side/rust-integration.md) |
| R3 | An IPC server in Rust | ✅ done | 2026-11-06 | NEOCLI 9/9 against the Rust NEOSRV; e32-rs `47d2a2d` | [user-side/rust-integration](user-side/rust-integration.md) |
| R4 | The UI on the Mac (Slint) | ✅ done | 2026-11-06 | neoui-host, first screens, snapshots; neoui `90871bb` | [user-side/rust-integration](user-side/rust-integration.md) |
| R5 | The UI server as SYSSTART | ✅ done | 2026-11-06 | launcher on the Syborg screen, taps in CI; neoui `6861aff` | [user-side/rust-integration](user-side/rust-integration.md) |
| R6 | The app model: apps as processes | ✅ done | 2026-11-06 | NEOCLOCK on a shared surface; neoui `5633ee2` | [user-side/rust-integration](user-side/rust-integration.md) |
| R6b | The terminal (ECONS, NEOTERM) | ✅ done | 2026-11-06 | ESHELL in a window; neoui `f25bc67` | [user-side/rust-integration](user-side/rust-integration.md) |
| R6c | System keyboard and live clock | ✅ done | 2026-11-06 | types `dir` by touch in CI; neoui `0efa85a` | [user-side/rust-integration](user-side/rust-integration.md) |
| R6d | Keyboard languages, terminal mode, text fields | ✅ done | 2026-11-12 | en/hy/ru; neoui `d579fa0` + `32b783a`; installed slot a | [user-side/rust-integration](user-side/rust-integration.md) |
| R7 | The UI on the Pixel, by touch | ✅ done | 2026-11-06 | neoui became the phone's shell (366f63d, kernel M3); R9, R10 ran there | [user-side/rust-integration](user-side/rust-integration.md) |
| R8 | File access and a Files app | ✅ done | 2026-11-06 | `e32::fs`, NEOFILES; the app is now NeoSymbian/files | [user-side/rust-integration](user-side/rust-integration.md) |
| R9 | neoui speed on the phone | ✅ done | 2026-11-07 | measured; the follow-up is smooth-ui S1–S6 | [user-side/rust-integration](user-side/rust-integration.md) |
| R10 | Apps keep running, app switcher | ✅ done | 2026-11-07 | neoui `fc54289`; Syborg CI and the Pixel | [user-side/rust-integration](user-side/rust-integration.md) |
| H3a | Power off, restart and the clock | ✅ done | 2026-11-08 | kernel `bee9830`, neoui `724475a`; installed slot b | [user-side/rust-integration](user-side/rust-integration.md) |
| US0 | Barriers in euser's `.cia` locks | ✅ done | 2026-11-21 | build#41; 3.5 min browsing, no crash; installed finchmane | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US1 | Audit user-side sync for single-core assumptions | ✅ done | 2026-11-21 | kernel#32, ossrv#4, e32-rs#8; `smp` 3/3 on the Pixel | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US2 | euser, efsrv, hal as ARMv8-A AArch32 | ✅ done | 2026-11-21 | build#46; NeoTrapFp keeps d8–d15 across a leave | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US3 | The rest of the 2010 ROM as ARMv8 | ✅ done | 2026-11-22 | build#52, ossrv#6; 276/276 accepted, boot median 15.1 s | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US4 | Rust and the browser on one ARMv8 target | ✅ done | 2026-11-25 | e32-rs#12 and seven repos; native atomics, `Arc`; neoui 32 ms home frame | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US5 | Clean-up: one user-side ABI | ✅ done | 2026-11-25 | build#56 #58 #59; CI and phone build the same 286 E32 images | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US6a | CI baseline on QEMU `virt` | ✅ done | 2026-11-25 | e32-rs#13, browser#17; NEOCPU, `smp` ×3, MIXTEST in CI | [user-side/user-side-smp](user-side/user-side-smp.md) |
| US6b | UI CI parity on `virt` | ✅ done | 2026-11-25 | kernel#40, legacy#8, build#60, neoui#36; `virt-taps` green | [user-side/user-side-smp](user-side/user-side-smp.md) |
| ARMv8 profile | `__CPU_ARMV8A__`: CRC32, LDA/STL measured | ✅ done | 2026-11-26 | kernel#43; CRC32 ships (8–11×), LDA/STL under the 10 % bar, not used | [user-side/user-side-smp](user-side/user-side-smp.md) |
| A0–A3 | A 64-bit (ILP32) user side | ⏸ parked | 2026-11-21 | studied; revisit for cores without AArch32 EL0 | [user-side/user-side-smp](user-side/user-side-smp.md) |

### Storage

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| FS1 | The FAT32 plugin: 8 GB C: | ✅ done | 2026-11-07 | kernel 6c404ef, build 584ba4e; f32test FAT tests not in the ROM | [storage/filesystem](storage/filesystem.md) |
| FS2 | eMMC speed: DDR52, write allow-list | ✅ done | 2026-11-07 | kernel fc0c929: 70 MB/s read, 39 MB/s write | [storage/filesystem](storage/filesystem.md) |
| FS3 | C: and E: on userdata, TRIM | ✅ done | 2026-11-07 | kernel 92586a0; survives a watchdog reset during a copy | [storage/filesystem](storage/filesystem.md) |
| FS4 | Z: on ROFS, from RAM then flash | ✅ done | 2026-11-07 | kernel f93a432 (FS4a), 2fd7deb (FS4b); the phone is installed | [storage/filesystem](storage/filesystem.md) |
| FS5 | Block hashes and A/B updates | ✅ done | 2026-11-08 | kernel 20b8f44 (FS5a), 5b0ba6b (FS5b); a bad update rolls back | [storage/filesystem](storage/filesystem.md) |
| FS6 | USB mass storage for E: | ⏸ parked | 2026-11-08 | researched; blocked on USB power on a normal boot (known issues) | [storage/filesystem](storage/filesystem.md) |
| FS7 | Install a big Z: | 🔵 active | 2026-11-26 | step 0 done (ROFS=ramdisk, kernel#45); plan steps 2–4 open | [storage/filesystem](storage/filesystem.md) |
| Later | Encryption, exchange formats, paging, CQHCI | ⬜ open | 2026-11-28 | encryption before personal data (KRN-016); ext4 and file-level USB now have Neo EPOC release gates | [storage/filesystem](storage/filesystem.md) |

### Hardware

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| S0 | telephony renamed neohw; docs centralised | ✅ done | 2026-11-18 | this hub | [hardware/](hardware/README.md) |
| S1 | neolink merged into neohw | ✅ done | 2026-11-18 | neohw#4: one host and one Symbian workspace | [hardware/](hardware/README.md) |
| S2 | modem-proto split into crates; a Bus | ✅ done | 2026-11-18 | neohw#5; phone registers, Wi-Fi works | [hardware/](hardware/README.md) |
| S3 | HWHUB.EXE and NeoHub | ✅ done | 2026-11-18 | neohw#6; registration over NeoHub on the phone | [hardware/](hardware/README.md) |
| S4 | AUDIOD.EXE, NeoAudio CONTROL from MODEMD | ✅ done | 2026-11-18 | neohw#7; media on the DSP on the phone | [hardware/](hardware/README.md) |
| S5 | WIFID.EXE, the supplicant out of SYSSTART | ✅ done | 2026-11-18 | neohw#8, neoui#21; auto-join, DHCP, internet | [hardware/](hardware/README.md) |
| S6 | ROM recipe for the neohw EXEs | ✅ done | 2026-11-18 | neohw symbian/exes.txt (five EXEs; GNSSD since 2026-11-20) | [hardware/](hardware/README.md) |
| D0 | Inventory | ✅ done | 2026-11-10 | tools/inspect-bonito.py; verification record of 2026-11-10 | [hardware/](hardware/README.md) |
| D1 | Foundations | ⬜ open | 2026-11-10 | bus startup and validation done; resource votes, async streams, device DMA open | [hardware/](hardware/README.md) |
| D2 | Power | 🔵 active | 2026-11-20 | TSENS, battery, display done; fuel policy, thermal shutdown, cold USB open | [hardware/](hardware/README.md) |
| D3 | Audio and haptics | ✅ done | 2026-11-18 | NeoAudio A0–A8 (audio.md), DRV2624; no ACDB calibration | [hardware/](hardware/README.md) |
| D4 | Sensors | ⬜ open | — | ADSP sensor PD over FastRPC first | [hardware/](hardware/README.md) |
| D5 | Cameras | ⬜ open | — | CAMSS, CCI, isolated DMA; IMX355 first | [hardware/](hardware/README.md) |
| D6 | Connectivity | 🔵 active | 2026-11-21 | Wi-Fi done (wifi.md); GNSS paused before a fix; Bluetooth designed | [hardware/](hardware/README.md) |
| D7 | Remaining hardware | ⬜ open | — | NFC, fingerprint feasibility, torch | [hardware/](hardware/README.md) |
| D8 | System acceptance | ⬜ open | — | suspend/resume, overnight idle, a 24-hour run | [hardware/](hardware/README.md) |
| A0 | This page and the protocol | ✅ done | 2026-11-17 | NeoAudio v1.0 | [hardware/audio](hardware/audio.md) |
| A1 | NeoAudio with the clock sink | ✅ done | 2026-11-18 | QEMU: Dev tools tone, sink clock | [hardware/audio](hardware/audio.md) |
| A2 | Media periods on the ADSP | ✅ done | 2026-11-18 | Pixel: tone through the DSP, routes, preemption | [hardware/audio](hardware/audio.md) |
| A3 | Old apps' DevSound over NeoAudio | ✅ done | 2026-11-18 | Pixel: Frozen Bubble plays; level not checked by ear | [hardware/audio](hardware/audio.md) |
| A4 | Tones, DTMF, WAV through MMF | ✅ done | 2026-11-18 | built into the ROM; not exercised on the phone | [hardware/audio](hardware/audio.md) |
| A5 | Recording | ✅ done | 2026-11-18 | Pixel: 5 s recorded and played back | [hardware/audio](hardware/audio.md) |
| A6 | Media volume, routes, focus | ✅ done | 2026-11-18 | Pixel: Settings and the volume keys | [hardware/audio](hardware/audio.md) |
| A7 | Amp fault IRQs, mic mapping | ✅ done | 2026-11-18 | polling runs; ADSP mixing and a QEMU audio device not done | [hardware/audio](hardware/audio.md) |
| A8 | 3.5 mm jack, ACDB investigation | ✅ done | 2026-11-18 | driver up; headphones untried; no ACDB | [hardware/audio](hardware/audio.md) |
| B0 | GENI UART, HCI LDD, power pulses | ⬜ open | — | a valid version answer after cold boot | [hardware/bluetooth](hardware/bluetooth.md) |
| B1 | Firmware download, baud, address, IBS | ⬜ open | — | LE scan and inquiry without hurting LTE or Wi-Fi | [hardware/bluetooth](hardware/bluetooth.md) |
| B2 | TrouBLE behind bt-core | ⬜ open | — | executor and atomics gates first | [hardware/bluetooth](hardware/bluetooth.md) |
| B3 | Pairing, SSP, LESC, bonds | ⬜ open | — | pair, reboot, reconnect | [hardware/bluetooth](hardware/bluetooth.md) |
| B4 | L2CAP, RFCOMM, SDP, NEOBT.PRT | ⬜ open | — | an unchanged 2010 client transfers | [hardware/bluetooth](hardware/bluetooth.md) |
| B5 | OBEX and old-app contracts | ⬜ open | — | files both ways, equal hashes | [hardware/bluetooth](hardware/bluetooth.md) |
| B6 | A2DP, SBC, AVRCP | ⬜ open | — | 30 minutes of music | [hardware/bluetooth](hardware/bluetooth.md) |
| B7 | HFP AG | ⬜ open | — | a two-way CVSD call, then mSBC | [hardware/bluetooth](hardware/bluetooth.md) |
| B8 | HID over GATT, watch services | ⬜ open | — | keyboard and mouse | [hardware/bluetooth](hardware/bluetooth.md) |
| B9 | Acceptance | ⬜ open | — | Wi-Fi, BT and LTE together; a 24-hour run | [hardware/bluetooth](hardware/bluetooth.md) |
| OP0 | Device facts and DTB | ✅ done | 2026-11-26 | private/fajita.dtb; boot header facts on this page | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP1 | ABL probes | ✅ done | 2026-11-26 | green and blue on the 6T's screen | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP2 | The board | ✅ done | 2026-11-26 | fajita_variant; neoui launcher up | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP3 | Debug link | ✅ done | 2026-11-26 | USB console, AUTOFASTBOOT, phone.py (kernel 58470a68) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP4 | Input | ✅ done | 2026-11-26 | keys and RMI4 touch | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP5 | Clocks | ✅ done | 2026-11-26 | cpufreq 4 + 4, touch boost, TSENS | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP6 | UFS, read-only | ✅ done | 2026-11-26 | every LUN's GPT read; PRs kernel#46 build#67 | [hardware/devices/fajita](hardware/devices/fajita.md) |
| U1 | UFS: Linux's split (core, vendor ops, QMP PHY) | ✅ done | 2026-11-27 | `blk init` + `blk luns` as in OP6 (kernel 90eea545) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| U2 | UFS: our own bring-up | ✅ done | 2026-11-27 | `blk reset`: link, NOP, fDeviceInit, LUNs (kernel 90eea545) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| U3 | UFS: 2 lanes, HS-G3 | ✅ done | 2026-11-27 | `blk gear`: pwrmode 11, lanes 2/2 (kernel 90eea545) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| U4 | UFS: interrupts + request queue | ✅ done | 2026-11-27 | 1 GB at 328 MB/s, 0 errors, `boot_a` hash matches (kernel df7ff8d1) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| U5 | UFS: guarded writes, C: on `system_b` | ✅ done | 2026-11-27 | guard + wtest; a file survives 3 reboots; 392 MB/s (kernel 18afb83c, 8f21452e) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| U6 | UFS: error recovery, own init by default | ✅ done | 2026-11-27 | 4 injected faults recovered, data intact (kernel afc16193) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP7 | C: on UFS | ✅ done | 2026-11-27 | C: on `system_b` (2.79 GB); formats only blank space or our own MBR (kernel f762cbec) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP8 | Panel | ✅ done | 2026-12-02 | brightness, screen off and wake over DSI0 DCS (kernel#51) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP9 | Battery | ✅ done | 2026-12-02 | bq27541 gauge (read only) + PMI8998 charger: 1 A FCC, ICL from APSD; 94 → 100 % (kernel#50, #52) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP10 | Modem | ✅ done | 2026-12-03 | LTE registration, calls and SMS both ways (kernel#53); no call audio until OP12 | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP11 | Wi-Fi | ✅ done | 2026-12-03 | WPA2 join, DHCP and ping over Wi-Fi beside LTE (kernel#54, neohw#25) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP12 | Audio and haptics | ✅ done | 2026-12-05 | a: ADSP, b: vibration (kernel#55, neohw#26), c: SLIMbus + WCD9340 (kernel#56, neohw#27), d: call audio (kernel#57, neohw#28), e: loudspeaker capped (kernel#58, neohw#29, build#82); the Wi-Fi start crash fixed (MSA in RAM, kernel#58) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP13 | Install | ✅ done | 2026-12-05 | NeoSymbian in `boot_b`, slot b active and marked successful by the launcher; Sailfish stays on slot a (kernel#59, build#83) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| OP14 | USB-C headphones | ⬜ open | — | FSA4480 switch + WCD9340 headset detection (no 3.5 mm jack on the 6T) | [hardware/devices/fajita](hardware/devices/fajita.md) |
| DP0 | Facts: the SDM670 DPU catalog, ABL's live pipeline (SSPP, LM, CTL, PP, INTF, autorefresh, source address), the MDSS interrupts, the TE source, the display SMMU path (without S2CR reads) | ✅ done | 2026-12-16 | VIG0 → LM_0 → CTL_0 → PP_0 → INTF_1, autorefresh on, physical 0x9c000000; display SMMU bank 3 has M=0 (pass-through) | [hardware/display](hardware/display.md) |
| DP1 | Buffers the DPU can read: our own context bank for streams 0x880/0xc80 (the splash identity-mapped first); fallback: a swapchain in the splash carve-out | ✅ done | 2026-12-16 | no SMMU work needed (bank 3 M=0): any RAM scans out; a flip latches under autorefresh in 1 frame; fliptest 120/120, MISR CRCs (kernel#66) | [hardware/display](hardware/display.md) |
| DP2 | Vsync and a swapchain: the frame interrupt, flips under autorefresh, the `d_display` LDD, the `virt` PDD, `e32::display`; neoui paces on vsync | ✅ done | 2026-12-17 | Pixel: NEODISP1 9/9, vsync 16.70 ms (0 outliers), presents 120/120 at 15.6 ms; frame IRQ = pp_done (kernel#68, e32-rs#24); neoui paces on vsync since DP4 (neoui#87, #88) | [hardware/display](hardware/display.md) |
| DP3 | Planes: several SSPPs, alpha, z, crop, position | ✅ done | 2026-12-17 | Pixel: 4 planes (VIG0 + DMA0–2: z, crop, position, alpha) latch under autorefresh, no underruns; the owner's photos of the hardware and CPU pictures match. LM_0's MISR differs across pipe types (bits not on the panel): an exact check needs an INTF/DSI MISR or writeback (kernel#70) | [hardware/display](hardware/display.md) |
| DP4 | The neoui compositor on planes and protocol 1.26 (zero-copy app buffers, PRESENT/RELEASED) | ✅ done | 2026-12-17 | Pixel (kernel#72 #73, neoui#87 #88): fades, home slides and the shade as plane stacks, 0 render frames during them; with the commit queue armed from pp_done (the latch is at rd_ptr, ~3 ms later) 13 scripted transition windows had **0 missed vsyncs**, build+commit avg 0.1–0.6 ms; protocol 1.26 apps (Settings) scanned out with no copy; the owner saw no glitches. Left: the back-edge peek is still drawn by the CPU (GX8) | [hardware/display](hardware/display.md) |
| DP5 | A video plane: VIG NV12 scaling and colour conversion; Files full screen (software decoder first, Venus after VN5) | ✅ done | 2026-12-18 | Pixel boot15 (kernel#76, neoui#94, files#25): Venus NV12 straight onto VIG1 (zero copy, the DPU scales and converts); portrait gate720 29.7 fps, 0 dropped, also with the controls up; h264-1080 29.9 fps, 0 dropped (boot6); the controls drawn by Files with alpha on its own plane above the video (protocol 1.27 `VIDEO_APP_OVER`); the clip end keeps its last picture. Landscape goes through the GPU: GX9 | [hardware/display](hardware/display.md) |
| GN0 | This design | ✅ done | 2026-11-20 | read by the owner | [hardware/gnss](hardware/gnss.md) |
| GN1 | crates/loc; hub port 0x28 | ✅ done | 2026-11-20 | 18 host tests; neohw#10 | [hardware/gnss](hardware/gnss.md) |
| GN2 | GNSSD.EXE, started by MODEMD | ✅ done | 2026-11-20 | phone: LOC bound, lock and mode answered; neohw#10 | [hardware/gnss](hardware/gnss.md) |
| GN3 | XTRA download, cache, inject | ⏸ parked | 2026-11-20 | code done (HTTP fetch, neohw 208b878); phone re-test pending | [hardware/gnss](hardware/gnss.md) |
| GN4 | Dev tools row and actions | ✅ done | 2026-11-20 | phone; neoui#26 | [hardware/gnss](hardware/gnss.md) |
| GN5 | First fix | ⏸ parked | 2026-11-20 | paused by the owner; resume at GR0 below | [hardware/gnss](hardware/gnss.md) |
| GL0 | Spike: a static freedreno + GLES + EGL build for the user side; the P.I.P.S. gaps listed and shimmed | ✅ done | 2026-12-16 | libneomesa.a links into egltest.elf, 14.9 MB at -Os; fork/mesa neosymbian b257eb2..18905f9 (local) | [hardware/gpu-mesa](hardware/gpu-mesa.md) |
| GL1 | `neodrm` over uAPI v1; `NEOGL.EXE` draws a triangle into a buffer and reads it back | ✅ done | 2026-12-17 | Pixel: NEOGL (surfaceless EGL, GLES 3.2) → GL_RENDERER FD615, a triangle into a 64×64 buffer read back 4096/4096 right, 0 GL errors, 0 SMMU faults; neodrm fixed (SYNCOBJ_IN/OUT flags, relative timeouts); fork/mesa `neosymbian` 78eec60 not published yet | [hardware/gpu-mesa](hardware/gpu-mesa.md) |
| GL2 | Robustness: a dEQP-GLES3 functional subset, shader compile cost, a shader cache on C: | ✅ done | 2026-12-17 | Pixel (image 5, mesa d55b12e = gl2 f359123): NEOGLES 57/57 ok cold and warm, 33/33 with no cache, no thread panic, no SMMU fault, no GPU hang; WebRender's 33 programs compile in 4.57 s cold → 0.79 s warm (avg 138.5 → 24.0 ms), 4.23 s with no cache; the cache holds 4 files, 2.3 MB. Fixes: neodrm handle-reuse race, one shader-cache thread on Symbian (an on-demand second thread panicked KERN-EXEC 0 at `eglTerminate`), a 300 s watchdog. Mesa in `neo apps` (build#101) waits for the toolchain image (meson etc.) to be published | [hardware/gpu-mesa](hardware/gpu-mesa.md) |
| GL3 | The browser on OpenGL ES: WebRender's GL path into a scanned-out buffer, SWGL as fallback | ✅ done | 2026-12-18 | Closed at ~30 fps by the owner's decision of 2026-12-18; 60 fps moves to GL5. Pixel (release 2026-12-18-yakquill: engine gl18, NEOWEB gl15; browser#32, servo#7, mesa#1): `renderer gles (FD615)`; scroll 28–37 fps, and gl15 keeps the GPU path through the toolbar's show/hide (no read-back stall); the WB9 site set loads (Wikipedia, DuckDuckGo, GitHub, Stack Overflow, BBC); background painting stopped by protocol 1.13 Visible; without a GPU the engine falls back to SWGL. Open: an engine crash on ~1 in 15 address-bar taps and handle growth per site load (known issues) | [hardware/gpu-mesa](hardware/gpu-mesa.md) |
| GL4 | Inline video as NV12 textures; memory, power, a 30-minute soak | ✅ done | 2026-12-18 | Pixel (browser#33, servo#7): inline 720p 28.6 fps, 2 dropped per 5 s, 144/144 pictures zero copy; on the release candidate inline 720p ~30 fps and a 30-min browse soak, 31 cycles, 0 phone resets, engine heap 200–350 MB; `stdtest smp` 7 ok ×3; the program's 30-min mixed soak passed (gpu.md, "The 30-minute mixed soak") | [hardware/gpu-mesa](hardware/gpu-mesa.md) |
| GL5 | 60 fps scrolling; CSS animations on the compositor; no animation of off-screen images; the Mesa null call | ⬜ open | — | (1) 60 fps scroll. (2) transform/opacity keyframes as WebRender property bindings with no scene build: Wikipedia's `@mw-pulsating-dot-pulse` makes Servo rebuild the scene on every tick, ~17 ms each. (3) Servo's `update_active_image_animation_frames` animates any image that has a box, on screen or not. (4) When a heap BO map fails, Mesa's `fd_bo_map_os_mmap` calls a missing `funcs->offset`; for now the engine checks for a dead GPU at start and falls back to SWGL. (5) Cached-coherent GPU buffers in `d_gpu` (`d_gpu.cpp:721` allows write-combined only, so `glReadPixels` reads uncached memory at ~20 MB/s) | [hardware/gpu-mesa](hardware/gpu-mesa.md) |
| GX0 | Facts: firmware on `vendor_a`, the speed-bin fuse, GPU_CC, the GMU bring-up and HFI version, PDC/RSC, the Adreno SMMU's state after ABL, the SCM aperture call, PAS 13 | ✅ done | 2026-12-16 | firmware a630_sqe 0x19a, a630_gmu, a615_zap.mdt; speed bin 90 (430 MHz); GPU off after ABL; aperture SCM and cmd-db addresses checked in GX1 | [hardware/gpu](hardware/gpu.md) |
| GX1 | Power + GMU: GPU_CC CX GDSC and clocks, GCC GPU branches, the bandwidth vote, GMU firmware load and boot, HFI init, GX on | ✅ done | 2026-12-17 | Pixel: chip id 06010500, GMU cold boot (babeface), HFI answers, GX on, speed bin 90 → 430 MHz (kernel#68) | [hardware/gpu](hardware/gpu.md) |
| GX2 | The Adreno SMMU: `qcom_smmu.cpp` as instances; TTBR1 global, TTBR0 per address space; fault logging | ✅ done | 2026-12-17 | Pixel: TTBR1 global + TTBR0 per address space; `gpu selftest` maps both spaces, the only fault is its deliberate cross-space write (kernel#68) | [hardware/gpu](hardware/gpu.md) |
| GX3 | The CP: SQE, ring, `CP_ME_INIT`, hwcg, protect, zap via PAS 13, `CP_SET_SECURE_MODE 0`; the RBBM interrupt and fences; `CP_SMMU_TABLE_UPDATE` per submit | ✅ done | 2026-12-17 | Pixel: SQE 0x19a, ME_INIT, zap accepted (PAS 13), aperture SCM 0; `gpu selftest` 4/4: fences by IRQ in 1 ms, the CP switches TTBR0, spaces isolated (kernel#68) | [hardware/gpu](hardware/gpu.md) |
| GX4 | The `d_gpu` LDD (uAPI v1), per-process TTBR0, process-death cleanup, the `virt` stub PDD, `e32::gpu`, `GPUINIT.EXE` | ✅ done | 2026-12-17 | Pixel: NEOGPU1 15/15 on the Adreno, incl. `hw_write` (two channels' CP_MEM_WRITEs isolated) and process death (kernel#68, e32-rs#24); `virt` CI: NEOGPU1 + NEODISP1 ok on e32-rs main (run 50034734808); GPUINIT.EXE in neohw#37 | [hardware/gpu](hardware/gpu.md) |
| GX5 | Robustness: hang detection, GMU/CP recovery, the guilty fence fails; idle power collapse and resume | ✅ done | 2026-12-17 | Pixel: `gpu hang` recovered 1014 ms after the submit (recovery 2 ms), selftest 4/4 after; 30-min soak 899988 submits, 0 bad, 0 hangs, NEOGPU1 alongside; stdtest smp 7 ok ×3; idle collapse wakes in 1 ms (off by default) (kernel#69) | [hardware/gpu](hardware/gpu.md) |
| GX6 | DCVS: GMU performance levels from the OPPs and the speed bin; bandwidth by load; a thermal hook | ✅ done | 2026-12-17 | Pixel (kernel#71): legacy GMU DCVS OOB (return 0), levels 180/267/355/430 MHz from bin 90; busy from GMU counter XOCLK_0, 50 ms governor; `gpu stress 30 load` → 430 MHz at 85 % busy, 0 hangs; light load stays 180; idle → 180; gfx PLL L 18/44 confirms; thermal cap from DTB gpu0/gpu1 zones (TSENS 0 sensors 11/12, 95 °C); DDR vote off by default (needs RPMh aggregation); param `CurFreq` 0x100 | [hardware/gpu](hardware/gpu.md) |
| GX7 | `neogpu`: register tables, PM4 builder, r2d operations, fixed r3d shaders, host golden tests | ✅ done | 2026-12-17 | Pixel: NEOGPUT 9/9 three runs (r2d fill/copy/scaled copy; compute kernels for blend, NV12→RGB, rotate 90/180/270, bit-exact against the CPU references; scaled copy ≤ 2), 0 faults (neogpu#1); compute instead of r3d draws: a tenth of the state, after Mesa computerator; kernels in ir3 asm via `tools/ir3asm` | [hardware/gpu](hardware/gpu.md) |
| GX8 | neoui on the GPU: what the planes can't hold, scroll shifts, copies; the CPU path as the fallback | ✅ done | 2026-12-18 | Pixel (kernel#75, neoui#91, #92, #93, #95): the shell's catch-up copies and list scroll shifts run on the Adreno inside the cached display buffers (GEM_IMPORT of display chunks, GEM_SYNC row cache ops). Apps-menu drags (round 7): every 18-frame window whole max 12.8–17.8 ms (the over-16.7 reads include the vsync-pacing wait, no missed vsync), shifted CPU avg 6.3–7.6 ms (CPU path ≈ 15–17 ms); the finger-lift frame is shifted now (was a 19–29 ms full redraw). Scroll-end repair in ≤512-row bands, whole max ≤ 15.6 ms (was one 23–31 ms frame). Menu→home Card peek on the GPU (page scaled into the card, round 5) with pipelined presents (round 6): 24–25 card frames, 0 missed, avg ~12 ms; its first frame 24–37 ms (Slint's full home render 13–24 ms + layer upload; accepted by the owner 2026-12-18, see known issues). Slides and the menu open stay on planes (25–26 frames, 0 missed). Left: app-damage copies need 64-byte app strides (protocol) | [hardware/gpu](hardware/gpu.md) |
| GX9 | Files video through the GPU (zero copy from Venus after VN5) | ✅ done | 2026-12-18 | Pixel boot15 (kernel#76, neoui#94, files#25, neohw#39): landscape NV12 → neogpu `nv12_to_xrgb` + quarter turn into the shell's XRGB video buffer, scaled by the DPU plane; steady play 29.5–29.9 fps, 0–1 dropped (≤ 0.7 %), gpu 15–17 ms, zero copy every picture, conversion CPU 0; the controls drawn by Files with alpha over the video plane (protocol 1.27 `VIDEO_APP_OVER`, as Android SurfaceView). Open: the ~3 s after a tap while the controls show drop 4–6 pictures per 5 s (3–4 %), accepted by the owner 2026-12-18, see known issues | [hardware/gpu](hardware/gpu.md) |
| GX10 | The Adreno 630 (OnePlus 6T) through the per-chip table | ⏸ parked | — | later, outside the program's acceptance | [hardware/gpu](hardware/gpu.md) |
| GX11 | The GPU starts at boot by itself: SYSSTART starts `GPUINIT.EXE`; after its LOAD_FIRMWARE the kernel starts the CP and turns DCVS and bandwidth voting on (until now `sh gpuinit` and the monitor's `gpu cp`, `gpu dcvs on`, `gpu dcvs bw on` by hand, so an installed phone had no GPU) | ✅ done | 2026-12-18 | Pixel (kernel#78 7eb50a3f, neoui#96, neohw#40, build#104): the zap load is busy while the ADSP loads, GPUINIT retries, `cp running`, the GPU is up ~18 s after boot with DCVS and bandwidth voting on; no manual commands. In the release 2026-12-18-yakquill (installed on slot a 2026-12-18); the monitor commands stay for debugging | [hardware/gpu](hardware/gpu.md) |
| C0 | Recon and backups | ✅ done | 2026-11-08 | radio partitions hashed, carve-outs safe (kernel 1253e70) | [hardware/modem](hardware/modem.md) |
| C1 | Linux reference run | ✅ done | 2026-11-08 | GO: LTE and a two-way call under mainline Linux | [hardware/modem](hardware/modem.md) |
| C2 | Kernel transport | ✅ done | 2026-11-08 | SCM, SMEM, SMP2P, QMP, GLINK (kernel a5283de) | [hardware/modem](hardware/modem.md) |
| C3 | Modem boot | ✅ done | 2026-11-08 | MSS boots from modem_a and talks QRTR (kernel a5283de) | [hardware/modem](hardware/modem.md) |
| C4 | Modem services | ✅ done | 2026-11-08 | rmtfs, locator, TFTP; the modem stays up | [hardware/modem](hardware/modem.md) |
| C5 | QMI, NeoModem, dialer (no audio) | ✅ done | 2026-11-09 | calls out and in, silent | [hardware/modem](hardware/modem.md) |
| C5b | IPA, the first half of C10 | ✅ done | 2026-11-09 | the modem stays on LTE (kernel d003355) | [hardware/modem](hardware/modem.md) |
| C6 | Call audio | ✅ done | 2026-11-09 | two-way audio on earpiece and loudspeaker (kernel b12d1ba) | [hardware/modem](hardware/modem.md) |
| C7 | Complete calls | ✅ done | 2026-11-21 | merged 2026-11-12; recovery accepted (kernel#38, neohw#14); 24-hour run not done | [hardware/modem](hardware/modem.md) |
| C8 | Call log and contacts | ✅ done | 2026-11-14 | NEOPHONE in NeoSymbian/phone, installed on slot a | [hardware/modem](hardware/modem.md) |
| C9 | SMS | ✅ done | 2026-11-16 | sent, delivered and received; installed on slot a | [hardware/modem](hardware/modem.md) |
| C10a | IPA data endpoints, CellLink, teardown | ✅ done | 2026-12-08 | kernel: AP_MODEM_TX/RX (ch3→ep2, ch6→ep10), QMAP framing, HAL 0x4e2b CellLink, `ipa_modem_crashed` teardown | [hardware/modem](hardware/modem.md) |
| C10b | WDA/WDS bearer in MODEMD | ✅ done | 2026-12-08 | neohw: WDA data format, two WDS clients (v4, v6), APN profiles, network mode, NeoModem 2.11 | [hardware/modem](hardware/modem.md) |
| C10c | NEONET dual interface, IPv6 | ✅ done | 2026-12-08 | neohw + build: a cellular `Medium::Ip` interface beside Wi-Fi, IPv6 on cellular, usage counting, NeoNet 1.2 | [hardware/modem](hardware/modem.md) |
| C10d | Settings and D13 | ✅ done | 2026-12-08 | neoui: Roaming, Network mode, APNs, Data usage, Mobile data tile, internet check on any bearer | [hardware/modem](hardware/modem.md) |
| C10e | Phone exit | 🔵 active | 2026-12-08 | SIM run passed on IPv4: LTE, 3G, Wi-Fi handover, modem restart, usage, APNs; open: IPv6 (carrier refuses it), call + SMS with data up | [hardware/modem](hardware/modem.md) |
| C11 | VoLTE (stretch) | ⬜ open | — | go/no-go after C10 | [hardware/modem](hardware/modem.md) |
| C12 | Persistence, power, compatibility | ⬜ open | — | G4 EFS writes need the owner's OK; suspend (H3) | [hardware/modem](hardware/modem.md) |
| VN0 | Facts: TrustZone PAS id, `venus.mdt` on `vendor_a`, DTB clocks, GDSCs, SMMU stream IDs, the Linux driver's bring-up order | ✅ done | 2026-12-08 | PAS 9; `venus.mdt` + `b00`–`b04` (VIDEO.VE.5.2, relocatable, 5 MB); streams 0x10a0/0x10a8/0x10b0 (VN0 facts below) | [hardware/venus](hardware/venus.md) |
| VN1 | Firmware load through `qcom_pas.cpp` + ext4ro; Venus out of reset | ✅ done | 2026-12-08 | kernel `vn` (`qcom_venus.cpp`, HAL 0x4e2c), neohw `vn` (VENUSD.EXE); on the Pixel: 890 KB authenticated and started in 689 ms | [hardware/venus](hardware/venus.md) |
| VN2 | VIDEO_CC clocks and GDSCs; an RPMh bandwidth vote | ✅ done | 2026-12-08 | venus + vcodec0 GDSCs, XO core clock, MM3/MM2; on the Pixel after the HW-gated branch fix (`e44968df`) | [hardware/venus](hardware/venus.md) |
| VN3 | An SMMU context for Venus | ✅ done | 2026-12-09 | kernel `vn` (`Smmu_Attach`/`Map`/`Unmap`, streams 0x10a0/0x10a8/0x10b0 on bank 45, window 0x80000000–0xdfffffff): Pixel 2026-12-09 | [hardware/venus](hardware/venus.md) |
| VN4 | A kernel buffer API (physical pages, cache maintenance) and an HFI queue driver in a new neohw EXE (UID from the 0xE0003xxx block) | ✅ done | 2026-12-09 | HAL 0x4e2c ops 6–12, SPI 174; neohw `crates/hfi` + VENUSD: `SYS_INIT done`, firmware `VIDEO.VE.5.2-00074-PROD-1` on the Pixel 2026-12-09 | [hardware/venus](hardware/venus.md) |
| VN5 | H.264 and VP9 decode to linear NV12; 1080p30 on the Pixel | ✅ done | 2026-12-18 | neohw#36 (WB10h) + neohw#38 (NeoVideo 1.1 SHARED/RELEASE). Pixel 2026-12-18: 1080p decode H.264 47.3 fps, VP9 44.4 fps, sums = ffmpeg's; zero-copy client H.264 49.1 fps / VP9 49.7 fps, 300 shared, client and VENUSD cpu 0 %; real time 30.0 fps (latency avg 238 / 49 ms); sustained VP9 900 pictures 55.8 fps, 900 shared, 0 errors. The 900-picture H.264 test file (30.8 MB) doesn't fit the test client's heap (it reads the whole file; players stream) | [hardware/venus](hardware/venus.md) |
| VN6 | A `VideoDecode` implementation in `neo-format-media`: the browser and Files pick Venus, with software as the fallback | 🔵 active | 2026-12-18 | NeoVideo (VENUSD, started on demand) serves the browser (WB10g: 1080p full screen 25 fps) and Files (files#21); Files' own Venus playback still to check on the Pixel | [hardware/venus](hardware/venus.md) |
| W0 | The firmware's WLFW service appears | ✅ done | 2026-11-12 | cause: the locator's message id (0x21) | [hardware/wifi](hardware/wifi.md) |
| W1 | Firmware control (WLFW) | ✅ done | 2026-11-12 | firmware-ready indication on the phone | [hardware/wifi](hardware/wifi.md) |
| W2 | Copy engines, HTC, WMI | ✅ done | 2026-11-12 | WMI READY on the phone | [hardware/wifi](hardware/wifi.md) |
| W3 | Scan | ✅ done | 2026-11-12 | direct WMI path, not UMAC/WHA; networks on both bands | [hardware/wifi](hardware/wifi.md) |
| W4 | Join a WPA2-PSK network | ✅ done | 2026-11-12 | connected from Settings by touch | [hardware/wifi](hardware/wifi.md) |
| W5 | An IP address (smoltcp, NEONET) | ✅ done | 2026-11-12 | DHCP, ping, internet check over NeoNet | [hardware/wifi](hardware/wifi.md) |
| W5a | ESOCK over NeoNet | ✅ done | 2026-11-13 | NEOSOCK passed on Syborg and on the phone; no CI run on virt | [hardware/wifi](hardware/wifi.md) |
| W6 | Wi-Fi in Settings | ✅ done | 2026-11-12 | W3c and W4: list, password, connect, details | [hardware/wifi](hardware/wifi.md) |
| W7 | Interrupts, handshake guard, modem restart | ✅ done | 2026-11-21 | interrupts 2026-11-13; re-init after a restart proven (kernel#38, neohw#14) | [hardware/wifi](hardware/wifi.md) |

### Shell (neoui)

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| Part 3 | Home pages, pin and unpin, dock, edit mode | ✅ done | 2026-12-02 | layout and editor neoui#61 (D10); Add to home from the menu neoui#64 `bf9f947` (W1) | [neoui-shell/home](neoui-shell/home.md) |
| Part 4 | Widgets: templates, catalogue, `WIDGET` | ✅ done | 2026-12-02 | neoui#64 `bf9f947` (2×2 widgets, app widgets via `WIDGET`); `clock.next` datetime#2 `80722b3`; live Media card with TP3 | [neoui-shell/home](neoui-shell/home.md) |
| A1 | The kit, tokens, glyphs, gallery | ✅ done | 2026-11-17 | `snapshots/kit-*.png`; installed on slot a 2026-11-17 | [neoui-shell/kit](neoui-shell/kit.md) |
| A2–A3 | Apps and the shell's screens on the kit | ✅ done | 2026-11-17 | Clock, Files, Dev tools, Terminal, NEOKIT, NEOPHONE ported | [neoui-shell/kit](neoui-shell/kit.md) |
| A5 | Protocol 1.8, `nav.mode` 0..=2 | ✅ done | 2026-11-17 | with Navigation v2 (NV1) | [neoui-shell/kit](neoui-shell/kit.md) |
| MV1 | Terminal moves to NeoSymbian/neoterm | ✅ done | 2026-12-02 | neoui#63 `adc3b99` (W0, history kept), neoterm#1 `acd6e8c` (repin to 1.22); neoui's `virt-taps` clones it | [neoui-shell/kit](neoui-shell/kit.md) |
| MV2 | Old apps become Classic apps in legacy | ✅ done | 2026-12-02 | legacy#9 `8aece84` (`CLASSIC.EXE` 0xE0002008), neoui#63 `adc3b99` (the shell keeps the entries) | [neoui-shell/kit](neoui-shell/kit.md) |
| G1 | Edge recognizer and gesture mode | ✅ done | 2026-11-16 | Back, Open apps, Home, Apps menu by edge swipe; an edge hint | [neoui-shell/navigation](neoui-shell/navigation.md) |
| P | v1 Five places: strip and Page API | ✅ done | 2026-11-17 | built 2026-11-16, replaced by Navigation v2 on 2026-11-17 | [neoui-shell/navigation](neoui-shell/navigation.md) |
| NV1–NV12 | Navigation v2, Gestures the default | ✅ done | 2026-11-17 | protocol 1.8, kit header, key row and band, both maps; installed on slot a | [neoui-shell/navigation](neoui-shell/navigation.md) |
| G2 | N9 peek: the screen follows the finger | ✅ done | 2026-12-02 | neoui#64 `bf9f947` (W1: peek, pause-to-cards, n9 flick, Back page slide), neoui#69 `279c0f4` (no peek over the shade); Pixel-verified | [neoui-shell/navigation](neoui-shell/navigation.md) |
| G3 | Open apps thumbnails, columns, close mode | ✅ done | 2026-11-27 | neoui#61 (D10): `nav.switcher_cols`, a 500 ms hold shows × on every card | [neoui-shell/navigation](neoui-shell/navigation.md) |
| G4 | Swipe down from the top closes the app | ✅ done | 2026-11-27 | neoui#61 (D10): `nav.swipe_close`; virt-taps closes Settings with it | [neoui-shell/navigation](neoui-shell/navigation.md) |
| G5 | Lanes home: Events, Home, Open apps | ✅ done | 2026-11-27 | neoui#61 (D10): `home.style`; not run on the phone yet | [neoui-shell/navigation](neoui-shell/navigation.md) |
| D1 | Shared row values, search, both roots | ✅ done | 2026-11-27 | neoui#61: one row model; left: dynamic instances, scroll to a hit | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D2 | Wi-Fi details, console overlay, slot | ✅ done | 2026-11-27 | neoui#61: WIFID link record, HAL 0x4e02/03, active slot | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D3 | Drive totals, per-drive kinds, C: free | ✅ done | 2026-11-27 | neoui#61; left: the per-drive kinds page, shell work (finishing plan W1), USB modes are tracked under D17 | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D4 | App identity, size by owner, Clear data | ✅ done | 2026-12-02 | neoui#61 (INFO 8, OWNER_REPORT, INFO 13); owners phone#13, files#19, datetime#2, browser#19, neoui#72 `689e057`; Messages waits for a MODEMD delete-all | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D5 | Screen-on time since full charge | ✅ done | 2026-11-27 | neoui#61: charge-cycle recorder, INFO 9 | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D6 | Profile feedback, previews, your own ringtones | ✅ done | 2026-11-27 | neoui#61, neohw#21 (modem-ipc 2.8, NeoAudio 1.1); WAV import not run on the phone | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D7 | Wallpaper, font scale, display language | ✅ done | 2026-12-02 | pictures neoui#64 `bf9f947` (INSTALL_WALLPAPER); other apps' font scale phone#13, files#19, datetime#2, browser#19 `7cb1bb6`; the language strings continue as settings.md LG0–LG2 | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D8 | Clipboard notice, permissions, diagnostics | ✅ done | 2026-11-27 | toast and diagnostics built; read-only app permissions deferred | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D9 | Notification policy and pages | ✅ done | 2026-12-02 | with TP4, protocol 1.21; MODEMD's alert policy neohw#24 `231a7a1` (modem-ipc 2.10), pushed by phone#13; inline reply neoui#70 | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D10 | Navigation settings and Edit home | ✅ done | 2026-12-02 | G3–G5 and the home editor; Add to home from the menu and 2×2 widgets neoui#64 | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D11 | SIM lock and attempts left | ✅ done | 2026-12-02 | review fixes neoui#70 `f624ade`, neohw#23 `aedd0e1`, e32-rs#20 `b52b2c9`, kernel#49 `d4b867f`; owner-pending: the spare-SIM PIN change test (`PIN_CHANGES_ENABLED` false) | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D12 | Hidden Wi-Fi join | ⬜ open | 2026-11-27 | "Not yet" row; needs the kernel's directed scan (SE1c-2) | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D13 | Mobile bearer, mode, APNs, traffic | 🔵 active | 2026-12-07 | built with C10 (modem.md C10a–C10e, owner 2026-12-07): NEONET + rmnet, IPv4 and IPv6, the modem's default APN first | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D14 | Bluetooth discovery, pairing, profiles | ⬜ open | 2026-11-27 | "Not yet" row; waits for B0–B8 | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D15 | Lock policy, device PIN, double-tap wake | ✅ done | 2026-12-02 | TP8/TP9 neoui#70 `f624ade` (W2); double-tap wake stays "Not yet" (needs the kernel's touch wake) | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D16 | Attributed battery estimates | ⬜ open | 2026-11-27 | "Not yet" row; after D5 and radio instrumentation | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D17 | USB connection chooser | ⬜ open | 2026-11-28 | requires installed cold-boot USB and file/photo transfer services | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D18 | Check for OS updates | 🔵 active | 2026-11-27 | status row built ("Update service unavailable"); a signed feed is open | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| D19 | Network reset extensions, Erase C: | ⬜ open | 2026-11-27 | "Not yet" row; after D13/D14, then recovery (SE7) | [neoui-shell/settings-data](neoui-shell/settings-data.md) |
| SE0 | NEOSET app, out of the shell | ✅ done | 2026-11-26 | neoui#38, e32-rs#16, neohw#17; three Pixel runs | [neoui-shell/settings](neoui-shell/settings.md) |
| SE1 | Grid, search, zones, saved Wi-Fi, apps catalogue | ✅ done | 2026-11-26 | neoui#39 #40 #43 #44, neohw#18; SE1c-2 (hidden networks) continues as D12 | [neoui-shell/settings](neoui-shell/settings.md) |
| SE2 | Sound profiles, tones, your sounds | ✅ done | 2026-11-27 | neoui#45 #46, neohw#19; WAV import built as D6 (neoui#61) | [neoui-shell/settings](neoui-shell/settings.md) |
| SE2c-2 | Ringtones longer than 2 s | ⏸ parked | 2026-11-26 | needs a kernel audio-buffer change; the owner's call | [neoui-shell/settings](neoui-shell/settings.md) |
| SE3 | Battery, input, storage, font size, wallpaper | ✅ done | 2026-12-02 | neoui#47 #48; font size and colours as D7 (neoui#61); pictures in W1 (neoui#64 `bf9f947`) | [neoui-shell/settings](neoui-shell/settings.md) |
| SE4 | Stop, Clear data, resets, notification pages | ✅ done | 2026-12-02 | SE4a neoui#49 neohw#20; TP4 + D9 neoui#61; TP7 Tiles rows and the capabilities view neoui#64 `bf9f947` | [neoui-shell/settings](neoui-shell/settings.md) |
| SE5 | Language, SIM PIN, panel, navigation rows | ✅ done | 2026-12-02 | G3–G5 rows (D10); panel rows neoui#64; SIM PIN fixes neoui#70 `f624ade`, neohw#23 `aedd0e1`, e32-rs#20 `b52b2c9`, kernel#49 `d4b867f`; the language as LG0–LG2 (W4); PIN changes wait for the owner's spare-SIM test | [neoui-shell/settings](neoui-shell/settings.md) |
| LG0 | Prove Slint `@tr` in our `no_std` build | ✅ done | 2026-12-02 | O2; bundled translations and a runtime switch through `neoui_kit::compile`; neoui#74 `94c9188` (W4); Pixel run on 2026-12-02-heronbat (slot b): hy and ru switch live and survive a reboot | [neoui-shell/settings](neoui-shell/settings.md) |
| LG1 | `ui.language` and the string catalogue | ✅ done | 2026-12-02 | O2; `po/{hy,ru}/neoui.po`, the kit's bundled translations, `neoui_proto::i18n`, `App::watch_language`; neoui#74 `94c9188` (W4); Pixel run on 2026-12-02-heronbat (slot b): hy and ru switch live and survive a reboot | [neoui-shell/settings](neoui-shell/settings.md) |
| LG2 | Armenian and Russian | ✅ done | 2026-12-02 | O2; hy + ru; Settings → Language & keyboard → Display language; neoui#74 `94c9188` (W4); Pixel run on 2026-12-02-heronbat (slot b): hy and ru switch live and survive a reboot | [neoui-shell/settings](neoui-shell/settings.md) |
| LG3 | Language for apps outside neoui | ✅ done | 2026-12-05 | W5+W6 (phone#14, files#20, datetime#3, browser#20; Pixel 2026-12-05): `neoui_kit` `compile_po`, `po::check`, `i18n::tr_in`; phone, files, datetime and browser repin and call `watch_language`, so their kit text follows; each app's own text is its own later stage (LG-P, LG-F, LG-DT, LG-B) | [neoui-shell/settings](neoui-shell/settings.md) |
| SE6 | Hardware pages and lock | ✅ done | 2026-12-02 | lock pages with TP8/TP9 neoui#70 `f624ade`; Not-yet pages for the blocked boards neoui#64 `bf9f947`; the hardware itself stays D12–D17 | [neoui-shell/settings](neoui-shell/settings.md) |
| SE7 | Erase C: through recovery | ⬜ open | — | waits for recovery support (D19) | [neoui-shell/settings](neoui-shell/settings.md) |
| V0 | Board check tool | ✅ done | 2026-11-26 | neoui#53, docs#74 | [neoui-shell/settings](neoui-shell/settings.md) |
| V1 | Kit parts A1–A9 | ✅ done | 2026-11-26 | neoui#54 | [neoui-shell/settings](neoui-shell/settings.md) |
| V2 | Every page to its board | ✅ done | 2026-11-26 | neoui#55 #56 #57 #58 #60; board check, Codex review, Pixel run each | [neoui-shell/settings](neoui-shell/settings.md) |
| V3 | Canvas sync | ⬜ open | 2026-11-27 | the fixes listed under Board parity; AS BUILT marks | [neoui-shell/settings](neoui-shell/settings.md) |
| S1 | Input and frame pacing | ✅ done | 2026-11-08 | neoui `f1a844b`, kernel `38eb607`; no lost taps on the Pixel | [neoui-shell/smooth-ui](neoui-shell/smooth-ui.md) |
| S2 | Retained layers and a CPU compositor | ✅ done | 2026-11-08 | home swipe at budget; fades and scrolling 1–4 ms over | [neoui-shell/smooth-ui](neoui-shell/smooth-ui.md) |
| S3 | CPU placement and clocks | ✅ done | 2026-11-08 | kernel S3a–S3d; gold 300 → 1996 MHz under touch | [neoui-shell/smooth-ui](neoui-shell/smooth-ui.md) |
| S4 | FP/NEON for user code, ARMv8 build | ✅ done | 2026-11-25 | kernel#19 (WB1); US4: home renders in 32 ms, was 68–72 | [neoui-shell/smooth-ui](neoui-shell/smooth-ui.md) |
| S5 | Display processor: vsync, planes | ✅ done | 2026-12-18 | done as hardware/display.md DP0–DP5 (vsync, planes, a video plane) | [neoui-shell/smooth-ui](neoui-shell/smooth-ui.md) |
| S6 | Adreno 615 GPU | ✅ done | 2026-12-18 | done as hardware/gpu.md GX0–GX11 and hardware/gpu-mesa.md GL0–GL4; follow-up GL5 (60 fps browser) | [neoui-shell/smooth-ui](neoui-shell/smooth-ui.md) |
| TP0 | Docs and canvas boards | ✅ done | 2026-11-21 | canvas version 67; this folder | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP1 | Status bar v2 and the shade's first stop | ✅ done | 2026-11-26 | neoui#50; Pixel run on image 33 | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP2 | Cards; Phone and Messages post their own | ✅ done | 2026-11-27 | TP2a neoui#51 (protocol 1.18); TP2b neoui#61, phone#12 | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP2c | Files' copy job as Progress style | ✅ done | 2026-12-02 | files#19 `122f204` (repin to 1.22, Progress card + activity); neoui#72 `689e057` (reap ends a dead app's ongoing cards) | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP3 | Media session, background playback | ✅ done | 2026-12-02 | neoui#64 `bf9f947` (W1), files#19 `122f204` (FA9 M1b); Files' background play gets its phone run in W4 | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP4 | Channels, banners, DND, Settings pages | ✅ done | 2026-12-02 | neoui#61, phone#12 (protocol 1.21, with D9); inline reply neoui#70 `f624ade`, phone#13 `8a1dd4f` | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP5 | Calls in the panel | ✅ done | 2026-12-02 | neoui#70 `f624ade` (W2, `SHELL_CALL_KEYS` set), neoui#71 `d0261e6`, phone#13 `8a1dd4f` | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP6 | Live island | ✅ done | 2026-12-02 | neoui#70 `f624ade`, neoui#72 `689e057`; producers phone#13, files#19, datetime#2 `80722b3` | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP7 | Control centre and tiles | ✅ done | 2026-12-02 | neoui#64 `bf9f947` (W1), neoui#69 `279c0f4` (Pixel-run fixes) | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP8 | Lock screen | ✅ done | 2026-12-02 | neoui#70 `f624ade` (W2); replaces Navigation G6 | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP8b | Quick launch on the lock screen | ✅ done | 2026-12-05 | W5, neoui#76 `fde284d`: the dock's 4 apps on a short bottom swipe; PIN first when set. Pixel 2026-12-03: `unlocked (PIN)` then `lock quick opens phone` | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP9 | Screen-lock PIN | ✅ done | 2026-12-02 | neoui#70 `f624ade` (W2) | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| TP10 | Notification history | ✅ done | 2026-12-05 | W5, neoui#76 `fde284d`: 24 h store (`history.dat`), History sheet in the shade footer, action 13 `OPEN_HISTORY`, protocol 1.23 `SHELL_HISTORY` = 2. Pixel 2026-12-03: 5 entries listed, `history read (5 entries)` after a reboot. Open: a Settings row that opens it | [neoui-shell/top-panel](neoui-shell/top-panel.md) |
| POWER | Power menu v2: the full-screen sheet | ✅ done | 2026-12-02 | neoui#70 `f624ade` (W2, board `sh-power-menu-v2`, O5); no Recovery button yet (owner-pending, see Power menu v2) | [neoui-shell/top-panel](neoui-shell/top-panel.md) |

### Apps

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| WB0 | Host proof: Servo on emulated 32-bit ARM Linux | ✅ done | 2026-11-16 | GO; results in browser `wb0/` | [apps/browser/](apps/browser/README.md) |
| WB0p | Speed gate on a physical ARM board | ⏸ parked | 2026-11-16 | no board; the Pixel gives the numbers now (WB4, WB5) | [apps/browser/](apps/browser/README.md) |
| WB1 | Kernel: FP/NEON, 16 MiB stacks, GC memory, entropy | ✅ done | 2026-11-17 | kernel#19, e32-rs#3 | [apps/browser/](apps/browser/README.md) |
| WB2 | Rust std over P.I.P.S., Tokio, TCP over NeoNet | ✅ done | 2026-11-19 | browser#3–#6, build#33 #34 #37, e32-rs#4 #5, kernel#21 #24, legacy#6, ossrv#1 #2 | [apps/browser/](apps/browser/README.md) |
| WB3 | SpiderMonkey, interpreter only (JSSHELL.EXE) | ✅ done | 2026-11-19 | browser#7, mozjs#1; jssuite 9 ok on the Pixel | [apps/browser/](apps/browser/README.md) |
| WB4 | Servo in the Browser app (engine NEOWEBE) | ✅ done | 2026-11-20 | browser#8, build#40, kernel#31, ossrv#3, mozjs#2 | [apps/browser/](apps/browser/README.md) |
| WB5 | Input and chrome; scrolling 15–18 fps | ✅ done | 2026-11-21 | browser#10 #11, ossrv#5, servo#1, webrender#1, build#47, docs#52 #53 | [apps/browser/](apps/browser/README.md) |
| WB6 | Certificates, cookies, logins, Wi-Fi portals | 🔵 active | 2026-12-05 | UI5 done (browser#13); site storage on C: (W6: servo#3, browser#21); the rest moved to WB8e | [apps/browser/](apps/browser/README.md) |
| WB7 | Media: video and sound, MSE, full screen (plan 2026-12-08: wb7-media.md) | 🔵 active | 2026-12-08 | WB7a–WB7f below | [apps/browser/](apps/browser/README.md) |
| WB7a | servo-media backend `std/media-neo` over Files' decoders and NeoAudio | 🔵 active | 2026-12-08 | servo `wb7`: the `media-embedder` hook | [apps/browser/](apps/browser/README.md) |
| WB7b | MSE: MediaSource, SourceBuffer in the Servo fork | 🔵 active | 2026-12-08 | the MSE contract fixed (servo `wb7`) | [apps/browser/](apps/browser/README.md) |
| WB7c | Full-screen video `br2-video` (= UI6), protocol 1.7, the direct frame path | ✅ done | 2026-12-09 | the direct path into NEOWEB's surface (protocol 1.7, browser `wb7` `c4e4adc`): on the Pixel 2026-12-09 | [apps/browser/](apps/browser/README.md) |
| WB7d | A/V sync and speed (video-sync.md's rules, threaded H.264, boost) | 🔵 active | 2026-12-09 | timed NeoAudio clock, the non-reference skip, 10 s stats; 720p full screen 15–23 fps (goal 25) | [apps/browser/](apps/browser/README.md) |
| WB7e | Platform: P.I.P.S. high-res timeouts, cacheable framebuffer, NeoAudio stereo + timed position, NEOWEBE caps, the lingering engine | 🔵 active | 2026-12-08 | started | [apps/browser/](apps/browser/README.md) |
| WB7f | The gate: direct files + YouTube with sound, full screen, soak | ⬜ open | — |  | [apps/browser/](apps/browser/README.md) |
| WB8 | The chosen sites work (wb8-sites.md) | 🔵 active | 2026-12-08 | WB8a–WB8e below | [apps/browser/](apps/browser/README.md) |
| WB8a | Intl (ICU en/hy/ru) | ✅ done | 2026-12-11 | on browser main (browser#22, mozjs `wb8a`); in the wb7-int Pixel image 2026-12-08 | [apps/browser/](apps/browser/README.md) |
| WB8b | DOM prefs and a mobile user agent | ✅ done | 2026-12-11 | IntersectionObserver, FontFace, viewport meta, visualViewport, columns and the mobile UA on in `std/webengine` (browser#22); Web Animations and container queries stay off | [apps/browser/](apps/browser/README.md) |
| WB8c | Mask icons ✅ (2026-12-08), module-script CORS, the offline cause | ✅ done | 2026-12-09 | masks, GitHub (no CORS error), Reddit's inline SVG icons, the No connection cause (DNS / refused / timed out): Pixel 2026-12-09 | [apps/browser/](apps/browser/README.md) |
| WB8d | JIT (Baseline) over local code chunks | ✅ done | 2026-12-10 | Baseline on by default with a switch (WB9b); the cross-core flush, Ion and wasm moved to WB10c/i/j | [apps/browser/](apps/browser/README.md) |
| WB8e | Logins: cookie rule, JavaScript switch, certificate and password stores, `set2-app-browser` | 🔵 active | 2026-12-08 | started | [apps/browser/](apps/browser/README.md) |
| WB9 | A browser for daily use (plan 2026-12-10: wb9-daily.md) | 🔵 active | 2026-12-10 | WB9a–WB9d below | [apps/browser/](apps/browser/README.md) |
| WB9a | Memory: heap cap 1 GB, heap log, media buffers freed | 🔵 active | 2026-12-10 | cap 576 MB (the most that maps); heap log not built; budget/eviction next | [apps/browser/](apps/browser/README.md) |
| WB9b | Speed: the JIT on by default if faster, scrolling toward 30 fps, the chrome hides on scroll | ✅ done | 2026-12-10 | scroll 38–50 fps on the Pixel; JIT on + switch (owner); webrender `wb9b` | [apps/browser/](apps/browser/README.md) |
| WB9c | Input and tabs: contenteditable, long `<select>`/URLs, tab ids (protocol 1.8), tabs kept, history list | 🔵 active | 2026-12-10 | tabs, history list, restore checked on the Pixel; contenteditable + long select left | [apps/browser/](apps/browser/README.md) |
| WB9d | Video: 25 fps full screen, the WB7f gate | 🔵 active | 2026-12-10 | ~23 fps (bandwidth-bound: Venus VN5–6 or NEON next); WB7f gate open | [apps/browser/](apps/browser/README.md) |
| WB10 | The remaining parts (plan 2026-12-12: wb10-round.md): memory, logins, load speed, video, Ion, wasm, extras | 🔵 active | 2026-12-12 | WB10a–WB10k in wb10-round.md | [apps/browser/](apps/browser/README.md) |
| UI0 | The app and its chrome | ✅ done | 2026-11-17 | browser#1; 5/5 built; Buttons mode not run on Servo | [apps/browser/](apps/browser/README.md) |
| UI1 | Address, loading, reading | ✅ done | 2026-11-17 | browser#2; 3/3 built; the chrome doesn't hide on scroll with Servo | [apps/browser/](apps/browser/README.md) |
| UI2 | Opened pages and Options | ✅ done | 2026-11-21 | in WB5c (browser#10); eviction not checked on the phone | [apps/browser/](apps/browser/README.md) |
| UI3 | Forms and dialogs | ✅ done | 2026-11-21 | in WB5a (browser#10); all 5 work on Servo | [apps/browser/](apps/browser/README.md) |
| UI4 | Library and settings | 🔵 active | 2026-11-21 | 6/7 built (browser#10); `set2-app-browser` not re-checked since the Settings app's Apps pages (SE4a) | [apps/browser/](apps/browser/README.md) |
| UI5 | Safety and errors | ✅ done | 2026-11-22 | browser#13, servo and neoui `ui5` branches; 4/4 on Servo on the Pixel | [apps/browser/](apps/browser/README.md) |
| UI6 | Media (`br2-video`) | 🔵 active | 2026-12-08 | = WB7c; 1/1 built, Pixel-tested 2026-12-09 | [apps/browser/](apps/browser/README.md) |
| WB10a | Owed checks: the controls after a full-screen video ends, contenteditable's keyboard, a 300-option `<select>`, the long one-engine session | ✅ done | 2026-12-16 | Pixel: all three, plus the long one-engine session (Results) | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10b | Memory: a heap line every 30 s, heap pressure → tab eviction (protocol 1.10), the heap cap at 1 GB (kernel address space) | 🔵 active | 2026-12-16 | 1 GB heap merged (kernel#64); eviction under pressure not yet seen on the Pixel | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10c | The JIT's code flush reaches every core (WB8d's left item) | ✅ done | 2026-12-16 | kernel#64; jssuite 11 ok, smp 7 ok ×3 | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10d | Logins: per-tab JavaScript switch and cookie rule applied, GitHub (+ Google) sign-in kept across restarts, `set2-app-browser` | 🔵 active | 2026-12-16 | switch + cookie rule merged; NEOSET row merged (neoui#84); GitHub sign-in across a restart (owner types the credentials) and the row's phone look left | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10e | `KEYSTORE.EXE`: sealed passwords and Wi-Fi keys | 🔵 active | 2026-12-16 | KEYSTORE merged (neohw#36), Wi-Fi keys sealed; a browser password as a sealed blob not yet checked | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10f | Page loads under 10 s: timing per phase first, then the biggest costs | 🔵 active | 2026-12-16 | phases logged, history 2; long-session slowdown open (Wikipedia after YouTube 12.4 s vs 5.6 s cold) | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10g | A NEON YUV → RGB converter in `neo-format-media` (browser and Files) | ✅ done | 2026-12-16 | files#21; NEON YUV, 5.1 Opus; WB7f gate met | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10h | Venus VN5–VN6: hardware H.264/VP9 decode (hardware/venus.md) | ✅ done | 2026-12-16 | neohw#36, files#21: Venus decode in the browser; Files' own Venus playback still to see | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10i | Ion (the optimising JIT) on ARM32 | ✅ done | 2026-12-16 | mozjs#7: Ion 119 ms vs 232 ms | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10j | WebAssembly without POSIX signals | ✅ done | 2026-12-16 | mozjs#7: wasm without signals | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10k | Reading mode, Files opens downloads, Memory card start folder | 🔵 active | 2026-12-16 | built and merged (files#21); Reading view, downloads into Files and the picker's start folder not yet checked on the Pixel | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| WB10l | The page's video player: NeoSymbian controls over the picture in three sizes (wide ≥ 420 px one row, medium the seek bar above the buttons, small the big play + full screen), double tap ±10 s, buffered range, time left, playback speed 0.5–2× with the pitch kept | ✅ done | 2026-12-16 | servo#6 + browser: Pixel at all sizes; boards `br2-video-inline`, `br2-video-inline-sizes`; the owner listens to 0.5×/2× | [apps/browser/wb10-round](apps/browser/wb10-round.md) |
| DT0 | Move Clock into the datetime repo | ✅ done | 2026-11-26 | NEOCLOCK 0xE0008001; neoui dropped `apps/clock` (datetime#1, neoui#59) | [apps/datetime](apps/datetime.md) |
| DT1 | DTSRV for alarms and timers | ✅ done | 2026-11-26 | protocol 1.19 service, stores, plan, cards; Pixel: alarm rang, came back after reboot | [apps/datetime](apps/datetime.md) |
| DT2 | Clock v2 | ✅ done | 2026-11-26 | every non-Proposed `clk2-*` board (23 snapshots); Ringing with a NeoAudio tone | [apps/datetime](apps/datetime.md) |
| DT3 | The calendar model | ✅ done | 2026-11-26 | `pim-ics`, `calendar-core` (RRULE subset with DST, fuzzed), DTSRV stores | [apps/datetime](apps/datetime.md) |
| DT4 | NEOCAL views | ✅ done | 2026-11-26 | every non-Proposed `cal2-*` board (27 snapshots); the shell mock is gone | [apps/datetime](apps/datetime.md) |
| DT5 | Reminders | ✅ done | 2026-11-26 | Pixel: a 1-minute reminder rang in Calendar | [apps/datetime](apps/datetime.md) |
| DT6 | Links: birthdays, .ics, share | ✅ done | 2026-11-26 | phone#11 (NCT2 birthdays), files#18 (Add to Calendar); Pixel-tested | [apps/datetime](apps/datetime.md) |
| DT7 | Home widgets | ✅ done | 2026-11-26 | ClockWidget and AgendaCard from `dtsrv.next` (neoui#59) | [apps/datetime](apps/datetime.md) |
| FA0 | Move Files to its own repo | ✅ done | 2026-11-17 | files `624fb01`, neoui#14; Pixel RAM boot | [apps/files/](apps/files/README.md) |
| FA1 | v2 browsing, footer tabs, icons | ✅ done | 2026-11-18 | files `4ed71d4`, e32-rs `0489694`, neoui `2047404` | [apps/files/](apps/files/README.md) |
| FA2 | Copy, move, trash, paste bar | ✅ done | 2026-11-18 | same PRs as FA1; protocol 1.11 progress in the shade | [apps/files/](apps/files/README.md) |
| FA3 | Recent, Types, search, bin, cleanup | ✅ done | 2026-11-18 | files `559c508` + `f00af5f`; Pixel: bin survives a reboot | [apps/files/](apps/files/README.md) |
| FA4 | Text and code viewer and editor | ✅ done | 2026-11-18 | files `e42811c`; Pixel: 5 MB log opens, byte-exact saves | [apps/files/](apps/files/README.md) |
| FA5 | Images: decoders, thumbnails, editor | ✅ done | 2026-11-19 | files#6; Pixel: 12 MP JPEG in 310 ms | [apps/files/](apps/files/README.md) |
| FA6 | Archives: zip, gzip, tar | ✅ done | 2026-11-19 | files#7; Pixel: 1 GB zip extracts in 70 s | [apps/files/](apps/files/README.md) |
| FA7 | vCard, iCal, fonts, certificates, hex | ✅ done | 2026-11-20 | files#8, phone#7; Add to Calendar later in files#18 (DT6) | [apps/files/](apps/files/README.md) |
| FA8 | Open with, share, file picker | ✅ done | 2026-11-20 | e32-rs#7, neohw#11, neoui#27, files#9 | [apps/files/](apps/files/README.md) |
| FA9 M0–M1 | Audio player and WAV | ✅ done | 2026-11-21 | files#10; the incoming-call test not run | [apps/files/](apps/files/README.md) |
| FA9 M1b | Background play: the media session | ✅ done | 2026-12-02 | files#19 `122f204` with top panel TP3 (neoui#64); shade and home controls | [apps/files/](apps/files/README.md) |
| FA9 M2–M6 | MP3 to MIDI | ⬜ open | 2026-12-02 | next: decoder choices, then M2 (MP3) | [apps/files/](apps/files/README.md) |
| FA10 | EPUB, docx, odt, rtf, xlsx | ✅ done | 2026-11-21 | files#11; Pixel-tested except pinch | [apps/files/](apps/files/README.md) |
| FA11 | PDF viewer (hayro fork) | ✅ done | 2026-11-25 | files#14, docs#64; Pixel-tested except pinch | [apps/files/](apps/files/README.md) |
| FA12 | Video player: H.264, VP8, VP9 | 🔵 active | 2026-11-26 | neoui#52, files#16; 720p30 plays on the Pixel; V5, V6, release layout open | [apps/files/](apps/files/README.md) |
| FA12b | A/V sync and speed fixes | ⬜ open | 2026-11-26 | seven steps in video-sync.md (FA12b plan); step 1 verifies files `fb90512` on the Pixel | [apps/files/](apps/files/README.md) |
| FA13 | Outside Files: USB, Bluetooth, MMS, .sis | ⬜ open | 2026-11-28 | USB chooser, B5, C10 and ST10 in their owning areas | [apps/files/](apps/files/README.md) |
| ST17 | CI upload on the server (OIDC, tokens, CI keys) | ⬜ open | 2026-12-16 | NS19; after ST14 | [apps/store-ci-publishing](apps/store-ci-publishing.md) |
| ST18 | Console publishing page and publish-action | ⬜ open | 2026-12-16 | after ST17 and ST12 | [apps/store-ci-publishing](apps/store-ci-publishing.md) |
| ST19 | Dev testers by invite code, on the phone | ⬜ open | 2026-12-16 | after ST17 and ST14 | [apps/store-ci-publishing](apps/store-ci-publishing.md) |
| ST20 | Server: classic imports, grades, reports, mail, Hide | ⬜ open | 2026-12-16 | NS22–NS24 | [apps/store-classic](apps/store-classic.md) |
| ST21 | NeoStore: grade badge and the Report sheet | ⬜ open | 2026-12-16 | after ST20 | [apps/store-classic](apps/store-classic.md) |
| ST22 | The classic corpus: triage, wave 1 (20), wave 2 (bulk), regrade | ⬜ open | 2026-12-16 | after ST20; feeds legacy L5 | [apps/store-classic](apps/store-classic.md) |
| ST12 | System packages: npk-pack, ROM stubs, reviewed caps | ✅ done | 2026-12-16 | merged: store#5, build#90 (`npk=`, `caps=` for ROM EXEs, ROM stubs, `neo npk`), kernel#65 + build#93 (the ROFS keeps header caps), neoui#83 phone#15 files#22 datetime#4 neoterm#3 browser#26 legacy#11 (reviewed `caps=`, `npk.toml`). `virt-taps` with every app on its reviewed caps and `PLATSEC_DIAG=1`: no refusals | [apps/store-system-apps](apps/store-system-apps.md) |
| ST13 | System updates in NEOINST | 🔵 active | 2026-12-16 | merged (store#8, neoui#86, protocol 1.25). `virt` (2026-12-16, test key for store + system): LIST shows ROM stubs `source=rom`; VERIFY `kind=npk code=`; a Clock `.npk` installs on C: and the C: copy runs (bare name, the loader's C: before Z:); `instcli remove-update` brings the ROM copy back; reconcile drops an update older than a new ROM's stub at boot; no PlatSec refusals. Pixel (2026-12-16, real keys, RAM boot): the published Clock with the ROM's code is refused ("not newer"); the newer one installs on C: while the shell holds and releases Clock (`app clock held for an update` / `released`); `remove-update` gives back the ROM copy. Left: `[requires] protocol`, a power cut mid-update, a newer image's reconcile on the phone | [apps/store-system-apps](apps/store-system-apps.md) |
| ST14 | Server channels and machine upload | ✅ done | 2026-12-16 | merged (store#6, with the console web v2 store#4) and live on atlas (`nsstore-api:main-66d5f74`, after a prod backup): migration 009, `channel=dev` on the index and updates, `POST /v1/dev/releases` (unsigned: 401), Promote to Stable in the console. The system UID block's owner was set in ST16 | [apps/store-system-apps](apps/store-system-apps.md) |
| ST15 | NeoStore lists and updates system apps | ⬜ open | 2026-12-16 | after ST7 and ST13 | [apps/store-system-apps](apps/store-system-apps.md) |
| ST16 | Build publishes system apps to Dev | ✅ done | 2026-12-17 | merged: store#9 (listings from the first signed upload, migration 010, `npk-pack --icon`/`keygen`, NEOSTORE packaged, `SYSTEM_KEYS`), browser#28, build#94 + #96 (`neo apps`, `neo publish` headers and skip), datetime#5, browser#30, store#13; the system key on atlas, registered on prod; `store` repo public; prod `nsstore-api:main-5f69222`. Dev has all 13 packages (approved, icons, licence, source); a second run published only the four that moved. The owner promoted all 13 to Stable (2026-12-17); `/v1/index` lists them. The `store` listing's UID was set to 0xE0009001 (owner-approved row update) and NeoStore 0.1.80 (`exe NEOSTORE.EXE`) republished and promoted; store#17 drops a built-in app's stale draft before a build's upload (prod `nsstore-api:main-23eb0bc`, 2026-12-17). Pixel run: a same-code Clock refused, a newer one installed, `remove-update` back to ROM | [apps/store-system-apps](apps/store-system-apps.md) |
| ST0 | Spikes: PlatSec proof, HTTPS, SIS enums | ✅ done | 2026-12-16 | first (NS13). Done on QEMU `virt`: NEOSECK (e32-rs#23) is refused writing `C:\sys\bin`, another `\private`, reading `\sys\bin` and a WriteDeviceData HAL call (-46 each); `PLATSEC_DIAG=1` (kernel#63, build#87); HTTPS NEOGET (browser#24); the SIS facts above. Pixel (2026-12-16): NEOSECK `5 ok, 0 failed` with a `*PlatSec* ERROR` line per refusal. NEOGET over HTTPS on the Pixel over Wi-Fi (2026-12-16, ST6 run): the signed index in 188 ms, NeoDebug 0.1.1 (1.39 MB) in 0.8 s, its SHA-256 matching the index | [apps/store](apps/store.md) |
| ST1 | The Go server on Atlas | 🔵 active | 2026-11-30 | API live. NeoDebug 0.1.1 verified, 1 of 3. NeoTube and NeoMusic deferred. | [apps/store](apps/store.md) |
| ST2 | Public catalogue and publishing console | ✅ done | 2026-12-16 | Public website live on Atlas. Console live since 2026-12-16: GitHub OAuth app "NeoStore console" (NeoSymbian org), Cloudflare edge header on `/console*`, owner signed in as admin. Console and website moved to the `store-web-*` boards (store `web-v2`), with Reviews, Developers (suspend), Installs, admins granted by the owner; `.npk` path checked on prod (`store-test`). Left: a non-owner sign-in check, delisting | [apps/store](apps/store.md) |
| ST3 | The `.npk` format and `npk-pack` | ⬜ open | 2026-12-16 | after ST6 (NS13); the manifest names its `abi` (NS15). Server side live (store#3, `st8-4f97117`): reading and verifying `.npk`, developer keys, UID blocks, review with system caps, per-ABI index and `/v1/updates`. Left: `crates/npk` + `npk-pack` in Rust to the same `META/SIGNATURE` format | [apps/store](apps/store.md) |
| ST4 | The app registry in neoui | ⬜ open | — | after ST3; opcodes reserved in protocol.md | [apps/store](apps/store.md) |
| ST5 | NEOINST for `.npk` | ⬜ open | 2026-12-16 | after ST4, on ST6's installer core | [apps/store](apps/store.md) |
| ST6 | NEOINST + SIS installs on the phone | 🔵 active | 2026-12-16 | replaces legacy L4's SWI port. Built: store#2 (NEOINST, INSTCLI, sis, inst-core), neoui#82, legacy#10. QEMU `virt`: X-plore and Frozen Bubble install, reinstall and uninstall, and Classic apps follows. Pixel RAM boot (2026-12-16, `DISK_C=1`): X-plore installs to C:, reinstalls, shows in Classic apps and runs; uninstall removes every file and its tile; Frozen Bubble installs to E: (hash in `C:\sys\hash`, the EXE loads) and uninstalls clean; 9 resets to fastboot during and after an install: always the old state or the whole install, never part of one; the runtime installs match the ROM-built files byte for byte; NEOSECK `5 ok`, no PlatSec refusals of NEOINST, LEGACY or SYSSTART; a side-loaded NeoDebug (SID 0xE0008A67) is refused (-46). (1) E: apps in Classic apps and (2) its refresh while open: fixed with ST7 (SISREG, legacy's 2 s re-read; Pixel 2026-12-16). Left: an upgrade to another version, SP/PU packages, FileRun/FileText (no test packages yet) | [apps/store](apps/store.md) |
| ST7 | NEOSTORE v1, the phone app, HTTPS via STOREGET | ✅ done | 2026-12-16 | NS17 (owner, 2026-12-16): the store app first, every install through it; without ratings (ST8). Built: store#7 (NEOSTORE, store-core, store-ui with 31 board snapshots, SISREG, approvals by sha256), browser#27 (STOREGET), build#91 (sisregistryclient shim, swisidchecker), neoui#85, files#23, legacy#12. Pixel RAM boot (2026-12-16): Discover loads the signed index over HTTPS; NeoDebug installs from the store (download, consent "reviewed by NeoStore", store approval, no -46), shows "Installed on C:" after a reboot and uninstalls from its page; X-plore side-loaded from Files gets the "Not from NeoStore" sheet, installs to E:, shows in Classic apps at once (SISREG + the swisidchecker) and runs; no PlatSec refusals of NEOSTORE, STOREGET, NEOINST or SISREG. Fixed on the way: NEOINST refused STOREGET's `<sha>.pkg` (now SIS by UID1). Left: a download resume after a power cut on the phone (host-tested; 1.4 MB downloads in under a second), "Get it from NeoStore" for a local copy on the phone (host-tested), uninstall stops a running app first, the side-load sheet's signer (fixed text) and capability count differ from Files', NeoDebug's registration keeps it out of Classic apps (hidden?) | [apps/store](apps/store.md) |
| ST8 | Ratings with the device key | ✅ done | 2026-12-16 | NS20 (owner, 2026-12-16): edit only, no reporting yet, no test posts to the live server. Server side live (store#3). Phone side: store#10 (store-core `rating.rs`, the Rate sheet, Ratings and reviews with Newest / Highest / Lowest, Your review, Settings' device key rows, NEOSTORE `rate.rs`), browser#29 (STOREGET 1.1: `POST` for `v1/apps/<id>/rating` only, GET's `date` line). Host: the server's Go handler takes the phone's Rust-signed vector (204, replay 409, changed signature 400). Pixel RAM boot (2026-12-16): the first run writes a 32-byte random `device.key`; Settings' fingerprint matches the public key derived off the phone; reset makes a new one; NeoDebug installed from the store shows Rate this app; the Rate sheet picks stars, counts text and sits above the keyboard; Ratings and reviews switches its three sorts; no PlatSec refusals of NEOSTORE or STOREGET. Fixed on the way: two sort chips lit at once (the kit's Chip flips itself), the keyboard stayed up after Cancel. Left: a post from the phone to the live server (owner: host only), reporting reviews, the moderation UI for ratings | [apps/store](apps/store.md) |
| ST9 | SisRegistry compatibility | ✅ done | 2026-12-16 | NS21 (owner, 2026-12-16): the 2010 client from its sources, fshell `swi` as the old client, the read set. Built: store#12 (SISREG's read set, `inst-core` `swreg`, the SISREGT test), oss.FCL.sf.mw.appinstall#1 (the client starts `SISREG.EXE`), fshell#2 (`swi` lists without SWI's launcher), build#95 (`sisregistryclient` from its `.mmp`: 179 of 216 exports real, the rest install-side stubs; `swi.exe`; USIF shim headers). QEMU `virt`: after NEOINST installs X-plore and Frozen Bubble, `swi list`, `swi list -v`, `swi list -m`, `swi -u` show both (name, vendor, UID), an unknown UID fails with -1; SISREGT 45 ok, 0 failed (UIDs, packages, IsInstalled, the SID queries, entries opened by UID, package and names; Version 1.64.0 and 0.94.0, Language, drives, Size, Sids, all 8 and 26 files, Property, Removable). Pixel RAM boot (2026-12-16, `DISK_C=1`): `swi` lists the two packages already on C:, SISREGT 45 ok, 0 failed, Classic apps shows both and Frozen Bubble runs; no PlatSec refusals. Left: an app on E: through the new client's SID checker on the phone (none was on E:; virt-tested in ST7 with the shim), install and uninstall through `swi` (NEOINST's), a third-party app that reads the registry | [apps/store](apps/store.md) |
| ST10 | Links from Files and Settings | ✅ done | 2026-12-16 | with ST7 (NS17). Pixel (2026-12-16): Files' Install opens NEOSTORE's side-load sheet; Settings → Apps lists the installed packages and uninstalls X-plore (its files and its Classic apps tile go). Left: the "Install apps from files" switch (NS17, later) | [apps/store](apps/store.md) |
| ST11 | STOREGET on the shared certificate store | ⬜ open | 2026-12-16 | needs browser WB6's certificates; HTTPS itself ships in ST7 | [apps/store](apps/store.md) |
| ST23 | Install without questions: NeoStore picks the drive, only real permissions | ⬜ open | 2026-12-17 | NS25 (owner, 2026-12-17). Found in the ST22 Pixel run: the consent sheet lists all six user capabilities for every package; Sky Force on E: looks for its data on C:; Angry Birds names E: for its reg file | [apps/store](apps/store.md) |

### Developer tools

| Stage | What | State | Updated | Next / evidence | Doc |
|---|---|---|---|---|---|
| DA0 | Design | ✅ done | 2026-11-10 | this document | [developer-tools/debug-access](developer-tools/debug-access.md) |
| DA1 | fshell runs | ✅ done | 2026-11-10 | T6: on QEMU through econs (build#12, graphics#1); on the phone over USB since DA3 | [developer-tools/debug-access](developer-tools/debug-access.md) |
| DA2 | Serial and fshell on QEMU, in CI | ✅ done | 2026-11-11 | T5, T7: kernel#4, kernel#6, build#14; the build CI job passes | [developer-tools/debug-access](developer-tools/debug-access.md) |
| DA3 | Second ACM function on the phone | ✅ done | 2026-11-11 | T8: kernel#7; two cu.usbmodem ports, monitor kept | [developer-tools/debug-access](developer-tools/debug-access.md) |
| DA4 | Files and programs from the Mac | ✅ done | 2026-11-11 | T9: kernel#8; phone.py sh, push, pull with SHA-256 | [developer-tools/debug-access](developer-tools/debug-access.md) |
| DA5 | Robustness | ✅ done | 2026-11-11 | T10, T11: kernel#9, kernel#10; the flood and full C: checks failed, skipped by the owner | [developer-tools/debug-access](developer-tools/debug-access.md) |
| DA6 | Installed boot | ⏸ parked | 2026-11-11 | T12: kernel#11; the host never sees the phone on a cold boot (KRN-027) | [developer-tools/debug-access](developer-tools/debug-access.md) |
| Later | memoryaccess, TRK, OST traces, coredumps | ⬜ open | — | each needs its own design (roadmap L1–L3) | [developer-tools/debug-access](developer-tools/debug-access.md) |

<!-- /board -->
