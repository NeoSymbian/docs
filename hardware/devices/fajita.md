<!-- SPDX-License-Identifier: Apache-2.0 -->
# OnePlus 6T (fajita): the second SoC

Part of [Hardware](../README.md) · Status: active · Updated: 2026-11-27

Written 2026-11-26, the day we got the phone. This is the port plan for the OnePlus 6T (fajita, Qualcomm SDM845): the
facts read from the phone, the decisions, and the stages OP0–OP13. The 6T was item 2 of the device recommendation in
[README.md](README.md#recommendation). The OnePlus 6 (enchilada) is the same board with another panel, so this
port should serve it too (untested).

**Status (2026-12-05):** OP0–OP13 done. NeoSymbian is **installed in `boot_b`** and slot b is active, so the 6T
boots it by itself; Sailfish OS stays on slot a (`fastboot set_active a` switches back). Open: OP14 (USB-C headphones).

**Earlier status (2026-11-26):** OP0–OP6 done, and **neoui runs on the 6T** (RAM boot): the launcher, apps, touch, keys, the USB console, CPU clocks with touch boost, and temperatures all work. Since `ROFS=ramdisk` (kernel#45), Z:'s ROFS rides as the boot image's ramdisk, which takes the image past the bootloader's ~49.5 MB kernel limit: the Files app is back in it. UFS reads work (read-only, OP6).

**UFS driver (2026-11-27):** U1–U6 done (kernel branch `fajita`, not pushed yet): our own UFS bring-up, 2 lanes at HS-G3, interrupts with an 8-slot queue (1 GB read at 392 MB/s), and guarded writes into `system_b` only. C: on `system_b` is the real C: since OP7 (it keeps files across reboots and never formats over another system's data), and the driver recovers from a dead host or a device reset mid-request (U6). Details: [The UFS driver](#the-ufs-driver-u1u6-2026-11-27).

**The phone changed (2026-11-27).** It no longer runs Ubuntu Touch; the owner had it reinstalled:
- **Software:** /e/OS 4.5.1 (Android 15, LineageOS-based) on slot a, active. Slot b holds OxygenOS 11.1.2.2 system and
  vendor, with the /e/OS recovery in `boot_b`.
  Since then: Sailfish OS on slot a (2026-12-03); NeoSymbian in `boot_b`, slot b active (OP13, 2026-12-05).
- **Firmware:** global OxygenOS 11.1.2.2 (Android 11) on both slots, `xbl`, `xbl_config`, `abl`, `tz`, `hyp`, `aop`,
  `modem` and `dsp` included. It was HydrogenOS 9.0.17.
- **GPT:** back to the stock layout (`system_a` = `system_b` = 0xB2C00000); Ubuntu Touch's layout is gone.
- **Bootloader:** reports "critical unlocked: false" and refuses fastboot writes to `xbl`, `abl`, `tz`, `aop`, ….
- **Seen on the new firmware:** a 2019 Android 9 kernel (TWRP 3.3.1) RAM-booted panics into Qualcomm CrashDump Mode,
  and `fastboot boot` of the /e/OS recovery returns to fastboot (it starts only from the fastboot menu).

**Our kernel on the new firmware (2026-11-27, 6 RAM boots).** The OP0–OP6 results below were measured on the old
firmware. Since the reinstall:
- **Boot:** a 36.4 MB `boot.img` (kernel + DTB 11.2 MB, ramdisk 25.2 MB) is accepted and boots to neoui.
- **RAM:** the same 1651 MB in 7 banks. Banks 0 and 1 moved slightly (0x81c00000–0x83e00000, 0x855ff000–0x85700000);
  banks 2–6 are unchanged.
- **Display:** the splash framebuffer is still at 0x9d400000 (1080×2340). Download mode is off, as before.
- **Hardware:** USB, the SMMU, UFS and touch all come up.
- **CrashDump:** the one seen that day was our own UFS semaphore bug, fixed in kernel `8f21452e`, not the firmware.
- **Not re-read yet:** the boots pass our own DTB (taken from the old `boot_a`). The live /e/OS device tree, the `dtbo`
  index and the exact kernel size limit under the new ABL are still to check. The reinstall runbook and the backups of the old firmware are kept
privately, outside this repo.

## Decisions (owner, 2026-11-26)

- **A new `kernel/baseport/arm64/sdm845_assp/`**, beside `sdm670_assp`. A driver is copied in when the stage that
  needs it comes, not all at once. Most SDM670 blocks sit at the same addresses on SDM845 (see the table below), so
  most copies are the same code with new tables. Fixes to a shared block have to go into both copies until the two
  folders are merged.
- **Ubuntu Touch stays on the phone** (until 2026-11-27: it now runs /e/OS, above). Every test is a RAM boot (`fastboot boot`), and nothing is flashed. The UFS
  driver stays read-only. C:/E: on UFS waits for the owner's call (OP7).
- **Board:** `kernel/baseport/arm64/fajita_variant/` (the `board.h` file `specific/oneplus_fajita.cpp`), built with
  `neo kernel fajita` / `neo nkernsa fajita`. The phone's DTB is `private/fajita.dtb`, never committed (like
  `private/bonito.dtb`).

## The phone (read over adb, 2026-11-26)

These facts were read on the old firmware (HydrogenOS 9.0.17), from the running Ubuntu Touch: `getprop`, `/proc/cmdline` and `/proc/device-tree`, read-only.

- **Software:** Ubuntu Touch (Halium 9, the downstream kernel 4.9.112).
- **Bootloader:** unlocked (`ro.boot.flash.locked=0`, verified-boot state orange). Slot `_a`.
- **IDs:** `project_name=18801` (the 6T), `hw_version=41`, `dtbo_idx=18`.
- **RAM:** 0x80000000 + 4 GB, and 0x180000000 + about 3.9 GB (the 8 GB model). Only the part below 4 GB is ours
  until `TPhysAddr` is widened ([roadmap](../../roadmap.md) M4).
- **CPUs:** 8, MPIDR 0x000–0x700 with Aff1 = core, as on bonito. Mainline says 4 × A55 + 4 × A75 (bonito: 6 + 2).
  PSCI `smc`.
- **GICv3:** GICD 0x17a00000, GICR 0x17a60000, the same as bonito.
- **Storage:** UFS only (`androidboot.bootdevice=1d84000.ufshc`), the usual Qualcomm A/B partition set (`boot_a/b`,
  `dtbo_a/b`, `modem_a/b`, `system_a/b`, `vendor_a/b`, `userdata`, …). No eMMC.
- **Panel:** `dsi_samsung_s6e3fc2x01_cmd_display`. The bootloader (ABL) starts it in **command mode**. Mainline Linux
  drives it in video mode, but what counts for us is what ABL leaves on, as for bonito's splash.

### Reserved memory (from the live DTB)

| Region | Base | Size | Note |
|---|---|---|---|
| hyp | 0x85700000 | 0x600000 | the same as bonito, so `A64_BOOT_RAM_END=0x85700000` holds |
| xbl | 0x85e00000 | 0x100000 | |
| removed | 0x85fc0000 | 0x4b40000 | cmd-db and SMEM inside it, as on bonito |
| qseecom | 0x8ab00000 | 0x1400000 | |
| ips_fw, ipa_gsi, gpu | 0x8c400000 / 0x8c410000 / 0x8c415000 | 0x10000 / 0x5000 / 0x2000 | IPA firmware at 0x8c400000 |
| adsp | 0x8c500000 | 0x1a00000 | |
| wlan_fw | 0x8df00000 | 0x100000 | |
| modem | 0x8e000000 | 0x7800000 | |
| video, cdsp, mba, slpi, spss | 0x95800000 … 0x97b00000 | | |
| cont_splash | **0x9d400000** | 0x2400000 | the framebuffer |
| bootloader_log | 0x9fff7000 | 0x100000 | |
| param, ramoops, mtp | 0xac200000 / 0xac300000 / 0xac700000 | 1 / 4 / 11 MB | |

The early kernel heap bonito uses (0xA2000000 + 96 MB) is free here too.

### Devices on the I2C buses (from the live DTB)

| Bus | Address | Part |
|---|---|---|
| 0xa90000 (QUP1 SE4, "i2c12") | 0x20 | Synaptics RMI4 touchscreen (`s3320` in the downstream DTB; S3706B per mainline) |
| 0xa88000 | 0x55 | TI bq27xxx fuel gauge (`bq27541` downstream, BQ27411 per mainline) |
| 0xa88000 | 0x26, 0x08, 0x0c | OnePlus fast charge MCU, two SMB1355 chargers |
| 0x890000 | 0x34 / 0x3a | NXP TFA9894 speaker amp / Maxim MAX98927 (one of the two is fitted) |
| 0x88c000 | 0x28 | NXP NFC |
| 0x89c000 | 0x42 | FSA4480 USB-C audio switch |

### SDM845 against our SDM670 drivers

Mainline Linux (`sdm845.dtsi`, `sdm845-oneplus-common.dtsi`, `sdm845-oneplus-fajita.dts`) was read as a register
reference only. No code was copied.

| Block | On SDM845 / fajita | For us |
|---|---|---|
| GIC, timer (PPI 19 = virtual), watchdog 0x17980000 | the same | as is |
| SPMI arbiter (0xc440000, obsrvr 0xe600000, cnfg 0xc40a000) | the same | as is |
| DWC3 0xa600000, QUSB2 v2 PHY 0x88e2000, qscratch 0xa6f8800 | the same | as is (we keep ABL's PHY values) |
| RPMh 0x179e0000, cmd-db 0x85fe0000, SMEM 0x86000000, TCSR mutex, QMP 0xc300000, SMP2P items | the same | as is; PM8998 rail names differ |
| cpufreq (OSM, L3 0x17d41000) | the same block | 4 + 4 cores, new step tables |
| LLCC | 4 banks + broadcast (SDM670: 2) | a new slice table (OP10: done) |
| TSENS | the same addresses | check the sensor count |
| MSS 0x4080000, IPA v3.5.1, WCN3990 0x18800000, ADSP | the same IP | new carve-outs (OP10); no SMEM 134 board record needed (ABL leaves none, the modem runs without it) |
| eMMC (`qcom_sdhci`) | not fitted | replaced by UFS: host 0x1d84000, QMP UFS PHY v3 0x1d87000, ICE 0x1d90000 |
| TLMM | the same tiles, other GPIO numbers | new pin numbers |
| Keys | power = PM8998 PON; volume = PM8998 GPIO 5/6 (not RESIN); the alert slider on TLMM 126/52/24 | small changes |
| Battery | the bq27xxx gauge over I2C, not the PMIC gauge; the PMI8998 charger is at SPMI SID 2 (PM660: SID 0) | a new small I2C driver |
| Haptics | the PMI8998 haptics block (unverified) | new |
| Audio | WCD9340 codec over SLIMbus, the TFA9894 amp, jack detection in the WCD934x | new, the largest block after UFS |

## Stages

Each stage is a RAM boot on the 6T; a stage is done when its exit check passes there. The gates in the workspace's
CLAUDE.md apply too: the build on atlas, CI green, bonito unaffected.

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| OP0 | Device facts and DTB | done | 2026-11-26 | private/fajita.dtb; boot header facts on this page |
| OP1 | ABL probes | done | 2026-11-26 | green and blue on the 6T's screen |
| OP2 | The board | done | 2026-11-26 | fajita_variant; neoui launcher up |
| OP3 | Debug link | done | 2026-11-26 | USB console, AUTOFASTBOOT, phone.py (kernel 58470a68) |
| OP4 | Input | done | 2026-11-26 | keys and RMI4 touch |
| OP5 | Clocks | done | 2026-11-26 | cpufreq 4 + 4, touch boost, TSENS |
| OP6 | UFS, read-only | done | 2026-11-26 | every LUN's GPT read; PRs kernel#46 build#67 |
| U1 | UFS: Linux's split (core, vendor ops, QMP PHY) | done | 2026-11-27 | `blk init` + `blk luns` as in OP6 (kernel 90eea545) |
| U2 | UFS: our own bring-up | done | 2026-11-27 | `blk reset`: link, NOP, fDeviceInit, LUNs (kernel 90eea545) |
| U3 | UFS: 2 lanes, HS-G3 | done | 2026-11-27 | `blk gear`: pwrmode 11, lanes 2/2 (kernel 90eea545) |
| U4 | UFS: interrupts + request queue | done | 2026-11-27 | 1 GB at 328 MB/s, 0 errors, `boot_a` hash matches (kernel df7ff8d1) |
| U5 | UFS: guarded writes, C: on `system_b` | done | 2026-11-27 | guard + wtest; a file survives 3 reboots; 392 MB/s (kernel 18afb83c, 8f21452e) |
| U6 | UFS: error recovery, own init by default | done | 2026-11-27 | 4 injected faults recovered, data intact (kernel afc16193) |
| OP7 | C: on UFS | done | 2026-11-27 | C: on `system_b` (2.79 GB); formats only blank space or our own MBR (kernel f762cbec) |
| OP8 | Panel | done | 2026-12-02 | brightness, screen off and wake over DSI0 DCS (kernel#51) |
| OP9 | Battery | done | 2026-12-02 | bq27541 gauge (read only) + PMI8998 charger: 1 A FCC, ICL from APSD; 94 → 100 % (kernel#50, #52) |
| OP10 | Modem | done | 2026-12-03 | LTE registration, calls and SMS both ways (kernel#53); no call audio until OP12 |
| OP11 | Wi-Fi | done | 2026-12-03 | WPA2 join, DHCP and ping over Wi-Fi beside LTE (kernel#54, neohw#25) |
| OP12 | Audio and haptics | done | 2026-12-05 | a: ADSP, b: vibration (kernel#55, neohw#26), c: SLIMbus + WCD9340 (kernel#56, neohw#27), d: call audio (kernel#57, neohw#28), e: loudspeaker capped (kernel#58, neohw#29, build#82); the Wi-Fi start crash fixed (MSA in RAM, kernel#58) |
| OP13 | Install | done | 2026-12-05 | NeoSymbian in `boot_b`, slot b active and marked successful by the launcher; Sailfish stays on slot a (kernel#59, build#83) |
| OP14 | USB-C headphones | open | — | FSA4480 switch + WCD9340 headset detection (no 3.5 mm jack on the 6T) |
<!-- /stages -->

| Stage | Work | Exit |
|---|---|---|
| **OP0** device facts + DTB ✅ | This page's facts. Copy the live DTB and `boot_a` off the phone, read the boot image header (version, page size, load address), pick the appended DTB whose `qcom,msm-id` / `qcom,board-id` match (SDM845 v2.1, `<8 0 18801 41>`) as `private/fajita.dtb`. `fastboot getvar all` (product name for `phone.py`) | `private/fajita.dtb`; the header facts on this page |
| **OP1** ABL probes ✅ | bonito's boot probes (`bonito_variant/probes`), built with fajita's framebuffer (`FB_BASE=0x9d400000 FB_BYTES=0x9a3f80`). If the command-mode panel doesn't show RAM writes, find the MDP frame kick | green (AArch64 EL1) and blue (AArch32 EL0) on the 6T's screen |
| **OP2** the board ✅ | `fajita_variant` (`variant.conf`, `oneplus_fajita.cpp`: GIC, timer, framebuffer console, a minimal I/O map), an empty `sdm845_assp/` | `neo nkernsa fajita`: nkernsa results on the screen; then `neo kernel fajita`: 8 CPUs, the self-test extension, the user side up to the neoui launcher (no input yet) |
| **OP3** debug link ✅ | `qcom_dwc3` + `qcom_usbpower` + the ACM monitor, the watchdog and `AUTOFASTBOOT` (the H0 equivalent), plus the OnePlus fixes below | `phone.py` reads the log, takes `shot`s and sends the phone back to fastboot |
| **OP4** input ✅ | keys (PM8998 PON + GPIO 5/6), the RMI4 touchscreen on 0xa90000 (its GCC clock, pins, supply, reset) | neoui takes taps and the volume keys |
| **OP5** clocks ✅ | cpufreq for 4 + 4, TSENS (RPMh came with OP3; the LLCC table moved to OP10, only the modem needs it) | touch boost works; temperatures in Dev tools |
| **OP6** UFS, read-only ✅ | the UFS host + QMP PHY, link start-up, READ(10) on each LUN, GPT per LUN, `blk` monitor commands | every LUN's GPT listed; read speed measured; no write path built |
| **OP7** C: on UFS | the owner's call, made 2026-11-27: C: on `system_b` (2.79 GB, no E:), /e/OS keeps `userdata`; never format over another system's data | files survive a reboot |
| **OP8** panel | DCS over DSI0 to the S6E3FC2X01 (brightness 0–1023, sleep, wake) | brightness slider, screen off and on |
| **OP9** battery | the bq27xxx gauge, the PMI8998 charger at SID 2 | percentage and charging state in the top panel |
| **OP10** modem | the LLCC slice table (4 banks on SDM845), then MSS on OnePlus firmware: carve-outs, rmtfs, the SMEM board record | the modem registers; a call and an SMS |
| **OP11** Wi-Fi | WCN3990 with OnePlus board data | joins a WPA2 network |
| **OP12** audio and haptics | a ADSP firmware from modem_a; b PMI8998 haptics; c SLIMbus NGD + WCD9340; d earpiece + mic; e TFA9894 speaker, DSP bypassed, capped at about −20 dBFS | call audio, the speaker (capped); a vibration |
| **OP14** USB-C headphones | the FSA4480 analog switch on USB-C, WCD9340 headset detection; the USB debug console shares the port | headphones and the headset mic |
| **OP13** install ✅ | A/B install on UFS, like FS4/FS5 on the Pixel: the owner chose slot b, active (2026-12-05) | the phone boots NeoSymbian by itself |

## Results

### OP0 (2026-11-26)

- **`boot_a` (Ubuntu Touch's):** Android boot header **v1** (header size 1648). Page 4096; kernel at base + 0x8000,
  tags at + 0x100; a gzip arm64 Image with `text_offset` 0x80000; three DTBs appended after it.
- **The appended DTBs:** the SoC's own (`board-id` 0), one each for SDM845 v1 (`msm-id 0x141 0x10000`), v2 (0x20000)
  and **v2.1 (0x20001)**. The phone is v2.1. ABL merges that base DTB with `dtbo` entry 18, which gives the live
  tree (`board-id <8 0 18801 41>`). `private/fajita.dtb` is the v2.1 base DTB; on atlas it is in
  `/DATA/dev/build/private/fajita.dtb`.
- **`fastboot getvar`:**
  - `product:sdm845` (not a codename: `phone.py --product` needs a board → product map in OP3);
  - `variant:SDM UFS`, `unlocked:yes`, `secure:yes`, `kernel:uefi`;
  - `max-download-size` 512 MB, logical block 4096;
  - slot a successful.
- **To fastboot:** `sudo reboot bootloader` in Ubuntu Touch (plain `adb reboot bootloader` lacks the permission),
  or **Volume Up + Volume Down + Power** held, which also gets a hung image back to fastboot. Since OP3, the monitor's `fastboot` and `AUTOFASTBOOT` do it with no buttons.

### OP1 (2026-11-26)

- **The ABL takes our boot image as is:** `tools/mkboot.py`'s header v0, gzip arm64 Image with `text_offset`
  0x80000, the v2.1 DTB appended.
- **`probe-a64`:** the screen turned all green. Our AArch64 code runs at EL1 with the MMU off, and its RAM writes to
  `cont_splash` (0x9d400000) reach the command-mode panel. ABL leaves the display refreshing from RAM, so no MDP
  frame kick is needed.
- **`probe-el0`:** all blue. AArch32 code at EL0 under our EL1 runs.

### OP2 (2026-11-26, kernel branch `fajita`)

- **Board:** `fajita_variant` (bonito's board file with the 6T's framebuffer; the GIC and the watchdog mapped) and
  an empty `sdm845_assp`. Built on atlas (workspace `fajita`) with `DTB=…/fajita.dtb`; RAM-booted with
  `fastboot -s <serial> boot` (`neo flash` waits for OP3's product map).
- **nkernsa:** the whole suite ran to "Tests Completed" with **0 failures**. Suspend/Kill/Migrate, with its ~140
  cross-CPU cases, is the long part.
- **ekern + the baseline user side:**
  - the user side is the atlas baseline's, with no Rust EXEs, so no neoui;
  - it boots to the 2010 window server's **eshell prompt** on the 6T's screen.
- **Next:** a ROM with neoui (`rust/` staticlibs + `exes.txt`) for the launcher. With no input drivers yet, taps wait
  for OP4.

### OP3 (2026-11-26, kernel `58470a68`)

The Pixel's USB console drivers sent the 6T into "QUALCOMM CrashDump Mode": a secure-side bus error, which happens even
with download mode off. OnePlus's ABL leaves USB unlike Google's after `fastboot boot`. Each gap was found with
breadcrumbs pinned on screen and photographed, with the root-cause research by Codex.

| Gap left by OnePlus ABL | Seen as | Fix (`sdm845_assp/`) |
|---|---|---|
| QUSB2 PHY powered down (`0x210 = 0x23`, PLL status `0x04`; Google's ABL: `0x17`) | the first endpoint command hangs | `A64UsbPhyInit`: GCC PHY reset, then the phone's own init table (live DT `qcom,qusb-phy-init-seq`), PLL ready (`0x17`) |
| no SMMU match for USB's stream `0x740` (unmatched streams fault) | the first TRB fetch (first DMA read) hangs | `Smmu_IdentityMap(0x740, 0)`, the identity context IPA uses on the Pixel (downstream: `qcom,smmu-s1-bypass`) |
| (precaution) NoC bandwidth for USB | | BCM votes APPS→USB (`SN12`, `SN3`, `CN0`) and USB→DDR (`SN11`, `SN0`, `SH0`, `MC0`); `ACV` left out |
| the command DB is not where mainline says | | its base from the AOP's pointer at `0x0c3f000c` (two candidates mapped) |
| download mode on | every reset or watchdog bite → CrashDump | `qcom_dload.cpp`: off at boot (an SCM I/O write of 0 to `TCSR_BOOT_MISC_DETECT`), so resets are plain resets |
| PON's first SPMI channel belongs to another EE | the reboot-reason write was refused (`-21`), so `fastboot` landed in Ubuntu Touch | prefer the channel the apps EE owns (like Linux `pmic_arb_read_apid_map_v5`) |

- **Also fixed:** the aggregate USB AXI clock is at GCC `0x8201c` on SDM845, and the cold path no longer writes the
  shared clkref gates.
- **Not needed on a RAM boot:** ABL leaves the USB GDSC and clocks on. On the installed boots of OP13 it left them on
  too (after `fastboot reboot`), so the cold path is still untested.
- **The two-phone hazard:** both boards' consoles enumerate as "Symbian Pixel debug". With the Pixel also running,
  pass `--monitor-port /dev/cu.usbmodemN` (or `--device`). `ANDROID_SERIAL=<the 6T's serial>` only picks the fastboot device;
  `phone.py`'s fastboot wait honours it since OP3.

### OP4 (2026-11-26, kernel branch `fajita`)

The 6T gets copies of bonito's `a64_keys.cpp` and `a64_touch.cpp` (`fajita_variant/specific/fajita_keys.cpp`,
`fajita_touch.cpp`) with its own wiring (owner: the Pixel's files stay untouched; merge them with a board table later).
The wiring comes from the live DT.

| Part | 6T wiring |
|---|---|
| Power | PM8998 PON `0x810` bit 0 |
| Volume Down / Up | PM8998 GPIO5 / GPIO6 (`0xc410` / `0xc510` bit 0, active low); the Up + Down 2 s → fastboot combo kept |
| Touch IC | Synaptics RMI4 (S3706) at I2C 0x20; sensor range 1079 × 2339 |
| I2C | SE12 = QUP wrapper 1 SE4 at `0xa90000`; GCC branch `0x184d4`, RCG `0x184d8`, vote bit 26; `qcom_geni_i2c` engine 0 |
| Pins | SDA/SCL gpio49/50 (north, `qup12`), reset gpio99 (north), attention gpio125 (**east** on SDM845) |
| Supplies | 1.8 V: TLMM gpio88 (east) driven high; 2.8 V: RPMh `ldoa28` at 3.008 V |

**Verified:** all three keys report down/up; touch has 54 presses and releases, 0 errors, 0 dropped (taps and
multi-finger swipes); Volume Up + Down held returns the phone to fastboot.

**Left out:** the hall sensor (gpio124), the alert slider (TLMM 126/52/24), and the touch interrupt (polled, as on the
Pixel).

### neoui on the 6T (2026-11-26)

**Working:** the neoui launcher and apps run on the 6T. The owner opened Clock, Settings, Terminal, UI kit and Dev
tools, went home after each, swiped and used the keys. The log shows no fault and no panic; touch counted 126
presses and releases with 0 errors.

- **How it's built:** atlas workspace `fajita-ui`, a copy of `armv8p` (build `9f4e9df`, owner's OK), with the kernel
  on branch `fajita` (from a git bundle; nothing pushed). Then:
  `DTB=…/fajita.dtb AUTOFASTBOOT=1500 USBDEBUG=1 ROFS=1 ROFS_CORE='\.dll$' neo kernel fajita`. No `EMMC_C`: the 6T has
  no eMMC, so C: is the RAM drive.
- **The bootloader's size limit:** OnePlus/Qualcomm ABL unpacks the gzip kernel at base + 0x80000 and allows only
  up to its device-tree address (`TagsAddress` 0x3200000, the stock `QcomModulePkg.dec` value), so the unpacked image
  must stay under **~49.5 MB**. Past that, `fastboot boot` says OKAY and the phone silently stays in fastboot. Google's
  ABL on the Pixel takes the full 67.7 MB image.
- **The trimmed image:** `fajita-ui/build/rust/exes.txt` is the full list (kept as `exes.full.txt`) minus NEOFILES
  (11.8 MB), NEOPHONE, NEOCONT, NEOMSG (9.4 MB together) and NEOWEB/NEOWEBE (NEOFILES and the phone apps came back
  later through the ramdisk route and OP10). That makes the image 41.7 MB. Their
  launcher icons stay, and tapping them does nothing.
- **The hardware daemons** (MODEMD, HWHUB, AUDIOD, WIFID, NEONET, GNSSD) start and cope with no hardware: HWHUB
  reports "no hardware", NEONET falls back to loopback. The status bar shows "Starting modem…".
- **Next, the ramdisk route:** ship Z:'s ROFS as the boot image's ramdisk (ABL loads it at base + 0x3400000, up to
  base + 0x5700000, 35 MB), and have `a64_medrofs` find it through the DTB's `linux,initrd-start`. The core image
  (≤ ~45 MB) plus the ramdisk (≤ ~33 MB) then hold the full ROM, until Z: comes from UFS (OP6/OP13).

### OP5 (2026-11-26)

`sdm845_assp/qcom_cpufreq.cpp` and `qcom_tsens.cpp` are copies of the SDM670 drivers. The OSM and TSENS blocks sit at
the same addresses on SDM845, and the frequency tables are read from the hardware at boot. The only change is SDM845's
core split: cpu 0–3 silver (capacity 611), 4–7 gold (1024).

| Domain | Steps | Range | ABL leaves it at |
|---|---|---|---|
| silver (A55, cpu 0–3) | 18 | 300–1766 MHz | 1612 MHz |
| gold (A75, cpu 4–7) | 27 | 825–2803 MHz | 825 MHz |
| L3 | 14 | 300–1478 MHz | 940 MHz |

**Verified:**
- **Touch boost:** the first touch puts all three domains at their top steps, and they return to ABL's steps ~3 s after
  the last touch.
- **TSENS:** 21 of 21 sensors valid; 34.7 °C at rest, 40.2 °C after a few seconds boosted.

**Not checked:** the Dev tools temperature page.

### OP6 (2026-11-26)

`sdm845_assp/qcom_ufs.cpp`: ABL leaves UFS up, so the driver **adopts** ABL's host and link instead of bringing
them up. The QMP PHY tables, link start-up and supplies are not needed and not written (`shortcut:` in the file).
- **What ABL leaves** (`blk info`, which reads the host only after its GDSC and clocks check on):
  - the host is enabled, the device is present, and both request lists are ready (HCS 0x10f);
  - the link is in fast mode, HS-G3 series B, with **1 lane each way** (the DT says 2);
  - its transfer list is in its own memory, and the task list is stopped;
  - the PHY is started and ready.
- **SMMU:** UFS's streams 0x100/0xf already match an SMR that routes to context bank 2, with translation off
  (SCTLR.M = 0). DMA is therefore physical, as for the Pixel's eMMC, and `Smmu_IdentityMap` leaves it alone.
- **`blk init`:** points the host at our own transfer list, sends NOP OUT, then TEST UNIT READY and
  READ CAPACITY(10) on LUNs 0–7. Six answer, all with 4096-byte blocks.
- **Read only by construction:** one function builds every command, and it refuses any opcode but TEST UNIT READY,
  REQUEST SENSE, INQUIRY, READ CAPACITY(10) and READ(10). There is no `A64BlkDev_Write`. `A64BlkDev_Init` declines,
  so C: stays the RAM drive.

| LUN | Size | Holds |
|---|---|---|
| 0 | 116 GB | `ssd`, `persist`, `misc`, `param`, `keystore`, `frp`, `op2`, `config`, `system_a`, `system_b` (2.79 GB each on the stock GPT; 4.6 GB and 1 GB under Ubuntu Touch), `odm_a/b`, `userdata` (110 GB) |
| 1, 2 | 4 MB each | `xbl_a` + `xbl_config_a`; `xbl_b` + `xbl_config_b` |
| 3 | 32 MB | `cdt`, `ddr` |
| 4 | 3 GB | the A/B firmware set: `aop`, `tz`, `hyp`, `modem` (120 MB), `abl`, `dsp`, `boot` (64 MB), `vendor` (1 GB), `vbmeta`, `dtbo`, `LOGO`, the `fw_ufs*` images; then `devinfo`, `splash`, `logdump`, `minidump` and others |
| 5 | 32 MB | `modemst1/2`, `fsg`, `fsc` |

**Verified:**
- **Read speed:** 64 MB in 303 ms, about **216 MB/s**, polled at one lane.
- **The data itself:** `boot_a`'s first 4 MB, read through `blk dump` from an unaligned 512-byte sector, has the same
  SHA-256 as the copy taken through Ubuntu Touch.
- **The rest of the phone:** the UI keeps running with no faults, and `drivers` lists `ufs` as partial.

Monitor commands:
- `blk info`: ABL's state;
- `blk init`: adopt;
- `blk luns`: every LUN's GPT;
- `blk lun N`: the LUN that `blk read`/`blk dump` use, in 512-byte sectors;
- `blk speed`.

### The ramdisk route (2026-11-26)

`ROFS=ramdisk` (kernel#45, docs filesystem.md FS7) works on the 6T unchanged:
- The kernel carries only the ROFS's 4 KB header and its hashes, and the image itself is the boot image's ramdisk.
- ABL put the ramdisk at 0x83700000–0x84eff000 and named it in `/chosen`; the kernel keeps that range out of
  its RAM banks.
- On boot, `[media] ROFS from the ramdisk`, and the hash check passes for every block.

**The ramdisk's own limit:** ABL loads it below the hypervisor region at 0x85700000, so it gets about **35 MB**. With
NEOFILES added, the ROFS was 37.5 MB, so NEOFILES goes into the core ROM instead (it runs in place there).

| | Kernel (core ROM) | Ramdisk (ROFS) |
|---|---|---|
| Limit on the 6T | ~49.5 MB | ~35 MB |
| Trimmed list + NEOFILES | 28.6 MB | 25.2 MB |

The build: `ROFS=ramdisk ROFS_CORE='(?i)\.dll$|neofiles\.exe$' neo kernel fajita` (plus `DTB`, `AUTOFASTBOOT`,
`USBDEBUG`), with NEOFILES back in `exes.txt`.

**Verified:** Files opens and browses C: and Z:. The rest of the left-out apps (NEOPHONE, NEOCONT, NEOMSG, NEOWEB,
about 14 MB together) would fit in the room left: about 21 MB in the kernel and 10 MB in the ramdisk.

### The UFS driver, U1–U6 (2026-11-27)

The plan (the owner's choices, 2026-11-26): port the **design** of Linux's UFS driver, not its code (Linux is GPL-2.0;
[fajita-ufs-reference.md](fajita-ufs-reference.md) lists the facts used), with our own bring-up, 2 lanes, interrupts and
a request queue, and writes only into `system_b`. Kernel branch `fajita` (local commits, not pushed yet), files in
`sdm845_assp/`, split like Linux's:
- `ufshcd.cpp`: the generic UFSHCI 2.1 core: request lists, UIC commands, link start-up, power mode, every command
  through one builder with an allow-list, the block backend;
- `qcom_ufs.cpp`: Qualcomm's vendor steps: supplies, GDSC, clocks, resets, the hooks around HCE and link start-up;
- `qcom_ufs_phy.cpp`: the QMP v3 PHY tables and calibration.

| Stage | What it adds | Measured on the 6T |
|---|---|---|
| U1–U3 | our own init (`blk reset`) instead of adopting ABL's link; `blk gear` to HS-G3 Rate B on 2 lanes | link up, 6 LUNs; pwrmode 11, lanes 2/2; 231 MB/s polled |
| U4 | SPI 265 interrupt (ISR masks the line, IDFC wakes the waiter, 10 ms timer as a bound), 8 slots in flight | 1 GB at 328 MB/s, 0 UIC/fatal errors, 0 timeouts; `boot_a`'s hash matches the Ubuntu Touch copy |
| U5a | WRITE(10) with FUA, 4 KB read-modify-write below FAT's 512-byte sectors; `DISK_C=2` = monitor writes | `blk guard` refuses sector 0, the last of `system_a`, the first after `system_b`; `blk wtest` passes; 64 MB written at 141 MB/s |
| U5b | `DISK_C=1` = C: on `system_b` at boot (medblk's MBR + FAT) | a 3 MB file keeps its SHA-256 across 3 reboots; 1 GB read at 392 MB/s |
| U6 | error recovery (below); our own init at boot in every build (read-only without `DISK_C`, C: then the RAM drive) | 4 injected faults, each recovered on the first try; 1 GB at 397 MB/s afterwards |

**The write guard:** a write must lie inside `system_b` on LUN 0, found exactly once in the GPT; it is checked in the
block backend and again in the command builder. Never WRITE BUFFER, purge or write-protect flags.

**Data checks:** the first 64 MB of `system_a` and `userdata` hash the same before and after every write test, on the old
layout (Ubuntu Touch, U5a) and on the stock one (/e/OS, U5b). On the stock layout the driver found `system_b` by name at
sectors 6543872–12401151 (2.79 GB), so C: takes all of it.

**A bug found on the way (U5b):** with C: on UFS, the boot-time init waits in the extension thread and later the file
server waits in its own. A wake-up left by both the interrupt and the timer firing made `NFastSemaphore::SetOwner`
fault (`nkern.cpp` 494: CrashDump). Fixed by dropping the count when the owner changes (kernel `8f21452e`).

**Monitor:** `blk reset`, `blk gear`, `blk irq on|off`, `blk speed [MB]`, `blk guard <sector>`, `blk wspeed [MB]`,
`blk hash <part> [MB]`, besides OP6's commands.

**Notes:**
- Before `blk gear` the link runs in PWM-G1 (~0.5 MB/s): a large read then blocks the monitor for minutes.
- fshell on a fresh C: needs Settings → Developer options → USB debugging (off by default); neoui saves it on C:.

**Error recovery (U6, Linux's error handler reduced):** a slot timeout (1 s), a fatal error bit, a UniPro PA_INIT
error, or the host found disabled or without a device marks the link broken. Every read and write then resets and
restores it (device reset, HCE, link start-up, NOP, fDeviceInit, HS-G3; up to 5 tries; the LUNs and the allow-list
stay as found) and runs again, up to 3 times. `blk inject <n> [dev]` disables the host (or pulses the device's
reset) while the n-th request from then is in flight. On the 6T:
- the host disabled, then the device reset, each in the middle of a 64 MB hash: both hashes still match;
- a device reset during a write of an on-phone copy to C: (`cp`): the copy hashes like the original, also after a
  reboot;
- a device reset during `phone.py push`: the write recovers, but the YMODEM transfer overruns while the file server
  waits (about a second) and aborts; pushing again works;
- `shortcut:` no ABORT TASK first: a timed-out request resets the whole link.

### OP7: the real C: on `system_b` (2026-11-27)

**The owner's decision (2026-11-27):** C: stays on `system_b`, slot b's system partition (2.79 GB on the stock
GPT): C: only, no E: (too small). /e/OS keeps `userdata` on slot a. Z: on UFS is a later stage.

**The guard:** `system_b` belongs to slot b, so an /e/OS update installed into slot b, or a flash of slot b, puts
an Android filesystem there. medblk writes an MBR and FAT over a window without one, so the 6T's backend
(`A64BlkBoard_Window` in `ufshcd.cpp`) first reads `system_b`'s first 4 KB:
- our MBR (a FAT32 entry): C:, as before;
- all zero: C: is made there (medblk writes the MBR, FAT formats);
- anything else (ext4, erofs, f2fs, unknown): left alone, logged, and C: is the RAM drive.

So an /e/OS update into slot b replaces C:'s contents, and our next boot leaves the new system alone. To give
`system_b` back to C:, a `DISK_C=2` image's `blk head zero` blanks its first 4 KB.

**The build flag is now `DISK_C`** (C: on the phone's storage, eMMC or UFS; `EMMC_C` is its old name and still
works). The 6T's phone image: `DISK_C=1 ROFS=ramdisk ROFS_CORE='(?i)\.dll$|neofiles\.exe$' USBDEBUG=1
AUTOFASTBOOT=1500 DTB=…/fajita.dtb neo kernel fajita`.

**Checked on the 6T:**
- the C: from U5b is taken as ours, its files intact;
- with a test ext4 magic at `system_b`'s start (`blk head ext4`), the boot logs "an ext4 filesystem: left alone, no
  C:", C: is the RAM drive, and `system_b`'s first 64 MB hash the same before and after;
- after `blk head zero`, the boot writes a new MBR. The FAT volume behind it was untouched, so it mounts again with
  its files;
- daily use: 16 copies of a 4 MB file plus 60 small files written through fshell all hash right after a reboot;
  neoui's settings persist; Files shows "C: Phone memory 2.8 GB, 2.7 GB free";
- `system_a` unchanged throughout. `userdata` changed once between two sessions while the phone was away from the
  Mac (probably /e/OS running; not confirmed); our writes on C: leave it unchanged (hashed before and after).

**Not done:** UNMAP (`shortcut:` in `ufshcd.cpp`), E:, Z: on UFS.

### OP8: panel brightness, screen off and wake (2026-12-02, kernel#51)

The Pixel's D2 ([hardware README](../README.md)) again, with the 6T's panel commands. neoui's brightness slider,
Power key and screen timeout use the generic display HAL (`a64_display.cpp`), so only the two board parts are new:
- **`sdm845_assp/qcom_dsi.cpp`:** a copy of the Pixel's DCS writer over DSI0's command DMA. Read on the 6T: DSI0 is
  v2.2 (`HW_VERSION` `0x20020001`), and ABL leaves it in command mode (CTRL `0x1f5`), as on the Pixel. ABL's packet
  page is `0x9c0e1000` (DMA_BASE at handoff), outside our kernel bank and heap. The DSI DMA reads through the SMMU, so
  we reuse that page (on the Pixel, a page elsewhere did nothing).
- **`fajita_variant/specific/panel_s6e3fc2x01.cpp`:** the sequences come from the phone's device tree
  (`dsi_samsung_s6e3fc2x01_cmd`):
  - brightness: DCS `51`, 10 bits, high byte first (`bl_ctrl_dcs`, levels 1–1023);
  - off: the DT's off-command as it is. `28`, then a vendor write (`b0 50`, `b9 82`), then `10`, then another
    (`b0 05`, `f4 01`), 150 ms;
  - wake: sleep out `11`, TE on `35 00`, display on `29`;
  - every standard command sits inside Samsung's key pair `9f a5 a5` … `9f 5a 5a`;
  - supplies (`pm8998_l14`, VCI GPIO 26) and reset (GPIO 6) stay ABL's;
  - `shortcut:` wake doesn't resend the DT's vendor init: sleep-in keeps the panel's registers while its supplies
    stay on. Send the full on-command if wake ever shows wrong colours.

**Checked on the 6T:**
- monitor `panel bright 5` / `1023` / `400` visibly change the screen;
- `panel off` goes black and `panel on` brings the UI back; ten off/on cycles all return 0;
- the Power key turns the screen off and on, and touch works after;
- the Settings brightness slider works;
- no faults and no DMA timeouts in the log.

Not done: HBM (above 1023), AOD, colour modes, the ESD register check.

### OP9: battery level and charging state (2026-12-02, kernel#50)

`fajita_variant/specific/fajita_battery.cpp` fills the Pixel's eight battery words (HAL `0x4e1a`,
[battery.md](../battery.md)), so neoui's top panel, Settings → Battery and Dev tools work unchanged.

- **The gauge:** a TI bq27xxx at I2C 0x55 on QUP SE10 (`0xa88000`). OnePlus marks PMI8998's own gauge
  `oem,use_external_fg`, so this chip is the real one. ABL leaves SE10 clocked and loaded with I2C firmware, and
  `I2c_Open` finds it ready. The chip type comes from the DEVICE_TYPE control subcommand: on this 6T, `0x0541`, a
  bq27541.

  | Chip | temperature | voltage | flags | average current | SOC |
  |---|---|---|---|---|---|
  | bq27541 | 0x06 | 0x08 | 0x0a | 0x14 | 0x2c |
  | bq27411 | 0x02 | 0x04 | 0x06 | 0x10 | 0x1c |

- **The charger:** PMI8998's SMB2 block at SPMI SID 2 (type `0x51`, subtype `0x15`, read on the phone), the same
  registers as the Pixel's PM660. The present, online, phase and fault logic is copied from the Pixel driver.
- **Read only:** the one write on the bus is the gauge's DEVICE_TYPE subcommand (`00 01 00`); one function builds
  every gauge read and refuses any other register. No other I2C address is touched: the SMB1355 chargers at
  0x08/0x0c and the Dash MCU at 0x26 share the bus. PMI8998 is never written.

**Checked on the 6T** (monitor `battery`):
- the gauge reads 4160 mV, 22.4 °C, flags `0x100`, SOC 93 %; PMI8998's unprofiled FG reads 4155 mV, within 5 mV;
- the charger watchdog is off after ABL (`WD_CFG` `0x00`), as on the Pixel, so nothing needs to pet it;
- the HAL returns valid `0x3f`, present, 93 %, 4 160 000 µV, USB present and online, state 2 (charging);
- the top panel shows a green 93 % battery with the charging bolt; Settings → Battery shows "Charging · USB
  Connected" and 4.160 V. That page's line "Reported by the PMIC · battery profile unverified" is the Pixel's
  wording, which neoui shows on every board.

**Charging (2026-12-02, kernel#52).** On our first image the battery held 92 % on USB at 0 mA: no drain, no
charge. Reading PMI8998's charger registers gave the cause.

| Register | Left by ABL | Meaning |
|---|---|---|
| `0x1061` FAST_CHARGE_CURRENT_CFG | **`0x00`** | charge current **0 mA**: ABL sets this again on every boot |
| `0x1051` CHGR_CFG2 | `0xc2` | charging is enabled by the hardware pin, which is on (phase FULLON) |
| `0x1070` FLOAT_VOLTAGE_CFG | `0x73` | 4.3425 V (`(uV − 3487500)/7500 + 1`) |
| `0x1370` USBIN_CURRENT_LIMIT_CFG | `0x14` | USB input limit 500 mA |
| `0x1308` APSD result | `0x04` | the Mac's port is a CDP |

Android's OnePlus driver programs the charge current (the live DT's `ibatmax-*`, `op,sw-*`); with no such driver
it stays 0.

Setting `0x1061` to 1 A from the monitor made the battery take +306 mA at once. PMI8998's own IBATT (`0x41a2/3`)
agreed with the gauge.

**The fix.** The owner allowed charger writes, conservatively: about 1 A, at most 4.35 V. `fajita_charger.cpp`
runs `ChargerTick` (`fajita_battery.cpp`) at boot and every 10 s, on its own DFC queue:
- **charge current:** 1 A (Linux's `qcom_pmi8998_charger.c` caps the OnePlus 6/6T at 1 A too) while the bq27541
  reads 2–43 °C. It goes back to 0 (ABL's own setting) at ≤ 0 °C or ≥ 45 °C (the DT's warm limit), or when the
  gauge can't be read, with 2 °C of hysteresis;
- **USB input limit:** from APSD, 1.5 A for a CDP or DCP, 500 mA for anything else.

These are the only two writes. The float voltage, enable pin, recharge and watchdog stay ABL's, and the SMB1355s and
Dash are never touched. `shortcut:` there is no step charging or software full detection; the charger hardware
terminates by itself.

**The run** (screen off, the Mac's USB port):

| Time | SOC | Voltage | Current | Charger phase | HAL state |
|---|---|---|---|---|---|
| boot | 93 % | — | — | the tick: `0 -> 1000 mA`, input limit `500 -> 1500 mA` | — |
| 10:53 | 94 % | 4293 mV | +679 mA | TAPER | 2 (charging) |
| 11:02 | 96 % | 4308 mV | +504 mA | TAPER | 2 |
| 11:25 | 99 % | 4330 mV | +250 mA | TAPER | 2 |
| 11:43 | 100 % | 4338 mV | +155 mA | TAPER | 2 |
| 12:01 | 100 % | 4342 mV | +104 mA | TAPER | 2 |
| 12:17 | 100 % | 4324 mV | 0 mA | TERMINATE (`0x45`) | **4 (full)**; gauge flag FC |

- It reached 100 % with ABL's 4.3425 V float voltage.
- The top panel showed the full battery with the bolt.
- After an unplug and replug, APSD said SDP (`0x1`). The tick set the input limit to 500 mA, and charging resumed
  at +213 mA to top up.
- PMI8998's status-2 bit 7 (`0x80`) reads "input current limited", not a fault.

Not tested: a cold or hot battery (covered by the host test only), a wall charger (DCP), and charging from low
SOC.

Temperature and current are in the `battery` dump only: HAL layout v1 has no field for them.

### OP10: the modem (2026-12-03, kernel#53)

The Pixel's telephony drivers were copied into `sdm845_assp`, following that folder's rule. Only the 6T's facts
differ, read from its live DTB (`private/fajita/fajita-live.dtb`). Every MSS register, reset, halt port, IRQ and
doorbell bit is the same as the Pixel's, and so are SMEM, QMP, IPA and the SMP2P bits.

| | Pixel (SDM670) | 6T (SDM845) |
|---|---|---|
| mpss | 0x8b000000, 152 MB | **0x8e000000, 120 MB** |
| mba | 0x95600000, 2 MB | **0x96500000**, 2 MB |
| adsp | 0x95800000, 34 MB | **0x8c500000**, 26 MB |
| ipa-fw | 0x97a00000 | **0x8c400000** |
| WLAN MSA | 0x94d00000 | **0x8df00000** |
| rmtfs | 0xfc201000 (DTB) | 0xfc201000: the 6T's tree allocates it at run time (`sharedmem-uio`); it is free DDR here (no reserved node, ABL loads below 0x85700000) |
| ADSP doorbell bits (GLINK, SMP2P) | 24, 26 | **8, 10** (24/26 are the SLPI's on SDM845) |
| LLCC | sdm670 table, 2 banks | **sdm845 table, 18 slices, 4 banks.** Linux's `skip_llcc_cfg` only skips the secure DIS_CAP_ALLOC/PCB_ACT writes, so ATTR0/1 and activation run as on the Pixel. The modem's slice read 0 before (unprogrammed). |
| SMEM 134 board record | written (Google's `modemsmem`) | not written: OnePlus's tree has none, ABL leaves none, and the modem runs without it |
| Wi-Fi supplies, WCN3990 driver | voted at modem boot | OP11: PM8998 rails, the same driver |

The firmware is on the UFS, not the eMMC. The partitions are now found by GPT name on any LUN, read only:
`ufshcd.cpp` `Ufs_FindPart`/`Ufs_ReadPart`, and the monitor command `blk part NAME`. The write path and `blk lun` are
untouched.

| Partition | LUN | 512-byte sectors | Size |
|---|---|---|---|
| `modem_a` (FAT16, `IMAGE/`: 348 files, 112 MB) | 4 | 6192 + 245760 | 120 MB |
| `vendor_a` | 4 | 544176 + 2097152 | 1 GB |
| `modemst1`, `modemst2`, `fsg` | 5 | 256, 4352, 8448 (+ 4096 each) | 2 MB each |
| `fsc` | 5 | 12544 + 256 | 128 KB |

The EFS sizes match HWHUB's `PART_SIZES`. The modem's EFS writes stay in rmtfs RAM: the UFS write guard only reaches
`system_b`.

**Runs (3 RAM boots, the same each time):**
- **Boot:** IPA through PAS 15, then the EFS images from LUN 5. The modem firmware is MPSS.AT.4.0.c2.15 (Aug 2019,
  OxygenOS 11.1.2.2's `modem`). 125 MB loads in 17 s. MBA comes up, the headers and then MPSS are authenticated, and
  the modem is **running 18 s after boot**.
- **Services:** QRTR comes up (rmtfs, the locator, TFTP, the IPA handshake, SSCTL), and HWHUB's existing code serves it
  unchanged.
- **Network:** registered on 283-01 at 21 s, on LTE with 4 bars, and the clock is set from the network (NITZ).
- **Owner:** an outgoing call connects, an incoming call rings and can be answered, and SMS works both ways. There is
  no audio or mic (OP12).
- **Stability:** no recovery (`tel stop generations 0/0`) after 6 minutes, and the IPCRTR traffic keeps flowing.
- **Image:** the phone apps are back in the 6T's image. They were added to the core ROM:
  `ROFS_CORE='(?i)\.dll$|neofiles\.exe$|neo(phone|cont|msg)\.exe$'`, with NEOPHONE, NEOCONT and NEOMSG in the
  workspace's `rust/exes.txt`. The boot image is 40.2 MB (kernel 15.1 MB, ramdisk 25.2 MB).
- **Gates:** `neo kernel bonito`, `neo kernel qemu`, and `neo qemu 60` (neoui up, probe PASS).

**Open:**
- **ADSP:** not started (`adsp: no start (-20)`). HWHUB reads `firmware/adsp.mdt` from `vendor_a`, but on the 6T the
  ADSP firmware is in `modem_a` `IMAGE/ADSP.*`. This belongs to OP12 (call audio).
- **Operator name:** the 2019 firmware's own table names 283-01 "Beeline AM" (now Team). MODEMD prefers that long
  name over the SIM's SPN. A MODEMD change is needed, and it affects the Pixel too.
- **Mobile data** through IPA is not built (as on the Pixel).
- **Wi-Fi:** the modem's WLAN domain asks for `wlanmdsp.mbn` over TFTP and is refused (fixed in OP11).

### OP11: Wi-Fi (2026-12-03, kernel#54, neohw#25)

The Pixel's Wi-Fi stack runs unchanged on the 6T. The 6T's live DTB (`qcom,icnss@18800000`) has the same WCN3990 block,
CE interrupts (SPI 0x19e–) and SMMU stream (0x40/1), so `sdm845_assp/qcom_wcn3990.cpp` is a plain copy. What differs:

| | Pixel (SDM670) | 6T (SDM845) |
|---|---|---|
| Supplies (RPMh votes before the modem boots) | PM660 `ldoa5`/`9`/`6`/`19` | **PM8998 `ldoa5` 800 mV, `ldoa7` 1800, `ldoa17` 1304, `ldoa25` 3300**; `rfclka2` on both |
| `wlanmdsp.mbn` (TFTP from the modem) | `/readonly/vendor/firmware/` = vendor_a | **`/readonly/vendor/firmware_mnt/image/`** = modem_a `IMAGE/` (OnePlus's mount of the `modem` partition); HWHUB maps it |
| Board data | vendor_a `firmware/bdwlan-bonito.bin` | **modem_a `IMAGE/BDWLAN.BIN`**: the firmware reports board 0, and there is no `BDWLAN.B00` (files `.B15`, `.B30`–`.B3F` are there too); WIFID falls back to FwRead |
| MSA carve-out | 0x94d00000 | **1 MB of ordinary RAM** the kernel allocates at WlanMsa op 2 (since kernel#58; 0x8df00000 crashed, see OP12). WIFID keeps 0x94d00000 when the op is missing |
| Firmware | | WLAN.HL.2.0.c8-00041 (2019-07-12), chip 0x30214, WMI ABI 1.0.0.570, 2 RF chains |

**Run** (RAM boot, `private/fajita/op11/b.log`):
- the four rails and `rfclka2` vote 0;
- the modem runs and registers on LTE as in OP10;
- TFTP serves `IMAGE/WLANMDSP.MBN` (3 MB);
- WLFW goes through MSA, board data, cal and mission mode;
- the copy engines, HTC and WMI reach READY, the HTT rx ring is up, CE interrupts serve, and the first scan lists 20
  networks on 2.4 and 5 GHz.

**Owner:** joined their WPA2 network in Settings. WIFID's 4-way handshake completed, NEONET got `192.168.3.66/24`
(gateway .1), and ping from atlas answered 5/5. At 570 s the status bar shows LTE and Wi-Fi together, with no modem
recovery.

**The image:** the 6T workspace now takes heronbat's Rust libraries (every main, 2026-12-02; HWHUB and WIFID from
the op11 branch), plus NEOSET for the Wi-Fi join. With those, the ROFS ramdisk was 47 MB, past ABL's ~35 MB, and
`fastboot boot` hung silently. That hang also marked slot a unbootable, and ABL switched the active slot to b (the
owner's OS on slot a no longer booted; `fastboot set_active a` restored it). The fix was to leave Calendar, Clock,
Kit, Classic apps and Terminal out of the 6T's list, which gives a 31.9 MB ramdisk and a 50 MB boot image. **After a
boot that hangs, check `fastboot getvar current-slot` and the `slot-unbootable` flags.**

**Open:**
- fshell (`phone.py sh`) doesn't answer on this image, so a NEOGET download over Wi-Fi isn't measured yet.
- Board data: the firmware says board 0, so the generic `BDWLAN.BIN` is used. Which of OnePlus's `.Bxx` files fits
  the 6T, and its regulatory domain, is still to check.

### OP12: audio and haptics (done 2026-12-05)

The Pixel's audio stack (AUDIOD's APR, NeoAudio, MODEMD's call intents, HALs Audio 0x4e18, AudioMem 0x4e26 and
Haptic 0x4e27) carries over; the board below it differs:

| | Pixel | 6T |
|---|---|---|
| ADSP firmware | vendor_a `firmware/adsp.*` | modem_a `IMAGE/ADSP.*` (vendor_a doesn't read here) |
| Audio SMMU stream | 0x1801 | **0x1821** (`qcom,msm-audio-ion`) |
| Earpiece, mics | CS35L36 + RT5514 on TDM | **WCD9340 on SLIMbus**: NGD 0x171c0000, reset GPIO 64, MCLK = LN_BB_CLK2 9.6 MHz, IRQ GPIO 54 |
| Loudspeaker | CS35L36 | **TFA9894** at I2C 0x34 on QUP0 SE4, reset GPIO 69, quaternary MI2S; no mainline driver |
| Vibration | DRV2624 on I2C10 | **PMI8998 LRA haptics**, SPMI SID 3 at 0xc000 |
| Headphones | 3.5 mm jack | none: USB-C through an FSA4480 (OP14) |

The owner's rules for this stage (2026-12-03):
- PMI8998 writes are allowed in the haptics block 0xc000–0xc0ff only.
- The loudspeaker runs with its DSP bypassed and a hard cap at about −20 dBFS.
- USB-C headphones are a later stage (OP14).

**OP12a, the ADSP (kernel#55, neohw#26):**
- HWHUB tries vendor_a first, then modem_a `IMAGE/ADSP.MDT`/`.Bnn` through FwRead.
- It loaded 11.1 MB, and the ADSP runs with IPCRTR, APR, `apr_voice_svc` and `glink_ssr` open. The locator serves
  `avs/audio`, and AUDIOD is connected.
- The modem still registers, at 25 s (21 s before, as the ADSP now loads first).

**OP12b, vibration (kernel#55):** `fajita_haptics.cpp`.
- The block arrives configured as the DTB asks (LRA, sine, direct mode, VMAX 2088 mV, ILIM 400 mA, rate 4255 µs). A
  pulse sets VMAX by amplitude (at most 2088 mV), then EN_CTL and PLAY; a timer stops it.
- Writes outside 0xc000–0xc0ff are refused in code.
- The owner felt the incoming-call vibration. Key taps buzz only for the system keyboard, with Settings' keyboard
  vibration on, as on the Pixel.

**OP12c, SLIMbus and the codec (kernel#56, neohw#27):**
- **HWHUB:** when the ADSP announces QMI service 0x301, HWHUB sends SELECT_INSTANCE (instance 0; mode 2, the ADSP is
  master), then POWER (active). It then calls HAL **SlimStart 0x4e2a** (0x4e29 is CpuBoost).
- **The kernel's `qcom_slim_ngd.cpp`:**
  - the codec's MCLK (`lnbclka2`) on, and its reset (GPIO 64) pulsed;
  - the NGD (controller version 0x201, NGD at +0x1000) enabled in **register mode**, the fallback in OnePlus's
    downstream driver. Mainline Linux only uses BAM DMA, so this needs no BAM driver;
  - the ADSP's MASTER_CAPABILITY answered with REPORT_SATELLITE, after which the NGD has its logical address;
  - ADDR_QUERY for the WCD9340's PGD (LA 0xcf) and IFD (0xce);
  - value elements, with the codec's 16-bit registers paged through 0x800.
- **Result, on the first boot:** **WCD934x chip ID major 0x108, minor 0x1**. The monitor's `audio slim [start | rd
  REG]` shows the state and reads registers.

**OP12d, call audio (kernel#57, neohw#28, build#81):**
- **Earpiece:** SLIMBUS_0_RX (0x4000) → the codec's RX0, port 16, channel 144 → RX INT0 → class-H → EAR PA.
- **Mic:** the handset mic AMIC4 (MIC BIAS1 at 2.7 V) → ADC4 → DEC7 → TX7, port 7, channel 135 → SLIMBUS_0_TX (0x4001).
- **Format:** 48 kHz, 16-bit, mono, both ways.
- **Kernel:**
  - `fajita_audio.cpp`: the codec's bring-up, clocks, routes and paths, plus the interface device's port registers
    (paged by 0x400);
  - `qcom_slim_ngd.cpp` `Slim_Channel`: CONNECT_SINK/SRC, DEF_ACT_CHAN (client 0x0f, the 48 kHz isochronous bytes
    0x24 0x20 0x83), RECONFIG_NOW. Each is ACKed, and accepted on the first try.
- **AUDIOD:** the ADSP's ports per board (`apr` `Audio::slim`). The codec probe answering 2 selects SLIMBUS_0 with
  AFE_PARAM_ID_SLIMBUS_CONFIG and no TDM clocks. The ports start first, then the codec and its channels, as in
  Linux.
- **Start-up:** the kernel's side of the SLIMbus starts at the first audio use (the ADSP still powers the bus at
  boot).
- **The owner's calls:** the far end is heard in the earpiece, the 6T's mic is heard, and Mute works. The loudspeaker
  waits for OP12e.
- Facts are in `private/fajita/op12/op12d-spec.md` (Linux wcd934x, wcd-clsh-v2, q6afe and slimbus; OnePlus's
  downstream; the postmarketOS fajita UCM).

**OP12e, the loudspeaker (kernel#58, neohw#29):**
- **Path:** QUATERNARY_MI2S_RX (AFE port 0x1006, clock 0x106 at 1.536 MHz, I2S on SD1; pins gpio58–61, function 1)
  → the TFA9894 at I2C 0x34 on QUP0 SE4 (I2C engine 2; pins gpio89/90 in the south tile; reset gpio69, east).
- **The amp:** its protection DSP is held in reset (bypass: CFE, AMPC, AMPINSEL, DCINSEL 0, HPF bypassed); boost in
  follower mode; input at −6 dB; TDM fields for 16-bit stereo, the left slot.
- **The cap:** AUDIOD scales the speaker's PCM to −20 dBFS (Q15 3277) for ring and media, whatever the volume.
- **Routes:** ringtone and media on the speaker; a call starts on the earpiece and moves to the speaker and back with
  the Speaker button (AUDIOD restarts the call's ports).
- **The owner's test:** the ringtone on the loudspeaker; speakerphone both ways; back to the earpiece.
- **A first version** added GCC's base twice to the SE4 clock registers (`KGcc + 0x117004`). The I/O window was NULL,
  so the kernel aborted when a ringtone started the amp.

**Fixed: the crash at Wi-Fi start (2026-12-03 to 12-05, kernel#58).**
- **Symptom:** about 2 boots in 3 since OP11 died about 20 ms after WIFID's WLFW MSA_READY. TrustZone logged
  `MEM_NOC ERROR` (and once `SYSTEM_NOC`): error code 4 (security violation), 64-byte non-secure reads, extid
  0x4304, at random addresses **inside the modem's MPSS** (0x8e77f900, 0x91dd9100, 0x957e0a40…), then `Fatal Error:
  NOC_ERROR` and crash-dump (`QUSB_BULK`). The CPUs stop because TrustZone halts them (FIQ 15).
- **Cause:** the MSA at mainline's `wlan_msa_mem` 0x8df00000, whose second region ends exactly at the MPSS base
  0x8e000000. The stock 6T kernel never uses that region: its DT reserves `wlan_fw_region@8df00000` but nothing
  refers to it, and icnss hands the firmware a `dmam_alloc_coherent` buffer.
- **Fix:** `qcom_telhal.cpp` `MsaAlloc`: 1 MB of ordinary RAM (1 MB aligned, zeroed through an uncached window) at
  the first WlanMsa op 2. With it, 5 of 5 boots were clean; at the old rate that is about 1 % likely by chance.
- **Ruled out on the phone, one boot each with a crash dump:** a wait before the assign (Linux ath10k's 20 ms, and
  200 ms); our SMMU identity map (MPSS left out of it: the same crash, so the master is not IPA or USB); the ADSP
  (the OP11 image, with no ADSP, crashed too). Also ruled out from logs: the EFS, the slot, the firmware files (all
  byte-identical between good and bad boots).
- **How the dumps were read:** in crash-dump mode the phone speaks Sahara memory-debug. A small read-only client
  (`private/tools/sahara_dump.py`, facts from bkerler/edl) reads the TZ log (OCIMEM 0x14680000, text near +0x14000)
  and our kernel's log ring (0x9f7e0000), then sends the Sahara reset. SMEM and AOP code RAM can't be read that way.
- **Timestamps:** TZ ticks at 19.2 MHz. The last `SMMU_TZ_Tlb_Over_Inval` before a crash is the MPSS hand-over at
  the end of the modem load, not the MSA assign.

### OP13, the install (2026-12-05, kernel#59)

The owner's choices: NeoSymbian in slot b, active; Sailfish stays on slot a as the fallback; `boot_b`'s old
contents were not kept.
- **The image:** the RAM-boot image without AUTOFASTBOOT (`DISK_C=1 ROFS=ramdisk`, 50.0 MB: kernel + DTB 18.1 MB,
  ramdisk 32.0 MB) in the 64 MB `boot_b`. Z: rides in the ramdisk and C: stays on `system_b`, so nothing else changed.
  Installed with `fastboot flash boot_b`, then `fastboot set_active b`.
- **The slot state:** `sdm845_assp/qcom_bootctrl.cpp` reads it as the Pixel does (FS5b): byte 54 of the `boot_a` /
  `boot_b` GPT entries. On the 6T they are in UFS LUN 4's GPT, in 4 KB blocks, with the backup header at block 786431.
  The monitor's `slot` command matches `fastboot getvar slot-*`.
- **ABL counts the tries itself:** `set_active b` cleared slot b's "successful", and its retries went 6 → 5 over a
  normal boot. On the Pixel, ABL counts only on RAM boots, and our kernel counts the rest. Here, without a mark,
  slot b would have run out after a few boots and fallen back to slot a. So the kernel has no try counting on the 6T,
  only the "successful" mark: neoui's `ENeoHalBootOk`, once the launcher is drawn.
- **The one write to LUN 4:** `ufshcd.cpp` `Ufs_WriteGptSector`.
  - **What may change:** the only bytes allowed to change are the slot byte of `boot_a`/`boot_b` and the two header
    CRCs. They are checked against what is on the device.
  - **What may be written:** `Build()` admits only that one block.
  - **The order:** the backup copy first, then the primary, each read back with its CRCs.
  - **The first boot:** 4 writes (entry and header, twice), 1 and 8 bytes each. Slot b read `77` (active, retries 6,
    successful). After another normal boot `fastboot getvar` still says retries 6, successful.
- **USB:** on the installed boots ABL left USB powered, so the debug console came up as on a RAM boot. The first boot
  after flashing showed nothing on USB (not seen again).
- **Switching back:** `fastboot set_active a` (Sailfish). Test images can still be RAM-booted: an image that reaches
  the launcher marks the active slot successful.

## Open questions

- What the 2026-11-27 firmware change (OxygenOS 11.1.2.2, above) left unchecked: the live device tree and its `dtbo`
  index, and the exact kernel size limit under the new ABL. The RAM map and the splash address were re-checked on our
  boots.

- Whether ABL applies `dtbo` on `fastboot boot` (the kernel reads `/memory` and `/reserved-memory` from what it is handed).
