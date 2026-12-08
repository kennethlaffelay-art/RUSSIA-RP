MP -> GAME TEXTURE LOADER COMPATIBILITY RESEARCH — FROZEN, READ ONLY

Pinned full2.4.0 APK58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6.
Game and multiplayer bytes match the existing2.3.0 source pins in both ABIs.
No APK, native renderer, source cache, asset qualification or production pack
was changed. This work adds no native hooks or flag assignments to a live Game.

Concrete allocation/OOB hypothesis examined:
MP TextureListing::GetMipCount may return1 when disableMipChainForce is1,
whereas Game's corresponding count predicate returns the declared full chain.
Would MP allocate/decode a short level-zero buffer but Game upload the full chain?

Result in the explicitly tested models: no such underallocation/OOB occurred.

Pure exact-native predicate coverage (both ABIs):
  * All243 sealed DXT candidate records were checked by their immutable hashes.
  * MP GetSegSize takes a GL-format enum and returns compressed BLOCK size,
    not the entire mip size. MP GetRLESegSize agrees with that block size.
  *2094 Game GetMipSize calls per ABI match every candidate level and the MP
    block formula, including minimum BC blocks and small tail dimensions.
  * Game GetTotalSize equals the FULL decoded record length for every record
    and covers all previously captured actual Game upload read ranges.

Exact MP bridge findings:
  * MP GetTotalSize calls dlsym(CHook::lib,
    "_ZNK14TextureListing12GetTotalSizeEv") and tail-forwards its this pointer.
    CHook::lib is a library HANDLE; g_libGTASA is a separate load-base value.
  * MP CreateRaster does not use dlsym: it tail-jumps through g_libGTASA to
    base+0x2851dc on ARM64 or base+0x1e8cf9 Thumb on ARM32. Those are exactly
    the pinned Game TextureListingContainer::CreateRaster entrypoints.
  * MP GetSegSize is a pure arithmetic format predicate. MP TextureListing
    and TextureDatabaseEntry InjectHooks functions are RET-only in these bytes.
  * MP LoadDataFile's actual instruction path stores delegated GetTotalSize,
    rounds allocation by RLE block size, adds64 padding bytes, and passes the
    stored FULL size as RLE output length. This callsite was inspected, not
    executed as a complete file/stream loader by this report.

Combined exact MP/Game instruction coverage:96 cases total,48 per ABI:
12 real unique-format/dimension headers x force0/1 x two explicit binding models.
  A. Game-local GetMipCount GOT binding: full-chain uploads for force0 and1.
  B. Deliberately preempted Game count GOT -> MP predicate: force0 uploads the
     full chain; force1 uploads only level0. Allocation remains full-sized.
Every delegated allocation equals decoded bytes. Every native computed upload
size, pointer range and uploaded byte hash matches the decoded buffer; canaries
after that buffer remain intact. Calls return normally within their budget.

Controlled boundary, not a real loader/driver claim:
  * CHook::lib is explicitly a synthetic pinned Game-only handle. dlsym is a
    controlled symbol lookup returning that Game's exact function. Game load
    bias is synthetic. Optional GOT preemption is deliberately modeled, not
    asserted as the real Android symbol binding order.
  * Native Game allocation predicates and raster upload loop execute unchanged.
    RwRaster/RQTexture object creation and virtual GPU upload/mode calls are
    finite stubs. No compressed driver fallback or actual Game scene is run.
  * The complete MP file/TDB-array/RLE streaming path, external patches and
    all startup/quality-setting writes to disableMipChainForce are not closed.
    ELF BSS initial0 and a conservative static read-only reference scan do
    not establish that flag's value after startup.
  * Safety in these models does not prove runtime mip use. Explicit force1
    preemption demonstrates a safe level-zero-only outcome is also possible.

Files: loader-static-proof.json, size-compatibility-proof.json,
combined-bridge-proof.json and mp-loader-seal.json. Scripts/inputs are pinned
by the seal. Earlier force0/1 predicate/static-reference research remains
separate under assets-next/mip-force; its runtime limitations are unchanged.
