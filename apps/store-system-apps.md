# System apps in NeoStore (NS18, ST12–ST16)

NeoSymbian's own apps (Phone, Files, Browser, Clock…) become NeoStore packages. A freshly flashed phone has them all,
and NeoStore updates them. This page extends [store.md](store.md); the `.npk` format, NEOINST and the server are
described there.

## NS18 (owner, 2026-12-16)

1. **The ROM plus store updates.** The apps stay in the flashed image (`Z:`) as their factory version: a fresh phone
   has them with no network and no first-boot step. The same build makes each one an `.npk` and publishes it. A store
   update installs to `C:` and eclipses the ROM copy; **Remove updates** goes back to the ROM copy. System apps can't be
   uninstalled. (Symbian did this with ROM stub SIS files, Android does it with system apps.)
2. **Scope: the apps and NeoStore itself.**

   | Package key | EXEs | Repo |
   |---|---|---|
   | `phone`, `contacts`, `messages` | NEOPHONE, NEOCONT, NEOMSG | phone |
   | `files` | NEOFILES | files |
   | `browser` | NEOWEB and the `std` helpers it starts | browser |
   | `clock`, `calendar`, `dtsrv` (hidden) | NEOCLOCK, NEOCAL, DTSRV | datetime |
   | `terminal` | NEOTERM | neoterm |
   | `settings`, `kit` | NEOSET, NEOKIT | neoui |
   | `classic` | CLASSIC | legacy |
   | `store` | NEOSTORE, STOREGET | store |

   SYSSTART, the neohw daemons (MODEMD, HWHUB, AUDIOD, WIFID, NEONET, GNSSD) and NEOINST change only with a new OS
   image.
3. **Two channels, Stable and Dev.** Atlas builds publish to Dev. Dev releases signed by the system key are approved at
   once; the owner promotes a release to Stable in the console. NeoStore's **Development updates** switch (off by
   default) opts a phone into Dev.
4. **Published as GPL-3.0 with their source.** The listings link the source at the build's commit. ROM images are still
   not published ([rust-integration.md](../user-side/rust-integration.md#open-items)).

## How it works

**The system developer.** The owner's console account holds a "NeoSymbian system" signing key, and the server reserves
the UID block 0xE0000000–0xE0FFFFFF to it. The apps keep today's UIDs (Phone stays 0xE0005001). Third-party developers
keep getting 0xE1000000–0xE1FFFFFF.

**Versions.** `code` is the app repo's HEAD commit time in UTC as `YYMMDDHHMM`; it only grows along main. A ROM and an
`.npk` built from the same commit have the same code, so no update is offered. `version` is `MAJOR.MINOR` from the
repo's `symbian/npk.toml` plus the repo's commit count as the build number. The store takes only `major.minor.build`,
up to 127.99.32767, so there is no room for a sha. Packages from one repo require each other at the same code
(`[requires] packages`), so **Update all** moves them together.

**Capabilities.** `caps=` in each repo's `exes.txt` is the truth for the ROM copy too. The XIP ROM always kept an EXE's
header capabilities. The ROFS gave every EXE `All`; now it keeps them too (kernel `build-userrom.sh`). The ROM copy and
its update then run with the same rights, and `PLATSEC_DIAG=1` shows any capability that is missing. A package EXE
must name its capabilities: an empty header still means "all" in the ROM.

**The build.** Each app repo has a `symbian/npk.toml`: one table per package key with `version = "MAJOR.MINOR"`,
`name` and, optionally, `caption`, `group`, `protocol`, `hidden` (a service such as DTSRV), `resident` and `requires`
(other keys). Its `exes.txt` lines say `npk=<key>`; the first line of a key is the package's app.
`tools/npk_stamp.py <repo>/symbian/npk.toml >> rust/npk.toml` adds the code and build number when the libraries are
copied into build's `rust/`. `neo rom` then writes `out/npk/` (stubs, images, npk-pack arguments) and puts the stubs in
the ROM. `NPK_KEY=<seed> NPK_PACK=<npk-pack> neo npk` packs them into `.npk` files and checks that npk-pack's stub is
the ROM's.

**The ROM stub.** For each package the build writes `Z:\private\e0009002\rom\<uid>.toml` (NEOINST's private folder):
key, uid, code, the files with their sha256, and the capability ceiling. NEOINST's `LIST` reports it with
`source = rom`, so NeoStore's Updates (installed × index) works unchanged.

**The update rule.** An `.npk` may eclipse a ROM file or use a ROM SID only if:
1. a ROM stub exists for its uid;
2. every file it eclipses is listed in that stub;
3. it carries the store's approval and its developer key is a system key built into NEOINST (`SYSTEM_KEYS`);
4. its code is above the installed one;
5. its capabilities fit the stub's ceiling;
6. it installs to `C:`.

Anything else keeps today's refusal (`Eclipses`, ROM SIDs).

**Which copy runs.** SYSSTART starts apps by bare name (`Process::spawn("NEOFILES.EXE")`). For a bare name, the 2010
loader searches `\sys\bin` on Y: down to A: and then Z: (kernel `sf_lepoc.cpp` `RImageFinder::Search`). A candidate
found later replaces the current one only if its module version is higher (`sf_ldr.cpp` `DetailedCompareVersions`).
So the `C:` update runs as long as its module version is not below the ROM copy's. Our emitter writes the same module
version into every build, so updates win; deleting the `C:` files ("Remove updates") brings back the ROM copy. ST13's
QEMU run still checks this on a device.

**Reconcile at boot.** When the phone is flashed with a newer image, an update on `C:` can be older than the new ROM
copy. Before SYSSTART starts the resident apps, NEOINST deletes every system update whose code is not above its ROM
stub's. Private data stays.

**Running apps.** System packages set `shutdown_apps`: NEOINST asks SYSSTART to close the app, swaps the files and
restarts it if it is resident. NeoStore updates itself by handing the package to NEOINST and exiting; NEOINST relaunches
it.

**Compatibility.** `[requires] protocol` is the neoui protocol the app was built against. NEOINST refuses a package
that needs a newer protocol than SYSSTART speaks, and NeoStore sends `protocol` with `/v1/index` and `/v1/updates` so
the server leaves such releases out.

**The server.**
- `releases.channel` is `stable` or `dev`. `/v1/index`, `/v1/apps/{id}` and `/v1/updates` take `channel=dev` (the
  newest of Dev and Stable) and `protocol`; both are part of the signed index body.
- **Machine upload:** `POST /v1/dev/releases?channel=dev` takes the `.npk` as the body with
  `X-Neo-Upload: <unix ts>.<hex sig>`, signed by the package's `META/SIGNATURE` key over
  `"neostore-upload-v1" 0x00 ‖ sha256(package) ‖ channel ‖ ts`, good for 5 minutes. The key must be an active key of
  the developer that owns the uid. No new secret type.
- Dev releases from the system developer are approved and signed at once (the NS16 record); everyone else's uploads go
  to the review queue. **Promote to Stable** is the owner's, in the console, and lands in the audit log.
- Listings get a `source_url`.
- **Listings of system apps (ST16).** The system developer's first signed upload of a uid in 0xE0000000–0xE0FFFFFF
  creates the listing: id = the package key, name and caption from the package (summary = caption), category `system`
  ("Built-in apps", migration 010), kind from the group, the icon from the package's `[app] icon` (512×512 PNG), the
  licence from `X-Neo-Licence` (`GPL-3.0-only` or `Apache-2.0`) and the source from `X-Neo-Source`
  (`https://github.com/NeoSymbian/<repo>/tree/<40-hex commit>`), which also becomes the release's source. A first
  upload without both headers gets 400; later uploads reuse the listing. Other developers still make their first
  release in the console. Screenshots and longer descriptions are edited in the console.

**The build.**
- `crates/npk` and `npk-pack` (the rest of ST3) build the same `META/SIGNATURE` bytes the server checks.
- `build_rust_exe.py` takes `npk=<key>`: it packs `out/npk/<key>-<code>.npk` from the same E32 image that goes into
  the ROM and writes the ROM stub.
- `neo npk` packs every system app of a build; `NPK_KEY=… neo publish` uploads them to Dev (`POST /v1/dev/releases`, `npk-pack sign-upload`'s header). The system key lives only on
  atlas (`/DATA/dev/build/private/neosys.key`, root, 0600, read-only in build workspaces; public half
  `db29b4a6…0d93` in NEOINST's `SYSTEM_KEYS`, registered on prod with `neostore admin dev-key add` and
  `admin system-uids`).
- `neo apps` (`tools/apps.sh`, in the toolchain image) clones neoui, phone, files, datetime, neoterm, legacy, browser
  and store at `main` (or `<REPO>_REF`), builds them with `cargo arm` (STOREGET with `cargo sym`,
  `tools/apps-std.sh`), and fills `rust/` with the staticlibs, `exes.txt`, `npk.toml` (stamped with `code`, the
  version, `licence` from the SPDX line and `source` = the repo at HEAD) and `icons/<key>.png` (neoui's launcher SVG at
  512×512). `build_rust_exe.py` passes the icon to `npk-pack --icon` and writes `out/npk/<key>.publish` (licence,
  source), which `neo publish` sends as headers. A package of several EXEs names its own in `npk.toml` (`exe =`, the
  package's UID and launcher; `store` = NEOSTORE.EXE, STOREGET.EXE rides along); otherwise it is the first `exes.txt`
  line's. A package's own `licence =` beats its `npk.toml`'s SPDX line, which is the file's (Clock, Calendar and the
  Browser link Slint: GPL-3.0-only, though their `npk.toml` files are Apache-2.0).

**Publishing (by hand, on atlas).** In a `neosymbian` workspace (the toolbox is Alpine: npk-pack is a musl build):
`neo fetch && neo apps && neo rom && NPK_KEY=/DATA/dev/build/private/neosys.key neo npk`, then
`NPK_KEY=… neo publish` prints one line per package (`<key> <the server's answer>`, or `REFUSED`). Builds aren't byte-for-byte
reproducible, so `neo publish` first asks the store for the key's newest code and skips a package whose code it
already has (`<key> unchanged`): only repos that moved get a new release. The releases land on Dev,
approved; the owner promotes them to Stable in the console.

**The phone.** NeoStore's Installed apps and Updates list the system apps with **Update** and **Remove updates**, never
**Uninstall**; Settings → Apps shows the same. NeoStore's settings get **Development updates**.

## Phases

| Phase | Work | Repos | Needs | Test |
|---|---|---|---|---|
| **ST12** system packages | `crates/npk` + `npk-pack`; `npk=` and `caps=` for ROM EXEs in build; ROM stubs; the capability audit of every system app; `neo npk` | store, build, the app repos | ST3's server side | NEOKIT packed and round-tripped; every system app runs on the Pixel with its reviewed caps, no PlatSec refusal |
| **ST13** system updates in NEOINST | the `.npk` reader for system packages (ST5's core without `REGISTER`); the update rule; `SYSTEM_KEYS`; Remove updates; reconcile; `shutdown_apps` through SYSSTART | store, neoui | ST12, ST6 | first, on QEMU `virt`: a `C:\sys\bin\NEOKIT.EXE` eclipses the ROM copy when SYSSTART starts it. Then each rule condition fails alone (host); on the Pixel an update, Remove updates, a power cut mid-update, a newer image |
| **ST14** server channels | migration 009, `channel` and `protocol`, machine upload, the system UID block, auto-approval, Promote to Stable, `source_url` | store | — | `go test` with Testcontainers: wrong key, stale time, foreign uid block, channel filters |
| **ST15** NeoStore system apps | Updates and Installed with Remove updates, Development updates, NeoStore's own update | store, neoui | ST7, ST13 | Files updated from Dev on the Pixel, then removed back to the ROM copy |
| **ST16** the pipeline | `neo publish`; the system key on atlas; every system app on Dev; the first promote to Stable | build, store | ST12, ST14 | a fresh image shows no updates; a new commit of Files appears in Updates on a Dev phone |

Order: ST14 and ST12 in parallel, then ST13, then ST15 (after ST7), ST16 last.

The `store` package (NEOSTORE + STOREGET) needs public source: `NeoSymbian/store` was made public on 2026-12-16
(owner), after a gitleaks scan of its whole history found nothing.

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| ST12 | System packages: npk-pack, ROM stubs, reviewed caps | done | 2026-12-16 | merged: store#5, build#90 (`npk=`, `caps=` for ROM EXEs, ROM stubs, `neo npk`), kernel#65 + build#93 (the ROFS keeps header caps), neoui#83 phone#15 files#22 datetime#4 neoterm#3 browser#26 legacy#11 (reviewed `caps=`, `npk.toml`). `virt-taps` with every app on its reviewed caps and `PLATSEC_DIAG=1`: no refusals |
| ST13 | System updates in NEOINST | active | 2026-12-16 | merged (store#8, neoui#86, protocol 1.25). `virt` (2026-12-16, test key for store + system): LIST shows ROM stubs `source=rom`; VERIFY `kind=npk code=`; a Clock `.npk` installs on C: and the C: copy runs (bare name, the loader's C: before Z:); `instcli remove-update` brings the ROM copy back; reconcile drops an update older than a new ROM's stub at boot; no PlatSec refusals. Pixel (2026-12-16, real keys, RAM boot): the published Clock with the ROM's code is refused ("not newer"); the newer one installs on C: while the shell holds and releases Clock (`app clock held for an update` / `released`); `remove-update` gives back the ROM copy. Left: `[requires] protocol`, a power cut mid-update, a newer image's reconcile on the phone |
| ST14 | Server channels and machine upload | done | 2026-12-16 | merged (store#6, with the console web v2 store#4) and live on atlas (`nsstore-api:main-66d5f74`, after a prod backup): migration 009, `channel=dev` on the index and updates, `POST /v1/dev/releases` (unsigned: 401), Promote to Stable in the console. The system UID block's owner was set in ST16 |
| ST15 | NeoStore lists and updates system apps | open | 2026-12-16 | after ST7 and ST13 |
| ST16 | Build publishes system apps to Dev | done | 2026-12-17 | merged: store#9 (listings from the first signed upload, migration 010, `npk-pack --icon`/`keygen`, NEOSTORE packaged, `SYSTEM_KEYS`), browser#28, build#94 + #96 (`neo apps`, `neo publish` headers and skip), datetime#5, browser#30, store#13; the system key on atlas, registered on prod; `store` repo public; prod `nsstore-api:main-5f69222`. Dev has all 13 packages (approved, icons, licence, source); a second run published only the four that moved. The owner promoted all 13 to Stable (2026-12-17); `/v1/index` lists them. The `store` listing's UID was set to 0xE0009001 (owner-approved row update) and NeoStore 0.1.80 (`exe NEOSTORE.EXE`) republished and promoted; store#17 drops a built-in app's stale draft before a build's upload (prod `nsstore-api:main-23eb0bc`, 2026-12-17). Pixel run: a same-code Clock refused, a newer one installed, `remove-update` back to ROM |
<!-- /stages -->
