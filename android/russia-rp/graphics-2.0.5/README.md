# RUSSIA RP 2.0.5 — graphics profiles

The phone launcher now applies Low, Medium, High and Maximum to the native
`wn_graphics.cfg` before preparing/launching the preserved SA/MP backend.
Maximum is selected by default. The native codec is 16 bytes, little-endian
`<iiiBBBB`: water, vehicle reflections, distance, reduced vehicle detail,
reduced distance, the native AA switch, sky. Maximum is `(3,3,100,0,0,1,1)`.
The packaged legacy default already contained that maximum; this change
connects the formerly disconnected launcher preference to the native file.
It does not increase native limits or add a new renderer.

Startup also restores the donor graphics layer which the previous direct
launch bypassed. A verified 287,970,623-byte GitHub pack supplies 85 P/F/B
recipes for 41 files. 2235 distinct texture entries have higher resolution
in the donor metadata. Model IDs, archive members and texture names/order
are retained. The final cache is 3,687,825,370 bytes in 313 files. Seven
unproven playerhi promotions are excluded; GPU formats are retained.
DAT/TOC/TMB/TXT pairs share the final manifest and activation transaction.
The legacy weather files whose input hashes do not match are retained.

`GraphicsAssets` checks bounds, tile and output hashes and stages every
operation atomically. The coordinator verifies the whole cache before
activation. Interrupted previous installations using manifest `93fd...`
are rolled back using the pinned legacy catalog before applying manifest
`45df4c8aea338d2ca42473d77be7325f372c08f1897588eeb5e7660a45a82de6`.
Space checks include baseline copies, reconstruction scratch and the
graphics archive. An existing g20 baseline is reused without download.

Previous settings are saved once to `.rrp-local-settings-backup/wn_graphics.cfg`
in the local game directory. Updates use a synced temporary file and atomic
replacement where supported. Other local settings, accounts and Wake stay
outside this operation. Existing cache validation continues to pin all 313
public game files. New APK package `com.russiarp.client` and certificate are
consistent with 2.0.2, and all existing JNI classes/natives remain unchanged.

The misleading FPS selector is replaced by the native target of 60. The
native code contains a `FPSLimit` INI reader but its consumer is unproven;
the confirmed timer call sets 60. No 144 FPS or multisample-strength claim
is made. There is no confirmed separate dynamic-shadow or ray-tracing API.

The cache audit checks IMG directory bounds, record allocations/overlaps,
candidate IDE registrations and pinned file hashes. It separates native
wrapped payload observations from container errors. All current files match
their pinned hashes. The 826 nonstandard car payloads and mobile TEXDB GPU
variants are retained. The validator does not certify skeletons, materials,
collision behavior, effective loader order or appearance on a phone.

This client still uses the original SA/CRMP runtime. Stock reVC targets Vice
City and cannot replace this runtime while retaining the SA model namespace,
cache and SA-MP protocol. This release enables the compatible donor HD
content; it does not perform a full engine port. Native game entry remains unverified on a
physical ARM device; Android launcher/profile checks are reported separately.

`build.py` compiles five Java overlay sources, replaces the overlay DEX,
manifest and pinned cache plans of 2.0.4, verifies preserved entries, aligns and signs
with the existing local key. Private keys are outside the repository. The
release workflow recovers the exact signed APK from public 2.0.4 and a
hash-pinned delta, checks all preserved backend entries and APK signatures.

For a source build in the Windows workspace, set `RRP_WORKSPACE` to its root
and optionally `RRP_TOOLCHAIN_JSON` to the verified Android/Java tool paths,
then run `python build.py`. The base APK must be under `outputs/`; the signing
key stays in `%USERPROFILE%/.codex/private/russia-rp-unified`. Each invocation
uses a fresh compilation directory, so removed classes cannot leak into DEX.
