PINNED MOBILE SKY / CLOUD / SUN / TIMECYCLE RESEARCH — NO RUNTIME FEATURE

Status: research only. No native hooks installed, no Game/cloud initialization
performed, no production APK/cache/renderer files edited. All native execution
below is bounded Unicorn instruction emulation with synthetic mapped state.

Exact evidence in ARM64 and ARM32 Game from signed baseline 2.3.0:

1. CGame::Process calls Weather::Update, Clouds::Update, TimeCycle::Update,
   Coronas::DoSunAndMoon and Coronas::Update. TimeCycle::Update passes the
   current camera position and the exported220-byte m_CurrentColours object
   to CalcColoursForPoint. The latter constructs and interpolates CColourSet
   values; the interpolation's full world/vehicle/weather behavior is not
   emulated by this work.

2. The exact CColourSet(hourIndex,weatherIndex) constructor was executed in
   both ABIs against synthetic exported byte tables. Twelve sky/sun fields
   at six table locations per ABI passed144 exact value comparisons. Native
   index is23*hourIndex+weatherIndex (8 time rows,23 weather columns). Sky top
   uint16 RGB fields are+0x24/26/28; bottom+0x2a/2c/2e; sun core+0x30/32/34;
   corona+0x36/38/3a. These offsets are measured in these pinned binaries,
   not copied from a desktop entity layout. Constructor writes stayed within
   the220-byte object; source tables were unchanged.

3. Idle calls DoRWStuffStartOfFrame_Horizon before RenderScene and HUD.
   Horizon uses current sky-top low bytes for RwCameraClear, begins camera
   update and invokes CClouds::RenderSkyPolys. That emits camera-relative
   gradient bands via SetUpOneSkyPoly, then BrightLights' shared geometry
   buffer flush. The height/underwater horizon blend is retained in native
   instructions in native-sky-proof.json; no replacement was installed.

4. An official NDK typed caller invoked the exact four-Vec3/six-uint8 sky
   helper in both ABIs. Six synthetic cases passed: four36-byte vertices;
   first two use the first RGB triplet, next two the second, alpha255;
   original normal bytes untouched, UVs zero; indices0,2,1,1,2,3. Native
   TempVertexBuffer, index-list and counter objects are exported with sizes.
   The helper itself does not validate buffer capacity; a future adapter
   would need the original caller's bounded buffer contract.

5. BrightLights' geometry flush passes TempVertexBuffer through
   RwIm3DTransform -> RxPipelineExecute and indexed primitive type3, with
   transform flags1. This is the ordinary immediate pipeline, not a special
   sky material. Exact node getters return OpenGLImmInstance.csl and
   OpenGLSubmitNoLight.csl. The bounded submit body calls emu_glBegin,
   emu_glColor4ubv, emu_glVertex3fv and, on relevant branches, texcoords/end.
   emu_glEnd calls EmuShader::AssignShader; EndInternal queues the vertex
   buffer/description and RQDrawNonIndexed. This research does not initialize
   the complete RxPipeline or observe a real queued Game draw.

6. Cloud initialization argument capture gives the same four texture/mask
   pairs in both ABIs: cloud1/no mask, cloudmasked/no mask, lunar/lunarm,
   cloudhigh/cloudhighm. Every TXD/texture/initialization callee was replaced
   by a documented controlled stub; real textures were not loaded or changed.
   Clouds::Render uses shared projected sprites and some Im3D geometry.
   DoSunAndMoon registers sun corona identifiers1/2, using the current sun
   vector/timecycle colors. Coronas later render through shared sprite paths.

Sky cannot safely be identified from generic unlit GLSL text, a primitive's
shape, brightness, texture name alone, or glDraw return address. Sky gradient,
cloud/sun sprites, other world effects and HUD can share color/texture program
families. Eight exact controlled builder+Game-rewriter captures for generic
flags0x10/0x30 show GlobalColor/Out_Color, not a sky-specific uniform/tag. These
are controlled comparison families; actual Game sky program flags are NOT
established by that capture. Threaded RQ identity/lifetime has the same open
reuse/reset closure noted in world/handoff.json. Bridge remains OFF.

Concrete next graphics step:
  A. Inventory the four named authored cloud/moon textures and actual CRMP
     time/weather inputs. Keep resource identity and existing world styling.
  B. Build an owned GLES2/3 sky-only lab pass with explicit program role,
     verified TimeCycle colors, bounded sun direction and weather snapshot.
     Compare smooth multi-band horizon/atmospheric scattering and cloud edge
     sampling over day/night/overcast/underwater cases with unchanged geometry
     coverage and alpha; use actual authored cloud pixels. No global boost.
  C. Before runtime integration, prove producer-origin-to-exact-GPU-program
     association, immutable per-draw state, complete queue reuse/reset/Kill
     closure, EGL/context ownership and isolated sky/HUD roles. Neither
     generic shader matching nor a new wait/Flush is an acceptable substitute.
  D. Only after independent synthetic ABI/GPU and live ARM Game validation,
     consider enabling a scoped adapter with strict original fallback.

Files: native-sky-proof.json (disassembly/call chains), sky-abi-verification.json,
timecycle-field-verification.json, immediate-pipeline-proof.json,
cloud-resource-proof.json, controlled-shader-proof.json, and the final
sky-research-seal.json. Scripts compile/run only in this owned directory.
The shader captures are evidence, not an installed sky improvement, GPU
qualification, physical-phone benchmark or future rendering promise.
