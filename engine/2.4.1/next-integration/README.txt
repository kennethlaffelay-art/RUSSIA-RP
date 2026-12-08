ISOLATED NEXT-SCENE INTEGRATION — NO APK/SIGNING/PUBLICATION BY THIS WORK

This directory copies only the frozen2.4 material link wrapper and inserts
makeMultiDirectionalCandidate BEFORE the existing skin/directional/env paths.
Its varying-budget rejection participates in the existing fallback result.
The original post-selection inverse-transpose normal adapter, source/attachment
ownership, compiled-original gate, precision gate and failed-link rollback are
retained. All other compilation inputs are the unchanged2.4 source files.

Baseline wrapper8810cae0e42c8c3fd238ed8923f7a484ee45605c8a13f846443365c7e0435af5
Next wrapper64daf1ecea9d88fe8a3e6404d0a00bc1bf0de106c3b682ba616f5880e51e7d33
Multi candidate7a30c34ebd96a7839d3f5a5d135ab38f21a7057decbe8d5e8426716effd475bd

Build:
  python prepare_wrapper.py
  python build_scene_next.py

Outputs are NEW build/scene-next/{armeabi-v7a,arm64-v8a,x86_64}/librrpshadows.so.
Existing build/scene, frozen materials/material_link.cpp,2.4 APKs, renderer,
resource pack and asset qualification seals are untouched. The exact source
chain, artifact hashes,16KiB LOAD alignment,3 allowed JNI exports and bounded
system dependency list are recorded in scene-next-build-report.json.
There is no Game world/HUD bridge installation or new point/spotlight source.

Required independent runtime gates before any APK consideration:
  * Actual GLES2/3 for20 new exact multi-directional profiles, isolated channels,
    fog/alpha/CPU oracles, and strict reject/budget cases.
  * Actual manual GL link-wrapper regression for82 previous valid profiles +
    20 new valid profiles,5 previously invalid profiles, failure rollback,
    pending-delete/shared/current programs and unchanged source attachments.
  * Existing inverse-transpose adapter with nonuniform/mirror/shear oracle.
  * APK assembly/signature/alignment/update preservation checks by root.
The build report itself does not establish those runtime gates. Independent
QA receipts must bind this exact wrapper and source chain.

The standalone source-only prototype stays in lighting/multi-directional-next.
Any later release/version decision and publication belong to root. This work
neither claims a released build nor modifies a production installation.
