# V6 Android standalone validation

Root granted exclusive use of the already-owned emulator-5610/private ADB5062
for this task. Use android-lab/lab_common.py. Do not query or alter user5580,
install an APK, start an Activity, or touch the main client. Only a source-bound
standalone executable may be pushed into a new UUID-named private /data/local/tmp
directory. Preserve V4/V5 failures and all host V6 sources/reports. This Android
subdirectory is the only writable scope. Record actual software driver limits;
do not claim a physical phone, live Game, native queue integration or FPS.
