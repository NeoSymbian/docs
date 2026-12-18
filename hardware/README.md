<!-- SPDX-License-Identifier: Apache-2.0 -->
# Hardware and drivers

Part of [NeoSymbian docs](../README.md) · Status: active · Updated: 2026-11-26

The hub for everything that drives the phone's hardware. Target: **Pixel 3a XL (bonito, SDM670)**; the Pixel 3a
(sargo) shares the SoC, and a OnePlus 6T port started 2026-11-26 ([devices](devices/README.md)). Each driver has two halves:
- **kernel** (C++, `kernel/baseport/arm64`: `sdm670_assp/` for the SoC, `bonito_variant/` for the board): MMIO,
  interrupts, DMA and buffer lifetime, exposed to the user side through HAL functions (`EHalGroupVariant`, 0x4exx);
- **user side** (Rust, [NeoSymbian/neohw](https://github.com/NeoSymbian/neohw)): the protocols and the policy, as
  daemons with IPC servers that apps and neoui talk to.

`neohw` was `telephony` until 2026-11-18, when it was renamed and `neolink` (Wi-Fi, Bluetooth) was merged into it.

## Documents

| Document | What | Status |
|---|---|---|
| [modem.md](modem.md) | The cellular modem: QRTR, QMI, rmtfs, calls, SMS, recovery, mobile data | active |
| [audio.md](audio.md) | NeoAudio, media and recording on the ADSP, the jack, the old apps' DevSound | done |
| [wifi.md](wifi.md) | WCN3990 Wi-Fi: firmware, copy engines, WPA2, NEONET (IP), ESOCK over NeoNet | done |
| [gnss.md](gnss.md) | GNSS: GNSSD.EXE, QMI LOC, XTRA over Wi-Fi | active (paused before a first fix) |
| [gnss-research.md](gnss-research.md) | Why the satellites show no signal yet, and the first-fix plan | research |
| [venus.md](venus.md) | Venus: hardware video decode (VN0–VN6) for the browser and Files | active |
| [gpu.md](gpu.md) | The Adreno 615 GPU: kernel driver, `neogpu`, its users (GX0–GX11; GX10 parked) | done |
| [display.md](display.md) | The display processor: vsync, swapchain, planes (DP0–DP5) | done |
| [gpu-mesa.md](gpu-mesa.md) | Mesa OpenGL ES and the browser on it (GL0–GL5) | active |
| [bluetooth.md](bluetooth.md) | Bluetooth: the Rust host stack and the 2010 facade | plan |
| [keystore.md](keystore.md) | KEYSTORE.EXE: the device key; Wi-Fi keys and browser passwords sealed (WB10e) | active |
| [battery.md](battery.md) | PM660 battery telemetry, its history, the charger watchdog | done |
| [devices/README.md](devices/README.md) | The phones NeoSymbian runs on and could go to next | reference |
| [devices/fajita.md](devices/fajita.md) | The OnePlus 6T (SDM845) port | active |
| [verification/driver-support-2026-11-10.md](verification/driver-support-2026-11-10.md) | The D0 inventory and D1 foundation checks | record |
| [verification/tsens-2026-11-10.md](verification/tsens-2026-11-10.md) | Read-only TSENS telemetry checks | record |
| [verification/battery-2026-11-11.md](verification/battery-2026-11-11.md) | Battery telemetry checks | record |
| [verification/charger-2026-11-20.md](verification/charger-2026-11-20.md) | The charger watchdog after ABL | record |
| [tools/inspect-bonito.py](tools/inspect-bonito.py) | The sanitized DTB inventory ([evidence](#evidence)); its test is `tools/test_inspect_bonito.py` | tool |
| [history/modem-bringup.md](history/modem-bringup.md) | The modem's C0–C9 bring-up log | record |
| [history/wifi-bringup.md](history/wifi-bringup.md) | The Wi-Fi bring-up log | record |

Also: [../developer-tools/debug-access.md](../developer-tools/debug-access.md) (USB console and monitor), [../storage/filesystem.md](../storage/filesystem.md) (eMMC, A/B),
[../known-issues.md](../known-issues.md), [../roadmap.md](../roadmap.md) track H.

## Driver status

"Phone" = last verified on the Pixel. HAL numbers are `EHalGroupVariant` functions; `telhal` =
`sdm670_assp/qcom_telhal.cpp`, `bv/` = `bonito_variant/specific/`.

| Driver | Kernel | HAL | User side (neohw unless named) | Status | Phone |
|---|---|---|---|---|---|
| CPU, GIC, timer, cpufreq | `arm64` port, `qcom_cpufreq.cpp` | 0x4e19 device list | — | 8 cores, GICv3, virtual timer | 2026-11-10 |
| Storage | `qcom_sdhci.cpp`, `qcom_fat16.cpp`, `qcom_bootctrl.cpp` | 0x4e09 slot info | — | eMMC, C:/E:, ROFS, A/B slots | installed |
| Display | `qcom_dsi.cpp`, `bv/panel_sofef00.cpp`, the DPU and Adreno drivers ([display.md](display.md), [gpu.md](gpu.md)) | display HAL, `d_display`, `d_gpu` | neoui (`screen.rs`), GPUINIT | vsync, planes, the GPU (2026-12-18); brightness, on/off ([below](#d2-display-brightness-screen-off-wake-done-2026-11-11)) | 2026-11-11 |
| Touch, keys | `bv/a64_touch.cpp` (RMI4), `bv/a64_keys.cpp` (PMIC) | — | neoui | 5 fingers; power/volume keys | 2026-11-17 |
| Battery, TSENS | `qcom_battery.cpp`, `qcom_tsens.cpp`, `qcom_spmi.cpp` | 0x4e1a | neoui (status bar, Settings, Dev tools) | read-only telemetry; no charger control; charger watchdog off after ABL ([checked](verification/charger-2026-11-20.md)) | 2026-11-20 |
| Haptics | `bv/a64_haptics.cpp` | 0x4e27 | MODEMD (ring, SMS), neoui | bounded pulses | yes |
| USB debug | `qcom_dwc3.cpp`, `qcom_usbpower.cpp` | 0x4e04/05 | neoui (`usb_debug.rs`) | console on RAM boots; cold-boot power open | RAM boots |
| Modem (MSS) | `qcom_mss.cpp`, `qcom_pas.cpp`, `qcom_glink.cpp`, `qcom_smp2p.cpp`, `qcom_ipa.cpp`, telhal | 0x4e0d–0x4e13, 0x4e24/25 | HWHUB (boot, QRTR, recovery) + MODEMD (cellular) ([modem.md](modem.md)) | calls, SMS, call log, recovery (accepted 2026-11-21) | 2026-11-21 |
| ADSP, audio | `qcom_adsp.cpp`, `bv/a64_audio.cpp` (CS35L36 ×2, RT5514), telhal AudioMem | 0x4e14–0x4e18, 0x4e26 | AUDIOD: NeoAudio (MODEMD drives calls/ring over op::CONTROL) ([audio.md](audio.md)) | call audio, media, recording, routes, amp protection | 2026-11-18 |
| 3.5 mm jack | `bv/a64_jack.cpp` (PM660L/SDM660 codec) | 0x4e18 ops 8–10 | AUDIOD | driver idle-tested; headphones/headset mic untested with a plug | 2026-11-18 |
| Wi-Fi | `qcom_wcn3990.cpp` (SNOC copy engines, HTC/WMI/HTT) | 0x4e1b–0x4e1f, 0x4e23 PRNG | WIFID (firmware over NeoHub, joining, WPA2, remembered networks) + NEONET (IP) ([wifi.md](wifi.md)) | scan, WPA2, DHCP, TCP/UDP; back after a modem restart | 2026-11-21 |
| Bluetooth | — (GENI UART + HCI LDD planned) | — | BTSRV planned ([bluetooth.md](bluetooth.md)) | design | — |
| Sensors | — (ADSP sensor PD via FastRPC) | — | — | not started (D4) | — |
| Cameras | — (IMX355 front, IMX363 rear; CCI/CAMSS) | — | — | not started (D5) | — |
| GNSS | — (QMI LOC on the modem) | — | GNSSD (LOC over NeoHub, XTRA over Wi-Fi) ([gnss.md](gnss.md)) | LOC up, engine unlocked; no fix yet (no satellite signal), paused | 2026-11-20 |
| NFC, fingerprint | — (NXP NCI I2C 0x28; FPC) | — | — | not started (D7) | — |

## neohw: the processes and their IPC

The user side of the hardware is a set of daemons, one per driver area, built from host-tested crates (`no_std`
+ `alloc`, Apache-2.0) in `neohw/crates/` and composed into EXEs in `neohw/symbian/`.

| EXE | UID3 | Owns | Serves |
|---|---|---|---|
| `HWHUB.EXE` | 0xE0003002 | the QRTR receive rings (MSS, ADSP ring 1) and the router; rmtfs, TFTP, the locator, SSCTL, IPA; MSS + ADSP boot and recovery; starts the others | NeoHub |
| `MODEMD.EXE` | 0xE0003001 | the cellular QMI clients: calls, SMS, call log, blocklist; haptic alerts | NeoModem (`modem-ipc`) |
| `AUDIOD.EXE` | 0xE0003003 | APR (ADSP ring 2), AudioMem, the mixer, routes, amps, the jack, the call voice path | NeoAudio (`neoaudio`) |
| `WIFID.EXE` | 0xE0004002 | the Wi-Fi firmware (WLFW over NeoHub), MSA, board data, scan, join, the WPA2 supplicant, saved networks | NeoWifi (`wifi-ipc`) |
| `GNSSD.EXE` | 0xE0003004 | the LOC client (NeoHub, client port 0x28), fix sessions, XTRA download and inject | NeoLocation (`loc`) |
| `VENUSD.EXE` | 0xE0003005 | Venus: its firmware from `vendor_a` through HAL 0x4e2c (VN1–VN2), the HFI driver (VN4), decode sessions and the NeoVideo server (VN5–VN6) | started on demand by its clients (the browser, Files) |
| `NEONET.EXE` | 0xE0004001 | the IP stack (smoltcp) on the Wi-Fi link | NeoNet (`net`) |
| `KEYSTORE.EXE` | 0xE0003006 | the device key (`C:\private\e0003006\key`); seals and unseals clients' secrets, AES-256-GCM; started on demand by its clients ([keystore.md](keystore.md)) | NeoKeyStore (`keystore-ipc`) |

```
 neoui / apps / legacy DevSound
   |NeoModem      |NeoAudio        |NeoWifi        |NeoNet
 MODEMD ----call, ring, DTMF----> AUDIOD          WIFID ---starts---> NEONET
   |NeoHub                         | APR ring 2     |NeoHub             | WlanLink frames
 HWHUB (QRTR router, MSS/ADSP boot, recovery) <------+                   |
   | MSS + ADSP QRTR rings, rmtfs, PAS                                   |
 kernel: qcom_telhal, qcom_mss, qcom_adsp, qcom_glink, a64_audio, qcom_wcn3990
```

GNSSD, started by MODEMD, is a NeoHub client of LOC like WIFID and fetches XTRA through NEONET.

**Rules:**
- **One reader per kernel ring.** The kernel's receive rings pop packets for whoever reads first
  (`qcom_telhal.cpp`), so HWHUB alone reads the QRTR rings and AUDIOD alone reads APR.
- **NeoHub** is QRTR over IPC: a client BINDs the services it wants and gets ports; SEND; an asynchronous RECV
  delivers its packets, NEW/DEL_SERVER and `RESET{subsystem, generation}`; a client answers a reset with QUIESCED.
  Each client's queue is bounded (64 packets; the oldest goes, logged), so a slow client cannot stall the hub.
- **Recovery** is coordinated by HWHUB: RESET to every client, QUIESCED (or 2 s), stop/restart, BIND again.
  An MSS stop invalidates the Wi-Fi firmware; an ADSP stop clears AudioMem.
- **PCM never crosses IPC:** it stays in AUDIOD (APR + AudioMem). MODEMD sends AUDIOD intents (call state, ring,
  DTMF, SMS chime) and mirrors AUDIOD's status into NeoModem.
- **Boot:** SYSSTART starts MODEMD and WIFID. MODEMD starts HWHUB, AUDIOD and GNSSD; WIFID starts NEONET. HWHUB
  probes: no modem (QEMU `virt`; Syborg until 2026-11-21) → "no hardware", AUDIOD plays on its clock sink. On the
  phone HWHUB loads the ADSP, then boots the MSS once IPA and the EFS are ready; MODEMD and WIFID connect to NeoHub
  and wait for their services.
- **Contracts keep their names:** `modem-ipc`, `neoaudio`, `phone-rules`, `sms`, `net`, `wpa` are pinned by neoui
  and phone; their package names stay.

The split into these processes was stages S0–S6 (2026-11-18, neohw#4–#8 and neoui#21); their rows are in the
[stages block](#program-d0d8-accepted-2026-11-10) below.

## Program D0–D8 (accepted 2026-11-10)

Native Rust apps first, legacy Symbian adapters later, without changing EKA2's AArch64 ILP32 kernel or the ARMv8-A AArch32
soft-float user ABI. This block also carries the neohw split (S0–S6) from [the processes](#neohw-the-processes-and-their-ipc).

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| S0 | telephony renamed neohw; docs centralised | done | 2026-11-18 | this hub |
| S1 | neolink merged into neohw | done | 2026-11-18 | neohw#4: one host and one Symbian workspace |
| S2 | modem-proto split into crates; a Bus | done | 2026-11-18 | neohw#5; phone registers, Wi-Fi works |
| S3 | HWHUB.EXE and NeoHub | done | 2026-11-18 | neohw#6; registration over NeoHub on the phone |
| S4 | AUDIOD.EXE, NeoAudio CONTROL from MODEMD | done | 2026-11-18 | neohw#7; media on the DSP on the phone |
| S5 | WIFID.EXE, the supplicant out of SYSSTART | done | 2026-11-18 | neohw#8, neoui#21; auto-join, DHCP, internet |
| S6 | ROM recipe for the neohw EXEs | done | 2026-11-18 | neohw symbian/exes.txt (five EXEs; GNSSD since 2026-11-20) |
| D0 | Inventory | done | 2026-11-10 | tools/inspect-bonito.py; verification record of 2026-11-10 |
| D1 | Foundations | open | 2026-11-10 | bus startup and validation done; resource votes, async streams, device DMA open |
| D2 | Power | active | 2026-11-20 | TSENS, battery, display done; fuel policy, thermal shutdown, cold USB open |
| D3 | Audio and haptics | done | 2026-11-18 | NeoAudio A0–A8 (audio.md), DRV2624; no ACDB calibration |
| D4 | Sensors | open | — | ADSP sensor PD over FastRPC first |
| D5 | Cameras | open | — | CAMSS, CCI, isolated DMA; IMX355 first |
| D6 | Connectivity | active | 2026-11-21 | Wi-Fi done (wifi.md); GNSS paused before a fix; Bluetooth designed |
| D7 | Remaining hardware | open | — | NFC, fingerprint feasibility, torch |
| D8 | System acceptance | open | — | suspend/resume, overnight idle, a 24-hour run |
<!-- /stages -->

S2 kept one MODEMD.EXE; S3 made MODEMD a NeoHub client. S4's phone check on 2026-11-18 covered media on the DSP, not
yet a call's voice path through AUDIOD.

### Evidence

Reviewed baseline: kernel `326fffcd`, neohw (then `telephony`) `54a8114`, neoui `ed9202f`, docs
`7f926e7`. The build lock still names kernel `2692bea`: a source checkout and an
installed image are separate baselines. Re-pin only the deliberately selected,
validated candidate, preserving other sessions' changes.

The private DTB SHA-256 is
`131c8d50af0aef16be883038198e94502261af1769f0dccab58e8105d473825f`.
It is configuration evidence, not physical chip identification. Generate a
sanitized report without dumping firmware, calibration or device identifiers:

```sh
python3 docs/hardware/tools/inspect-bonito.py private/bonito.dtb
```

Run that command from the workspace root. The report lists only selected public
compatible strings and effective enabled state (including disabled ancestors).
An enabled node does **not** establish a working NeoSymbian driver. Missing nodes
do not prove hardware absence. Keep full DTBs and firmware under `private/`.

The inventory as reviewed on 2026-11-10 (DTB evidence for the hardware not started yet):

| Subsystem | Evidence / existing implementation | Remaining work |
|---|---|---|
| CPU, interrupt, timer | Eight-core boot recorded; GICv3, virtual timer | Focused timer/wake correctness before deep suspend |
| Storage | eMMC, persistent C:/E:, ROFS and A/B recorded | Preserve partition allow-list and recovery gates |
| Display/input | Bootloader OLED framebuffer, Synaptics RMI4 touch, PMIC keys; panel brightness and on/off, touch sleep, screen timeout and power key (2026-11-11, below) | Independent panel initialization, IRQ/wake from suspend |
| PMIC/power | SPMI, RPMh, RTC and reboot code | Fuel gauge (`qcom,pmi8998-fg`), PM660 RRADC, charger, TSENS, policy |
| USB | DWC3 debug console on RAM boots | Cold/installed-boot power remains open; see known-issues |
| Audio | ADSP, dual CS35L36 amps, RT5514 mic; C6 two-way calls; NeoAudio (2026-11-18, [audio.md](audio.md)): ASM/ADM PCM playback and recording, routes, amp protection polling, the 3.5 mm jack driver | ACDB calibration, headset-mic recording path, audible QEMU |
| Haptics | DTB TI DRV2624, I2C10 `0x5a`, reset GPIO24 | Driver, verified supplies/actuator configuration, bounded pulse; PM660 haptics disabled |
| Sensors | ADSP FastRPC transport described; sensor GPIO ownership reserved | Discover exact chips, firmware sensor protocol and calibration requirements |
| Front camera | DTB Sony IMX355, CCI1 `0x1a`, MCLK2 19.2 MHz, reset GPIO9 | CCI/CAMSS/DMA and software image processing |
| Rear camera | DTB Sony IMX363, CCI0 `0x1a`, MCLK0 24 MHz, reset GPIO127; LC898219XI focus actuator | Separately pinned downstream mode/calibration evidence, capture and focus |
| Wi-Fi | DTB WCN3990 enabled at `0x18800000` | QMI firmware control plus SNOC copy engines and full packet/protocol path |
| Bluetooth | DTB WCN3990 UART transport; design in [bluetooth.md](bluetooth.md) | GENI UART/HCI, firmware, IBS sleep, BLE and audio profiles |
| GNSS | Qualcomm modem; QMI LOC is a protocol reference | Discover live service, standalone fixes and typed location API |
| NFC | DTB NXP NCI I2C `0x28`; AOSP NXP configuration | Verify chip/firmware, NCI and tag reading |
| Fingerprint | Google FPC service configuration | Verify exact sensor and secure enrollment/matching interface; PIN fallback |

Prior feature results above remain historical implementation-note evidence;
checks repeated in this change are identified in the verification record. Sensor and camera entries in Dev tools were catalogue
placeholders, not linked working drivers.

### Integration contracts

- Kernel C++ owns MMIO, interrupt/DFC execution, DMA mappings and buffer lifetime.
  Rust owns protocols and policy. Retain static linking and SoC/board ownership;
  avoid a tree-wide framework rewrite as a prerequisite.
- Initialize buses explicitly before their consumers. Aggregate clock/regulator
  and bandwidth votes; a consumer must not power off a resource another needs.
- Use bounded lifecycle operations: probe, initialize, run, stop, failed/retry.
  Partial initialization unwinds; optional-device failures leave shell/storage usable.
- Streaming uses asynchronous logical channels and shared chunks. Fixed-width
  fields, chunk handles/offsets and checked stride/length arithmetic cross the ABI;
  arbitrary physical addresses do not. Complete requests on cancel/client death/fault.
- Add separate device DMA/SMMU contexts and cache/barrier contracts. Existing IPA
  low-4-GiB identity mapping is **not** a camera or FastRPC buffer API. Do not reuse
  memory until DMA has stopped or completion is acknowledged.
- The allocator currently exposes one bank ending at `0x85700000`, not all 4 GB.
  Budget DMA rings, RAW conversion, preview and JPEG together against measured
  free/contiguous RAM. Cleanly reject OOM; never increase RAM_END across carve-outs.
- The ring owners are in [neohw: the processes](#neohw-the-processes-and-their-ipc). Originally MODEMD owned APR and ADSP QRTR exclusively. Independent ADSP/radio
  state machines must pump even after radio failure; support-only routing must
  never advertise dummy RMTFS memory. Use fixed deadlines and bounded work under
  IPC load. AUDIOD was extracted in S4 (2026-11-18, neohw#7).
- Versioned native IPC: audio configure/queue/reclaim/start/stop/route/focus;
  sensors enumerate/subscribe/timestamped samples/calibration/drops; camera
  exclusive session/modes/queue/dequeue/controls/capture; power/network/location
  subscriptions. Enforce capabilities at the service and kernel boundaries.
- Report actual readiness through the existing device registry: absent, off,
  starting, ok, partial or error. DSP boot or driver linkage alone is not readiness.

### Milestones and gates

| Stage | Work | Acceptance |
|---|---|---|
| D0 inventory | Sanitized DTB inspection, reconcile roadmap, pin reference/firmware provenance; probe exact silicon before using it | Reproducible report plus explicit unknowns; no public firmware/calibration |
| D1 foundations | Explicit bus startup, validated bus requests; resource votes, async streams and per-device DMA follow | Existing call/storage/input regressions pass; cancellation and OOM bounded |
| D2 power | Read-only TSENS telemetry phone-tested (21/21 valid; Dev tools display and check verified); fuel gauge/RRADC, charging telemetry and conservative policy; OLED brightness/blanking and input wake; cold USB | Compared telemetry, thermal shutdown and cold-boot logs; power baseline |
| D3 audio/haptics | Independent audio lifecycle; conservative amplifier gain and fault mute; ASM/ADM 48 kHz S16 playback and mono capture; typed audio service; DRV2624; 3.5 mm jack later | Tone/WAV playback, recorded WAV, ringtone→call, volume/mute/routes; audio with no SIM/radio off and radio failures; bounded vibration |
| D4 sensors | Sensor PD/FastRPC/reverse file service; discover actual sensor protocol; proximity/light→accel/gyro→compass/barometer→batching/fusion | Six-orientation gravity, gyro zero/motion, call proximity/light transitions, calibrated units/timestamps and wake |
| D5 cameras | CAMCC/power/CCI/CAMSS/isolated DMA; ID→testgen→sensor pattern→scene; IMX355 first, IMX363/focus next | Reduced preview >=10 fps and recognizable persistent JPEG, correct format/orientation, bounded RAM/latency, no SMMU faults |
| D6 connectivity | Wi-Fi: [wifi.md](wifi.md) (Symbian WLAN stack over an ath10k-derived WHA driver, decided 2026-11-12); WCN3990 SNOC/CE DMA, QMI and HTC/WMI/HTT, WPA2-PSK and ESOCK/TCPIP6 NIF coordinated with C10; Bluetooth: [bluetooth.md](bluetooth.md) (a new Rust host stack + a 2010-compatible facade, decided 2026-11-15); BT UART/HCI/IBS and BLE→A2DP/HFP; QMI LOC | Wi-Fi scan/auth/IP/traffic, BT pairing/GATT/audio routing, outdoor standalone fix; coexistence and idle-power evidence |
| D7 remaining hardware | NXP NCI/tag read; secure fingerprint feasibility→enrollment/matching; bounded torch | Tag events and thermal limits; fingerprint remains unsupported if secure path unavailable |
| D8 system acceptance | Coordinated quiescence, timer accounting, wake sources/resume; legacy framework adapters after native acceptance | Repeated suspend/resume, overnight idle and recorded 24-hour mixed-use run; measured results, not a battery-life promise |

D0 precedes hardware programming; D1's required contracts precede each consumer.
Power telemetry/haptics can overlap audio after shared-bus ownership is established.
Cameras and connectivity can proceed independently after their DMA foundations.
Hardware-specific discoveries are gates, not guesses delegated to driver authors.

First camera processing is software: RAW unpacking, black level, Bayer demosaic,
white balance/exposure, orientation and JPEG. Select a documented reduced sensor
mode against the D1 memory budget, and record its dimensions, stride, buffers and
latency before implementation. RAW/test patterns alone do not close D5. Full
resolution, video, HDR, OIS, GPU acceleration and payments are follow-up programs.

### Verification and implementation record

Keep run records under `private/driver-support/<run-id>/`: exact commands/status,
source/diff identity, toolchain/image digest, DTB/firmware hashes, image and ELF,
serial logs, test counts and measured data. Never publish private identifiers.

Host tests cover malformed protocols, deadlines/backpressure, ownership, radio
failure, cancellation and late responses. Kernel/QEMU checks cover bounds,
permissions, cache/lifetime contracts, OOM and process death. Require completion
markers and zero failure counts. QEMU cannot validate Qualcomm registers or DMA.

Phone gates use recoverable RAM boots before installed images. Regress C6's mic
before voice / speaker after START_VOICE sequencing and teardown at END. Exercise
media→call→media, recording→call, camera during calls, haptics sharing I2C, DSP
failure and late completions. Preserve working debug/recovery paths and update
source pins only for a selected tested candidate.

The first implementation tranche adds explicit SPMI startup/readiness and bus
argument validation, a support-only ADSP router with later radio-storage attachment,
independent daemon servicing after radio failure, and fixed polling deadlines.
`radio-disabled` is a MODEMD build feature for startup testing, not a runtime
airplane-mode setting. There is no new PCM service or sensor/camera driver yet.
Synchronous firmware/storage HAL calls can still delay polling: the deadline helper
fixes starvation by unrelated IPC, not hard real-time behavior.

Implementation status is intentionally split: documentation/inventory tooling can
be complete while hardware probes and the later milestones remain pending. See
[the implementation verification record](verification/driver-support-2026-11-10.md)
for the initial foundation commands and limitations. The subsequent read-only
TSENS addition has a [separate verification record](verification/tsens-2026-11-10.md).

The subsequent [battery telemetry implementation](battery.md) includes
live status-bar/Settings/Dev tools and retained history; physical acceptance is
tracked separately in its verification record.

### D2 display: brightness, screen off, wake (done 2026-11-11)

Phone-tested in RAM boots (kernel #13, neoui #6; evidence in `private/display/`):
- **What ABL leaves:** DSI0 (`0xae94000`, 6G v2.2; controller registers at +4) in **command mode**, 4 lanes, with
  the DPU pushing the splash framebuffer and command DMA from memory, low power, a software trigger.
- **Panel commands:** `qcom_dsi.cpp` sends DCS writes through that DMA from **ABL's own packet page `0x9a027000`**.
  The DMA reads through the SMMU (stream 0x880); a page in the framebuffer region (`0x9c8f0000`) was not reachable:
  the commands completed with no effect.
- **Panel:** `panel_sofef00.cpp` (DTB `samsung,sofef00-bonito`): brightness DCS `0x51`, 16 bits, 0..1023; off
  `0x28` + `0x10`; on `0x11` + `0x29`. The supplies and reset stay ABL's.
- **Kernel interface:** Symbian's display HAL: `EDisplayHalMax/Set/DisplayBrightness` and `EDisplayHalSetState`
  (a mutex serialises them). The monitor's `panel on|off|bright N`. While off, the touchscreen sleeps (RMI4 F01
  sensor sleep, no polling).
- **neoui:**
  - `display.brightness` (0..255) is scaled to the panel;
  - `display.timeout` (default 60 s, 0 = never; no timeout without a panel);
  - a short Power press toggles the screen, and a 1-s hold is the Power menu;
  - Power or a ringing call wakes it, and a tap doesn't;
  - nothing is drawn while dark.
- **Never read the SMMU's S2CR table (`0x15000c00`) from the monitor:** it hangs the phone.
- **Not done:** wake on a call not phone-tested; no suspend (H3); tearing (no TE/vsync; smooth-ui S5).

### Primary hardware references

Read for register/protocol facts; preserve the project's licence boundaries:

- [Linux Google SDM670 device tree](https://raw.githubusercontent.com/torvalds/linux/master/arch/arm64/boot/dts/qcom/sdm670-google-common.dtsi): front camera and supplies; does not establish rear support.
- [IMX355 reference](https://raw.githubusercontent.com/torvalds/linux/master/drivers/media/i2c/imx355.c).
- [Google camera wiring](https://android.googlesource.com/kernel/msm/+/b9d5f1970a0e0a6482250f2e076dd7f6c192e566/arch/arm64/boot/dts/google/sdm670-camera-sensor-v2.dtsi).
- [HexagonRPC](https://github.com/linux-msm/hexagonrpc): FastRPC/reverse file service.
- [WCN3990 SNOC](https://raw.githubusercontent.com/torvalds/linux/master/drivers/net/wireless/ath/ath10k/snoc.c), [Bluetooth HCI/IBS](https://raw.githubusercontent.com/torvalds/linux/master/drivers/bluetooth/hci_qca.c).
- [QMI LOC definitions](https://raw.githubusercontent.com/linux-mobile-broadband/libqmi/main/data/qmi-service-loc.json).
- [Google device configuration](https://android.googlesource.com/device/google/bonito/+/refs/heads/main/device.mk), [hardware diagram](https://support.google.com/pixelphone/answer/7157629?hl=en).

## Devices: where NeoSymbian can go next

Ported: the Pixel 3a XL (bonito) and the Pixel 3a (sargo, 2026-11-16); in progress: the OnePlus 6T
([devices/fajita.md](devices/fajita.md)). The shortlist and what a port needs: [devices/README.md](devices/README.md).
