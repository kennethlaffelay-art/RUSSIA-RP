NATIVE RW WORLD -> EMULIGHT HANDOFF: ISOLATED RESEARCH, FROZEN 14-CASE PROOF

handoff-proof.json executes existing ARM64 Game instructions from the signed
2.4.3 APK (Game SHA89b7cc2d...) in one bounded64MiB Unicorn address map.
It advances the previously missing transport boundary:

native GenerateLightsAffectingObject/AddAnExtraDirectionalLight/RpLightSetColor
 -> selected synthetic RW lights + generated frame modelling direction
 -> finite identity-root model-to-LTM synchronization stub
 -> actual _rwOpenGLLightsGlobalLightsEnable world-list traversal
 -> actual RwFrameGetLTM/emu_glLightfv/emu_glLightf/emu_glEnable/GetLight
 -> actual ReevaluateLightingFlags/GetLightByType and native type ordering.

Only three functions are stubbed: RwMatrixUpdate (finite identity-root matrix
flags), RwFrameUpdateObjects (64byte modelling-to-LTM copy, no hierarchy), and
GetMobileEffectSetting (controlled0/3). GetCurrentObjectMatrix and
RwFrameGetLTM themselves execute their native instructions with seeded
identity object matrix/native stack index0 and root-frame dirty flags clear.
The synthetic world list includes one optional reserved primary sun and three
reusable extra-directional RW objects, linked by the observed ARM64 offsets.

Fourteen scenarios cover zero lights, quarter/half/three-quarter distance,
zero distance, beam center/away/boundary, outdoor2/indoor3 slot replacement,
sun plus extras at quality0/3, light-mask0, and native Remove+world rewalk.
RGB is compared to the existing independently derived energy law; final
native generated RGB, frame direction, EmuLight storage and selected indices
are checked. These transport cases use an identity matrix and an axis-aligned
toward-light vector; this is not arbitrary matrix/coordinate-space coverage.

The handoff exposes an existing native factor: emu_glLightfv multiplies RW
diffuse RGB by1.5. Generated frame-at is negated into the directional EmuLight
position with w=0. This is native inherited behavior, not a new extra shader
light or additional energy introduced by this research.

The generated slot capacity and shader cap are distinct: outdoors2/indoors3
generated extras can become EmuLights; primary sun plus3extras gives4 active
EmuLights, while quality3 selects only the first3 directional indices and
quality0 only the first2. The presence of a sun/light list in an actual world
is not inferred from these seeded cases.

No new hooks, GOT patch, runtime/APK modification, actual Game process/world,
Android/physical driver, EGL/GL call or image/FPS test occurs. In particular,
EmuShader::Select, its RenderQueue payload and the uniform consumer are NOT
executed by this14-case proof. Any follow-on uniform-stage experiment must
use a separate script/report and preserve this source and receipt unchanged.
