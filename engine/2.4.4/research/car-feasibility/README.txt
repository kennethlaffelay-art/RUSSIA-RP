REFLECTION MATERIAL FEASIBILITY — BASE 2.4.3, RESEARCH ONLY

What was established
--------------------
Exact ARM64 MP source-builder and Game final-source rewriter captures cover
14 controlled flag combinations × 4 quality values (56 source pairs each).
The current 2.4.3 APK library hashes are checked against the capture inputs.
No Game process, GL driver, Android startup, or production frame was executed.
Existing historical captures and runtime sources were not changed.

28 final pairs have bit24 set and bit6 clear. The six directional families are
01002022/01002422 (one light), 01006022/01006422 (two lights),
0100e022/0100e422 (three lights); the second member of each pair has fog.
01000022 is an additional zero-directional family, outside the initial proposal.
These are static, not skinned, profiles.

The other 28 pairs combine bit24 and bit6. Their vertex shader writes Out_Refl
but not vE, while the fragment shader still reads vE. These are native undefined
varying combinations and must be rejected, even when both stages compile.

Native role evidence
--------------------
The packaged Game car environment pipeline calls SetReflMap for quality >=2.
SetReflMap calls emu_SetEnvMap(texture, coefficient, mode=1). The actual native
setter ORs bit24 into curShaderStateFlags. Legacy SetEnvMapTexture uses mode0,
which ORs bit6 instead. ResetEnvMap clears both bits, preserving all other flags.

probe_env_setter.py executes the exact setter/getter/reset code for both ARM
ABIs in sequential 64MiB Unicorn VMs: 18 controlled cases per ABI. Only the two
texture vtable callbacks (enable and bind) are stubbed; their typed arguments are
checked. Mode1 uses 0 when input is exactly zero; otherwise native
clamp(input, .01, .32)*1.4. This coefficient is not a physical roughness value.
The missing-reset negative sequence genuinely produces bit24+bit6 together.

The native car callback also branches into existing appended classifier code.
That code IS file-backed by executable PT_LOAD although absent from the section
table. An initial section-only parser observation was corrected by explicit
program-header resolution; native-role-proof.json records the actual bytes.

probe_car_classifier.py executes the exact ARM64 classifier -> SetReflMap ->
emu_SetEnvMap chain in64MiB,36 controlled cases. Glass/chrome/remapvehicle/body
controls classify; vehiclelights128/body_int and very low alpha are excluded.
Only texture virtual enable/bind callbacks are stubs. The reflection raster chain,
RasterExtOffset=0, material fields, null optional atomic and LOD are synthetic.
No claim is made that every car part or a particular production mesh takes this
path. The current vehicle-preview fixture assigns one controlled shader to its
batches and does not prove native part selection. Uniform queue transport and
the entire car callback/startup were not executed in this research.

Existing rendering must not be relabelled as a new feature
--------------------------------------------------------
At qualities 2/3, the packaged Game source rewriter already moves Out_Refl
reflection to the fragment shader. It provides rrN plus the scaled view vector,
rrUnit, rrCoat, rrDiffuse, and authored quality-dependent sharpening. Calling a
future candidate's quality2/3 reflection itself a new per-pixel feature would be
incorrect. Existing diffuse and primary Out_Spec remain vertex calculated.
Current material transforms reject or fail exact matching for Out_Refl, so the
normal-matrix improvement also does not reach these fallback programs.

Bounded next candidate
----------------------
For the 24 directional rows (24 distinct exact source pairs), transfer existing
diffuse lighting and primary-only specular into the fragment shader. Retain all
native coefficients, lowp alpha multiplication, fog, rrDiffuse and rrCoat rules;
do not add second/third specular or new lighting sources. Permit the existing
normal adapter using its exact rrpL_ WorldNormal rule. Qualities 0/1 can also
recompute their existing native reflection coordinates/Fresnel in the fragment.
Qualities 2/3 retain their already-per-fragment reflection formula.
Quality1 already uses wrapped primary diffuse/shoulder and a pass-through
rrDiffuse helper; quality0 uses the original Lambert/clamp path. Those distinct
sources and responses must remain distinct despite both using legacy reflection.

Expected conservative varying budget: four vectors without fog, five with fog,
using the existing color alpha, view and normal channels. Unknown profiles,
hybrid bit6 profiles, changed coefficients, unknown skinning and insufficient
budgets must preserve the original source. Source equality must precede edits.
This proposal is not integrated or GPU qualified by this README.

Missing inputs and excluded claims
---------------------------------
No proven metal/roughness/tangent/normal-map data, no per-part chrome/glass role,
no safe global Fresnel change, no extra reflection texture, no new spotlight,
no guaranteed car-wide coverage, no FPS/phone result. Exact material and active
uniform metadata, flat/degenerate/fog/alpha/oblique reflection oracles, original
fallback and actual GLES2/3 compilation/linking must be qualified before release.
