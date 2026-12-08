2.4.1/code95 helpers: local preparation only; no signing/publishing.
Baseline outputs/RUSSIA-RP-2.4.0.apk 374443077 bytes,
SHA58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6.

Actual reviewed APKs: full471fbe86.../374549657, compat769e394e.../374443161.
Both capsules were encoded with pinned zstd1.5.7 -19 -T1 --long=29 and decoded
with pinned zstandard0.25.0; exact signed bytes roundtrip passed. See capsules/
transport-report.json. No key or signing operation was used.

Scope validator full: AndroidManifest.xml and exactly2 ARM librrpshadows.so
entries replaced; only assets/render-upgrade-241/feature.json added.
Compat: manifest replaced and same new feature path added; native2.4 retained.
All15DEX, cache23/source URLs, UI, Game/MP, renderer and old feature/license
remain byte exact. No resource parts or new resource ZIP asset are created.
Resource reference remains pinned to public2.4 bcdd5d09.../33933648 bytes.

Ten actual-APK scope/negative/template checks passed in verify_helpers.py.
This is not final source/QA recovery proof: standalone reconstruct template
intentionally refuses work until prepare freezes APK/source/QA/evidence pins.

After all four seals, root's final encrypted backup and aggregate qa241 exist:
python work/engine-upgrade-20261208/release241-tools/prepare_publication.py
  --backup-receipt FINAL_SOURCE.zip.enc.json
  --qa FINAL_QA241.json
  --render-report work/engine-upgrade-20261208/RELEASE-241.txt
  --recovery work/engine-upgrade-20261208/RECOVERY-241.txt
  --evidence-directory work/engine-upgrade-20261208/validation/multi-directional-next
  --required-evidence prototype-independent-qualification.json
  --required-evidence integration-independent-qualification.json
  --required-evidence apk241-update-independent-qualification.json
  --required-evidence scene241-abi-independent-qualification.json
These are arguments of one command, wrapped here for readability.
Build reports default to build/game/241-{full,compat}-build-report.json;
--full-report/--compat-report may provide explicit alternative paths.

QA schema rrp-render241-qa-v1, status passed, baseAPK_SHA256 above,
profileAPKSHA256 {full,compat}, nativeLibrarySHA256 {only2 scene APK paths},
physicalARMGameVerified:false, gameBridgeInstalled:false.
validations[] contains exactly the four seal leaf names, passed:true,
reportSHA256, nonempty scope/limits/sourceBinding/artifactBinding.
appUpdate exactly requires passed/sameAppUID/preferencesPreserved true,
forcedGameStart/clientActivityStarted/productionConnectionsAttempted false.

Canonical staging: release241-tools/publication/release/2.4.1/*.
Manifest: release241-tools/publication-manifest.json, schema
rrp-render241-publication-v1, files[] {path,localFile,bytes,sha256,gitBlobSHA1}.
Source/APK parts384000 bytes maximum; no resource parts. Staging must be empty
and files are created exclusively, never overwritten.

Before root publishes, RUN the generated standalone recovery with official
apksigner.jar and Java onPATH into a NEW output directory:
python STAGED_RELEASE/reconstruct.py outputs/RUSSIA-RP-2.4.0.apk NEW_OUT SIGNER.jar
It must verify exact signed APK hashes, APKv2/certificate, strict scope,
both scene libraries (3JNI each)/ABI/16KiB layout, inherited renderer4JNI+2C
exports, all four frozen
QA seals, source cipher header/hashes and fixed existing-resource reference.
It does not sign, decrypt source, download cache, launchGame or change a host.

Workflow is a review template only. Same branch codex/engine-upgrade-20261208,
new paths release/2.4.1 and publish-render-241.yml, baseline release2.4.0,
new tag russia-rp-v2.4.1. Pinned actions/verifier;15minute timeout; no existing
release overwrite; draft upload -> every asset GitHub SHA/size check -> publish.
Root decides publication only after gates pass. Otherwise retain a candidate.
World bridge remains OFF; no physical Game/phone/worker integration claim.
