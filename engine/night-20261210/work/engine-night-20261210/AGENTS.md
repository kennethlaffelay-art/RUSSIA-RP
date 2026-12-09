# Engine and graphics night stage

Latest user authorization extends engine/render/graphics work through10December
2026 05:00 Moscow (2026-12-10T02:00:00Z). It supersedes the older laboratory
deadline only. Published2.4.4/2.4.5 source/build/qualification outputs are frozen.

Root owns shader revisions, Android fixture revisions, integration, recovery
and release decisions. sky-validation/ belongs to sky_gpu_night;
light-transport/ belongs to light_transport_night; source-audit/ belongs to
engine_sources_night. Communicate before crossing another writer's directory.

Use existing emulator5580/ADB5038 only while available, or reuse the already
created task-owned RussiaEngineEvening20261208 AVD on5610/ADB5062 with1536MiB
and a newly bounded blank userdata file after the old QA cleanup removed it.
Keep its original config unchanged, all logs in this stage, and private ADB keys
outside the workspace. Do not start/reconfigure the user's stopped5580. Never
replace, start, stop, or read data of the user's main Android client for a lab.
Do not install live Game/MP hooks, restart servers, change original asset banks,
or silently expand proof scopes. Any candidate for production must have exact
source/build bindings, meaningful failure cases and independent qualification.

Root may install the signed245/246APK chain on the newly blank task-owned5610
only for PackageManager validation, without launching any Activity or Game.
Keep the user's5580 and all other ADB servers out of this check. Preserve
canonical246 qualification reports as the scope recorded at their creation.

Record software Android GLES2, host GPU, native instruction emulation and actual
physical Game separately. Preserve failing source/fixtures when deriving fixes;
do not lower an acceptance threshold to turn a failure into a pass.

Backups may append encrypted artifacts to scriptfiles/rrp_backups on Maze. Never
upload signing keys, master encryption keys, passwords or original large banks.
