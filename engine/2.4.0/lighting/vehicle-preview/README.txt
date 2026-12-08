REAL PRODUCTION VEHICLE RESOURCE PREVIEW — FROZEN LABORATORY FIXTURE

Result: actual OpenGL ES 2.0 and ES 3.1 both passed 30 checks. Three 640x480
views were rendered before/after on the same isolated Android x86_64 AVD.
Readbacks from both APIs are byte-identical. This fixture uses real production
infernus.dff geometry (existing ID 411, authored Aston Martin DB11 resources)
and nine original diffuse texture level-zero payloads. It does not initialize
Game, connect to a server, alter a production pack, or measure phone speed.

Before is the exact captured Game/MP flags0x2062 quality3 directional/specular/
environment shader. After applies the qualified makeLightingCandidate and
the root inverse-transpose normal adapter to that same pair. Geometry,
textures, authored materials, matrices, camera, environment, lights and raster
state are identical in both renders. One controlled captured shader family
is assigned to every diffuse batch; actual native Game per-part shader
selection has not been established by this resource fixture.

Geometry preparation:
  * Verified the DFF byte hash against the existing production overlay audit.
  * Parsed 39 hierarchical frames and 16 geometries, including column-major
    right/up/at/position transforms composed parentWorld * local.
  * Used the actual 0x50e BINMESH material splits, with exact triangle-multiset
    comparison against geometry topology. The raw triangle material fields
    are all zero in this export and are not an authoritative material split.
  * Rendered 15 authored atomics, 55 batches and 18,093 triangles. Preserved
    original normals, indices, UV0 and authored material RGBA/surface values.
  * Omitted the explicit chassis_vlo low-detail alternative (406 triangles)
    and five batches referencing unavailable protected vehiclelights128
    runtime atlas (238 triangles). Missing light artwork was not invented.

Limits visible in the images:
  * Only one wheel atomic is serialized. Native Game wheel cloning, component
    visibility/damage, vehicle-paint remapping, dynamic lamp state and material
    plugin effects are not emulated. The authored green/pink paint markers
    remain visible. These are resource previews, not complete native cars.
  * Reflections use the same deterministic neutral studio environment in
    both renders; it is not a captured Game environment. Env coefficient .15
    is a documented laboratory control, not reconstructed material semantics.
  * Original encoded diffuse level zero is CPU-decoded and sampled with
    GL_LINEAR in both renders. This is not a comparison of the new mip pack.
  * Culling is disabled; transparent batches use a documented standard
    SRC_ALPHA blend and centroid sorting. No native alpha-test threshold is
    asserted. Border addressing, if encountered, is approximated by clamp.
  * No new point/spot lights, shadows, HDR scene pipeline or Game hook is
    demonstrated here.

The shader-only difference on this dense authored mesh is small. Full-frame
mean absolute RGB difference is 0.010893, 0.021824 and 0.004603 byte for the
three views. An approximate color mask gives 0.150, 0.284 and 0.147 byte.
That mask is not a native depth/segmentation buffer. Images were not relit,
retouched or amplified to advertise a stronger improvement.

Reproduce preparation/build (from this directory):
  python prepare_vehicle.py
  python build_vehicle.py
Use the configured repository Python and official Android NDK r27d.
The original production IMG files are required by the preparation script.
Run only in an owned Android x86_64 fixture environment, not the live Game:
  vehicle-fixture --gles 3 --assets /data/local/tmp/vehicle-data --out /data/local/tmp/vehicle-es3
  vehicle-fixture --gles 2 --assets /data/local/tmp/vehicle-data --out /data/local/tmp/vehicle-es2
vehicle-data must contain the pinned dataset/vehicle.bin. The supplied binary
is x86_64 Android API26, statically linked C++ runtime, linked EGL/GLESv2.

Evidence:
  build-report.json                 exact binary/source/header/capture pins
  dataset-manifest.json             model, topology, materials, texture pins
  comparison-settings.json          shared camera/lights/raster state/limits
  readback-analysis.json            non-mutating quantitative image analysis
  vehicle-preview-qualification.json producer evidence seal
  ../../validation/vehicle-preview-independent-qualification.json
                                    independent actual-GLES execution seal

Raw RGBA witnesses and lossless display PNGs are kept in the two referenced
validation/results/fx-vehicle-preview-v1-fa5c76b4-*-es* folders. PNG export only
converts the documented lower-left-origin readback into display orientation.
The production native runtime, resource pack and user's devices were untouched.
