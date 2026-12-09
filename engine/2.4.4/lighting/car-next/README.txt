OUT_REFL MATERIAL CANDIDATE — ISOLATED, NOT INTEGRATED

API
makeCarReflectionCandidate(vertex, fragment, maxVaryingVectors, out, reason)
uses the existing materials::Candidate structure. Unknown source and resource
failure leave every field of out unchanged. The caller must retain its original
compile/link/ownership rollback. This component installs no hook, light or sampler.

Exact gate
24 separately captured source pairs: static bit24/clearbit6/clearwaterbit19,
one/two/three existing directional uniforms, each with and without fog, qualities
0/1/2/3. Whitespace and comments may vary; all GLSL tokens must match a captured
pair before any rewrite. Bones, vertex RGB lighting, hybrid vE+Out_Refl, altered
coefficients, unknown alpha variants and unknown source are rejected.

What changes
The original vertex diffuse and primary-only specular response is evaluated per
fragment from interpolated highp world normal and highp camera-to-world vector.
Normalization rescales before inverse square root and leaves exact zero at zero.
The original vertex alpha multiplication/clamp remains before interpolation.
All material, ambient, emissive and directional uniforms retain their names and
types. No position/radius/cone/local-light uniform or texture is introduced.

Quality0 keeps Lambert and RGB clamp. Quality1/2/3 keep the native primary wrapped
diffuse, secondary Lambert, and native shoulder response. All retain ambient .94,
primary spec exponent10, coefficient2, denominator(.72+s), and primary color.
Second and third lights do not acquire a specular term in this candidate.

Legacy quality0/1 reflection moves its existing .31+.69*F*F calculation and
spherical-coordinate lookup to the fragment shader. Qualities2/3 already have
native per-fragment reflection: rrCoat, rrUnit (including its threshold/fallback),
the .015625 view convention, rrDiffuse body and sharpening strength remain
unchanged. rrCoat is applied before the same additive primary specular; the fog
mix remains last. This preserves the authored two-term reflection/spec energy
model instead of adding another light or another coat. RGB interpolation and
precision intentionally change; alpha's expression/order does not.

Resource contract
The candidate uses four conservative varying vectors without fog, five with fog:
Out_Tex0, Out_Color (only alpha carries data), rrpL_Normal, rrpL_View, optional fog.
Out_Spec, Out_Refl and the redundant rrN varying are removed. Too small a budget
returns false with reason varying-budget. Unknown profiles return false.
The standard normal adapter recognizes the rrpL_ family and exact WorldNormal
assignment; standalone candidate generation does not silently invoke it.
car_probe.cpp explicitly applies the separately pinned adapter when requested.

Role and evidence limits
The native static car environment callback has a quality>=2 path through
SetReflMap -> emu_SetEnvMap(mode1) -> bit24. The exact setter/getter/reset native
CPU proof is in research/car-feasibility and covers both ABIs. The packaged
appended material-name classifier is file-backed through PT_LOAD; its bounded
native chain is also executed in36 controlled ARM64 cases. Full callback/startup,
concrete car-part assignment and shader/uniform queue transport remain
unexecuted here. The quality0/1 bit24 captures are valid generic material sources;
this static car callback uses the legacy bit6 path at those qualities. Therefore
this is an Out_Refl family candidate with bounded car-path evidence, not proof
that every car part or every quality level uses it.

Validation at this freeze
The exact compiled ARM64 C++ transform plus current normal adapter passed378
CPU checks in64MiB Unicorn: all24 profiles,4/5-vector budgets, exact coat/diffuse
helper/order checks, unknown/hybrid and coefficient perturbation fallback, NUL,
oversized/empty source, unchanged output on rejection. Allocation high-water was
1,293,360bytes. All24 raw and normal-adapted stage pairs are saved under extracted/
with SHA256 in transform-verification.json. No handwritten GLSL substitute is used.

The VM uses bounded malloc/free and byte/classifier stubs. Fortify's object size
is enforced. Only single-thread static-initialization mutex success/gettid=1 and
atexit suppression are modeled; no concurrency, Android, driver or Game execution
is claimed. No actual GL compile/link/draw, native integration or phone test is
part of this CPU receipt. Independent actualGPU qualification is required.
