<!-- SPDX-License-Identifier: Apache-2.0 -->
# NeoStore: the classic S60 catalogue (NS22–NS24, ST20–ST22)

Part of [Apps](README.md) · Status: open · Updated: 2026-12-16

Old S60 apps reach a NeoSymbian phone the way any app does: from NeoStore. The store publishes unmodified, publicly
shared S60 3rd/5th edition and Symbian^3 packages from archive.org. Each one credits its source and author, and is
graded on the Pixel. Anyone can ask for an app to be removed, and every request is tracked. This builds on
[store.md](store.md): NEOINST, NEOSTORE, SISREG and the channels of [store-system-apps.md](store-system-apps.md).
It also feeds legacy L5's corpus ([legacy.md](../user-side/legacy.md)). It was decided with the owner in the console on
2026-12-16.

NeoSymbian is a non-commercial, community project. Nothing in the store is sold, and no listing makes money.

## Decisions (owner, 2026-12-16)

- **NS22 Public classic packages (replaces NS12).**
  - **What may be published:** an old `.sis`/`.sisx` that is public on archive.org: freeware, open source, free
    editions (such as Nokia's NFC Asphalt) and formerly paid titles. It must be the **original package**: signed by its
    publisher or self-signed by its author, with every file matching its signed hashes.
  - **Never published:** anything patched, cracked, re-signed, repacked or labelled "mod".
  - **The store keeps its own copy** in MinIO, pinned by sha256, like every other release.
  - **Every listing credits its source.** The description ends with "Originally by <author or publisher>, <year>.
    Shared from archive.org/details/<item>, unmodified, non-commercial." The release's `source` is the archive.org
    item and file, its `licence` reads `archive.org public, non-commercial`, and its licence proof records the item
    URL, file name, fetch date, sha256 and the credited author.
  - **Qualifies:** platform S60 3rd edition (0x101F7961), 5th (0x1028315F) or Symbian^3 (0x20022E6D), read from the
    controller. No embedded or required Qt. Open C/P.I.P.S. is fine. Not tied to a dead service (Ovi, Nokia Maps
    online, Skype…). Passes `legacy/tools/sis.py check` and the store's `crates/sis` parse. System capabilities need
    the usual review (NS07).
  - **Out:** S60 1st/2nd edition (EKA1), N-Gage 2.0, J2ME, Python, Flash Lite, WRT.
  - **Dev first:** every classic release goes to the **Dev** channel and moves to Stable only after its Pixel grade
    (NS24).
- **NS23 Reports and removal requests.**
  - Every app page, on the phone and on the website, has **Report**. Its kinds are: rights/removal request, doesn't
    work on my phone, wrong information, harmful.
  - **A report gets a tracker ID** (`NSR-` and six characters) and a **status link** (`/r/<tracker>?t=<token>`).
    The status page shows the state and the message thread, and the requester can reply there.
  - **Email goes both ways.** The requester's email address is optional, except for a rights request, where it is
    required.
    - The store sends the confirmation (with the tracker link) and every admin reply.
    - Replies to those mails come back into the thread.
    - Mail goes through a transactional mail service (Resend or Postmark) from `store@neosymbian.org`.
  - **The console has a Reports queue:** filter by kind and state, reply, set the state
    (`open | waiting | resolved | rejected | hidden`).
  - **Hide:** a rights request can **Hide** the listing (back to `draft`, out of every index within a minute).
    Hide works on any listing from the console. Unhide brings it back.
  - Phone reports are signed with the ratings device key (NS20) and rate-limited. The web form has an anti-bot check.
  - This is the "reporting" that NS20 left out. It covers whole apps; reports on individual reviews keep their
    own endpoint.
- **NS24 Compatibility grades.**
  - Each classic release carries a grade from its Pixel run, with notes and the build it was tested on:
    - **A** Works well;
    - **B** Works with issues (listed on the app page);
    - **C** Starts, unusable;
    - **D** Fails at start (with the failing DLL or ordinal);
    - `untested`.
  - **Stable shows A and B**, with a badge. C, D and untested stay on Dev. NeoStore filters classic apps by grade.
  - **Testing installs from the store only:** the Pixel, set up as a Dev phone, installs each release from NeoStore.
    Nothing is baked into a ROM. QEMU `virt` is not used to grade.
  - **Regrade:** after a legacy or kernel pin change, and when the owner frees the phone, a scripted Pixel run
    grades the corpus again. It proposes the changes on the console's Grades page, and the owner approves them.

## How it works

- **Import:** `neostore admin import` already creates approved, signed SIS releases. ST20 adds `channel` (and
  `compat`) to its release input, so one corpus file puts a batch on Dev. The console draft flow isn't needed.
- **Data:** the `releases` table gains a `compat` column (jsonb: `grade`, `issues[]`, `tested_build`, `tested_at`,
  `device`), served in `/v1/apps/{id}` and the index summaries. `neostore admin compat --file grades.json` prints a diff
  and applies it only with `--apply`. `--propose` sends it to the console's Grades page instead.
- **Reports:** two new tables:
  - `reports`: tracker, token hash, app, kind, text, email, device fingerprint, state, times;
  - `report_messages`: report, who wrote it (requester or admin), body, time.

  The endpoints and pages:
  - `POST /v1/apps/{id}/reports`: the phone's report;
  - `/apps/{id}/report`: the web form;
  - `/r/{tracker}`: the status page;
  - `POST /hooks/mail`: inbound mail, with the provider's signature checked; it matches by the `reports+<tracker>@`
    reply address.

  The mail client sits behind one interface, with a fake for tests. Its secrets live in the k8s Secret `nsstore-mail`.
  SPF and DKIM records go on neosymbian.org.
- **The corpus itself** lives in `private/classic-corpus/`, never in a repo: the packages, `source.json`, the proof
  files, icons, the triage and Pixel-run tools, and the run logs. It is discovered through archive.org's API only
  (`advancedsearch.php`, `/metadata/<item>`, single-file `/download/`), never by fetching whole collections.

## Phases

| Phase | Work | Repos | Check |
|---|---|---|---|
| **ST20** server | `channel` + `compat` in `admin import`; `admin compat`; console Grades, Hide/Unhide, Reports; `reports` + `report_messages`; the phone and web report paths, the status page; mail out and in | store/server, atlas (Secret), DNS | Go tests for each handler and migration (atlas gate). Live, on a dev-only test listing: a web report gets a tracker, the confirmation mail arrives, a reply by mail joins the thread, an admin reply arrives, the status page shows it all; Hide drops the listing from both indexes, Unhide restores it |
| **ST21** NeoStore | the grade badge and issue list on the app page, the grade filter for classic apps, ⋮ → Report (kind, text, email; tracker shown, link copied) through STOREGET's POST | store (store-core, store-ui, symbian/store) | snapshots `store-report-*`, `store-compat-*`; `cargo arm`, `clippy-arm`; Pixel: a report on the test listing reaches the console and mail |
| **ST22** the corpus | triage (`private/classic-corpus/tools/triage.py`); **wave 1**: about 20 hand-picked apps (≈12 games, 8 apps) on Dev, played on the Pixel for about 2 minutes each, graded, A/B promoted; **wave 2**: every candidate that passes triage, in batches of about 50, through a scripted Pixel run (install from NeoStore, open, screenshot, uninstall), graded and promoted the same way; the regrade script | private tools, store (imports), legacy (issues) | the Dev index lists every import with a valid signature; every release has a grade with screenshots; Stable holds only A and B; C: back to its state before; each distinct failure is a legacy issue ranked by how many apps it blocks |

Order: ST20 first, then ST21 (it needs ST20's API), then ST22's wave 1 (its import needs only ST20's `channel`).
Wave 2 and regrades follow.

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| ST20 | Server: classic imports, grades, reports, mail, Hide | open | 2026-12-16 | NS22–NS24 |
| ST21 | NeoStore: grade badge and the Report sheet | open | 2026-12-16 | after ST20 |
| ST22 | The classic corpus: triage, wave 1 (20), wave 2 (bulk), regrade | open | 2026-12-16 | after ST20; feeds legacy L5 |
<!-- /stages -->

## Not doing
- Fixing the apps' failures in this round. Each becomes a legacy issue; small fixes only when one unblocks several
  apps.
- Qt apps (a Qt runtime package would be a stage of its own), Java, N-Gage 2.0, S60 1st/2nd edition.
- Cracked, re-signed or repacked packages, and DRM-protected ones.
- Languages other than English in the listings.
- Grading on QEMU `virt`.
