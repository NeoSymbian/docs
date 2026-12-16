<!-- SPDX-License-Identifier: Apache-2.0 -->
# NeoStore: publishing from a repo's CI (NS19, ST17–ST19)

Part of [Apps](README.md) · Status: open · Updated: 2026-12-16

Developers link a GitHub repo to their NeoStore apps. After that, a merge to `main` publishes a Dev build, and a
release tag publishes to Stable, with no manual upload. The design builds on [store.md](store.md): developer keys, UID
blocks, review, `.npk`. It also builds on the channels and machine upload of `store-system-apps.md` ([docs#103](https://github.com/NeoSymbian/docs/pull/103), a link once it merges)
(ST14). It was designed with the owner in the console on 2026-12-16.

## NS19 decisions (owner, 2026-12-16)

1. **Two ways to authorise an upload:**
   - *Trusted publishing:* a GitHub Actions OIDC token, matched against the repo link the developer made in the
     console. No upload secret is involved.
   - *Scoped API tokens:* for any other CI or a laptop.
2. **Triggers:**
   - A push to `main` publishes to **Dev**.
   - A tag `vX.Y.Z` publishes to **Stable**. For the system developer, Stable is approved automatically. For other
     developers, the tag sends the release to review.
3. **A reusable action:** `NeoSymbian/publish-action` packs, signs and uploads. A repo adds about five lines of
   workflow.
4. **One CI signing key per linked repo.** The developer registers a CI key's public half in the console. The seed is a
   GitHub secret. A CI key signs only the apps of its link, and it can be revoked alone. The `.npk` is still signed
   (`META/SIGNATURE`); OIDC or a token only authorises the upload.
5. **System apps keep ST16's path.** They publish from atlas with `neo npk && neo publish`, and the system key never
   leaves atlas. Repo CI publishing is for third-party developers. The NeoSymbian app repos don't use it.
6. **Dev builds of third-party apps go only to that app's testers.** A phone joins a test with an **invite code**.
   Phones have no accounts (NS03).
7. **Versions:**
   - A tag `vX.Y.Z` gives version `X.Y.Z`.
   - A merge gives `MAJOR.MINOR.<commit count>`, where `MAJOR.MINOR` comes from the repo's `npk.toml`, as in ST12.
   - `code` is the commit time in UTC, `YYMMDDHHMM`.
   - The server refuses a code that isn't higher than the last one on that channel.
8. **Stable needs a GitHub environment.** The link names an environment, such as `neostore`. The OIDC `environment`
   claim must match, so the repo's own required reviewers and tag protection also guard Stable.
9. **Listing data from CI:**
   - The **source link**, taken from the OIDC claims (repository and sha), so it can't be forged.
   - The **release notes**, from the GitHub release body or the tag message, shown as "What's new".
   - Screenshots and descriptions stay edited in the console.
10. **API tokens:**
    - Each token is scoped to one developer, a chosen set of that developer's apps, and chosen channels.
    - It expires after 90 days by default, 1 year at most.
    - It is shown once and stored hashed. It can be revoked, and the console shows when it was last used.
    - Every use goes in the audit log.
11. **Feedback:**
    - The upload's reply says whether the release was accepted, approved automatically, or queued for review, with
      the release's URL. The action writes this into the job summary.
    - The result of a review shows in the console's activity log.
    - No email yet.

## How it works

### In the console
An app's **Publishing** page has three sections.

**Repo links.** A link holds:
- the provider: `github`;
- the repository, as `owner/repo` and also its numeric `repository_id`, so that a deleted and re-created repo of the
  same name doesn't inherit the link;
- the workflow file, such as `.github/workflows/neostore.yml`;
- the Dev branch, `main` by default;
- the Stable environment, `neostore` by default;
- the link's CI key.

One link can cover several apps of the same developer, for a repo that builds more than one package.

**CI keys.** These are Ed25519 public keys with `kind = ci`, bound to one link. A CI key may sign only the UIDs of
that link's apps. Revoking a CI key stops new uploads only; releases it already signed stay.

**API tokens.** A token looks like `nst_<32 random bytes, base32>`. The server keeps only its sha256. Each token
records:
- its developer, its apps and its channels;
- when it expires, when it was last used, and whether it was revoked.

**Testers.** Invite codes per app: 8 characters, random, with an optional expiry, revocable. The console shows how many
phones used each code.

### Upload: `POST /v1/ci/releases?channel=dev|stable`
The request body is the `.npk`, and the release notes go in `X-Neo-Notes`, base64, at most 4 KB.

The upload carries `Authorization: Bearer <token>`. The token is one of two kinds:
- **A GitHub OIDC JWT.** The action asks for it with `audience = https://store.neosymbian.org`, and the server checks:
  - it was issued by `https://token.actions.githubusercontent.com`, signed by a key from GitHub's JWKS (cached), and
    not expired. Its `jti` is not reused before it expires.
  - `repository_id` and `job_workflow_ref` match a link that covers the package's UID.
  - **Dev:** `ref = refs/heads/<dev branch>` and the event is `push`.
  - **Stable:** `ref = refs/tags/v*`, the event is `push` or `release`, and `environment` matches the link's Stable
    environment.
- **An API token.** It must not be expired or revoked, and its apps and channels must cover the package and the
  channel.

Then, for both kinds, the upload takes the same path as the console's (`internal/npk`, streamed):
- the `.npk` must verify;
- its signer must be an active key of that developer, and a CI key must be the link's own key;
- the UID must be in the developer's block;
- the code must be higher than the last code on that channel.

The source link is `https://github.com/<repository>/tree/<sha>` from the claims. With an API token, the upload may give
its own source link in `X-Neo-Source`, and the console marks it "not verified".

**What happens to the release:**

| Who | Dev | Stable |
|---|---|---|
| System developer (via ST14/ST16 from atlas, not this endpoint) | approved automatically | approved automatically |
| Other developers | approved automatically with **user capabilities only** (what a side-load gets, NS07). Shown only to phones holding an invite code of that app. A build that asks for system capabilities waits in review, even for Dev | review queue, as today |

The reply is JSON: `{release, app, version, code, channel, state: approved|review, url}`, plus `problem` lines on a
4xx.

### On the phone (NEOSTORE)
- NeoStore Settings → **Join a test**: enter a code, or open a `neostore://test/<code>` link. "Development updates" turns
  on for that app only.
- The codes are kept in NEOSTORE's private folder and sent in `X-Neo-Tests` with `/v1/index` and `/v1/updates`.
- The server adds the Dev releases of the apps whose code is valid. A revoked code drops them on the next refresh.
  Installed builds stay until the next update.
- The app page shows a "Test build" badge on a Dev release.

### The action: `NeoSymbian/publish-action`
It is a public composite action, Apache-2.0. Its inputs are:
- `package`: the `.npk`, or a folder for `npk-pack`;
- `channel`: worked out from the ref when left out;
- `ci-key`: a secret;
- `token`: optional; without it the action uses OIDC.
- `notes`: release notes; by default the release body or the tag message.

What it does:
1. Downloads a pinned `npk-pack` release (Linux x86_64/arm64, sha256 checked).
2. Stamps the version and code (decision 7).
3. Signs with `ci-key`.
4. Gets the OIDC token or uses `token`.
5. Uploads, and writes the reply into the job summary.

A repo's workflow:

```yaml
on:
  push: { branches: [main], tags: ['v*'] }
permissions: { id-token: write, contents: read }
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: ${{ startsWith(github.ref, 'refs/tags/') && 'neostore' || '' }}
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }          # the commit count
      # build the app's E32 image(s) with the toolchain image here
      - uses: NeoSymbian/publish-action@v1
        with: { package: out/npk, ci-key: '${{ secrets.NEOSTORE_CI_KEY }}' }
```

## Security notes
- Neither OIDC nor a token can sign a package: a leaked token can upload only what a valid CI key signed. A leaked CI
  key can't upload without the repo's OIDC or a token.
- `repository_id`, not the name: renaming or re-creating a repo can't take over a link.
- Stable for third parties is always reviewed, whatever CI says. The environment gate only adds the repo owner's own
  check.
- Dev builds of third-party apps never get system capabilities without review, and only phones that hold an invite code
  see them.
- Rate limit: 30 uploads an hour per app, 200 a day per developer (HTTP 429).

## Phases
| Phase | Work | Repos | Check |
|---|---|---|---|
| **ST17** CI upload on the server | migrations: `repo_links`, CI keys (`developer_keys.kind`, `link_id`), `api_tokens`, `oidc_jti`, `releases.notes`, `releases.source_verified`; GitHub JWKS cache; `POST /v1/ci/releases`; the approval table above; rate limits; audit log | store/server | Go tests: wrong repo id, wrong workflow, wrong ref, Stable without the environment, a reused `jti`, an expired or revoked token, a token outside its apps or channels, a CI key of another link, a code that isn't higher, user capabilities only on third-party Dev; the atlas gate |
| **ST18** console and the action | Publishing page (links, CI keys, tokens shown once, testers), release notes and source links on the website; `NeoSymbian/publish-action` with `npk-pack` release builds | store, new repo publish-action | a sample third-party repo publishes Dev on merge and Stable (to review) on a tag, from real GitHub Actions |
| **ST19** testers on the phone | invite codes on the server (`X-Neo-Tests` in `/v1/index` and `/v1/updates`); NEOSTORE Join a test, the badge, the `neostore://test/` link; canvas boards `store-settings-tests`, `store-app-testbuild`, `store-web-publishing` | store, neoui (link scheme) | on the Pixel: join with a code, a Dev build shows and installs; revoke the code and it drops from the index |

Order: ST17 first, then ST18 (it needs ST17 and ST12's `npk-pack`), then ST19 (it needs ST7, which is merged, and
ST14's channels).

<!-- stages -->
| Stage | What | State | Updated | Next / evidence |
|---|---|---|---|---|
| ST17 | CI upload on the server (OIDC, tokens, CI keys) | open | 2026-12-16 | NS19; after ST14 |
| ST18 | Console publishing page and publish-action | open | 2026-12-16 | after ST17 and ST12 |
| ST19 | Dev testers by invite code, on the phone | open | 2026-12-16 | after ST17 and ST14 |
<!-- /stages -->

## Not doing
- GitLab, Codeberg or other OIDC issuers. They use API tokens until someone asks.
- Building packages on the store server. CI builds them, and the store only checks and signs approvals.
- Email notifications.
- Phone accounts. Testers use invite codes (NS03 stays).
