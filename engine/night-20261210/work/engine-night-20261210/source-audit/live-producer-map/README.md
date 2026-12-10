Current native producer/queue map — bounded read-only research

This joins existing2026-12-08 light ABI, light-energy and world/HUD queue audits
to the EXACT libGame bytes packaged in full2.4.6. Both current ZIP Game members
were rehashed against the already-existing frozen library files. No whole APK or
Game library was copied/extracted. Closed Game bodies remain external native
prerequisites, outside sourceBinding/source recovery payloads. The sealed APK
hash is a prior static-build binding; this audit rehashes only its two Game
members. It executes no Game code, Unicorn, Android, GL, hook or patch.

Concrete facts

- CPointLights::NumLights is an exported4-byte object on BOTH current ABIs.
  aLights has1536bytes on ARM32 and1792 on ARM64. Existing exact-native synthetic
  ABI proof demonstrates32 records of48/56bytes and the AddLight signature with
  the extra CEntity*. ReVC reference declares int16 NumLights,44-byte records
  and no entity argument. It is not a drop-in SA/CRMP ABI.
- The reused ABI proof establishes first10float record fields: world position,
  direction, radius and effective RGB. Entity pointer begins at byte40; the
  three kind/fog/shadow bytes follow the4/8-byte pointer. These are pinned
  observations of this exact binary, not a new live capture API. The old proof
  uses synthetic mapped camera/state, not a physical Game frame.
- Native AddLight already applies camera-distance acceptance/fade. A future
  snapshot must preserve the native accepted/effective records and respect
  semantic light types. Direction/type must not be blindly relabelled as a new
  spotlight/cone or all anti-light/fog-only records treated as positive lamps.
  Native selection/legacy energy handoff remains the separately pinned proof.
- CPointLights::Init resets cached map reads/results/NextCachedValue; its name
  does NOT establish a per-frame NumLights reset. The earlier exact call audit
  resolves its caller as CMovingThings::Init. The correct global-light snapshot
  boundary/reset writer is still UNPROVEN here and must be established before
  creating a live frame lease.
- CTimer::m_FrameCounter and m_snTimeInMilliseconds are exported4-byte values.
  They are candidate observation fields, not ready-made camera/program/renderer
  generation leases. Camera/render/mirror passes can differ within one frame.
- TheCamera exports3328bytes on ARM32 and3504 on ARM64. The short
  emu_GetCameraPosition getter resolves through FILE relocations to the separate
  12-byte emu_cameraPosition export on both ABIs. Its relationship to the
  gameplay camera/current pass and update
  ownership are NOT established. Dirty flag and pointer existence do not prove
  a coherent per-draw camera snapshot.
- _rwOpenGLCameraBeginUpdate statically calls RwFrameGetLTM and the emulated
  matrix-mode/load-identity/multiply path to construct camera state. CGame::Process
  contains CCamera::Process call sites; Idle schedules scene, mirrors, camera
  updates and later2D work. Static call sites are not a trace or proof that all
  branches execute in that order on each frame.
- ES2Shader::SetMatrixConstant takes RQShaderMatrixConstantID and a float pointer,
  compares/copies matrix state and marks it dirty. ES2Shader::Select serializes
  selected shader constants into RenderQueue. RQ_Command_rqSelectShader calls
  glUseProgram plus scalar/vector/matrix GLuniform functions. This is the
  candidate native handoff chain, not permission to invent native constant IDs.
  The semantic ObjMatrix enum mapping, exact per-pass camera snapshot and all
  queue payload/lifetime/version guarantees are UNPROVEN by this map.
- RQMatrix::Identity is a68-byte exported object on both ABIs; native CMatrix
  objects also have ABI-specific extra fields. Neither is automatically a
 64-byte LAB mat4/RwMatrix alias. Prefer proving the actual submitted canonical
  matrix payload over blindly copying an entity CMatrix memory layout.
- RQDrawIndexed/NonIndexed serialize draw arguments into the queue; their command
  consumers bind attributes/textures and call glDrawElements/glDrawArrays.
  Pointer-shaped indexed arguments can be GPU offsets or CPU data depending on
  state. They do not authenticate an owned vertex/index byte span or revision.
  Vertex/index create/update/select/CPU commands are exported but immutable
  buffer provenance, stride/offset/draw-range capture and skin deformation are
  still separate work.
- RenderQueue::Initialize calls OS_ThreadUnmakeCurrent and OS_ThreadLaunch;
  Process dispatches command handlers, with mutex/semaphore paths visible.
  Crucially RQ_CheckThread is ONLY ret on ARM64 and bx lr on ARM32. Calling it
  supplies NO actual thread/context validation in these binaries. Process can
  also be reached by producer-side queue paths depending on configuration.
- ES2Shader::activeShader is an exported4/8-byte pointer. It is not a globally
  unique GLuint/source/context generation. Native reuse/retirement/context loss
  must be mapped before attaching the isolated backend's ownership policy.

The existing production material bridge targets ES2Shader::Build and glLinkProgram
for source/link transformations. Its existence is not the missing V7 uniform
consumer or renderer snapshot producer. Fourteen LAB logical objects/48 lanes
must not be reinterpreted as native RQ enum IDs or injected into unknown packets.
Native GenerateLightsAffectingObject already feeds legacy lighting state. A
future world-light producer must also prove per-profile channel meaning and
avoid counting the same native dynamic contribution twice; merely copying
the first three raw lights is not that proof.

Required next integration gates

1. Establish the exact same-pass light boundary/reset and supported source light
   semantics; copy immutable accepted records and select up to3 deterministically
   without corrupting native light energy/material behavior.
2. Capture actual submitted camera/object matrices with frame/pass/context/source
   generation leases at the native producer boundary; never read later globals
   while consuming earlier queued draws.
3. Establish renderer-owned immutable vertex/index bytes and all updates/lifetimes,
   array layouts/draw ranges/skin pose identity; compute static bounds only where
   the static-buffer contract applies. The LAB mesh parser cannot prove these.
4. Prove real program creation/locations/source ownership and context-thread sink,
   ordered retirement/context loss/foreign writes and safe original fallback.
5. Produce truthful raster/helper/material and actual shader/driver/camera error
   envelopes. Unknown certificates keep the new cull OFF/keep all lights.
6. Only after independent same-frame native integration qualification may the
   V7/mesh/cache/cull LAB components be considered for Game activation. Current
   static symbol/call evidence is not runtime compatibility, safety, FPS or
   physical-phone image quality proof.

Reused old proofs remain immutable. Fresh disassembly is limited to selected
file-backed functions and may include Thumb literal pools after return; such
trailing bytes are not asserted executable. No raw runtime address is probed.
The research hard stop is2026-12-10T01:20:00Z; this map can be finalized earlier.
