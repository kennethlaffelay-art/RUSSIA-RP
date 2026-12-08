NATIVE HEADLIGHT ENERGY RESEARCH — SOURCE ONLY, NO HOOKS

Both pinned mobile Game ABIs were inspected and executed in bounded Unicorn
memory with synthetic light/RW objects.38 Generate/AddExtra/Remove scenarios
and30 existing EmuLight directional classification scenarios passed.
Only RpLightSetColor, RwMatrixUpdate and RwFrameUpdateObjects are stubs in the
energy fixture. No world/LOS/allocator, Game scene, EGL or GL code is invoked.

Measured mobile energy law (different from desktop reversed plateau code):
  q = distance / radius, strict inside-radius tests.
  scalar totalLighting += (1-q) * (red+green+blue)/3, before cone rejection.
  extra directional RGB = (1-q)^2 * cone * inputRGB.
  cone = max(2*(-0.5-dot(dirTowardLight,beamDirection)),0) for kind1 unless
  source entity equals target entity. Other emitting kinds use cone1.
  At distance0 scalar is added, but no directional vector is generated.
  Antilight kind2 multiplies the returned attenuation by q; fog kinds3/4 skip.
Input RGB already includes the camera-distance fade from native AddLight;
that earlier law remains separately proved in lighting/headlights.

Actual AddAnExtraDirectionalLight selects strongest maxRGB into two reusable
slots outdoors, three when CGame::currArea!=0. It sets actual light enable bits
and writes the negative normalized light direction into synthetic RW frames.
Remove disables all three and resets active count. The tests cover radius/
cone/owner/zero distance/antilight/fog/slot replacement and null scalar output.

Existing material path and double-count risk:
SetupLighting calls Generate for entities/peds/cars/objects. CEntity passes a
null scalar and scales the returned antilight multiplier; physical subclasses
also accumulate scalar into an existing entity field. This report does not
claim every scalar is directly ambient. The generated RW directional RGB is
already an energy contribution, so blindly adding the same spotlight again
in a fragment shader can double that diffuse energy.

No-new-world-hook next step is possible but narrower than a true spotlight:
Native ReevaluateLightingFlags classifies existing directional EmuLights into
bits0x2000/0x4000/0x8000 and existing light type-index storage. Third directional
is enabled only when GetMobileEffectSetting>=1.30 controlled native cases
verify0..4 active lights and quality0/1/3 on both ABIs. Real RW-world->EmuLight
copy and live quality state are not executed by those controlled tests.

48 controlled MP builder + Game rewriter captures include actual DirLight2/3
uniforms for static and skinned families. Existing9 directional and28skin
allowlists contain only primary RGB/direction (+same-RGB skin backlight), and
the45 valid old environment fixtures contain no Dir2/3. Multi-directional
specular captures therefore need a new strict candidate path; the existing
generic environment transform rejects specular use of r outside its block.
This is a current coverage gap, not evidence that native extra lights are lost:
the original program remains the fallback.

Relocating EXISTING Dir2/3 Lambert terms from vertex to fragment preserves
native center-distance attenuation, cone, slot ordering and uniform transport
without an additive second copy. It improves interpolated normal response.
It cannot produce true per-fragment positional/radius/cone variation: those
positions/radii are not present in the existing directional uniforms.
Primary specular semantics must remain primary-only; do not invent extra
specular lobes or apply primary wrap to secondary Lambert terms.

Producer/uniform/queue limits:
The exact native path exposes RW-light conversion, EmuShader::Select virtual
uniform updates, and RQ select consumer glUniform calls in the static proof.
The complete native world->EmuLight->RQ payload snapshot was not executed as
one end-to-end live flow. Extending existing uniform-backed shader sources
avoids NEW world hooks/data transport, but needs exact-profile GPU/rollback
qualification and actual ARM Game validation. New point/spot positions would
still require independent snapshot/lifetime/queue-generation closure.

No production APK/runtime/lighting allowlist or asset qualification was changed.
New multi-directional source-only candidate is separate, not enabled in2.4.0.
