SOURCE-ONLY MULTI-DIRECTIONAL PER-FRAGMENT CANDIDATE — NOT IN RELEASE2.4.0

API: rrp::materials::makeMultiDirectionalCandidate(vertex, fragment,
maxVaryingVectors, Candidate&, const char*& reason).
Caller header: multi_transform.h. This is portable C++17 source transformation,
with no EGL/GLES calls, native light hooks, new lamp sources or global state.

Exact scope:20 deduplicated captured pairs from32 controlled MP-builder/Game-
rewriter pairs, flags6042/6062/e042/e062 and fog6442/6462/e442/e462 at Game
quality0/1/2/3. Only static unskinned two/three-directional specular families
are accepted. Primary-only, skinned, Out_Refl, altered or unknown families
remain the original caller's fallback. Numeric author coefficients are not
parameterized. Token-equivalent comments/whitespace follow the existing
strict matcher behavior; NUL, malformed comments and source budgets reject.

What moves:
The original primary and secondary/tertiary Lambert response, existing primary
specular and environment reflection are evaluated using fragment-normalized
normal/view varyings. Existing Out_Spec and vE varying slots are reused; the
count does not increase. Native DirLight2/3 direction/color uniforms are
declared in fragment with the same names/types/precisions. No new uniform
source, positional field, buffer tag, world hook or extra light is added.

Preserved semantics:
  * Native per-object center attenuation/cone/slot selection is already folded
    into the existing directional RGB; it is not added a second time.
  * Diffuse terms sum in original order before multiplication by MaterialDiffuse.
  * Only primary diffuse uses the existing rrWrap when present. Secondary and
    tertiary terms keep max(dot(normal,direction),0) exactly.
  * Specular remains PRIMARY ONLY, with original exponent10, factor2 and .72
    shoulder denominator. No extra secondary specular lobe is invented.
  * Ambient .94, emissive, original shoulder .75/1.6, Fresnel .31/.69,
    environment coefficient, texture/fog/alpha/skinning exclusion are preserved.
  * Interpolated normal/view normalization is bounded exactly as in the
    qualified lighting_transform baseline; varying budgets are checked before
    output mutation. Rejected candidates leave caller output untouched.

Normal matrix adapter:
The rrpL_ family prefix and exact WorldNormal assignment are deliberately
retained for the frozen root normal_math::improveNormalMatrix(Candidate&)
gate. The standalone fixture calls and checks this adapter after the strict
candidate succeeds. A future wrapper can follow that same two-call order,
then retain the established compile/link rollback path. No production wrapper
or normal_math source was changed here. The producer fixture uses identity
object matrices; independent nonuniform/mirror tests require their own receipt.

Laboratory fixture:
multi-directional-fixture --gles N --out NEW_PREFIX (N2 or3)
Actual GLES execution is assigned to independent QA; build-report.json alone
only proves the official NDK x86_64/API26 build and exact source pins.
The fixture checks every profile against original flat-normal output and a
CPU curved-normal RGB/alpha oracle. Separate cases turn off primary, ambient,
emissive, environment and specular energy, then test L2-only, L3-only, combined
L2+L3 and negative L2 dot with distinct RGB/directions. No-lights/emissive-only
disables all three colors. Fog oracles retain its native .92 maximum blend.
Unknown tokens, coefficients, preprocessor, NUL, varying budget and repeated
transformation cases test strict fallback without changing thresholds.

Reproduce source/build in order:
  python capture_fog.py
  python generate_candidate.py
  python extend_fixture.py
  python build_multi.py
Baseline energy capture inputs remain pinned and untouched in the sibling
headlight-energy-research folder. Build uses official NDK r27d.

This improves normal interpolation for existing native headlight-derived
directional lights. It does NOT implement a true positional per-pixel spotlight,
new distance/cone samples, shadows, HDR scene transport or actual Game FPS.
Production2.4.0 renderer/APK/assets and their existing seals are unchanged.

Observed standalone qualification (exact frozen source7a30c34e): independent
actual GLES2 and GLES3 passed2470 base checks per API, plus3991 checks per API
in the independent matrix extension. The matrix suite repeats the base checks;
these counts are not disjoint coverage. Nonuniform/mirror/shear inverse-T and
zero-normal controls passed. ARM32/64 compile-only receipt is separate. See
multi-directional-qualification.json and the independent prototype receipt.
This standalone seal does not qualify the copied next-integration GL wrapper
or an APK update; those require their own exact-source receipts.
