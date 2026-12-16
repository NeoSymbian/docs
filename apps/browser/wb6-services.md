<!-- SPDX-License-Identifier: Apache-2.0 -->
# WB6: browser services

Part of [Apps](../README.md) · Status: active · Updated: 2026-11-22 · Neighbours: [the browser hub](README.md)

**Status:** 🟡 started: UI5 (the safety screens) done 2026-11-22, run on the Pixel.

## Scope

| Stage | Work | Gate | Estimate (PM) |
|---|---|---|---:|
| WB6 browser services | certificate handling and errors, cookies/storage on C:, redirects, logins; wifi.rs opens portals in NEOWEB | Signing in to a site; a captive portal over Wi-Fi | 2–4 |

## What it covers

| Item | Status | Where |
|---|---|---|
| Certificate errors: a `neo:` error page; "Open the site anyway (unsafe)" only with Settings' switch, off by default (B10) | ✅ built (UI5): our page, the override only with the switch on | [ui.md](ui.md#decisions) B10, `br2-cert-error` |
| A certificate store (trusted roots on the phone, shared with Files' certificate viewer) | ⬜ (Servo uses webpki's built-in roots) | [the Files plan](../files/README.md) |
| Site info from the lock: TLS version, the certificate, cookies with Clear | ✅ built (UI5; a second handshake, a shortcut) | `br2-siteinfo` |
| No connection page with Retry and Check Wi-Fi (1.9 `OPEN` of Settings › Wi-Fi) | ✅ built (UI5) | `br2-offline` |
| Wi-Fi sign-in: Sign in in Settings and the shade opens the login page in NEOWEB | ✅ built (UI5, neoui) | `br2-captive` |
| Cookies and site storage on C:, kept across restarts | ✅ localStorage and IndexedDB on C:, kept across an engine restart (W6, servo#3 + browser#21, Pixel 2026-12-05); Clear data (WB5). Open: the engine lingers after it says it exits, so a second one can share the files | [architecture.md](architecture.md) (storage) |
| The cookie rule (allow, block third-party) and the JavaScript switch applied | ✅ applied (WB10d: `network_cookies_block_third_party` at once, `dom_scripting_enabled` from the next load; Pixel 2026-12-16: a third-party iframe's cookie blocked, a first-party one kept, a page's script off after the switch) | `br2-settings` |
| Saving passwords: needs a secure store (B11), shared with Wi-Fi keys later | 🟡 Save is on in the engine's data cage, not encrypted yet (WB8e, 2026-12-09) | `br2-login-save` |
| Permission requests: deny by default | ⬜ | [ui.md](ui.md#architecture) |
| Redirects and signing in to real sites | ⬜ (not tested as a gate yet) | — |

**Since 2026-12-08** the open rows above (certificate store, cookie rule and JavaScript switch, passwords, permissions,
signing in to real sites) are [WB8e](wb8-sites.md).

The screens are UI5's: [ui-screens.md](ui-screens.md#ui5-safety-and-errors).
