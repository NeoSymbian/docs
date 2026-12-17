<!-- SPDX-License-Identifier: Apache-2.0 -->
# NeoStore: apps for NeoSymbian (NEOSTORE, NEOINST, the store server)

Part of [Apps](README.md) · Status: active · Updated: 2026-12-16

The design was written on 2026-11-18 for [NeoSymbian/store](https://github.com/NeoSymbian/store). The server is live.
The phone design calls for installing two kinds of app without a ROM build:
- **classic S60 apps** (`.sis`, `.sisx`), which run in Old apps ([../user-side/legacy.md](../user-side/legacy.md));
- **new NeoSymbian apps**: Rust neoui apps in a new package format, `.npk`.

It has three parts:
- **a Go server** with Postgres and MinIO. It holds the apps, their texts, icons, banners and screenshots, the
  releases, the 5-star ratings and the reviews;
- **the phone app** `NEOSTORE.EXE`;
- **a trusted installer server** `NEOINST.EXE`, which installs both formats.

The [status below](#status) records what has shipped and what still needs implementation.

**The design** is on the canvas's Store page (https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#page-af8ae2719594):
- 33 phone boards (`store-*`), drawn in Gestures, plus a Buttons row;
- 6 developer and admin web pages (`store-web-*`);
- the interactive prototype [`prototype`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-4bcd5e160a59);
- five spec sheets: [`spec-decisions`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-608e5fabb2da), [`spec-map`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-0e862b7a5e00), [`spec-npk`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-9abf29cffae0),
  [`spec-install`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-25c1f1c37a6d), [`spec-api`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-b65de07881be).

All of it was published 2026-11-18. Each board carries its phase tag (`PLANNED STn` or `PROPOSED`). The canvas is
private.

**Not the N8 store.** `~/WS/Symbian/NeoStore` serves the stock Nokia N8 at `store.notallow.cc` (Go stdlib, files on
disk, no database) and stays as it is (NS01). The new server shares no code with it. It does borrow three ideas:
pre-sized raw icons (`icon.565`), ETag + gzip on the index, and the category vocabulary.

## Decisions

From the console (owner, 2026-11-18):

- **NS01 A new backend.** The N8 NeoStore stays separate and untouched.
- **NS02 Postgres 17 + MinIO** on the home server atlas's Prod Infra (the `atlas-prod-infra` skill), with the
  app's own credentials. Dev uses the shared atlas dev Postgres (`atlas-dev-infra`, through `atlas tunnel`); it has
  no S3 yet, so dev blobs use a local MinIO until `dev-s3` exists. Tests use testcontainers.
- **NS03 Ratings: an anonymous device key.**
  - The phone makes an Ed25519 key on first run.
  - One signed rating per app per phone: 1–5 stars plus optional text. Posting again replaces it.
  - Admins can hide reviews.
  - There are no user accounts on the phone.
- **NS04 Developers publish with review.**
  - Developers have accounts and upload releases and listings.
  - Everything waits in a review queue until an admin approves it.
- **NS05 New apps ship as `.npk`.** It is a zip with `manifest.toml`, the files and Ed25519 signatures. The manifest
  carries every fact a SIS package or an app registration carries, plus the facts only neoui needs
  ([the format](#the-package-format-npk)).
- **NS06 A Rust SIS installer: core features plus registry compatibility.**
  - It keeps: SIS v2 parsing, conditions, embedded SIS, SA/SP/PU upgrades, FileRun/FileText/FileNull, `\sys\hash`,
    our own package registry, and a Rust SisRegistry server behind the 2010 client DLL.
  - Certificate chains are shown, not trusted: the Symbian Signed roots expired in 2012.
  - It drops: OCSP (the servers are gone), Java, widgets, DRM and backup/restore.
  - This replaces the SWI port planned for legacy L4.
- **NS07 Capabilities.**
  - The user-grantable set is granted after a consent screen: NetworkServices, LocalServices, ReadUserData,
    WriteUserData, Location, UserEnvironment.
  - System capabilities are granted only when store review approves them.
  - A side-loaded package gets user capabilities only.
- **NS08 Tabs: Discover · Apps · Games · Updates.**
  - The header is `[NeoStore · search · ⋮]`.
  - Classic S60 apps sit in the same lists, with a CLASSIC S60 badge and a filter.
- **NS09 The board set:** the phone app (Gestures and Buttons rows, the prototype, the spec sheets) plus the developer
  and admin web console.
- **NS10 Sign-in: GitHub OAuth** for developers and the admin. No passwords are stored, and the owner's GitHub login is
  the admin.
- **NS11 Host: `store.neosymbian.org`.**
  - The web console uses HTTPS only.
  - The phone uses plain HTTP for `/v1` and `/dl` until NEOSTORE ships with HTTPS ([ST7](#phases), NS14). Until
    then a Cloudflare configuration rule turns off Always Use HTTPS for those two paths.
- **NS12 Old apps must be redistributable.** *Replaced by NS22 (owner, 2026-12-16;
  [store-classic.md](store-classic.md)): unmodified originals that are public on archive.org, credited, non-commercial.*
  - Only freeware and open-source apps whose licence allows redistribution, or apps whose author gave permission.
  - Each release records its licence and the proof.

Revised from the console (owner, 2026-12-16):

- **NS13 SIS first.** NEOINST's core (the trusted copy into `\sys\bin`, rollback, the package record, uninstall) lands
  with SIS as its first format (ST6), right after ST0. Real packages exist to test it (X-plore, Frozen Bubble,
  NeoDebug), `legacy/tools/sis.py` is the reference to port, and AppArc already registers old apps, so neoui needs no
  protocol change for it. `.npk` (ST3), the neoui registry (ST4) and NEOINST's `.npk` reader (ST5) follow on the same
  core.
- **NS14 HTTPS from the first phone release, through a `std` helper.** NEOSTORE stays a `no_std` neoui app. Its
  network traffic goes through `STOREGET.EXE`, a small `std` server grown from the browser's `NEOGET.EXE`, with
  rustls as in the browser engine (WB4). It uses bundled web roots until the browser's certificate store (WB6) can be
  shared. This replaces the planned `no_std` `neo-http` client and the plain-HTTP period of NS11: the Cloudflare rule
  for `/v1` and `/dl` goes once ST7 ships.
- **NS15 `.npk` names its ABI.** `[package] abi` is `e32-aarch32` (today's ARMv8 AArch32 E32 images) or, after kernel
  NEK5, `elf64` (native LP64 programs, [../kernel/modernization.md](../kernel/modernization.md)). One ABI per
  package, no fat packages: the store serves each phone the release it can run, and NEOINST refuses an ABI the phone
  can't run.
- **NS16 One store signature for both formats.** An approved `.npk` gets the same detached, signed approval record
  as a SIS package (`neostore-sis-approval-v1`, with `format` `npk` and its `abi`); there is no `META/STORE` entry. The
  package keeps the developer's bytes and sha256, and inst-core's verifier covers both. NEOINST keeps the record
  with the installed package, so a later side-load of the same file from Files still finds it.

Revised from the console (owner, 2026-12-16, second round):

- **NS17 The store app first; every install goes through it.**
  - NEOSTORE owns every install screen: store downloads and packages opened from Files use the same sheets
    (`consent`, `sis-options`, `sideload`, `installing`, `installed`, `install-error`). Files and Settings link in.
  - Installing from Files is allowed: the "Not from NeoStore" sheet, user capabilities only. When the package's UID is
    in the catalogue, **Get it from NeoStore** is the main button and Install anyway the secondary one. A Settings
    switch "Install apps from files" (default on) comes later.
  - This round is ST7 v1 without ratings (ST8 next), plus the ST10 links and the `IsSidPresent`/`SidToFileName`
    part of ST9 so E: installs reach Classic apps.
  - Uninstall is in NeoStore (Installed apps, the app page) and in Settings → Apps.
- **NS20 Ratings on the phone (ST8; owner, 2026-12-16, console).**
  - Edit only: a device changes its rating by posting again. There is no delete (the server has no route for it), so
    `review-mine` loses its delete icon.
  - No reporting of reviews this round; the server's report route stays unused by the phone.
  - No test posts to the live server: the phone's signed body is checked by the server's own handler in a Go test
    (a Rust-made vector), and the Pixel run tests everything but the send.
  - Only an installed catalogue app can be rated: `version` is the installed one, in the server's form.
  - The reviews sort as the server does: Newest, Highest, Lowest (no "Most helpful" or "This version"). Reviewers
    show as "Device 9C41"; the text limit is 500 characters (at most 2000 bytes, the server's limit).
  - The device key is made on NEOSTORE's first run from the kernel's secure RNG (seeded from the SoC PRNG on the
    Pixel), written whole; if the RNG fails there is no key and no rating. Ratings are signed with the server's
    clock (STOREGET passes the reply's `Date`), so a wrong phone clock can't cause a refusal. What the phone rated
    is kept in `C:\private\e0009001\ratings.txt` (a stars-only rating never shows in the review list); a rating
    made before a key reset shows read-only.
- **NS21 SisRegistry compatibility (ST9; owner, 2026-12-16, console).**
  - The client is the 2010 `sisregistryclient.dll` built from its own sources (the appinstall fork), not a shim: the
    install-side classes it pulls in (`CApplication`, `CInstallPrefs`, `Sis::CController`, trust status, …) link to
    the loud unimplemented stubs. The fork's one change: the client starts `SISREG.EXE` (UID3 0xE0009003).
  - The old client that proves it is fshell's 2010 `swi`, for list and info only (install and uninstall stay with
    NEOINST); `swi` makes SWI's launcher only when it installs.
  - SISREG serves the read set: the session's installed UIDs and packages, `IsInstalled`, the SID queries, removable
    packages, and every read of an entry (opened by UID, package, or name and vendor). Writable (58 up) and TCB (64
    up) opcodes, certificate chains and trust are `KErrNotSupported`: NEOINST is the only writer of the registry.
  - Only SIS packages are in it (NEOINST's SIS-kind records); `.npk` apps are not SIS. The language is English (the
    2010 default), no package has properties (`PropertyL` gives `KErrNotFound`), and nothing is in ROM, preinstalled
    or an augmentation.
  - The release has no USIF, so build carries minimal USIF headers (`toolchain/shims/usif/`) for SWI's own headers.
- **NS25 Install without questions, like Android (ST23; owner, 2026-12-17, console).** The Pixel run of the classic
  wave (ST22) showed the flow asked in some places and not others, while one global drive setting broke apps.
  - **One tap.** Get downloads, checks and installs. NeoStore never asks where to install.
  - **NeoStore picks the drive**, in this order:
    1. a package that names a fixed drive for its files (not `!:`) goes where it says;
    2. `.npk` apps (ours and new ones) go on C:;
    3. a SIS goes on C: when its files or its EXE name a `C:\` path (it would look for its data there), or when it
       is small (under 10 MB) and C: has room;
    4. otherwise, or when C: would drop under 200 MB free, on E:.
  - **Move to C: / E:** sits in the app's ⋮ menu, for those who care. The "install drive" setting goes away.
  - **The permission sheet lists only what the package asks for** (the E32 headers' capabilities, NS07), never the
    whole user set. With none, or only NetworkServices and LocalServices, there is no sheet: it installs straight
    away. ReadUserData, WriteUserData, Location and UserEnvironment still need one tap on Accept; reviewed system
    capabilities show on that same sheet.
  - A SIS's own option choices, language and FileText dialogs stay: they are the package's questions, not ours.
    The drive row leaves that sheet.

For the implementation (2026-11-18):
- **The repo:** `NeoSymbian/store`, laid out like `phone` and `files`.
- **UIDs:** the block **0xE0009xxx** (the next free one): `NEOSTORE` 0xE0009001, `NEOINST` 0xE0009002, `SISREG`
  0xE0009003.
- **Third-party UIDs:** the store assigns them from **0xE1000000–0xE1FFFFFF**, one range per developer. Old SIS apps
  keep their own UIDs, and the package registry refuses a UID that another vendor already installed.
- **Protocol:** the store's neoui opcodes (`REGISTER`, `UNREGISTER`) are reserved in
  [protocol.md](../neoui-shell/protocol.md#opcodes-app--shell), the only owner of protocol numbers; they take the protocol version that is next when ST4 ships.
  (This page said 1.12 until 2026-11-27; Files FA8 took 1.12.)
- **The phase prefix is ST.**

## Today

| Part | State |
|---|---|
| Installing old apps | Build time only. `legacy/tools/sis.py` unpacks `SIS=…` packages into the ROFS (`build/scripts/build-steps.sh`). No signature or hash checks, no E: targets, no conditions, no embedded SIS. |
| Installing new apps | They are compiled into neoui. `APPS`, `LAUNCHERS`, `PAGES` and `RESIDENT` are fixed tables in `neoui/symbian/src/host.rs`. The names are fixed in `shell.slint` and the tiles in `home.slint`/`menu.slint`. `connect` binds only EXEs the shell launched itself. |
| An EXE dropped on C: | It runs from the debug shell, but it's missing from the grid, OPEN refuses its key and `connect` returns `KErrNotSupported`. |
| HTTP on the phone | NEONET (neohw `crates/net`: DHCP, DNS, TCP) and ESOCK over it. `no_std` apps have hand-written GETs only (the Wi-Fi internet check). The browser's `std` `NEOGET.EXE` (0xE0007009) downloads files over HTTP at 1.7 MB/s. |
| TLS | only in the browser's `std` code: rustls with aws-lc-rs since browser WB4 (2026-11-20); a certificate store comes with WB6. None for `no_std` apps (NS14 routes the store through `std`). |
| Capabilities | ROM EXEs get all of them. `drive=c` EXEs get none; `exes.txt` can't set capabilities or VID. PlatSec is enforced: the boot ROM header's `iKernelConfigFlags` (built in `a64boot.cpp`) has no PlatSec bits, but the kernel ORs in `__PLATSEC_FORCED_FLAGS__` (Enforcement, ProcessIsolation, EnforceSysBin; `u32std.h`, `kern_priv.h`) because the arm64 port doesn't define `__PLATSEC_UNLOCKED__`. Only Diagnostics is off. The ROM grants every EXE all capabilities ([KRN-001](../kernel/issues.md#krn-001-rom-capability-policy)). ST0 confirms it on the phone. |
| Notifications | `NOTIFY`: at most 16 per app; an optional progress field since Files FA2 (2026-11-18). |

## The repo

The Go server lives in `server/`. The layout below includes future server modules and the planned host and Symbian
workspaces, following `phone` and `files`.

```
store/
  server/              Go (Apache): cmd/neostore {serve, migrate, admin}
    internal/db        pgx/v5, SQL migrations embedded (one table schema_migrations)
    internal/blob      minio-go; content-addressed by sha256
    internal/api       the phone API (/v1, /dl, /img)
    internal/web       html/template: developer console, admin review, GitHub OAuth (x/oauth2)
    internal/sis       a SIS v2 metadata reader (the controller only, for listings and review)
    internal/npk       manifest parse, signature check, store countersignature
  crates/
    npk/               Apache, no_std + alloc: manifest, zip reader (miniz_oxide), Ed25519 verify;
                       bin npk-pack (host)
    sis/               Apache, no_std + alloc: the SIS v2 reader and install planner (a port of
                       legacy/tools/sis.py, plus conditions, embedded SIS, upgrades, file actions)
    store-core/        Apache: catalogue model, API types, install state machine, device key
    store-ui/          GPL (Slint): the screens, host snapshots snapshots/store-*.png
  symbian/
    app/               NEOSTORE.EXE  0xE0009001  (GPL)
    inst/              NEOINST.EXE   0xE0009002  resident installer server (Apache, no Slint)
    sisreg/            SISREG.EXE 0xE0009003  SisRegistry-compatible server (Apache)
    instcli/           INSTCLI.EXE   0xE0009005  fshell client for NEOINST until the screens exist (Apache)
    exes.txt
  std/                 the std workspace (NS14): the browser's armv8a-symbian-eabi.json, `cargo sym`
    storeget/          STOREGET.EXE  0xE0009004  HTTPS GET + download with Range resume (Apache)
    exes.txt
```

**Pins:** e32, neoui (`neoui-proto`, `neoapp`, `neoui-kit`) and Slint, by git rev; `std/` pins rustls like the browser. They must match
neoui's `symbian/Cargo.toml`. Nightly as in neoui. Go as in `server/go.mod`.

**Licences:** Apache-2.0 for the server, the crates, NEOINST and SISREG. GPL-3.0 for `store-ui` and `symbian/app`,
which link Slint.

**CI:**
- server (implemented): `go vet`, `gofmt -l`, `go build`, `go test ./...` (Testcontainers PostgreSQL + MinIO);
- host crates: `cargo fmt/clippy/test` and the snapshots; fuzz targets for `npk` and `sis`;
- device: `cargo arm`;
- neoui's `virt-taps` workflow clones store (as it clones files) and taps through it on QEMU `virt`, with a local
  server on the runner.

## The package format (.npk)

The owner's rule: the manifest must cover every metadata need, now and later. The section has four parts:
1. a table of every fact a 2010 package, app registration or E32 header can carry, and where each one lands in
   `.npk`;
2. the facts only neoui has;
3. the manifest itself;
4. how a package is packed and signed.

The example is on [`spec-npk`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-9abf29cffae0).

**Checked in ST0 (2026-12-16)** against `oss.FCL.sf.mw.appinstall` (pin `8262df3e`, `installationservices/swi/`),
AppArc (appsupport `d87d1ec3`) and the file server's loader:

- **SIS fields:** every field type, install type (SA 0, SP 1, PU 2, PA 3, PP 4) and install flag (ShutdownApps 1,
  NonRemovable 2, ROMUpgrade 4, Hide 8) the store server's Go reader uses matches `sisfieldtypes.h`/`installtypes.h`.
  File ops: Install 1, Run 2, Text 4, Null 8.
- **File option bits:** RI 0x2, RR 0x4 (RB = both), FM 0x8, RW 0x10, RS 0x20, RBS 0x40, RA 0x80 (makesis sets RI with
  it); TS 0x400, TA 0x800, TE 0x1000, FA 0x2000 (TC has no bit); VR 0x8000.
- **Expressions:** operators 1-16 (Equal … Number). Variable 0-0xFFF is `HAL::Get` (an error reads as 0), 0x1000 is
  the install language; `Exists` (10) also carries `VERSION()` (prefix `\sys\install\pkgversion\?`) and
  `SUPPORTED_LANGUAGE()` (prefix `\sys\install\supportedlanguage\?`); `DevProperties` (12) is `package(uid)`, "is it
  installed".
- **`\sys\hash`:** SWI writes `C:\sys\hash\<name.ext>` (the raw 20-byte SHA-1 of the file) for every `\sys\bin` file,
  but the loader (`sf_lepoc.cpp`) checks it **only on removable drives**. NEOINST writes it for E: installs only.
- **SisRegistry** (for ST9): server `!SisRegistryServer`, UID 0x10202DCA, version 1.0.0. The opcodes old apps use:
  0 open entry by UID (subsession), 3 close, 5 Version, 7-9 names, 12 Property, 33 InstalledUids, 34
  InstalledPackages, 36 IsInstalled, 41 Uid, 46 Files; a list that doesn't fit returns KErrOverflow with the size in
  the buffer. Everything from 64 up is SWI's own.
- **AppArc** rescans `\private\10003a3f\import\apps\` and `\resource\apps\` on every drive by itself (0.25 s after a
  change, at most every 3 s); `RApaLsSession::SetNotify` reports the change. A reg rsc has UID2 0x101F8021.
- **Folders a package may write** (`securitycheckutil.cpp`): its own SIDs' `\private\<sid>\`, another SID's
  `\private\<sid>\import\`, `\sys\bin\` (never a FileNull there), `\resource\`.

### Every fact and where it goes

| Fact | Comes from | In `.npk` |
|---|---|---|
| package UID | SISInfo | `[package] uid` |
| vendor unique name, vendor names per language | SISInfo | `[package] vendor`, `[text.<lang>] vendor` |
| names per language, supported languages | SISInfo names[], SupportedLanguages | `[text.<lang>] name` |
| version (major.minor.build), creation time | SISInfo | `[package] version`, `code`, `created` |
| install type SA / SP / PU | SISInfo | `[package] install = new / patch / partial` (`upgrade` = SA over an older version) |
| install type PA / PP (preinstalled) | SISInfo | not used for removable media; NeoSymbian's own apps get ROM stubs ([NS18](store-system-apps.md)) |
| ShutdownApps flag | SISInfo install flags | `[package] shutdown_apps` |
| user options, If/ElseIf variants (language, device, option) | SupportedOptions, If/ElseIf + Expression | none: one `.npk` per variant, and the store picks it. NEOINST still evaluates them in SIS. |
| target devices + version ranges | Prerequisites | `[requires] devices` |
| dependencies (UID + version range) | Prerequisites | `[requires] packages` |
| properties (int → int) | SISProperties | `[properties]` |
| installer logo | SISLogo | `[app] icon` (one image for both) |
| per-file target, `!:` drive | FileDescription | `[[file]] target` (`!:` = the drive the user picks) |
| per-file MIME | FileDescription | not needed: `[[handles]]` says what the app opens |
| per-file hash | FileDescription (SHA-1) | `[[file]] sha256` |
| file actions: install, run (RI, RR, RB, RW, RS, RBS, RA, FM), text (TC, TS, TA, TE, FA), null; VR on install | FileDescription op + options | `[[file]] op`, `options` |
| capabilities | FileDescription capabilities, E32 header | `[[exe]] caps`. The header stays authoritative: NEOINST checks they match. |
| SID, VID, stack, heap, flags | E32 header | `[[exe]] sid`, `vid`, `stack`, `heap` |
| signatures + certificate chain | SignatureCertificateChain | `META/SIGNATURE` (developer, Ed25519) and the store's detached approval record (NS16) |
| embedded packages | InstallBlock controllers | none: a dependency on another package instead |
| caption, short caption per language | LOCALISABLE_APP_INFO | `[text.<lang>] name`, `caption` (≤ 48 bytes, the ENTRY limit) |
| group (Games, …) | reg rsc `group_name` | `[text.<lang>] group` (Apps, Games). It also picks the default key pad for classic games. |
| hidden | reg rsc | `[app] hidden` |
| launch in background | reg rsc `launch` | `[app] background` |
| MIME types it opens + priority | reg rsc `datatype_list` | `[[handles]]` |
| views | reg rsc `view_list` | `[app] pages` |
| file ownership list, services, embeddability, newfile, opaque data | reg rsc | not used by neoui; kept under `[x-symbian]` if a tool needs them |

### What only neoui knows

These have no SIS or reg-rsc equivalent.

| Fact | Today | In `.npk` |
|---|---|---|
| app key (≤ 16 bytes): the address for OPEN, settings ownership, `APPS` | `host.rs` `APPS` | `[package] key` |
| named pages + page numbers + URI args | `host.rs` `PAGES`, `datetime.md` URIs | `[app] pages = [{name, page, uri}]` |
| launcher (draws a grid until FRONT) | `host.rs` `LAUNCHERS` | `[app] launcher` |
| resident (started at boot, never evicted) | `host.rs` `RESIDENT` | `[app] resident`: needs store review (it costs RAM at every boot) |
| tile icon (192 px, 72 dp on screen) and ENTRY icon (≤ 128 px ARGB) | `ui/icons/apps/*.svg`, `make_icons.py` | `[app] icon`, `entry_icon` |
| settings keys owned or shared, with type, default and limit | `neoui-proto` settings registry | `[[settings]]` |
| file-type handlers with "Always" | files FA8: `neoui_proto::open::HANDLERS`, the `open.always` setting | `[[handles]] types`, `page`, `priority` |
| minimum protocol, platform release | none | `[requires] protocol`, `platform` |
| the binary ABI | none (one user-side ABI today) | `[package] abi` (NS15) |

### manifest.toml

TOML, UTF-8, with `manifest.toml` as the zip's first entry. Unknown keys and sections are kept and ignored, so the
format can grow. NEOINST refuses a manifest whose `format` it doesn't know.

```toml
format = 1

[package]
key           = "tasks"          # neoui app key, ≤16 B
uid           = 0xE1000014       # package UID
abi           = "e32-aarch32"    # e32-aarch32 | elf64 (after kernel NEK5); one per package (NS15)
vendor        = "Hayk Studio"
version       = "1.4.0"          # major.minor.build
code          = 14               # monotonic; updates compare this
created       = 2026-11-18T09:12:00Z
install       = "upgrade"        # new | upgrade | patch | partial
shutdown_apps = true

[text.en]
name    = "Tasks"
caption = "Tasks"
group   = "Apps"                 # Apps | Games
summary = "To-dos with reminders and a home widget"
[text.hy]
name    = "Առաջադրանքներ"

[requires]
protocol = "1.N"                 # the version that ships REGISTER (protocol.md)
platform = ">=0.9"
devices  = ["bonito", "sargo"]   # empty = all
packages = [{ uid = 0xE1000002, version = ">=1.0" }]

[[exe]]
file  = "sys/bin/TASKS.EXE"
uid3  = 0xE1000014
sid   = 0xE1000014               # = uid3 unless set
vid   = 0
caps  = ["ReadUserData", "NetworkServices", "Location"]
stack = "128K"
heap  = "1M"

[app]
exe        = "TASKS.EXE"
launcher   = false
resident   = false
hidden     = false
background = false
icon       = "icon.svg"          # or a 192 px PNG
entry_icon = "icon-128.png"      # optional
pages = [
  { name = "list",     page = 0, uri = "tasks:/list" },
  { name = "edit",     page = 1, uri = "tasks:/edit?id=" },
  { name = "settings", page = 2, uri = "tasks:/settings" },
]

[[handles]]
types    = ["text/calendar", ".ics"]
page     = "tasks:/import?path="
priority = "normal"              # high | normal | low | last

[[settings]]
key     = "tasks.sort"
type    = "u8"
default = 0

[[file]]
src    = "sys/bin/TASKS.EXE"
target = "!:\\sys\\bin\\TASKS.EXE"
sha256 = "9b1e…44d0"

[[file]]
src     = "private/readme.txt"
target  = "!:\\private\\e1000014\\readme.txt"
op      = "text"                 # install | run | text | null
options = ["continue"]           # run: install, remove, wait · text: continue, skip, abort, exit
sha256  = "51c0…7a2e"

[properties]
1 = 3
```

**The rules NEOINST enforces:**
- `abi` must be one the phone runs (NS15).
- Files may only target `\sys\bin\` (names from `[[exe]]`), `\resource\apps\<key>\` and `\private\<sid>\` of the
  package's own EXEs.
- `\sys\bin` names must be unique on the phone unless this package owns them (an upgrade).
- `caps` must equal the E32 header's capabilities and fit NS07.
- `key` and `uid` must be unused, or belong to the same vendor key (an upgrade).

### Packing and signing

| # | Zip entry | Rule |
|---|---|---|
| 1 | `manifest.toml` | stored, never compressed; read before anything else |
| 2…n | the files (`sys/`, `private/`, `resource/`, icons) | stored or deflate (miniz_oxide on the phone) |
| n+1 | `META/SIGNATURE` | 96 bytes: the developer's Ed25519 public key, then its signature over `"neostore-npk-v1" 0x00 ‖ sha256(manifest.toml) ‖` for every other entry except `META/*`, sorted by name bytes, `name ‖ 0x00 ‖ sha256` (raw 32-byte digests). No other `META/` entry is allowed. |

The store's approval is not in the zip: it is the detached record of NS16, served with the release. The server
already checks this layout ([server README](https://github.com/NeoSymbian/store/blob/main/server/README.md#neosymbian-packages-npk));
`crates/npk` builds the same signed bytes.

- **`npk-pack`** (host, `crates/npk`) builds a package from a staticlib build. It takes an `exes.txt` line plus a
  `manifest.toml` and fills in sha256, stack, heap and caps.
- **`build/emitter/build_rust_exe.py`** gains `caps=` and `vid=` on `exes.txt` lines (today it can set neither) and an
  `npk=` output, so the same build makes the ROM image and a store package.
- **Developer keys** are registered in the console (`/console/keys`), where a developer also reserves a block of 256
  UIDs from 0xE1000000. An upload is accepted only when its signer is one of the uploader's active keys and the
  package UID and every UID3 and SID are in the uploader's blocks. The store's key pair lives on the server. The phone has the public key built in, with a second slot for rotation.

## How it works

### The server

**Storage design (NS02):**
- **Postgres** holds the rows; the schema is on [`spec-api`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-b65de07881be). The tables:
  - `developers`;
  - `apps` (slug, key, uid, platform `neo | s60`, kind `app | game`, category, licence, source, icon, banner, status,
    rating sum and count);
  - `app_texts` (per language);
  - `releases` (version, code, format `npk | sis | sisx`, abi (NS15), blob, size, the whole extracted manifest as `jsonb`, caps,
    notes, status `draft | pending | approved | rejected`, reviewer, note, licence proof);
  - `blobs`, `screenshots`, `categories`, `collections`, `devices`, `ratings`, `downloads`, `audit_log`.
- **MinIO** holds packages, icons, banners and screenshots in one bucket, keyed by sha256.
- **Migrations** are numbered `.sql` files embedded in the binary, applied by `neostore migrate`.

**The phone API** (JSON; plain HTTP under NS11 until ST7, then HTTPS only, NS14). The table includes later phases. The
[server README](https://github.com/NeoSymbian/store/blob/main/server/README.md#phone-api) documents every route, the
signed message formats for ratings and reports, and the rate limits.

| Method | Path | What |
|---|---|---|
| GET | `/v1/index?abi=&device=` | Every listed app, light, with the newest release this ABI (NS15) and device can run: id, key, name, kind, platform, icon, rating, latest version + code, size, sha256. It has an ETag, and the `X-Neo-Sig` header carries the store key's signature over the body. |
| GET | `/v1/apps/{id}` | Texts, screenshots, banner, releases, capabilities, rating histogram, top reviews |
| GET | `/v1/apps/{id}/reviews?sort=&cursor=` | Reviews, paged |
| POST | `/v1/apps/{id}/rating` | `{stars, text, version, ts, pubkey, sig}`, signed by the device key over `"neostore-rating-v1" 0x00 app 0x00 stars 0x00 version 0x00 ts 0x00 text`. One per device: a newer `ts` replaces it, an older one is a replay. Rate-limited per key and per IP. |
| POST | `/v1/apps/{id}/reviews/{key}/report` | A device-signed report on a review; the admin's queue lists it. |
| GET | `/v1/featured`, `/v1/categories`, `/v1/search?q=` | Banners and rows, the vocabulary, search (Postgres full text) |
| POST | `/v1/updates` | Body: `abi`, `device` and the installed `(uid, code)` pairs. Returns the newest approved release with a greater code for each. |
| GET | `/healthz` | Database reachable: the readiness probe. |
| GET | `/dl/{sha256}` | The package, proxied from MinIO, with Range |
| GET | `/img/{sha256}?w=&fmt=png\|argb` | Images pre-sized for the phone. `argb` is raw pixels, so the phone needs no PNG or JPEG decoder for icons. HTTPS-only on Atlas. |

**The web console** (NS04, NS10) uses `html/template`, a GitHub OAuth session cookie and CSRF tokens on every
form. The design includes the pages below.
- **Sign in:** [`web-signin`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-fa9c40f7be3a).
- **My apps:** [`web-dev-apps`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-d86869e10001).
- **The listing editor:** title, short and full description, category, kind, licence, source, the icon (512 px),
  a 1080×480 banner, 2–8 screenshots. [`web-dev-listing`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-95477f374bcd).
- **New release:** an `.npk` or `.sis`/`.sisx` upload. The server reads the manifest or the SIS controller,
  checks the developer signature and flags new capabilities. [`web-dev-release`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-c1db1c79ae63).
- **Admin, the review queue:** releases and reported reviews. [`web-admin-queue`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-e577a9a701a0).
- **Admin, a review:** the extracted metadata (for SIS also the supported languages and the installed files), the
  capability diff, the licence proof (NS12), and Approve, Ask for changes or Reject with a note. [`web-admin-review`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-e483852bb49a).
- **Reviews:** the ratings on the developer's own apps, read-only (moderation is the admin's), 50 a page.
  [`web-reviews`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-store-web-reviews).
- **Signing keys:** the developer's UID block and Ed25519 keys. [`web-keys`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-store-web-keys).
- **Admin, Developers:** console accounts with apps, active keys, UID range and last activity. The admin can revoke
  a key or suspend an account with a note: the developer is signed out and can't sign in, their pending submissions
  go back to them with the note, and their listed apps stay listed. The owner grants or revokes admin rights here.
  [`web-developers`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-store-web-developers).

The console follows these boards since 2026-12-16 (store `web-v2`): the 60 px top bar, the sidebar (My apps, New
release, Reviews, Signing keys; Review queue and Developers for the admin), tables and chips, and self-hosted Inter.
The public website uses the same look. **Installs** on My apps counts download starts per package: a `/dl` answer
of 200, or a 206 whose range starts at byte 0. It is not a count of devices or of completed installs.

**Admins.** The owner (`STORE_GITHUB_OWNER_ID`) is always an admin and is the only one who grants or revokes admin
rights. A granted admin reviews, approves and signs, moderates reviews and suspends developers, but can't suspend the
owner or another admin, revoke their keys, or approve their own submission: another admin must. Every change is
audited (`grant-admin`, `revoke-admin`).

A `store-test` listing (a header-only `.npk` fixture) has been in the index since 2026-12-16. It is the prod check of
the `.npk` upload, review and signing path, and must be delisted before NEOSTORE (ST7) ships.

Approve signs the detached approval record (NS16) with the system capabilities the reviewer ticked (NS07) and
republishes the signed index. Listing changes go through the same queue.

ST2 also adds an HTTPS website at `/` for catalogue browsing, search and filters, with public details under
`/apps/{slug}`. It uses the published catalogue and existing `/dl/` routes. Any GitHub account can submit a
private draft under `/console/`. The owner reviews each listing and release before publication. For SIS, review
shows requested capability changes and keeps signed system grants empty.

**Production deployment.** `prod-nsstore-api` runs in the `prod-nsstore` namespace on Atlas k3s. It uses a dedicated
database and private bucket on the existing `prod-infra` PostgreSQL and MinIO services. Production omits Redis.
The Cloudflare tunnel routes `store.neosymbian.org` to Atlas loopback `127.0.0.1:8195`. Both HTTP and HTTPS serve
`/v1/` and `/dl/`. Artwork under `/img/` uses HTTPS.

The initial rollout was a direct k3s deployment. GitHub Actions runs the server checks. Automated deployment and
confirmation of `nsstore` database backup coverage remain open.

### The phone

**Processes:**

| Process | UID | Role |
|---|---|---|
| `NEOSTORE.EXE` | 0xE0009001 | The UI: catalogue, app pages, consent, ratings. It holds no system capability. Network goes through STOREGET. |
| `STOREGET.EXE` | 0xE0009004 | A `std` server (NS14): HTTPS GETs into memory (index, app JSON, images) and downloads into `C:\private\e0009004\dl\` with Range resume and progress. Only NetworkServices. |
| `NEOINST.EXE` | 0xE0009002 | A resident installer server in the ROM, with TCB and AllFiles. The only writer of `\sys\bin`, `\resource` and the package registry. |
| `SISREG.EXE` | 0xE0009003 | Serves `RSisRegistrySession` for old apps that query installed packages, behind the 2010 `sisregistryclient.dll` (ST9). |
| `SYSSTART.EXE` | 0xE0002001 | neoui: the app registry, the Apps grid, OPEN (ST4). |
| `LEGACY.EXE` | 0xE0002006 | The old apps' runtime (the guest desktop). |
| `CLASSIC.EXE` | 0xE0002008 | Classic apps, the old apps' list (legacy repo). It refreshes after an AppArc change (ST6). |

**The pipeline** ([`spec-install`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-25c1f1c37a6d)):
1. **Fetch.** NEOSTORE reads `/v1/index` over HTTPS through STOREGET and checks `X-Neo-Sig`. The last good index
   is cached in `C:\private\e0009001\`, so Discover works offline ([`offline`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-a5d6fba0d114)).
2. **Download.** STOREGET writes `/dl/{sha256}` to `C:\private\e0009004\dl\`, with Range resume. Progress shows in the button
   ([`downloading`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-42cb74e6cc31)) and in the shade ([`shade`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-26e1d76ed174)).
3. **Verify.** NEOINST `VERIFY`:
   - the sha256 matches the index;
   - the store's detached approval record and, for `.npk`, `META/SIGNATURE` are valid;
   - the key and UID belong to this vendor;
   - `[requires]` is met.
4. **Consent** (NS25: only the capabilities asked for; no sheet for none or only NetworkServices and
   LocalServices; the drive is NeoStore's pick, never asked). The capability sheet ([`consent`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-118ab796bc7a), NS07). For a SIS, also its language and
   option choices and its FileText dialogs ([`sis-options`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-04c8824816e0)).
5. **Copy.** NEOINST `INSTALL` writes to a temporary name, then renames. On any error it rolls back, and nothing is
   left half-installed ([`install-error`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-beaa08ab6295)). For E: it also writes `\sys\hash\` entries, as SWI did.
6. **Register.**
   - `.npk`: NEOINST sends `REGISTER` to SYSSTART, and the app joins the grid, OPEN and `connect`.
   - SIS: the `_reg.rsc` goes into AppArc's import folder, and Classic apps refreshes its list.
7. **Record.** One file per package in `C:\private\e0009002\packages\`: uid, key, vendor, version, code, source
   (store or side-load), the granted caps, and every file with its sha256. FileRun-on-uninstall and FileNull entries
   are recorded for uninstall.
8. **Done.** A toast and a shade entry with Open ([`installed`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-338d889e6ca1)). Uninstall replays the record in reverse,
   runs the RR and FN actions and sends `UNREGISTER` ([`uninstall`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-5c5159a21e52)).

**inst-ipc 1.0** (NEOSTORE, Files and Settings → NEOINST):

| Op | Arguments | Returns |
|---|---|---|
| `VERIFY` | path | manifest summary, caps, signer, problems |
| `INSTALL` | path, drive, granted caps, SIS options | job id (async) |
| `WATCH` | job id | progress %, phase, error (async) |
| `UNINSTALL` | package uid | job id |
| `LIST` | — | installed packages: uid, key, version, code, drive, size, source |

**ST7 contracts** (NS17, 2026-12-16):
- **Opening NEOSTORE.** neoui-proto `open::store`: `KEY` `store`; page `INSTALL` = 1 with the package's path as the
  `OPEN` arg (`by_path`; NEOINST reads it with AllFiles); page `APP` = 2 with the store id (`neodebug`); page `LIBRARY` = 3. The handler
  table maps `sis`, `sisx` and `npk` to `INSTALL`; Files' package viewer opens it from its Install button.
- **The store approval reaches NEOINST by the package's sha256.** NEOSTORE writes the release's `approval` object from
  `/v1/apps/{id}` exactly as received (`{"payload":"<base64>","signature":"<base64>"}`) to
  `C:\private\e0009001\approvals\<sha256 hex>.json`. NEOINST (AllFiles) hashes the package, looks there and checks the
  record with `verify_approval` (store key, the package's UID and sha256). `INSTALL` without `ALLOW_SIDELOAD` needs a
  valid record (else `KErrPermissionDenied`, -46); with `ALLOW_SIDELOAD`, a valid record still makes it a store install.
  The package record keeps a copy (NS16), so a later side-load of the same bytes from Files finds it. VERIFY reports
  `signer=store` or `signer=sideload`, `sha256=…`, one `text=` line per FileText note (newlines as `\n`) and
  `languages=` (the package's language codes, comma-separated).
- **INSTALL's language:** flags bits 8–15 = the chosen language's index in VERIFY's `languages=` plus 1 (0 = the
  phone's language, as today).
- **NEOSTORE's pages:** `APP`'s arg is a store id (`neodebug`) or `uid:<8 hex>` (Settings → Apps → Open in NeoStore);
  page `LIBRARY` = 3 is Installed apps.
- **STOREGET** (`storeget-ipc`, store `crates/`): server `NeoStoreGet`, version 1.1 (1.1 adds `POST` and the
  `date` header line, ST8), only NEOSTORE's SID, only `https://store.neosymbian.org/` URLs.

  | Op | Arguments | Returns |
  |---|---|---|
  | `GET` 1 | 0 URL; 1 out body (desc8); 2 out headers (desc8: `x-neo-sig`, `etag`, `date` as `name: value` lines) | the body length, or `KErrOverflow` (-9) with the length needed in slot 2's first line `need: N` (the body is kept, so the retry costs no traffic); HTTP errors as `-1000 - status` |
  | `DOWNLOAD` 2 | 0 URL (`/dl/{sha256}`); 1 sha256 (hex) | a job id; the file goes to `C:\private\e0009004\dl\<sha256>.part`, resumed with Range, renamed to `<sha256>.pkg` once its sha256 matches (`storeget-ipc`) |
  | `WATCH` 3 | 0 job id; 1 out (desc8): `done=… total=… path=…` | completes on the next change: 0, or the job's error |
  | `CANCEL` 4 | 0 job id | 0 |
  | `POST` 5 | 0 URL, only `…/v1/apps/<id>/rating` (`allowed_post`); 1 the JSON body (desc8, at most 8 KiB) | 0 for a 2xx reply, else `-1000 - status` or a network error; no redirects |
- **SISREG** (ST9, NS21): `!SisRegistryServer` 1.0.0 behind the 2010 `sisregistryclient.dll`, which build compiles
  from the appinstall fork's `.mmp` (`SYMBIAN_UNIVERSAL_INSTALL_FRAMEWORK` numbering); the fork's client starts
  `SISREG.EXE` on demand. It answers from NEOINST's SIS package records:
  - session: 23 `IsSidPresent`, 24 `SidToFileName`, 33 `InstalledUids`, 34 `InstalledPackages`, 35 `SidToPackage`,
    36 `IsInstalled`, 257 `RemovablePackages`; 0/1/2 open an entry by UID, package or names (the subsession handle
    goes to the client's slot 3);
  - entry: 3 close, 5 `Version`, 6 `Language` (English), 7/8 vendor names, 9 `PackageName`, 10 `IsInRom` (no), 12
    `Property` (`KErrNotFound`), 13 `SelectedDrive`, 14 `InstalledDrives`, 41 `Uid`, 43 `IsPresent` (every file
    exists), 44 `IsAugmentation` (no), 45 `Sids`, 46 `Files` (count, then pages), 48/53 augmentations (none), 50
    `PreInstalled` (no), 51 `Size`, 52 `Package`, 54 `Removable`;
  - a reply that doesn't fit the client's buffer gets the needed size as `TPckg<TInt>` and `KErrOverflow`; the client
    retries. Lists are estor streams (`inst-core` `swreg`: int32 counts, `TCardinality` + SCSU descriptors).
  - anything else is `KErrNotSupported`, an unknown entry handle `KErrBadHandle`.
- **The SID checker:** SWI's `swisidchecker` (ECOM interface 0x20007D8C, implementation 0x10281FBD) is built from
  its 2010 `.mmp`; without a checker AppArc skips every app registered on E:. STOREGET keeps a copy of
  `storeget-ipc` (the store repo is private, browser is public).

**The app registry in neoui** (`REGISTER`/`UNREGISTER`, reserved in [protocol.md](../neoui-shell/protocol.md#opcodes-app--shell)):
- `REGISTER {key, exe, uid, caption per language, icon, pages, launcher, resident, hidden, handles}` and
  `UNREGISTER {key}`. Only NEOINST's SID is accepted.
- The registry persists in `C:\private\e0002001\apps\` and is read at boot.
- `APPS`, the names in `shell.slint` and the tiles in `home.slint`/`menu.slint` become the ROM's built-in entries in
  the same registry.
- The Apps grid becomes a model and no longer a fixed Slint list.
- OPEN and `connect` accept registered keys.
- The download entry uses `Notification`'s optional `progress` (0–100), built for Files FA2.

**The device key (NS03):**
- An Ed25519 key in `C:\private\e0009001\device.key`, made on first run.
- Reviews show the first four hex digits of the public key ("Device 9C41").
- Settings can reset it: the old ratings stay but can no longer be edited ([`settings`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2d739b3f8410)).

**Security:** the index signature, the package sha256 and the package signatures protect integrity on their own.
HTTPS (NS14) adds privacy: the network no longer sees which apps a phone browses. Until WB6's certificate store is
shared, STOREGET trusts bundled web roots (ST11 switches it over).

### The screens

From the canvas (the full table is on [`spec-map`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-0e862b7a5e00)):
- **Discover:** a featured banner carousel, then rows "New for NeoSymbian", "Classic S60 apps" and "Top rated".
  [`discover`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2ab0bd3ae9ca), [`discover-loading`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-13ef84fd3759), [`offline`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-a5d6fba0d114).
- **Apps and Games:** category chips, sorted lists with stars and size, a filter sheet (platform, rating).
  [`apps`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-9ef244c7a60f), [`games`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-0bcd1b1850a5), [`category`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-01578e09938b), [`filter`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-7fd89bd4aee9).
- **Search:** recent queries and categories, then results with platform chips. [`search`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-74430da5a9a5),
  [`search-results`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-797df93ddbdc).
- **The app page:** icon, name, developer, platform badge; then rating, size, version and category; then Install,
  screenshots, the description, and ratings with a histogram.
  - Classic apps add a "Runs in Old apps" card with licence and signer.
  - Installed apps show Open, Uninstall and Update.
  - [`app`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2f38a283d1c7), [`app-classic`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-05c811454b3c), [`app-installed`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-1c61fbcaae8c), [`screens`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-6ee5ca7d347d), [`about`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-eedbe11abe2c).
- **Install:** [`consent`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-118ab796bc7a), [`downloading`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-42cb74e6cc31), [`installing`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-8b4a1a4915c5), [`installed`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-338d889e6ca1),
  [`install-error`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-beaa08ab6295), [`sis-options`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-04c8824816e0), [`shade`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-26e1d76ed174).
- **Updates:** the count badge on the tab, Update all, then the installed list. [`updates`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-cde1c41781a7),
  [`updates-empty`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-78a528d3f9f8), [`library`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-413d62f4389a), [`uninstall`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-5c5159a21e52).
- **Ratings:** [`rate`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-614f282e5550), [`reviews`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-b8a64fe52686), [`review-mine`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-f215389ade3e).
- **Menu and settings:** auto-update on Wi-Fi, mobile data, show Classic apps (no install drive since NS25), server, device key.
  [`menu`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2b5f6bf2f828), [`settings`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2d739b3f8410).
- **Side-load:** an `.npk` opened in Files. It shows a "Not from NeoStore" warning and gets user capabilities only.
  [`sideload`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-808545ab7c45).
- **Buttons mode:** [`b-discover`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-8c686ed8651c), [`b-app`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-44be6aa1cef6).

## Platform gaps

| Need | Today | Needs | Where | Phase |
|---|---|---|---|---|
| Proof that PlatSec guards `C:\sys\bin`, `\private` and capabilities at load | enforced by the forced flags (read from the source, not tested) | a cap-less `drive=c` test EXE; Diagnostics on (`iKernelConfigFlags` bit 2 in the boot ROM header, `kernel/eka/kernel/arm64/a64boot.cpp`) to log every refusal | kernel, build | ST0 |
| An HTTP(S) client | hand-written GETs (`no_std`); `NEOGET.EXE` (`std`, HTTP) | STOREGET: NEOGET's code + rustls, Range, redirects to the same host, an IPC front for NEOSTORE (NS14) | store, browser | ST0, ST7 |
| A certificate store | none outside the browser | bundled web roots in STOREGET; the browser's WB6 store later | store, browser | ST7, ST11 |
| Capabilities on built EXEs | `exes.txt` sets none | `caps=`, `vid=` in `build_rust_exe.py` | build | ST3 |
| Apps the shell doesn't know at build time | fixed `APPS`/grid, `connect` only for its own launches | the registry, `REGISTER` ([protocol.md](../neoui-shell/protocol.md#opcodes-app--shell)) | neoui | ST4 |
| A trusted writer of `\sys\bin` | none | NEOINST in the ROM with TCB | store, build | ST6 |
| Install SIS on the phone | build time only | `crates/sis` in NEOINST | store, legacy | ST6 |
| Classic apps list updates live | refreshed when it starts | watch AppArc's change notification, or refresh on a NEOINST event | legacy | ST6 |
| Progress in the shade | done: `Notification.progress` (Files FA2) | — | neoui | ST5 |
| `RSisRegistrySession` for old apps | done (ST9): the 2010 client DLL + SISREG's read set | — | store, build | ST9 |
| Open `.npk`/`.sis` from Files | the Package board only | `store:/install?path=` | files, store | ST10 |

## Phases

Each phase ends with host tests, and for the phone, the QEMU `virt` CI (neoui's `virt-taps` workflow) and the Pixel.

NeoSymbian's own apps as store packages (NS18, ST12–ST16) are in [store-system-apps.md](store-system-apps.md).
The classic S60 catalogue, reports and compatibility grades (NS22–NS24, ST20–ST22) are in
[store-classic.md](store-classic.md).

| Phase | Work | Repos | Gate | Boards |
|---|---|---|---|---|
| **ST0** spikes | PlatSec Diagnostics on (`a64boot.cpp`, a `PLATSEC_DIAG` build switch) and the refusals logged on QEMU `virt` and the Pixel; a cap-less `drive=c` test EXE tries to write `C:\sys\bin`, write another SID's `\private` and load a DLL with more capabilities; NEOGET with rustls fetches `https://store.neosymbian.org/v1/index` and checks `X-Neo-Sig` (the STOREGET seed); the SIS enums, option bits and reg-rsc fields checked against mw.appinstall and AppArc. (The `neosymbian.org` zone is done: ST1 is live there.) | kernel, build, browser, docs | the test EXE is refused each time with a diagnostic line; the index arrives over HTTPS on the phone; the answers are written into this doc | — |
| **ST1** the server | Repo, schema and migrations, MinIO blobs, `/v1/index` (signed), `/v1/apps`, `/dl`, `/img`, `neostore admin import` (adds an app from a `.sis` with its texts and images); deploy on atlas k3s (`prod-nsstore`) at `store.neosymbian.org` | store | `go test` green against testcontainers; the index of 3 imported classic apps verifies with the store key | [`spec-api`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-b65de07881be) |
| **ST2** the website and console | Public catalogue and downloads. GitHub OAuth, listing edits, SIS uploads, review and signed approvals, audit log. `.npk` follows ST3 and ratings moderation follows ST8. | store | Local developer submits a fixture, owner approves, signed index changes. Verify CSRF, roles and resumed bytes. On Atlas, verify real OAuth roles, public web pages and the existing signed catalogue and NeoDebug download. | [`web-signin`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-fa9c40f7be3a), [`web-dev-apps`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-d86869e10001), [`web-dev-listing`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-95477f374bcd), [`web-dev-release`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-c1db1c79ae63), [`web-admin-queue`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-e577a9a701a0), [`web-admin-review`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-e483852bb49a) |
| **ST3** `.npk` | `crates/npk` (manifest with `abi`, zip, signatures) + fuzzing; `npk-pack`; `caps=`/`vid=`/`npk=` in build; `.npk` uploads and countersigning on the server | store, build | NEOKIT packed as `.npk` round-trips; a tampered file or manifest is refused; a foreign `abi` is refused | [`spec-npk`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-9abf29cffae0) |
| **ST4** the app registry | `REGISTER`/`UNREGISTER` (reserved in protocol.md); the registry file; the built-in apps moved into it; the grid as a model; OPEN and `connect` for registered keys | neoui | a registered test EXE on C: shows on the grid, opens a page and connects; the ROM apps are unchanged | — |
| **ST5** NEOINST for `.npk` | the `.npk` reader on ST6's core: the approval record + `META/SIGNATURE`, `[requires]`, NS07 consent, `REGISTER`/`UNREGISTER` to SYSSTART | store, neoui | install, upgrade, uninstall of a test `.npk` on the Pixel; the app joins the grid and OPEN; power cut mid-install leaves the old version | [`consent`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-118ab796bc7a), [`installing`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-8b4a1a4915c5), [`installed`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-338d889e6ca1), [`install-error`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-beaa08ab6295), [`uninstall`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-5c5159a21e52), [`shade`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-26e1d76ed174) |
| **ST6** NEOINST + SIS on the phone (first, NS13) | NEOINST's core: inst-ipc 1.0, temp-then-rename copy with rollback, the package record, uninstall; `crates/sis` (a port of `sis.py`, then conditions, embedded, SA/SP/PU, FR/FT/FN, `\sys\hash`); the store's detached SIS record checked; AppArc registration; Classic apps refreshes live; a small fshell client (`INSTCLI.EXE`) until ST7/ST10 bring the screens. Replaces legacy L4's SWI port | store, legacy, build | X-plore, Frozen Bubble and NeoDebug installed at runtime from C: and E: match the ROM-built ones and run; upgrade works; uninstall leaves no files; a power cut mid-install leaves the old state; a cap-less EXE still can't write `\sys\bin` or another app's `\private` | [`app-classic`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-05c811454b3c), [`sis-options`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-04c8824816e0) |
| **ST7** NEOSTORE v1 | STOREGET (HTTPS, NS14), the index cache, the four tabs, search, app page, screenshots, download with resume, updates and Update all, installed apps, settings; since NS17 also every install sheet (store and Files), Install from file, the approval sidecar and SISREG's `IsSidPresent`/`SidToFileName` | store, browser, build | every phone board matches its host snapshot; a 200-app index scrolls smoothly; Discover works offline; NeoDebug installs from the store with its approval; an `.sisx` from Files installs to E: and shows in Classic apps | [`discover`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2ab0bd3ae9ca), [`apps`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-9ef244c7a60f), [`games`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-0bcd1b1850a5), [`category`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-01578e09938b), [`filter`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-7fd89bd4aee9), [`search`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-74430da5a9a5), [`search-results`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-797df93ddbdc), [`app`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2f38a283d1c7), [`app-installed`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-1c61fbcaae8c), [`screens`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-6ee5ca7d347d), [`about`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-eedbe11abe2c), [`downloading`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-42cb74e6cc31), [`updates`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-cde1c41781a7), [`updates-empty`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-78a528d3f9f8), [`library`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-413d62f4389a), [`menu`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2b5f6bf2f828), [`settings`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-2d739b3f8410), [`offline`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-a5d6fba0d114), [`discover-loading`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-13ef84fd3759), [`b-discover`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-8c686ed8651c), [`b-app`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-44be6aa1cef6), [`sideload-sis`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-store-sideload-sis), [`sideload-instore`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-store-sideload-instore) |
| **ST8** ratings | The device key, signed ratings, reviews list and sort, my review, server rate limits and hiding | store | one rating per device enforced; a forged signature is refused | [`rate`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-614f282e5550), [`reviews`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-b8a64fe52686), [`review-mine`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-f215389ade3e) |
| **ST9** SisRegistry compat | SISREG with the 2010 `sisregistryclient.dll`: installed packages, versions, files | store, build | an old app that queries the registry sees the packages installed in ST6 | — |
| **ST10** links | Files opens `.npk`/`.sis` in NEOSTORE's `INSTALL` page (`open::store`, NS17; Files' Install button on its package viewer); Settings → Apps uninstalls and shows granted caps | files, neoui, store | a side-loaded `.npk` from E: installs with user caps only | [`sideload`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-808545ab7c45) |
| **ST11** shared certificates | STOREGET moves from bundled web roots to the browser's WB6 certificate store (HTTPS itself ships in ST7, NS14) | store, browser | a root removed from the phone's store breaks the store's connection | — |

**Order** (NS13, 2026-12-16):
- ST0 first.
- ST1 → ST2 is the server line. ST2's SIS console can start against the live server implementation while the other
  classic releases are deferred. `.npk` verification and countersigning need ST3.
- ST6 (NEOINST + SIS) comes right after ST0: the installer core with real packages.
- ST3 → ST4 → ST5 is the `.npk` line; ST5 builds on ST6's core.
- ST7 needs ST1 and ST6 (classic apps first; `.npk` apps once ST5 lands). ST8 needs ST7. ST9, ST10 and ST11 come
  last.
- The prototype ([`prototype`](https://claude.ai/artifact/RsLEm6u3dCW6Q88R7LkhtZ#artboard-4bcd5e160a59)) walks Discover → app → consent → download → installed → rate, and the
  Updates tab.

## Status

The design (39 screen and web boards, the prototype, 5 spec sheets) is done, on the canvas. The N8 NeoStore
(`store.notallow.cc`) runs separately (NS01).

- **Shipped.** The Go API, PostgreSQL migrations, MinIO storage and operator SIS import are running on Atlas.
  Formatting, vet, build and PostgreSQL/MinIO integration tests passed on `eb4f144`.
  [Store CI run](https://github.com/NeoSymbian/store/actions/runs/46437480834)
- **Verified release.** NeoDebug 0.1.1 is listed. The public index signature and detached SIS approval verified
  against the Store public key. Two HTTP `206` responses using `If-Range` reassembled to the original SIS
  SHA-256 `d5a90db4801600b6f8073cb396620b4d198d13453948be6de500c49afbc40643`.
  [Public index](https://store.neosymbian.org/v1/index) · [NeoDebug listing](https://store.neosymbian.org/v1/apps/neodebug)
- **Deferred classic releases.** ST1 remains active at one of three. NeoTube 0.4.0 needs service configuration
  clearance and provenance for one historical NeoKit input. NeoMusic 0.4.5 needs OAuth client reuse authorization
  and provenance for four historical NeoKit inputs. The original binaries remain unpublished. When this work
  resumes, record clearance for each exact binary, then verify its public signature, approval and resumed download.
- **ST2, 2026-12-01.** The public catalogue and GitHub publishing console passed local fixture tests with
  PostgreSQL and MinIO. The owner approval published the signed index and detached SIS record, and the resumed
  download matched the fixture bytes. Atlas runs `nsstore-api:st2-71f44cf` with the public website enabled.
  Public browsing, filtered search, the NeoDebug detail page, signatures and download resume verified on Atlas.
  The publishing console went live on 2026-12-16 (see below).
  [Public catalogue](https://store.neosymbian.org/) · [Store implementation](https://github.com/NeoSymbian/store/pull/1)
- **Server for ST3 and ST8, 2026-12-16.** Atlas runs `nsstore-api:st8-4f97117`
  ([store#3](https://github.com/NeoSymbian/store/pull/3)); migrations 005 and 006 applied. Signed `.npk` releases
  through the console (developer keys, UID blocks, system caps ticked at review and signed in the detached record),
  `?abi=&device=` on the index, `POST /v1/updates`, signed ratings and reports, `/healthz`. Verified live: the index
  signature, the NeoDebug approval and a resumed download, updates for NeoDebug's UID, an empty `elf64` index, a forged
  rating refused. The console is on: the owner signs in through GitHub as admin; without the Cloudflare edge header
  `/console` answers 404, also to a direct origin request with a spoofed `X-Forwarded-Proto`. The `.npk` path is tested end to end against PostgreSQL and MinIO, not yet with a real package.
- **Later phases.** The phone app, `npk-pack`, NEOINST for `.npk` and the phone side of ratings are still planned.
  Installing the NeoDebug SIS on-device is part of ST6.

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| ST0 | Spikes: PlatSec proof, HTTPS, SIS enums | done | 2026-12-16 | first (NS13). Done on QEMU `virt`: NEOSECK (e32-rs#23) is refused writing `C:\sys\bin`, another `\private`, reading `\sys\bin` and a WriteDeviceData HAL call (-46 each); `PLATSEC_DIAG=1` (kernel#63, build#87); HTTPS NEOGET (browser#24); the SIS facts above. Pixel (2026-12-16): NEOSECK `5 ok, 0 failed` with a `*PlatSec* ERROR` line per refusal. NEOGET over HTTPS on the Pixel over Wi-Fi (2026-12-16, ST6 run): the signed index in 188 ms, NeoDebug 0.1.1 (1.39 MB) in 0.8 s, its SHA-256 matching the index |
| ST1 | The Go server on Atlas | active | 2026-11-30 | API live. NeoDebug 0.1.1 verified, 1 of 3. NeoTube and NeoMusic deferred. |
| ST2 | Public catalogue and publishing console | done | 2026-12-16 | Public website live on Atlas. Console live since 2026-12-16: GitHub OAuth app "NeoStore console" (NeoSymbian org), Cloudflare edge header on `/console*`, owner signed in as admin. Console and website moved to the `store-web-*` boards (store `web-v2`), with Reviews, Developers (suspend), Installs, admins granted by the owner; `.npk` path checked on prod (`store-test`). Left: a non-owner sign-in check, delisting |
| ST3 | The `.npk` format and `npk-pack` | open | 2026-12-16 | after ST6 (NS13); the manifest names its `abi` (NS15). Server side live (store#3, `st8-4f97117`): reading and verifying `.npk`, developer keys, UID blocks, review with system caps, per-ABI index and `/v1/updates`. Left: `crates/npk` + `npk-pack` in Rust to the same `META/SIGNATURE` format |
| ST4 | The app registry in neoui | open | — | after ST3; opcodes reserved in protocol.md |
| ST5 | NEOINST for `.npk` | open | 2026-12-16 | after ST4, on ST6's installer core |
| ST6 | NEOINST + SIS installs on the phone | active | 2026-12-16 | replaces legacy L4's SWI port. Built: store#2 (NEOINST, INSTCLI, sis, inst-core), neoui#82, legacy#10. QEMU `virt`: X-plore and Frozen Bubble install, reinstall and uninstall, and Classic apps follows. Pixel RAM boot (2026-12-16, `DISK_C=1`): X-plore installs to C:, reinstalls, shows in Classic apps and runs; uninstall removes every file and its tile; Frozen Bubble installs to E: (hash in `C:\sys\hash`, the EXE loads) and uninstalls clean; 9 resets to fastboot during and after an install: always the old state or the whole install, never part of one; the runtime installs match the ROM-built files byte for byte; NEOSECK `5 ok`, no PlatSec refusals of NEOINST, LEGACY or SYSSTART; a side-loaded NeoDebug (SID 0xE0008A67) is refused (-46). (1) E: apps in Classic apps and (2) its refresh while open: fixed with ST7 (SISREG, legacy's 2 s re-read; Pixel 2026-12-16). Left: an upgrade to another version, SP/PU packages, FileRun/FileText (no test packages yet) |
| ST7 | NEOSTORE v1, the phone app, HTTPS via STOREGET | done | 2026-12-16 | NS17 (owner, 2026-12-16): the store app first, every install through it; without ratings (ST8). Built: store#7 (NEOSTORE, store-core, store-ui with 31 board snapshots, SISREG, approvals by sha256), browser#27 (STOREGET), build#91 (sisregistryclient shim, swisidchecker), neoui#85, files#23, legacy#12. Pixel RAM boot (2026-12-16): Discover loads the signed index over HTTPS; NeoDebug installs from the store (download, consent "reviewed by NeoStore", store approval, no -46), shows "Installed on C:" after a reboot and uninstalls from its page; X-plore side-loaded from Files gets the "Not from NeoStore" sheet, installs to E:, shows in Classic apps at once (SISREG + the swisidchecker) and runs; no PlatSec refusals of NEOSTORE, STOREGET, NEOINST or SISREG. Fixed on the way: NEOINST refused STOREGET's `<sha>.pkg` (now SIS by UID1). Left: a download resume after a power cut on the phone (host-tested; 1.4 MB downloads in under a second), "Get it from NeoStore" for a local copy on the phone (host-tested), uninstall stops a running app first, the side-load sheet's signer (fixed text) and capability count differ from Files', NeoDebug's registration keeps it out of Classic apps (hidden?) |
| ST8 | Ratings with the device key | done | 2026-12-16 | NS20 (owner, 2026-12-16): edit only, no reporting yet, no test posts to the live server. Server side live (store#3). Phone side: store#10 (store-core `rating.rs`, the Rate sheet, Ratings and reviews with Newest / Highest / Lowest, Your review, Settings' device key rows, NEOSTORE `rate.rs`), browser#29 (STOREGET 1.1: `POST` for `v1/apps/<id>/rating` only, GET's `date` line). Host: the server's Go handler takes the phone's Rust-signed vector (204, replay 409, changed signature 400). Pixel RAM boot (2026-12-16): the first run writes a 32-byte random `device.key`; Settings' fingerprint matches the public key derived off the phone; reset makes a new one; NeoDebug installed from the store shows Rate this app; the Rate sheet picks stars, counts text and sits above the keyboard; Ratings and reviews switches its three sorts; no PlatSec refusals of NEOSTORE or STOREGET. Fixed on the way: two sort chips lit at once (the kit's Chip flips itself), the keyboard stayed up after Cancel. Left: a post from the phone to the live server (owner: host only), reporting reviews, the moderation UI for ratings |
| ST9 | SisRegistry compatibility | done | 2026-12-16 | NS21 (owner, 2026-12-16): the 2010 client from its sources, fshell `swi` as the old client, the read set. Built: store#12 (SISREG's read set, `inst-core` `swreg`, the SISREGT test), oss.FCL.sf.mw.appinstall#1 (the client starts `SISREG.EXE`), fshell#2 (`swi` lists without SWI's launcher), build#95 (`sisregistryclient` from its `.mmp`: 179 of 216 exports real, the rest install-side stubs; `swi.exe`; USIF shim headers). QEMU `virt`: after NEOINST installs X-plore and Frozen Bubble, `swi list`, `swi list -v`, `swi list -m`, `swi -u` show both (name, vendor, UID), an unknown UID fails with -1; SISREGT 45 ok, 0 failed (UIDs, packages, IsInstalled, the SID queries, entries opened by UID, package and names; Version 1.64.0 and 0.94.0, Language, drives, Size, Sids, all 8 and 26 files, Property, Removable). Pixel RAM boot (2026-12-16, `DISK_C=1`): `swi` lists the two packages already on C:, SISREGT 45 ok, 0 failed, Classic apps shows both and Frozen Bubble runs; no PlatSec refusals. Left: an app on E: through the new client's SID checker on the phone (none was on E:; virt-tested in ST7 with the shim), install and uninstall through `swi` (NEOINST's), a third-party app that reads the registry |
| ST10 | Links from Files and Settings | done | 2026-12-16 | with ST7 (NS17). Pixel (2026-12-16): Files' Install opens NEOSTORE's side-load sheet; Settings → Apps lists the installed packages and uninstalls X-plore (its files and its Classic apps tile go). Left: the "Install apps from files" switch (NS17, later) |
| ST11 | STOREGET on the shared certificate store | open | 2026-12-16 | needs browser WB6's certificates; HTTPS itself ships in ST7 |
| ST23 | Install without questions: NeoStore picks the drive, only real permissions | open | 2026-12-17 | NS25 (owner, 2026-12-17). Found in the ST22 Pixel run: the consent sheet lists all six user capabilities for every package; Sky Force on E: looks for its data on C:; Angry Birds names E: for its reg file |
<!-- /stages -->

## Not doing

- **Paid apps, in-app purchases, DRM.**
- **Java (`.jar`/`.jad`), WRT widgets, Qt `.sis` runtimes** as store items. A Qt or Open C runtime is a dependency
  package, if an app needs one.
- **OCSP and the Symbian Signed trust chain:** the servers are gone and the roots expired. The certificate is shown;
  trust comes from store review.
- **User accounts on the phone** and syncing ratings across devices (NS03).
- **Copying the 2010 SWI or Ovi Store client code:** the 2010 sources (EPL) are reference for formats and behaviour
  only.
