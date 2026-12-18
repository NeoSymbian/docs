<!-- SPDX-License-Identifier: Apache-2.0 -->
# The NeoUi protocol: every opcode and event

Part of [neoui shell](README.md) · Status: reference · Updated: 2026-12-03

The protocol between an app and the shell (`SYSSTART.EXE`, server `NeoUi`), in one table. The source of truth is
`neoui/crates/neoui-proto/src/ipc.rs`: its module doc has the version history, and the constants have the wire
details. The app side is `neoapp` ([kit.md](kit.md#the-app-api-neoapp)). This page also **reserves the numbers for
work that has been designed but not built**, so that two designs can't pick the same opcode again.

**Rules**
- **Major and minor versions.** A connect with another major version is refused; minors are additive. A record that
  grows keeps its old bytes as a prefix, so an older app's record still decodes (1.9's NOTIFY, 1.11's progress).
- **Numbers are never reused.** Retired opcodes and event kinds stay reserved.
- **Taking a number.** A design takes the next free opcode and event kind from the table below and records it here
  in the same docs PR. The minor version is assigned when the code merges, in merge order.
- **Events** are 16 bytes: `[kind, a, b, c]` as little-endian u32s.

## Versions (built)

| Version | Date | What came | Where it is described |
|---|---|---|---|
| 1.0 | 2026-11-06 (R6) | geometry, surface, damage, events, keyboard, nav, power | `ipc.rs` |
| 1.1 | 2026-11-09 | the settings store | [settings-store.md](settings-store.md) |
| 1.2 | 2026-11-10 | the shell wakes Clock for an alarm | [settings-store.md](settings-store.md#clock-neoclockexe-neoui-872e6dc) |
| 1.3 | 2026-11-12 | keyboard modes and height changes | [keyboard.md](keyboard.md) |
| 1.4 | 2026-11-14 | title, toolbar, pages (title and toolbar retired in 1.8) | `ipc.rs` |
| 1.5 | 2026-11-14 | number and phone pads | [keyboard.md](keyboard.md) |
| 1.6 | 2026-11-14 | launcher entries, front | [../user-side/legacy.md](../user-side/legacy.md#the-old-apps-launcher-protocol-16) |
| 1.7 | 2026-11-16 | PAGE and QUERY (the strip and Options sheet were retired in 1.8) | [navigation.md](navigation.md) |
| 1.8 | 2026-11-17 | Navigation v2 and Shell v2: the app draws header and footer; toasts, shade entries, badges, clipboard, the area event | [kit.md](kit.md#protocol-18-neoui-proto) |
| 1.9 | 2026-11-17 | apps open each other; notification actions | [kit.md](kit.md#protocol-19-apps-open-each-other) |
| 1.10 | 2026-11-17 | haptic pulses; input reset | [../user-side/legacy.md](../user-side/legacy.md) |
| 1.11 | 2026-11-18 | a progress bar on a shade entry | [kit.md](kit.md#status) |
| 1.12 | 2026-11-20 | files between apps by handle; the clipboard's kind | [kit.md](kit.md#protocol-19-apps-open-each-other) (its 1.12 part), [../apps/files/README.md](../apps/files/README.md) FA8 |
| 1.13 | 2026-11-26 | Settings is an app (NEOSET): `SETTINGS_INFO`, `SETTINGS_ACTION`; shell keys writable by NEOSET's secure ID | [settings.md](settings.md#the-settings-app-neoset) |
| 1.14 | 2026-11-26 | `INFO_APPS` (the old apps), `ACTION_OPEN_ENTRY` (SE1d) | settings.md |
| 1.15 | 2026-11-26 | `ACTION_PROFILE`: the sound profiles through the shell's reducer (SE2a) | settings.md |
| 1.16 | 2026-11-26 | `INFO_BATTERY_USAGE` (SE3a) | settings.md |
| 1.17 | 2026-11-26 | `INFO_RUNNING`, `ACTION_STOP`, `ACTION_RESET`, `ACTION_CLEAR`, event `ClearData` (SE4a) | settings.md SE4a |
| 1.18 | 2026-11-26 | `NOTIFY` grows (flags, style, channel, group, when, ≤ 3 actions with kinds: button, reply, danger, in place), `NOTIFY_CLEAR`, event `NotifyGone` (only to 1.18 clients); NOTIFY / NOTIFY_CLEAR / BADGE only from the app's own EXE (TP2a) | top-panel.md TP2a |
| 1.19 | 2026-11-26 | services: an `APPS` entry with no screen (`dtsrv` = DTSRV.EXE, datetime DT1) started at boot and kept alive; `OPEN` grows `flags` (slot 3, `OPEN_WAKE` 1: screen on, shade closed; only from a service); a service's card taps and actions all arrive in place; `AppEvent::Alarm` retired (Clock gets `Open { page }` + `arg`) | [services](#services-119) |
| 1.20 | 2026-11-26 | Settings contracts: paged, revisioned `SETTINGS_INFO` kinds 8 `APP_DETAIL`, 9 `BATTERY_CYCLE` (built with their producers D4/D5 in the same run), 13 `JOBS`, 14 `FEATURES`; `SETTINGS_ACTION` 6 confirmed `CLEAR` and 7 `MEASURE_APP` (nonces, tickets); `OWNER_REPORT` = 42 (owner work); `ENTRY_THUMB` = 43; `CONTROL_FEEDBACK` = 44 (D6, touch and dial-key feedback); `REPAINT` = 45 (D2); sessions bound by SID and the spawned process id; `ACTION_PROFILE` tags 6–9 (D6: feedback, your sounds); events 27 `SettingsInfo`, 29 `OwnerWork`, 28 with a ticket (`ClearTicket`), only to 1.20 clients. Kinds 1–6 and the 1.17 event 28 are byte-identical | [Settings snapshots](#settings-snapshots-owner-reports-and-panel-policy-120-121) |
| 1.21 | 2026-11-27 | Notification channels and the user's policy (TP4/D9): `CHANNEL` = 34; `SETTINGS_INFO` kind 7 `CHANNELS` (paged, Settings only); the registered `notify.*` and `n.<app>` keys; NOTIFY refused (`KErrPermissionDenied`) for an app or channel turned off, its cards gone with `NotifyGone(id, GONE_OFF)`; banners, the shell's chime, Do not disturb in the shell. `REPLY_TEXT`/event 24 stay reserved | [TP4 policy](#tp4-policy-121) |
| 1.22 | 2026-11-27 | **Contract** for TP3–TP9 and home Part 4 (W0a): `MEDIA` 33 / event 23, `REPLY_TEXT` 35 / event 24, `ACTIVITY` 36 / event 25, `TILE` 37 / event 26, `WIDGET` 46, `SHELL_VERSION` 47 (built); INFO 12 `TILES`, ACTION 8 `INSTALL_WALLPAPER`, 12 `EDIT_TILES`, 14 `LOCK_DIALOG` codecs; NOTIFY flag `STICKY` (8) and the Call style's Answer/Reject (0xA0/0xA1); home layout v2 (app widgets); the keys `shell.tap`, `shell.media`, `shell.tiles`, `island.on`, `island.deny`, `lock.on`, `lock.pin_set`, `ui.language`, `power.style`. Landed as codecs, constants and `neoapp` helpers (W0a); **the shell side and the producers were built in W1–W3** (neoui#64, #70, #72; phone#13, files#19, datetime#2; 2026-12-02), and `SHELL_VERSION` now sets `SHELL_CALL_KEYS` | [Protocol 1.22](#protocol-122) |
| 1.23 | 2026-12-05 | **W5 (neoui#76 `fde284d`):** feature `SHELL_HISTORY` = 2 (the shell keeps the 24 h notification history and shows it); `SETTINGS_ACTION` 13 `OPEN_HISTORY` becomes real | [Protocol 1.23](#protocol-123-w5) |
| 1.24 | 2026-12-07 | **C10/D13 (neoui#78, open):** `SETTINGS_INFO` kind 16 `INFO_MOBILE_DATA` (paged singleton, Settings only, advertised as info bit 16): the bearer and v4 address from NeoNet STATUS, the v6 address from STATUS6, the monthly usage from USAGE. No new opcodes | [Protocol 1.24](#protocol-124-c10) |
| 1.25 | 2026-12-16 | **Store ST13 (neoui `st13-system`, open):** `SETTINGS_ACTION` 15 `UPDATE_HOLD` and 16 `UPDATE_RELEASE`, NEOINST only: it closes an app while it swaps the app's files. Advertised as action bits 15–16. No new opcodes | [Protocol 1.25](#protocol-125-store-st13) |
| 1.26 | 2026-12-17 | **DP4b (neoui `dp4`, open):** app buffers: `SURFACE_BUFFERS` 48, `PRESENT` 49, `VIDEO_PLANE` 50 (reserved), event 30 `Released` (only to 1.26 clients). The shell scans the front app's buffer out as a display plane with no copy when it can. Old clients keep `SURFACE` + `DAMAGE` | [Protocol 1.26](#protocol-126-app-buffers) |
| 1.27 | 2026-12-18 | **DP5 (neoui `dp5`, open):** `VIDEO_SHOW` flag 2 `VIDEO_APP_OVER`: the app's buffer has alpha (premultiplied ARGB8888; neoapp's pixel writer keeps it, a see-through window background leaves 0). The shell stacks the app's display plane over the video plane as Android's SurfaceView under its window: a player's controls with their translucent backgrounds over the moving picture, no copy. No new opcodes | [Protocol 1.26](#protocol-126-app-buffers) |

## Opcodes (app → shell)

| # | Opcode | Since | State |
|---|---|---|---|
| 1 | `GEOMETRY` | 1.0 | built |
| 2 | `SURFACE` | 1.0 | built |
| 3 | `DAMAGE` | 1.0 | built |
| 4 | `NEXT_EVENT` | 1.0 | built |
| 5 | `KEYBOARD` | 1.0 (modes 1.3, pads 1.5) | built |
| 6 | `NAV` | 1.0 | kept for LEGACY.EXE only |
| 7 | `POWER` | 1.0 | built |
| 8 / 9 / 10 | `SETTING_GET` / `SETTING_SET` / `SETTING_WATCH` | 1.1 | built |
| 11 / 12 | `TITLE` / `TOOLBAR` | 1.4 | **retired** in 1.8 (`KErrNotSupported`) |
| 13 | `ENTRY` | 1.6 | built |
| 14 | `FRONT` | 1.6 | built |
| 15 | `PAGE` | 1.7 | built (reduced in 1.8) |
| 16 | `QUERY` | 1.7 | built |
| 17 | `NOTE` | 1.8 | built |
| 18 | `NOTIFY` | 1.8 (actions 1.9, progress 1.11, card fields 1.18) | built; 1.18: progress 255 = none when the 1.18 fields follow; 24 per app (the oldest goes) |
| 19 | `BADGE` | 1.8 | built |
| 20 / 21 | `CLIP_SET` / `CLIP_GET` | 1.8 (kind 1.12) | built |
| 22 / 23 / 24 | `OPEN` / `ARG` / `DONE` | 1.9 (flags 1.19) | built |
| 25 | `HAPTIC` | 1.10 | built |
| 26 / 27 / 28 / 29 | `OPEN_FILE` / `ARG_FILE` / `DONE_FILE` / `RESULT_FILE` | 1.12 | built |
| 30 | `CLIP_KIND` | 1.12 | built |
| 31 | `BLOB` | — | **reserved:** [top-panel.md](top-panel.md) (moved out of TP2a: no producer yet) |
| 32 | `NOTIFY_CLEAR` | 1.18 | built: every card of the caller |
| 33 | `MEDIA` | 1.22 | built (TP3, neoui#64; [1.22](#media-33)) |
| 34 | `CHANNEL` | 1.21 | built: TP4 ([policy](#tp4-policy-121)) |
| 35 | `REPLY_TEXT` | 1.22 | built (TP4's inline reply, neoui#70; [1.22](#reply_text-35)) |
| 36 | `ACTIVITY` | 1.22 | built (TP6, neoui#70; [1.22](#activity-36)) |
| 37 | `TILE` | 1.22 | built (TP7, neoui#64; [tiles](#tp7-tiles-122)) |
| 38 / 39 | `REGISTER` / `UNREGISTER` | — | **reserved:** [../apps/store.md](../apps/store.md) ST4 (store.md said "1.12", which Files FA8 took) |
| 40 | `SETTINGS_INFO` | 1.13 (paged kinds 1.20) | built (neoui#38): [settings.md](settings.md#the-settings-app-neoset) SE0 (`[kind, cursor, Des8 out]`: a bounded snapshot only the shell has; kinds 1 battery history, 2 Wi-Fi IP/portal, 3 clock sync, 4 old apps (1.14), 5 battery usage (1.16), 6 running apps (1.17, Settings only)). 1.20: kinds 7–15 are paged ([below](#paging)) |
| 41 | `SETTINGS_ACTION` | 1.13 | built (neoui#38): settings.md SE0 (`[kind, Des8 request]`: 1 sign in to the current network, 2 open an old app (1.14), 3 sound profile (1.15; tags [below](#sound-profile-tags-120)), 4 stop an app, 5 reset (0 network, 1 settings), 6 clear an app's data (1.17; confirmed form 1.20), 7 measure an app (1.20); 8–14 reserved; 15–16 NEOINST's update hold (1.25) ([below](#requested-settings-actions))) |
| 42 | `OWNER_REPORT` | 1.20 | built: [owner work](#owner-work) |
| 43 | `ENTRY_THUMB` | 1.20 | built: [thumbnails](#entry_thumb) |
| 44 | `CONTROL_FEEDBACK` | 1.20 | built (D6): `[kind, key]` → 0: a control of the app in front accepted a touch (kind 0; the kit reports it with `neoapp::kit_feedback!`) or a dial pad key (kind 1, key = its ASCII `0`–`9`, `*`, `#`). The shell answers at most once per finger-0 press it delivered to that app: a pulse with `sound.touch_vibrate`, the key's DTMF pair with `sound.keypad_tones` out of a call in an audible profile. `KErrNotReady` without a press to answer or not in front, `KErrArgument` for another kind, `KErrNotSupported` from a client older than 1.20 |
| 45 | `REPAINT` | 1.20 | built (D2 fix): no arguments → 0: something drew straight onto the screen (the kernel console overlay, just turned off), so the shell copies its whole frame and the front app's whole surface at the next frame. `KErrNotSupported` from an older shell |
| 46 | `WIDGET` | 1.22 | built (home Part 4, neoui#64; [1.22](#widget-46)): checked against the catalogue. home.md's first `WIDGET = 12` (and the plan's 11) were 1.4's retired `TOOLBAR`/`TITLE`: numbers are never reused |
| 47 | `SHELL_VERSION` | 1.22 | built: no arguments → `features << 16 \| major << 8 \| minor` (`ipc::ShellVersion`; 15 feature bits, so it stays positive), for any app: a publisher's way to learn the shell reads 1.22 and what it draws. Bit 0 `SHELL_CALL_KEYS`: the shell draws a Call card's Answer and Reject (set since W2, neoui#70; the shell answers `0x1_0116`). An older shell answers `KErrNotSupported` |
| 48 | `SURFACE_BUFFERS` | 1.26 | built (DP4b): `[count, format, index]` → the handle of buffer `index` ([1.26](#protocol-126-app-buffers)) |
| 49 | `PRESENT` | 1.26 | built (DP4b): `[index, x \| y << 16, w \| h << 16]` → 0 at once; event 30 gives the buffer back |
| 50 | `VIDEO_PLANE` | 1.26 | (DP5) a video buffer on the display's video plane over the app: sub-ops `VIDEO_BUFFERS`, `VIDEO_SHOW`, `VIDEO_OFF`, `VIDEO_SHARE` (a decoder's own picture, no copy) |
| 51 | — | — | next free |

## AppEvent kinds (shell → app)

| Kind | Event | Since | State |
|---|---|---|---|
| 1 / 2 | `Input(Touch)` / `Input(Key)` | 1.0 | built |
| 3 | `Quit` | 1.0 | built |
| 4 | `Back` | 1.0 | built |
| 5 | `Options` | 1.0 | kept for LEGACY.EXE only |
| 6 | `Visible(bool)` | 1.0 | built; `Visible(false)` also when the screen goes off (TP3, neoui#64) |
| 7 | `Settings { seq }` | 1.1 | built |
| 8 | `Alarm { id }` | 1.2 | **retired** in 1.19 (DTSRV opens Clock on its ring page instead); the number stays taken |
| 9 | `Keyboard { h }` | 1.3 | built |
| 10 | `Page { page }` | 1.4 | built |
| 11 | `Action` | 1.4 | **retired** |
| 12 | `Entry { id }` | 1.6 | built |
| 13 / 14 / 15 | `Primary` / `Cancel` / `Option { i }` | 1.7 | **retired** in 1.8 |
| 16 | `Answer { i }` | 1.7 | built |
| 17 | `NoteAction` | 1.8 | built |
| 18 | `Area { h }` | 1.8 | built |
| 19 | `Open { page }` | 1.9 | built |
| 20 | `Notified { id, action }` | 1.9 | built: 0 = the card, `i + 1` = its action `i` |
| 21 | `InputReset` | 1.10 | built |
| 22 | `NotifyGone { id, why }` | 1.18 | built: why 0 swiped, 1 cleared all; 2 channel off (TP4), 3 expired (later); only to a running app |
| 23 | `Media { cmd, arg }` | 1.22 | built (TP3): `[23, cmd, arg, 0]`, PLAY 1, PAUSE 2, NEXT 3, PREV 4, SEEK 5 (arg ms), SHUFFLE 6, REPEAT 7 (arg 0 off, 1 on); other commands arg 0 |
| 24 | `NotifyReply { id }` | 1.22 | built (TP4's inline reply): `[24, card_id, 0, 0]`; the text through `REPLY_TEXT` |
| 25 | `ActivityTap { id, i }` | 1.22 | built (TP6): `[25, id, i, 0]`, id 0–3; i 0 the activity, 1–2 its button, 0x10–0x13 a call's Mute, Keypad, Speaker, End |
| 26 | `Tile { id, hold }` | 1.22 | built (TP7): `[26, local_id, hold, 0]`, local id 0–3, hold 0 tap, 1 hold |
| 27 | `SettingsInfo { kind, rev }` | 1.20 | built: `[27, kind, rev, 0]`, to the Settings session that read that paged kind ([below](#paging)) |
| 28 | `ClearData` / `ClearTicket { ticket }` | 1.17 / 1.20 | built: `[28, 0, 0, 0]` is the 1.17 event (Settings → Apps → an app → Clear data; the app deletes its own data and quits, SE4a). `[28, ticket, 0, 0]`, ticket nonzero, is 1.20's acknowledged clear, only to a registered 1.20 owner ([owner work](#owner-work)) |
| 29 | `OwnerWork { ticket }` | 1.20 | built: `[29, ticket, 0, 0]`, to a registered owner: claim a measurement |
| 30 | `Released { index }` | 1.26 | built (DP4b): `[30, index, 0, 0]`, index 0–2: the app may draw into that buffer again |
| 31 | — | — | next free |

## Services (1.19)

A **service** is an app with no screen: an `APPS` entry with `service: true` (`neoui_proto::apps`). The first is
`dtsrv` (DTSRV.EXE 0xE0008003, NeoSymbian/datetime, [../apps/datetime.md](../apps/datetime.md)). It owns the alarms, timers,
events and to-dos and rings them.
- **Start:** the shell starts it hidden at boot, like a [`RESIDENT`] app, and starts it again when it exits. It is never
  closed for room, never the screen, and never listed in the Apps menu or in Settings → Apps.
- **Connects** like any app (`connect`, then `SETTING_GET` / `SETTING_SET` / `SETTING_WATCH`, `NEXT_EVENT`). It never
  sends `SURFACE`, `GEOMETRY` or `DAMAGE`. `FRONT` from a service answers `KErrNotSupported`.
- **`OPEN` with flags:** `[0] key  [1] page  [2] arg  [3] flags` (int; 0 when an older client leaves it out).
  `OPEN_WAKE` (1) turns the screen on, as an incoming call does, and closes the shade. The opened app's Back at its
  root goes Home: `opened_by` is none, because a service has no screen to return to. The flags count only from a
  service; an app's flags are ignored.
- **Cards** (`NOTIFY`, `NOTIFY_CLEAR`, `BADGE`, the 1.18 SID check by `apps::sid("dtsrv")`): a tap on a service's
  card (action 0), and every action on it, arrive as `Notified { id, action }`, delivered in place. They never bring
  up a screen. The service decides what to open (DTSRV: `OPEN clock` on the alarm's page).
- **Settings keys:** a service writes the keys it owns or shares (`Owner::Apps(&["clock", "dtsrv"])` for
  `clock.alarms` and `clock.timer`, which DTSRV imports once and then deletes). It also writes `dtsrv.*` (`dtsrv.next`:
  the next alarm and the next event, which the shell shows in the home widget and the agenda card).

## Sound profile tags (1.20)

`ACTION_PROFILE` (`SETTINGS_ACTION` kind 3, Settings only) carries `sound_profile::Command`: `[op, id, flags, volume,
name…]`. Tags 0–5 are 1.15/SE2b's (choose, set, add, rename, delete, tones). D6 adds:

| Tag | Request | Meaning |
|---|---|---|
| 6 | `[6, profile, flags, 0]` | keypad tones (bit 0) and vibrate on touch (bit 1); other bits `KErrArgument`; Offline `KErrNotFound` (it uses General's) |
| 7 | `[7, tone, 0, 0, name…]` | register one of the user's sounds, id 4–15, unused; name 1–24 UTF-8 bytes, not blank, no control characters. NEOSET wrote `C:\private\e0002007\tones\<id>.pcm` (192,000 bytes) first |
| 8 | `[8, tone, 0, 0, name…]` | rename it (`KErrNotFound` if absent) |
| 9 | `[9, tone, 0, 0]` | delete it: every profile using it as ringtone or message tone goes back to the built-in tone; NEOSET deletes the file afterwards |

Keys the reducer writes (shell-only, kept by Reset settings): `sound.feedback` (Bytes ≤34, `[1, n, (profile, flags)*]`,
beside the version-1 `sound.profiles`; absent = from before D6, all off; a fresh phone gives General keypad tones),
the active mirrors `sound.keypad_tones` and `sound.touch_vibrate` (Bool), and `sound.your_tones` (Bytes ≤512,
`[id, len, name]*`, ids 4–15). `sound.ringtone` / `sound.message_tone` take 0–15 (NeoModem 2.8, NeoAudio 1.1; an
older MODEMD gets the built-in tone in place of the user's own).

## Settings snapshots, owner reports and panel policy (1.20, 1.21)

**1.20** (built, neoui `crates/neoui-proto/src/settings_app/{wire,jobs}.rs`, SYSSTART `symbian/src/settings_info.rs`,
neoapp `symbian/neoapp/src/settings_info.rs`) brings revisioned Settings snapshots and acknowledged owner work.
**1.21** (built, TP4/D9: neoui `crates/neoui-proto/src/notification_policy.rs`, SYSSTART `symbian/src/notifications.rs`,
NEOSET `symbian/apps/settings/src/notifications.rs`) activates `CHANNEL` and INFO 7; `REPLY_TEXT` and TP7 got their contract in
[1.22](#protocol-122). A number may be reserved before its producer ships; the
shell advertises a feature (INFO 14) only when it can answer it. 1.19 services, `OPEN_WAKE` and all page IDs keep
their meanings; DTSRV and the 1.19 phone and files apps keep working against a 1.20 shell.

**Encoding.** Integers are little-endian and packed. `b`, `h`, `w`, `q`, `i`, `t` are `u8`, `u16`, `u32`, `u64`,
`i32`, `i64`. `sN` is a length byte and at most `N` bytes of valid UTF-8 (encoders cut on a character boundary). `key`
is an `s16` holding a key of the app catalogue (`neoui_proto::apps`). `app` is `0:b, key` for a native app or
`1:b, entry_id:w` for an old app. `optional-app` is `present:b`, then `app` when present. A Boolean is 0 or 1. UTC
times are Unix seconds. Reserved bits and bytes are zero. A decoder refuses a truncated field, an impossible count, a
duplicate identity, an invalid enum, a reserved bit, trailing bytes or an overflow before anything changes.

| Minor | Interface | Slots or event words | State |
|---|---|---|---|
| 1.20 | `SETTINGS_INFO=40`, new kinds | `[kind, first_record, Des8 out, expected_rev]`. Kinds 1–6 keep their request and answer | built: 8, 9, 13, 14; 7 (1.21); 12 codec (1.22); 10, 11, 15 reserved (`KErrNotSupported`) |
| 1.20 | `SETTINGS_ACTION=41` | `[subkind, DesC8 request, 0, 0]`. The older subkinds keep their completions | built: 6 confirmed `CLEAR`, 7 `MEASURE_APP`, 9 `EDIT_HOME`; 8, 12, 14 codecs (1.22); 13 `OPEN_HISTORY` in 1.23 (W5, in progress); 10, 11 reserved |
| 1.20 | `OWNER_REPORT=42` | `[mode, ticket, descriptor, 0]`: 0 register, 1 claim, 2 finish | built |
| 1.20 | `ENTRY_THUMB=43` | `[entry_id, Des8 out, expected_app_detail_rev, 0]`, Settings only | built |
| 1.20 | `REPAINT=45` (D2) | no arguments: a full repaint at the next frame | built |
| 1.20 | `CONTROL_FEEDBACK=44` (D6) | `[kind, key, 0, 0]`: 0 accepted control, 1 dial key (ASCII); one answer per delivered press, from the app in front, 1.20 clients only | built |
| 1.20 | `SETTINGS_ACTION=41` `ACTION_PROFILE=3` tags 6–9 (D6) | see [sound profile tags](#sound-profile-tags-120) | built |
| 1.20 | `SettingsInfo`, event 27 | `[27, kind, rev, 0]`: a hint to the Settings session that read that kind | built |
| 1.20 | `OwnerWork`, event 29 | `[29, ticket, 0, 0]`: wakes a registered owner to claim a measurement | built |
| 1.20 | `ClearData`, event 28 | `[28, 0, 0, 0]` stays the 1.17 event; `[28, ticket, 0, 0]` (`ClearTicket`, nonzero ticket) wakes a registered owner to claim a confirmed clear | built |
| 1.21 | `CHANNEL=34` | `[DesC8 declaration, 0, 0, 0]`, own publisher only | built |
| 1.22 | `REPLY_TEXT=35`, `NotifyReply`, event 24 | `[card_id, Des8 out, 0, 0]` takes the reply text; event `[24, card_id, 0, 0]` tells the owner it is ready | built ([1.22](#reply_text-35)) |
| 1.22 | `TILE=37`, `Tile`, event 26 | `[DesC8 offer, 0, 0, 0]`; event `[26, local_id, hold, 0]`, hold 0 tap, 1 hold | built ([tiles](#tp7-tiles-122)) |
| 1.22 | `MEDIA=33`/event 23, `ACTIVITY=36`/event 25, `WIDGET=46` | see [Protocol 1.22](#protocol-122) | built |
| — | TP2, Store | 31 `BLOB`, 38/39 `REGISTER`/`UNREGISTER` | reserved. 32 `NOTIFY_CLEAR` is built; event 8 stays retired. Next free: opcode 51, event 31 |

**Never to an older client.** The shell drops an event a client can't decode (`AppEvent::needs_minor`: 22 for 23–26;
20 for 27, 29 and the ticketed 28; 18 for `NotifyGone`) before it queues it, so a 1.19 app never sees one. Owner wakes and hints go
only to the authenticated session they are for: the shell checks the recipient's session when it delivers. 1.20's
event words are exact: reserved words are 0, a revision is never 0, a ticket is `1..=i32::MAX`, and `[28, 0, 0, 0]`
is the only 1.17 clear; anything else is no event.

**A connection is its own process's.** Since the 1.20 fixes a new session is bound to its app at its first message, by
the kernel's word twice: the process that sent it is the one SYSSTART started for the app (e32 `Process::id` against
`Message::client_process_id`, e32-rs `7d6ab96`), and its secure ID fits the app's EXE (`apps::sid_fits`; the legacy
bridge by its shared 0xE0002006). Two hidden starts at once (an owner's cold start and an `OPEN_FILE`) can't swap
sessions, files or settings, and the kit and the bridge, which share a SID, can't take each other's session (so a
`NOTIFY` or `CHANNEL` is never put down to the wrong one). A session that fits no started app is refused
(`KErrNotSupported`).

### Paging

A first read sends `first_record = 0, expected_rev = 0`. For the Settings session (its key and SID) it also
subscribes that session to event 27 for the kind, before the snapshot is taken. A page is at most **4,096 bytes**:
a 16-byte header `schema:b = 1, kind:b, count:h, rev:w, first:w, next:w`, then `count` whole records, each
`length:h, payload[length]`. `rev` is never 0. `first` echoes the request. `next = 0xffffffff` ends the traversal;
otherwise `next = first + count` and `count > 0`. An empty collection is one terminal header with count 0. A kind
the shell doesn't build answers `KErrNotSupported` (the 1.19 shell answered `KErrArgument`); a kind 7+ from anyone
but Settings `KErrPermissionDenied`.

A continuation sends the `next` and `rev` it got (the raw `u32` bits in the integer slots). The shell checks the
revision and the cursor before it writes. A changed revision answers `KErrNotReady` (-18) and writes nothing; so do a
cursor past the end or a continuation without a revision (`KErrArgument`). The page holds as many whole records as fit
in the caller's descriptor (at most 4,096 bytes); a descriptor that can't hold the header and the next record answers
`KErrOverflow` and gets nothing. Success completes with the page's length.

The client (`wire::Traversal`, `App::settings_records`) checks the header, the progress, the counts and that every
byte was read (a `count` its bytes can't hold is refused before anything is reserved; a page without records is only
the first page of an empty collection; `first + count` never reaches or passes `0xffffffff`), keeps the pages to
itself, and hands over one generation when the last page came. On `KErrNotReady` it
drops the traversal and starts again at 0, once; a second change returns `KErrNotReady`, and the app keeps its last
complete result marked stale and reads again from its loop. One traversal is capped at 4,096 records and 1 MiB.

Revisions are per kind, start at 1 and change on every change that matters; they skip 0 when they wrap. Queued event
27s coalesce per kind (the newest revision). A new connection starts with no subscriptions and no cursors. Re-read on
resume even without a hint. Kinds 1–6 get **no wrapper**: INFO 4 still answers its old-apps list and total, INFO 5
`[0]` or its 28-byte record, INFO 6 keeps its Settings-only check (golden vectors in
`crates/neoui-proto/tests/settings_wire.rs`).

### New INFO kinds

All are Settings only (its key and SID).

| Kind | One record's payload, in wire order | State |
|---|---|---|
| **7 `CHANNELS`** · TP4 | App record `0:b, owner:key, caption:s48, requested_flags:b, effective_flags:b, requested_lock:b, effective_lock:b, tone:b`. Channel record `1:b, owner:key, channel:b, declared_importance:b, override:b, effective_importance:b, effective_flags:b, effective_lock:b, name:s32, description:s64`. An app record even with no declarations. Flags, lock and importance as in [TP4 policy](#tp4-policy-121). The owners in `notification_policy::OWNERS` order, each app record then its channels by id; channel 0 `General` when it declared none | built (1.21) |
| **8 `APP_DETAIL`** · D4/D8 | `app, caption:s48, exe:s32, version:s64, identity_source:b, sid:w, cap_source:b, caps_lo:w, caps_hi:w, coverage:b, measured_utc:t, clear_scope:w, drive_count:b`, then `drive_count` tuples `drive:b, valid:b, installed:q, data:q, cache:q, logs:q`. Drives 0 = A: to 25 = Z:, unique, at most 26. Validity bits 0–3 go with the four counts; a count whose bit is clear is unknown and 0 on the wire. Data leaves out cache, logs and installed files. `identity_source` 0 unknown, 1 catalogue, 2 deployed image/manifest, 3 verified running component. `cap_source` 0 unknown, 1 deployed E32 header, 2 kernel security info. Coverage 0 unknown, 1 measuring, 2 partial, 3 complete, 4 failed. A zero SID or time is unavailable. A version is never inferred from a board. One record per app | codec built (`wire::AppDetail`); the shell answers an **empty collection** and doesn't advertise it until D4 produces it. Its revision also moves when the legacy bridge's entries change (the thumbnails' catalogue) |
| **9 `BATTERY_CYCLE`** · D5 | Singleton `flags:b, start_pct:b, end_pct:b, reserved:b, start_utc:t, last_utc:t, on_battery_s:q, screen_on_battery_s:q, gap_s:q`. Bits 0 a full charge then discharge was seen, 1 incomplete coverage, 2 checkpoint failure, 3 screen counter valid. Percent 0–100 or 255 unknown. Empty before the first observation. Durations from monotonic intervals; uncertain intervals go into the gaps | codec built (`wire::BatteryCycle`); **empty collection**, not advertised until D5 |
| **10 `VOLUME_STATE`** · D17 | `drive:b, state:b, supported:b, debug_state:b, mount_generation:w, last_error:i`. State 0 unknown, 1 mounted, 2 busy, 3 dismounting, 4 dismounted, 5 exported, 6 remounting, 7 failed. Support bits 0 dismount, 1 remount, 2 export. Debug state 0 unknown, 1 off, 2 on, 3 suspended for export. The acknowledged owner state | reserved |
| **11 `UPDATE_STATUS`** · D18 | Singleton `state:b, valid:b, reserved:h, last_attempt_utc:t, last_success_utc:t, last_error:i, installed_build:s64, available_build:s64`. State 0 no configured service, 1 idle, 2 checking, 3 current, 4 update available, 5 failed. Valid bits 0 attempt, 1 success. A failed check keeps the previous success; a failed read shows "Unknown" | reserved |
| **12 `TILES`** · TP7 | `global_id:h, owner:s16, local_id:b, kind:b, state_flags:b, glyph:h, page:h, order:h, label:s16, subtitle:s24`. An empty owner is the shell. `order = 0xffff`: offered, not placed. Flags bits 0 on, 1 backed/available, 2 wide. The placed order first, then the offers sorted by `(owner, local_id)` | built with TP7 (`tiles::Record`, neoui#64) |
| **13 `JOBS`** · D4/D7/D17/D18 | `ticket:w, action:b, state:b, reserved:h, subject:optional-app, requested_scope:w, committed_scope:w, result:i, finished_utc:t`. State 0 queued, 1 running, 2 committed, 3 partial, 4 failed, 5 interrupted. `result` 0 on a committed success, a negative error on failure. The unfinished jobs (at most 16), then the latest 32 receipts in the order they finished. A record agrees with
itself: queued and running have no result, committed scope or time; committed has `result = 0` and all that was asked;
failed `result < 0`; partial and interrupted `result ≤ 0`; `committed_scope ⊆ requested_scope` | built (`wire::Job`, `jobs::Jobs::records`) |
| **14 `FEATURES`** · common | Singleton `server_major:b, server_minor:b, reserved:h, info_bits:q, action_bits:q, opcode_bits:q`. Bit `n` is number `n`, for the caller. It says what is implemented; per-app `clear_scope`, volume support and feed state say what is available now. Probe it once per connection | built: 1.20 advertises INFO 1–6, 13, 14; actions 1–7; opcodes 1–10, 13–30, 32, 40–44 (`wire::Features::SHELL`); 1.21 adds INFO 7 and opcode 34 |
| **15 `ENERGY_SHARES`** · D16 | `category:b, quality:b, basis_points:h, model_version:w, cycle_start_utc:t`. Categories 0 Screen, 1 Mobile network, 2 Phone & Contacts, 3 Browser, 4 System, 5 Wi-Fi, 6 Messages, 7 Clock, 8 Unassigned. Quality 1 calibrated estimate, 2 partial calibrated estimate. One model and cycle per traversal, the residual included, 10,000 basis points in all. Advertised only after the measurement and calibration gate | reserved |

### Requested settings actions

Each new subkind needs `access::caller(key, client_sid) == Caller::Settings` (`KErrPermissionDenied`). Actions 1–6
and their old payloads stay. `nonce` is a nonzero `u64` the client makes and keeps across retries of the same request.
The shell remembers the latest 32 `(caller SID, nonce)` with their exact request (in RAM, not across a restart): the
same request again answers the same ticket, the nonce with another request `KErrAlreadyExists` (-11). A job's
completion is its ticket, `1..=i32::MAX`; NEOSET reads INFO 13 for the outcome (`App::settings_job`).

| Subkind | Request and completion | State |
|---|---|---|
| **3 `PROFILE`**, D6 extension | Tags 0–5 keep their layout. Adds `[6, profile_id, flags, 0]` (keypad/touch feedback, bits 0/1) and `[7, tone_id, 0, 0]` (remove an imported tone 4–15, references replaced through the reducer). Completion 0 after the store changed | reserved (D6) |
| **5 `RESET`**, D19 | Bytes 0 network, 1 settings stay. Byte 2 (`RESET_ERASE_C`) is the recovery-mediated erase: unsupported until the trusted confirmation, recovery handoff and partition-boundary gates pass | byte 2 reserved |
| **6 `CLEAR`**, D4 extension | The bare app key keeps its 1.17 meaning. The confirmed form `0xff:b, 1:b, nonce:q, app, scope:w` (`wire::ClearRequest`) → a ticket. `scope` is nonzero, exactly the scope the confirmation named, and still offered by the app's INFO 8 `clear_scope` (`KErrNotSupported` otherwise: **until D4 produces INFO 8 offers, every confirmed clear answers `KErrNotSupported`**). An old app, a service, the legacy bridge or Settings itself has no owner (`KErrNotSupported`). Never downgraded to the 1.17 clear | built |
| **7 `MEASURE_APP`** | `1:b, nonce:q, app` (`wire::MeasureRequest`) → a ticket for the app. Measurements of the same app while one is unfinished share its ticket. Ordinary enumeration reads cached receipts and starts no app | built |
| **8 `INSTALL_WALLPAPER`** | Slot 1 `1:b, format:b = 1, width:h = 540, height:h = 1080, stride:h = 1620, bytes:w = 1749600`. Slots 2/3 pass an open RFs/RFile holding exactly that tightly packed RGB888, top-down. Validate the length, the dimensions and the product; adopt the handle, stage privately, install atomically, then publish `display.wallpaper`. A ticket | codec 1.22 (`wire::WallpaperRequest`: format 1, sides 1–4096, stride = 3 × width, bytes = stride × height; the shell checks the size against its own cache); built with D7 (neoui#64) |
| **9 `EDIT_HOME`** | Empty. Opens the shell's Home editor; 0 once entered. Saved through the editor's own Done/Back | reserved (D10) |
| **10 `VOLUME`** | `1:b, op:b, drive:b, reserved:b = 0, generation:w, nonce:q`. Ops 0 dismount, 1 remount, 2 export, 3 end export/remount. E: only (`drive = 4`); recheck the generation and busy state, confirm in SYSSTART, a ticket | reserved (D17) |
| **11 `CHECK_UPDATE`** | `1:b, nonce:q`. Checks authenticated release metadata for the deployed board/build. A ticket, or `KErrNotSupported` without a configured verifier/feed. No install | reserved (D18) |
| **12 `EDIT_TILES`**, 1.22 | Empty. Opens the control-centre editor; 0 once entered; Done commits the whole validated order | built with TP7 (`tiles::edit_tiles_request`, neoui#64) |
| **13 `OPEN_HISTORY`**, 1.21 | Empty. Opens the shell's bounded 24-hour notification history (built in 1.23). Search indexes the action's title only | built 1.23 (TP10, neoui#76 `fde284d`) |
| **14 `LOCK_DIALOG`**, TP9 | `1:b, mode:b`, 0 enrol, 1 change, 2 remove. Launches SYSSTART's trusted dialog; digits, verification and backoff stay there | built with TP9 (`wire::lock_dialog_request`, neoui#70) |

`clear_scope` bits (`wire::scope`): **0** owner preferences approved for clearing, **1** cache, **2** owner logs, **3**
Browser history/cookies/site storage, **4** Phone call log, **5** Messages SMS except blocked senders, **6** Clock
alarms/timers/stopwatch/world clocks, **7** Calendar events/to-dos, **8** Files recent/favourites/index metadata;
bits 9–31 reserved. An owner may offer a subset. INFO 8 and the confirmation use the same mask. Public
downloads/documents, contacts, trash contents and imported birthdays have no implicit bit.

### Owner work

`OWNER_REPORT` (`App::register_owner`, `App::claim_owner_work`, `App::finish_owner_work`; the state machine is
`neoui_proto::settings_app::jobs`):
- **Mode 0, register:** `[0, 0, DesC8, 0]` with `1:b, capabilities:b` (bit 0 measure, bit 1 confirmed clear; at
  least one, no other) → 0. Only from a 1.20 client whose kernel SID is its catalogue SID (`apps::sid`); the kit and
  the legacy bridge are refused (they share SID 0xE0002006 until their UIDs are separated). A new registration replaces
  the app's last one: what it was woken for is woken again (on this session, with the capability), and work another
  session of it claimed is **interrupted**. Register again after every connect.
- **Mode 1, claim:** `[1, ticket, Des8 out, 0]` → the length of `1:b, work:b, subject:app, scope:w` (work 0 measure,
  1 clear; `wire::OwnerWork`). The reply is copied to the owner first and only then is the job taken and saved; a
  buffer too short answers `KErrOverflow`, a claim that doesn't save answers its error (the job stays queued, the
  owner does nothing). Claiming again on the same session answers the same work.
- **Mode 2, finish:** `[2, ticket, DesC8, 0]` with `1:b, state:b, committed_scope:w, result:i, coverage:b,
  measured_utc:t, version:s64, drive_count:b, drive_tuple*` (INFO 8's tuple; `wire::OwnerReport`) → 0 once the
  receipt is saved. States 2–5 only. Committed: `result = 0` and, for a clear, `committed_scope` = what was asked.
  Failed: `result < 0`. Partial, interrupted: `result ≤ 0`. `committed_scope` is never more than was asked. The
  owner needs the capability it has **now** (registered again without it: `KErrPermissionDenied`). The same report
  again answers 0 (and retries a save still due), after a restart too: the table keeps a fingerprint of each accepted
  report (`jobs::fingerprint`, FNV-1a 64; `jobs.dat` version 2). The first build's table (version 1, no
  fingerprints) is still read: its receipts and next ticket stay, its unfinished jobs are interrupted, and it is saved
  as version 2. A different one on a finished ticket answers `KErrAlreadyExists`. The owner
  can't name its own SID, capabilities or another app: the shell knows those.

Claim and finish check the owner's key, its kernel SID, its current session, its declared capability and the pending
ticket (`KErrPermissionDenied`; `KErrNotFound` for a ticket that isn't pending; `KErrArgument` for a finish before the
claim). **A wake alone authorises nothing:** the owner deletes only after its claim answered. The flow:
1. Settings asks (6 or 7); the job is queued and the table saved **before** any wake. A save writes
   `C:\private\e0002001\jobs.tmp`, flushes and closes it, then replaces `jobs.dat` with it in one file-server
   operation, so a failed save leaves the last table whole. **A change a request makes stands only once saved:** a
   failed save puts the table back and the request answers the error, with no ticket (and no nonce remembered), no
   claim, no acknowledged report. INFO 13 shows the table as last saved. A change nobody asked for (an owner gone, a
   job expired) is kept and saved again every second until it is. A table that couldn't be read at boot (other than
   "not there") is read again every second, and until then the 1.20 requests and owner reports answer `KErrNotReady`
   and nothing overwrites it.
2. A registered owner with the capability gets `OwnerWork` / `ClearTicket` on its session. A cold owner is started
   hidden, at most one start a second: the first app of a queued job that isn't running (a running app that never
   registers, a 1.19 one, doesn't hold up the others). It is woken when it registers.
3. A job not claimed within 20 s fails (the millisecond counter wraps: a time before the job's start restarts its
   wait): `KErrNotSupported` when its app never registered (a 1.19 app, or not an
   owner), `KErrTimedOut` (-33) when it was woken.
4. The owner claims (running), works, and finishes; the receipt is saved **before** the 0, and INFO 13's revision
   moves on (event 27) after it.
5. An owner that goes away with a claimed job leaves it **interrupted** (`KErrDied`, -13); one only woken is woken
   again once it registers again. After a restart every unfinished job is **interrupted** (and finishes then, after the receipts already
   there): nothing resumes on its own,
   and an ambiguous partial clear needs a new confirmation before newly created data is deleted. The latest
   measurement report per app is kept in RAM for INFO 8's producer (`Jobs::measured`).

### `ENTRY_THUMB`

Answers the old app's launcher icon in the `ENTRY` icon encoding, `width:h, height:h` and one straight-alpha
`0xAARRGGBB` LE word per pixel, cut down (nearest pixel, aspect kept) to at most 32 × 32: at most 4,100 bytes. Zero
bytes for the generic icon. `KErrNotFound` for an entry the bridge doesn't have; `KErrNotReady` when
`expected_app_detail_rev` isn't 0 and isn't INFO 8's revision now (0 skips the check); `KErrOverflow` for a short
buffer. Cached per entry until the bridge's entries change (which moves INFO 8's revision). A 128 × 128 icon never
goes into an INFO page and isn't loaded for every search hit (`App::entry_thumb`).

### TP4 policy (1.21)

`CHANNEL` declaration: `1:b, id:b, default_importance:b, name:s32, description:s64`. Channel 0 is the fallback for
legacy cards; 16 explicit declarations per publisher. Importance 1 Min/Silent, 2 Low, 3 Default, 4 Urgent. Override
byte 0 inherits, 1–4 override the importance, 5 turns the channel off. A repeated declaration updates the publisher's
metadata and keeps the user's override. Messages' IDs: 1 Conversations, 2 Failed to send, 3 Delivery reports, 4
Blocked messages. Trusted system exceptions are classified by authenticated publisher and channel. DTSRV can declare
alarm/timer/reminder channels under `dtsrv`; the Settings caption can say "Clock & Calendar".

`n.<app>` is a typed `Bytes` setting: `1:b, flags:b, lock:b, tone:b, count:b, (channel:b, override:b)*`. Flags bits 0
allow, 1 banners, 2 sound, 3 badge. `lock` 0 inherit, 1 show, 2 hide content, 3 counts only, 4 off. `tone` 255 follows
the active profile, 0–15 picks an available tone. Defaults: allow/banner/sound/badge on, inherit lock, follow profile,
no overrides. Duplicate channel entries are refused; validated on load and on write. The pinned baseline has no
shipping `n.<app>` codec. Registered shell-owned keys (or a validated catalogue-backed namespace rule covering access,
validation, reset and load) are needed: `Caller::Settings` can't write arbitrary `n.*` today.

**As built in 1.21.** The keys are registered, shell-owned (Settings writes them, the apps can't): `n.phone`,
`n.messages`, `n.dtsrv` ("Clock & Calendar"), `n.files`, `n.browser`, `n.devtools`, `n.terminal`, `n.kit`
(`notification_policy::OWNERS`); a registry `Limit::Policy` runs the one decoder on SET, load and reset. Another
app's cards get the defaults and no INFO 7 record. `CHANNEL` from an app outside `OWNERS` answers
`KErrPermissionDenied`, a 17th `KErrOverflow`; the declarations are kept in `C:\private\e0002001\channels.dat`
(`1:b, count:h, (owner:s16, len:b, declaration)*`). `effective(policy, channel, declared, global_lock)`: off (app or
channel) refuses; Urgent may banner, Default and Urgent may sound and show the status-bar glyph, Low and Min don't; Min
cards fold under the shade's SILENT section; badge follows the app's badge flag; lock = the strictest of the app's,
`notify.lock`'s and the importance's (Low counts only, Min off). A card alerts only when new (a replacement, ongoing or
`SILENT_UPDATE` card never), with at most five alerting posts per app in a rolling minute. The banner is the shade's
card under the status bar for `notify.bannert` seconds, never over a full-screen call or while the keyboard's field
has the input. The shell chimes (`neoaudio::tones`, the profile's message tone, its ring volume; Silent mutes it) and
buzzes only for apps whose sound is its own: **Phone, Messages and DTSRV are not** (MODEMD rings calls and SMS, Clock
its alarms), so their Sound row in Settings says so. **Do not disturb** holds the shell's banners, chimes and buzzes;
the cards still reach the shade. MODEMD holds the rings and tones itself (modem-ipc 2.10 `ALERT_POLICY`, op 29,
neohw#24): NEOPHONE pushes `notify.dnd`, `notify.dndto`, `notify.dndfav` and the favourites' number hashes at every
connect and change (phone#13), and with `notify.dndfav` on, favourites and repeat callers (within 15 min) still ring; a
2.9 MODEMD answers `KErrNotSupported` and everything rings. The shell
turns `notify.dnd` off once `notify.dndto` passes. A policy change removes the cards and badges of what is off
(`NotifyGone(id, GONE_OFF)` to a running 1.18+ app) and moves INFO 7 on (event 27).

`notify.dnd: Bool = false`, `notify.dndto: Bytes` (empty or an 8-byte LE UTC expiry), `notify.dndfav: Bool = true`,
`notify.bannert: Int = 5` s (1–30). Global `notify.lock` as in TP8: 0 show, 1 private, 2 off. Per-app settings may
tighten global visibility; the board's "Counts" is the stricter counts-only rendering. The effective policy is computed
once for Settings, badge, shade, banner, sound and lock. Off removes the eligible cards and badges and refuses new
posts; shell-owned captive-portal cards stay. DND silences alerting and keeps eligible shade cards. The alarm,
favourite-call and repeated-call exceptions apply, and at most five alerting posts per minute per app; silent updates
are free. A board's sample "4 s" shows the effective `notify.bannert`.

`REPLY_TEXT` answers at most 480 UTF-8 bytes for the authenticated publisher and the exact active card. One pending
reply per `(owner, card_id)`, gone after 60 s, after a successful copy, a cancel, the card's replacement or removal, or
the owner's death. A short buffer leaves the text there. Reply text never enters a Settings snapshot, the search
index or a log.

### TP7 tiles (1.22)

`TILE` offer: `1:b, local_id:b, kind:b, on:b, glyph:h, page:h, label:s16, subtitle:s24`. Local IDs 0–3 per publisher.
Kind 0 withdraw, 1 toggle, 2 action, 3 detail; a withdrawal has zero/empty other fields. Glyph 0 is the publisher's
catalogue glyph; 1 stopwatch, 2 terminal, 3 shuffle, 4 phone, a generic fallback for later ones. A declaration alone
never places a tile. A withdrawal is kind 0 with an empty label and zeros; an offer needs a label, and only a toggle
has `on`. `(authenticated publisher, local_id)` maps to a persistent shell-wide 15-bit ID (`tiles::Id`): 1–255 for
built-ins, apps from 256 as `256 + 4 × slot + local_id`, where the shell hands each publisher a slot once and never
gives it to another (the slot table is TP7's, kept across reboots), so a new publisher never inherits a removed one's
place. Built-ins: 1 Wi-Fi, 2 Mobile data, 3 Silent, 4 Do not disturb, 5 Airplane, 6 Battery saver, 7 Dark, 8
Bluetooth, 9 Flashlight, 10 Auto-rotate, 11 Hotspot, 12 Cast, 13 Location, 14 NFC, 15 Screen record, 16 Night light;
1–7 are backed (`tiles::backed`), the rest stay hidden. `shell.tiles` is the ordered LE `u16` words, high bit wide,
low 15 bits the ID; duplicates and unknown IDs refused, at most 32 placed (`Limit::Tiles` on SET and load); empty is
the default order (Wi-Fi and Mobile wide, then Silent, DND, Airplane, Battery saver, Dark), so **the editor keeps at
least one tile** and `tiles::encode_order` refuses an empty, repeated or unrepresentable order (an id past 15 bits never
turns into a wide tile). Only the shell's editor writes it (shell-only, kept by Reset settings: owner, 2026-11-27).

**Slots and cold owners (TP7, built by W1-B).** On load the shell checks every app tile of `shell.tiles` against its
persistent slot table: a tile whose slot isn't assigned, or whose local id the slot's owner hasn't offered since,
stays out of the drawn order (it is dropped from the value at the editor's next save) and never reaches another app.
A tap or hold on a placed tile whose owner isn't running starts it hidden and holds the event until the owner binds
with minor ≥ 22; a 1.21 owner gets no `Tile` event (and its tile shows as unavailable). Tests:
`tiles_slot_table_drops_unassigned_on_load`, `tile_tap_waits_for_a_1_22_owner` (`neoui-proto` `tile_table.rs`).
The first stop shows the first four backed, placed tiles. `shell.tap` 0 shade, 1 control centre (TP7); `shell.swipehome` as registered.

**Compatibility and authority (1.22).** Events 23–26 only to clients of minor ≥ 22 (`needs_minor`), and only to the
app that owns the session, card, activity or tile. A missing SID mapping fails closed for new owner operations. INFO 4 and the cached legacy thumbnails can still
come from the shell.

## Protocol 1.22

The contract for the top panel's TP3–TP9 and home Part 4 (W0a, 2026-11-27): `neoui-proto` `media.rs`,
`activity.rs`, `tiles.rs`, `widget.rs`, `page.rs` (STICKY, Call keys, reply text), `home.rs` (layout v2),
`settings_app/wire.rs` (actions 8 and 14), `settings/registry.rs`; `neoapp` `App::media`, `end_media`, `activity`,
`end_activity`, `tile`, `widget`, `reply_text`, `watch_font_scale` + `font_scale!`. **Producers and consumers were
built in W1–W3** (2026-12-02). SYSSTART binds the caller as for NOTIFY (the session by SID and the spawned process id at its
first message), then requires **a positive catalogue SID match** before it reads anything: the app's key has an
`apps::sid` and the message's SID is it, else `KErrPermissionDenied` (the legacy bridge, which has no catalogue SID,
publishes none of these). Then it decodes the record (`KErrTooBig` past its maximum, `KErrArgument` malformed; an
ACTIVITY of kind 4 Media too, which is the shell's own; `WIDGET` `KErrNotFound` for a name not in the app's
catalogue) before it acts on it (`neoui_proto::contract::ingress`). `SETTINGS_ACTION` 8, 12 and 14 answer
`KErrPermissionDenied` to anyone but Settings and `KErrArgument` for a malformed request (`contract::settings_action`). Encoding as in
[the 1.20 rules](#settings-snapshots-owner-reports-and-panel-policy-120-121); every record starts with a version byte
1, and decoders refuse a reserved bit, an unknown enum, a long string, a short record and trailing bytes.

### `MEDIA` (33)
`[DesC8 session]` → 0; an empty descriptor ends the caller's session. Session (≤ 171 bytes): `1:b, state:b, caps:b,
modes:b, title:s48, artist:s48, album:s48, art:w, duration_ms:w, position_ms:w, at:q`. State 0 Stopped, 1 Playing, 2
Paused, 3 Buffering. Caps bits PLAY 1, PAUSE 2, NEXT 4, PREV 8, SEEK 16, SHUFFLE 32, REPEAT 64. Modes bits shuffle on
1, repeat on 2. Title 1–48 bytes. `art` a `BLOB` id, 0 none. `duration_ms` 0 unknown (no bar, no seek), else
`position_ms ≤ duration_ms`. `at` is unix ms; while Playing the shell moves the bar from `position_ms` at `at`
(`Session::position_at`). One session system-wide: the last app that sent Playing owns it, the previous owner gets
`Media { PAUSE }`. Event 23 as in the table.

### `REPLY_TEXT` (35)
`[card_id, Des8 out, 0, 0]` → the text's length: 1–480 bytes of UTF-8 (`page::REPLY_MAX`, `page::reply_text`) for the
caller's card `card_id` after event 24. The rules in [TP4 policy](#tp4-policy-121) (one pending reply per card, 60 s,
never logged) hold. `KErrNotFound` with none pending.

### `ACTIVITY` (36)
`[DesC8 activity]` → 0. Activity (≤ 155 bytes, a full Text trail being the widest): `1:b, id:b, kind:b, flags:b, tint:w, lead:h, page:h, title:s32,
text:s64, trail:b, payload, buttons:b, button:s16*`. Id 0–3 per app. Kinds in the island's order: 1 Call, 2
Recording, 3 Timer, 4 Media (the shell's own, derived from MEDIA; an app's is refused with `KErrArgument`), 5
Progress, 6 Other. Flags
(Call only) MUTED 1, SPEAKER 2. `tint` 0xRRGGBB (clamped by the shell), `lead` a kit glyph (0 the app's; glyph only
in 1.22, a BLOB would come as a grown record). Trail 0
Text `s8`, 1 Since `q`, 2 Until `q` (unix ms; the shell ticks them), 3 Ring `value:h, max:h` (`0 < max`, `value ≤
max`). At most 2 buttons, each 1–16 bytes. **A Call has no buttons** (O1): the shell draws Mute · Keypad · Speaker · End
and reports them as `ActivityTap { i }` 0x10, 0x11, 0x12, 0x13. An empty title with every other field zero ends
activity `id`. `KErrPermissionDenied` for an app in `island.deny` (TP6).

### `WIDGET` (46)
`[DesC8 content]` → 0. Content (≤ 252 bytes): `1:b, name:s16, template:b, page:h, payload`. Templates 1 Text (`icon:h,
title:s32, lines:b ≤ 3, line:s48*`), 2 Count (`icon:h, value:w, label:s32`), 3 People (`count:b ≤ 5, (initials:s8,
tint:w, name:s32)*`). The name and template must match `widget::CATALOGUE` for the caller (`KErrNotFound` for another
name, `KErrArgument` for another template); the first entry is `clock.next` (Text, 2×2 and 4×1, "Next alarm"). The shell
keeps the content under `widget.<app>.<name>` (written by the shell only: the `widget.` prefix is the shell's, even
for an app whose key were "widget"; at most 32 bytes, so `widget::setting_key`
refuses a longer pair). The size is the user's choice on home, not the app's: `home.layout` **version 2** adds the item
`[2, keyRef, nameLen, name, size]` for a catalogue widget at one of its sizes; a layout without one is still written as
version 1, and both are read.

### Cards: `STICKY` and the Call style's keys (O1)
`Notification::flags` bit 8 `NOTIFY_STICKY`: the banner doesn't time out; an Urgent Call-style card with it gets past
Do not disturb. A 1.21 shell refuses a card with it (`KErrArgument`), so a publisher asks first: `SHELL_VERSION` (47,
`neoapp::App::shell_version`) answers the shell's minor and features, and an older shell answers `KErrNotSupported`.
**Fallback before 1.22:** no STICKY. **Answer and Reject are the card's own actions unless the reply has
`SHELL_CALL_KEYS`** (bit 0; set since W2, neoui#70).
With it, the shell draws round Answer and Reject on a Call-style card and reports them as `Notified { id, action }`
with `action` 0xA0 (`page::CALL_ANSWER`) and 0xA1 (`CALL_REJECT`); the app's own ≤ 3 actions (Silence, Reply with
message) stay `i + 1`. An action label is at most 16 bytes (`page::ACTION_MAX`), so NEOPHONE posts Reply with message
with the label "Message" (neoui#71, phone#13).

**Call keys for a cold owner (W2-J).** An Answer or Reject for a publisher that isn't running (`open_notification`
starts it cold, unbound and minor 0) is held until it binds; `needs_minor` (22) is applied after binding, so a 1.22
owner gets it and a 1.21 owner gets none. Tests: `call_key_waits_for_a_1_22_owner`, `call_key_dropped_for_a_1_21_owner`
(`neoui-proto` `calls.rs`).

### Keys (1.22, all shell-owned; Settings writes them unless noted)
`shell.tap` Int 0–1 (0 shade, 1 control centre), `shell.media` Bool on, `shell.tiles` Bytes ([tiles](#tp7-tiles-122);
shell only, kept by Reset), `island.on` Bool on, `island.deny` Bytes ≤ 272 (`s16` app keys, `activity::encode_deny`; `Limit::AppKeys` checks the structure on SET and
file load, and a refused SET keeps the value before),
`lock.on` Bool on, `lock.pin_set` Bool off (**shell only**, kept by Reset: SYSSTART's PIN dialog sets it), `ui.language`
Str ≤ 8 (`en`; `hy`, `ru`; anything else shows English), `power.style` Int 0–1 (0 the full-screen sheet, O5; 1 the
short list; owner, 2026-11-27). The font scale stays `display.font_size` (0–3): `neoapp::App::watch_font_scale` watches it (and returns the watch's error) and
`neoapp::font_scale!(ui, app)` sets the kit's `Theme.font-size`.

## Protocol 1.23 (W5)
Started 2026-12-03 for [top-panel.md](top-panel.md#phases) TP10, the notification history:
- the feature `SHELL_HISTORY`: the shell keeps 24 h of dismissed cards in a store that survives a reboot and shows
  them in a History sheet opened from the shade;
- `SETTINGS_ACTION` 13 `OPEN_HISTORY` ([above](#requested-settings-actions)) opens that sheet.

Expiry and `NotifyGone` why 3 stay later. The numbers land with the W5 merge.

## Protocol 1.24 (C10)

D13's Mobile network pages need data only the shell has, so 1.24 adds one Settings snapshot and nothing else:
- `SETTINGS_INFO` (40) kind 16 `INFO_MOBILE_DATA`: a paged singleton (`crates/neoui-proto/src/settings_app/wire.rs`), Settings only. `Features::SHELL` sets info bit 16.
- The shell fills it from NeoNet 1.2 ([wifi.md](../hardware/wifi.md#interfaces)): STATUS for the active bearer and its IPv4 address, STATUS6 for the cellular IPv6 address, USAGE for the monthly cellular counts.
- The mobile switches, the network mode and the APN list go to MODEMD over NeoModem 2.11 ([modem.md](../hardware/modem.md#c10-mobile-data)), not through this protocol.

## Protocol 1.25 (store ST13)

NEOINST updates built-in apps from NeoStore ([store-system-apps.md](../apps/store-system-apps.md)) and must not swap
the files of a running app. Two `SETTINGS_ACTION` kinds, accepted only from NEOINST's session (app `inst`, secure ID
0xE0009002; anyone else `KErrPermissionDenied`); the request is the app's secure ID (u32 LE, else `KErrArgument`):
- 15 `ACTION_UPDATE_HOLD`: the shell stops starting the app and sends it `Quit`, a resident app too, then kills it
  after the 3 s grace. It answers `KErrInUse` while the process is still running (NEOINST asks again every 100 ms,
  for 5 s) and 0 once none is; `KErrNotFound` for a secure ID that is no app's (a helper EXE).
- 16 `ACTION_UPDATE_RELEASE`: the app may start again; a resident one starts at once, from the new files.

NEOINST reads the shell's version with `SHELL_VERSION` (47) and holds only on 1.25 or later; it compares the same
version with an `.npk`'s `[requires] protocol`.

## Protocol 1.26 (app buffers)

DP4b of [display.md](../hardware/display.md): an app draws into buffers it hands over, instead of one surface the
shell copies from.
- `SURFACE_BUFFERS` (48) `[count, format, index]`: count 2–3, format 1 (`BUFFER_XRGB8888`, `0x00RRGGBB`), index
  `0..count`. Index 0 makes them (every buffer `width × screen height` pixels, `width` a row, like `SURFACE`); each
  call answers one buffer's chunk handle. `KErrArgument` for another count, format or index; an older shell
  `KErrNotSupported` (the app then uses `SURFACE`). The shell makes them display buffers (physically contiguous,
  cached) when the app is as wide as the screen and the display has planes, else plain chunks.
- `PRESENT` (49) `[index, x | y << 16, w | h << 16]` → 0 at once: buffer `index` is the app's picture from the next
  frame on; the rectangle is everything the app wrote into that buffer since it last presented it (the shell cleans
  it from the caches before the display reads it). The shell holds the buffer until a newer one replaces it and the
  display no longer shows it, then sends `Released { index }` (event 30, `[30, index, 0, 0]`). A buffer presented
  and replaced before any frame showed it comes back at once. `KErrArgument` for a buffer the shell holds.
- **Zero-copy:** while nothing of the shell's lies over the app (no toast, banner, HUD, island, edge hint or touch
  rings, no shade or dialog, no transition), the front app's display buffer is a plane over the shell's (DMA pipe):
  nothing is copied. Otherwise the shell copies the presented rectangle as with `DAMAGE`.
- `VIDEO_PLANE` (50, DP5; an older shell answers `KErrNotSupported`): the sub-op is arg 0's low byte.
  - `VIDEO_BUFFERS` (1) `| format << 8 | index << 16, w | h << 16` → buffer `index`'s chunk handle (index 0 makes
    the set of 3, replacing an earlier one). Format 1 XRGB8888, 2 NV12 (`h` lines of Y, then `h / 2` of Cb Cr);
    lines `video_stride` bytes (a multiple of 64); physically contiguous, write-combined (write in order, never
    read). `KErrNotSupported` without a video plane (NV12) or planes.
  - `VIDEO_SHOW` (2) `| flags << 8 | index << 16, x | y << 16, w | h << 16` → 0: the whole buffer shows over the app
    at that surface rectangle, scaled (flag 1: BT.709). The shell holds it until `Released { index: 0x80 | i }`.
    `KErrNotReady`: no plane now (something of the shell's over the app, a transition, not in front): the app
    draws the frame itself and tries again later. (1.27) Flag 2 `VIDEO_APP_OVER`: the app's buffer has alpha and goes over
    the video instead (its controls over the moving picture): the shell commits the app's buffer as a premultiplied
    ARGB8888 plane above the video plane (neoapp's pixel writer keeps the alpha; a window with a see-through background
    leaves 0 where nothing is drawn), and paints its own buffer black under the rest of the app's area. Only while the app's buffer is a
    display plane (`PRESENT`, scanned out): else `KErrNotReady`. A shell before 1.27 ignores the flag (the video then
    covers that part of the app).
  - `VIDEO_OFF` (3): no video plane.
  - `VIDEO_SHARE` (4) `| index << 16`, a chunk handle (as a handle argument), des8 of a `VideoShare` (24 bytes:
    stride, lines, crop x, y, w, h; u32 LE) → 0: an NV12 picture of the app's own (a hardware decoder's buffer,
    VN5's `SHARED`: contiguous, written by a device, nothing to clean) becomes video buffer `index` with no copy: the
    shell opens the chunk and imports it into NeoDisplay (`lines` rows of Y from byte 0, then Cb Cr); `VIDEO_SHOW`
    shows its crop. It comes back with `Released` like a set's buffer (the shell frees the import then); the app
    keeps the picture unchanged until then. The first one replaces a set; a set replaces the shared ones.
    `KErrInUse` while the shell holds `index`; `KErrArgument` for a bad layout (stride a multiple of 64, the rest
    even, the crop inside); the display's import errors otherwise.
  - Handles: what the shell completes `VIDEO_BUFFERS` with is the client thread's; `neoapp` makes it the process's
    (`process_owned`), since an app's GPU imports it on another thread (GX9's `KErrBadHandle`, 2026-12-18).
- `SURFACE` after `SURFACE_BUFFERS` ends the buffers (the app writes pixels itself: `raw_target`); `DAMAGE` keeps
  working on the surface. `neoapp` asks for 3 buffers on its first visible frame, brings each up to date with the
  newest picture before drawing into it, and handles `Released` itself (`next_event` never returns it).

## Older numbering, now void

These designs drew numbers before the table existed. They are void; use the table above.
- `neoui-shell.md` Part 2 (2026-11-09): `NOTIFY = 10`, `NOTIFY_CANCEL = 11`, `AppEvent::Opened` kind 8. Replaced by
  [top-panel.md](top-panel.md).
- The canvas's `api-notify-protocol` (the "proposed 1.9" notifications, live island and tiles): opcodes 18–25 and
  kinds 19–25. They are renumbered above as 31–37 and 22–26; 18 (`NOTIFY`) grows in place.
- The key pads plan: `HAPTIC = 15/19`, `VIEWPORT = 16/20`, `InputReset` kind 19. HAPTIC became 25 and InputReset
  kind 21 in 1.10; VIEWPORT was not needed (`PAGE.full`).
- [../apps/store.md](../apps/store.md) ST4: `REGISTER` as "protocol 1.12". Now opcodes 38/39.
