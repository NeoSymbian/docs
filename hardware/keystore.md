<!-- SPDX-License-Identifier: Apache-2.0 -->
# Key store: KEYSTORE.EXE

Part of [Hardware](README.md) · Status: active · Updated: 2026-12-12 · Neighbours: [wifi.md](wifi.md), the browser's [WB10](../apps/browser/wb10-round.md) (WB10e)

`KEYSTORE.EXE` (neohw `symbian/keystore`, UID3 0xE0003006) keeps one random 256-bit key and seals and unseals
secrets for its clients, so the secrets are not stored on C: as plain text.

**The owner's decisions (2026-12-11):** a random 256-bit key held by KEYSTORE in its private folder; AES-GCM seal
and unseal for clients. It protects against copying files off C:, not against a rooted phone.

## How it works

- **The key:** at its first start, KEYSTORE takes 32 bytes from the kernel's secure RNG (`Exec::MathSecureRandom`,
  WB1: IRQ-timing entropy seeded from the SDM670 PRNG; KEYSTORE waits up to 30 s while it reports `KErrNotReady`)
  and saves them in `C:\private\e0003006\key`. A key is used only after it was saved whole, so a key file of another
  length (cut during the first save) is replaced. A key file that can't be read is never replaced, because a new key
  would lose every sealed file. Every request then fails with `KErrNotReady`.
- **NeoKeyStore** (neohw `crates/keystore-ipc`, host-tested): the server is `!NeoKeyStore` (the `!` needs ProtServ,
  which only ROM EXEs have). Clients connect with `connect_checked` to SID 0xE0003006, so an impostor gets nothing.
  - **SEAL (1):** arg 0 is the plaintext (up to 256 KB); arg 1 receives the blob.
  - **UNSEAL (2):** arg 0 is the blob; arg 1 receives the plaintext.
  - Both complete with the length written, or `KErrArgument` (too long), `KErrOverflow` (arg 1 too short) or
    `KErrCorrupt` (not a blob, another client's blob, or changed).
- **The blob** is `NKS1`, a 12-byte random nonce, the ciphertext and a 16-byte tag. It uses AES-256-GCM (RustCrypto
  `aes-gcm` 0.11, no default features) with `NKS1 ‖ client SID` as associated data, so a blob unseals only for the
  process that sealed it. `NKS1` also tells a sealed file from the plain one it replaces.
- **Start:** on demand. A client that finds no server starts `KEYSTORE.EXE` and retries for up to 5 s
  (`keystore_ipc::KeyStore::connect`). KEYSTORE then stays up, so nothing needs a boot order.

## Clients

| Client | File | Plain file from before | Without the key store |
|---|---|---|---|
| WIFID | `C:\private\e0004002\wifi.dat` (SSIDs + PMKs) | sealed in place when WIFID starts; SYSSTART's pre-S5 copy is deleted once it has moved | nothing is saved; a sealed file is never overwritten (an empty list is written plain: it holds no key) |
| NEOWEBE | `C:\private\e0007008\passwords` | sealed in place on the first read | nothing is saved; a store that can't be opened is never overwritten |

Rewriting a file in place doesn't scrub the old plain clusters on the FAT volume. A raw image of C: taken before a
migration may still hold them.

## What it doesn't protect

The key sits on C: too, in KEYSTORE's private folder. Anything that can read every private folder (AllFiles, or a
raw copy of the whole C: volume) gets both the key and the blobs. Any process can have KEYSTORE seal and unseal its
own blobs, but no one else's. A key bound to the hardware (a TrustZone-derived key) would close the raw-copy case. It
isn't planned.
