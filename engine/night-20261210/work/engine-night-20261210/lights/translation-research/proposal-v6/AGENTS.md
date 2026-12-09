# V6 relative spotlight proposal

Root approved this isolated V6 implementation after the measured translation
failure and explicit design review. This directory is the only writable shader
proposal area. V4/V5, their failures, all production stages and other agents'
validation directories remain immutable.

CameraOrigin and ObjectOriginRelative are new LAB-only vec3 uniforms. They have
no native fixed IDs or proven producer/queue path. Snapshot ownership/generation
and affine finite matrix requirements are explicit activation gates. Preserve
native geometry/alpha/fog and the V4/V5 point-role path, especially mask0.
