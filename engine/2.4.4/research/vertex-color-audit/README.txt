Definitive findings: census-conclusions.json, world-prelit-census-v2.json,
world-geometry-records-v2.json and native-bit-semantics.json.

The initial capture_2032.py intentionally stopped on its old rejection
assertion: the assumption that shader bit0x10 meant baked RGB under lighting
was false. Its output and script are preserved as research history. Do not
use its rejected-profile expectation as a release test.

Actual native 0x2032/Q3 stages equal 0x2022/Q3 exactly. They are safely
accepted by the known-token matte family. Shader bit0x8 (0x202a) instead
selects the baked GlobalColor.xyz*MaterialDiffuse.xyz ambient contribution,
which the initial matte component correctly rejects unchanged. The separate
prelit-matte-inventory contains its96 controlled quality/flag captures.

RWGeometry PRELIT is also bit8, but it belongs to a different namespace.
Serialized geometry alone does not establish a native live shader assignment.

V2 census recognizes a leading RW UVAnimDictionary chunk0x2b before a clump.
V1 reports/supplement are preserved and superseded, not silently rewritten.
There are13 remaining unsupported/invalid DFF entries in gta_int.img, all
explicitly listed. The corpus is available materialized-g20-r2 world cache,
not evidence that the actual phone generation23 is byte-identical.

No Game/Android/GPU was executed for this research. Preview candidate
pumpkin01.dff is serialized normal-bearing, opaque, non-skin/non-prelit,
but no live shader assignment or rendered asset preview is claimed.
