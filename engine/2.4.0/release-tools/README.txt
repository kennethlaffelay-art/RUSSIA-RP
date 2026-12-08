RUSSIA RP 2.4.0: local release preparation only

No helper here signs an APK, starts Game, writes the server, publishes a Git
reference, uploads assets or creates the final encrypted backup. The workflow
is a REVIEW TEMPLATE: prepare_publication only copies it into new local staging.
Root owns approval and any later remote publication.

Pinned baseline: outputs/RUSSIA-RP-2.3.0.apk, 374172468 bytes,
bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5.
Full: 58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6.
Compat: 5270c6dd9a578e4b5060b51117d93aedf3edd0fd7a8b72bcfe91d35baf5c666c.
Both code94, same original certificate. Compat and full use identical cache23
and CacheGate; compat retains stock 2.3.0 render/material libraries.

1. create_capsules.py was run successfully. capsules/transport-report.json
   binds exact signed APK bytes to two zstd patch frames. Compressor is the
   already pinned zstd1.5.7 binary with -19 -T1 --long=29. Decoder zstandard
   0.25.0 has a 524288KiB window bound. Recovery is byte exact and never signs.

2. verify_helpers.py checks both real signed APK inventories and negative
   scope/ABI/export/filename/part cases. It writes helper-verification.json.
   It needs no backup credentials, source decryption key, network or Game.

3. Root creates final encrypted backup and independent verification receipt,
   plus qa.json and eleven frozen independent qualification seals. qa schema:
   rrp-render240-qa-v1, status passed, profileAPKSHA256 {full,compat},
   nativeLibrarySHA256 {four exact APK entry names: hashes},
   physicalARMGameVerified:false, gameBridgeInstalled:false,
   appUpdate:{passed:true,sameAppUID:true,preferencesPreserved:true,
   forcedGameStart:false,clientActivityStarted:false,
   productionConnectionsAttempted:false}.
   Each validations[] row: name (seal leaf filename), passed:true,
   reportSHA256, nonempty scope and limits, nonempty sourceBinding dictionary
   and artifactBinding dictionary. Historical lighting-before-normal evidence
   must retain that historical scope. Mandatory seal names are literal in
   prepare_publication.py; all eleven files are copied and hashed.

4. Run from the workspace with the trusted Python runtime:
   python work/engine-upgrade-20261208/release-tools/prepare_publication.py
     --backup-receipt FINAL_CIPHER.zip.enc.json
     --qa FINAL_QA.json
     --recovery work/engine-upgrade-20261208/RECOVERY.txt
   These are consecutive arguments in one command, wrapped here for reading.
   --render-report defaults to work/engine-upgrade-20261208/RELEASE-NOTES.ru.md.
   --evidence-directory defaults to the current validation folder.
   The receipt must name a cipher in the owned root backup directory; helper
   verifies its SHA/header, both APK bindings and independent decryption flags.
   No private encryption key is read. All validation occurs before staging.

   Output: release-tools/publication/release/2.4.0/* and local workflow template
   release-tools/publication/.github/workflows/publish-render-240.yml.
   File list: release-tools/publication-manifest.json, schema
   rrp-render240-publication-v1, files[] with path,localFile,bytes,sha256,
   gitBlobSHA1. APK/source/resource parts are at most384000 bytes. Existing89
   resource parts retain exact bytes/names/Git blob IDs; remote uploader may
   reuse the previously verified blobs. Publication directory must be empty;
   outputs are created exclusively and never overwritten.

   reconstruct_release.py is deliberately inactive until prepare freezes
   source SHA/size, QA SHA and all evidence SHAs into published reconstruct.py.
   Frozen full/compat SHA/size constants already match the signed APKs.

5. Before any remote action, reconstruct the staged release into a NEW output
   directory with official apksigner.jar (Java on PATH) and zstandard0.25.0:
   python RELEASE_DIR/reconstruct.py outputs/RUSSIA-RP-2.3.0.apk
     NEW_VERIFICATION_DIRECTORY PATH_TO_OFFICIAL_APKSIGNER.jar
   This verifies every part and bounded decode, both exact APK hashes, APKv2
   certificate, all unchanged ZIP entries,14 unchanged DEX, Game/MP/UI bytes,
   six renderer exports vs three scene exports, native LOAD alignment,
   generation23/PIN/resource URL, all frozen QA evidence, source cipher header
   and immutable resource ZIP. It writes verification.json and signature logs.
   Recovery never starts Game, signs or decrypts encrypted source.

6. Only root may inspect staging/manifest and perform remote publication.
   Workflow uses pinned checkout/setup-python commits, branch
   codex/engine-upgrade-20261208, baseline tag russia-rp-v2.3.0, new tag
   russia-rp-v2.4.0. It refuses to overwrite an existing release; creates a
   draft, verifies every uploaded filename/size/GitHub SHA256 digest, then
   publishes a prerelease. This agent has not run that workflow.

Limits remain explicit: Game world bridge OFF / installedHooks0; no physical
ARM phone/Game scene, FPS or thermal claim. Native BC1/3 GPU driver sampling
was unavailable in the lab; decoded-content and RGB565 checks are separate.
