"""Tune only the existing road-light draw passes of the pinned Moscow release."""
import hashlib
import struct

DIGESTS={
    ("arm64-v8a","Game"):"f426f7aad5ba1a7dba4f66e29b45c191b86b7318127ebc3afc9851d73a2de2f9",
    ("arm64-v8a","multiplayer"):"5810f93508f22c600858d615e6a2c7f2fdff3a1e67c8c6825134ed0b18f91e9b",
    ("armeabi-v7a","Game"):"fc57afcc3c45176664320d2c96f1b989b667d908a31baba3c413f4346eba84ae",
    ("armeabi-v7a","multiplayer"):"1612403ebcbff7fe03d1b81a034f787a319942c47b17e0d6c25462b83784d117",
}


def headlights(original,abi,name):
    if hashlib.sha256(original).hexdigest()!=DIGESTS[abi,name]:raise ValueError("Unexpected lighting renderer")
    out=bytearray(original)
    def replace(at,old,new):
        before=bytes.fromhex(old);after=bytes.fromhex(new)
        assert len(before)==len(after) and out[at:at+len(before)]==before,(name,abi,hex(at))
        out[at:at+len(before)]=after
    if name=="Game" and abi=="arm64-v8a":
        # This release generates the displayed beam at runtime in addition to the
        # fallback particle raster. Correct the three colour curves independently.
        for addr,reg,old,new in [(0x812740,15,255,164),(0x812744,16,240,183),(0x81275c,17,216,229)]:
            def mov_float(value):
                high=struct.unpack("<I",struct.pack("<f",value))[0]>>16
                return struct.pack("<I",0x52a00000+(high<<5)+reg).hex()
            replace(addr,mov_float(old),mov_float(new))
        # StoreCarLightShadow used to drop upright parked bikes in exterior cameras.
        # Submit the same projected shadow as the moving vehicle at that call site.
        replace(0x6de4dc,"e1010054","0f000014")
        # Camera direction must not turn off illumination in front of the vehicle.
        replace(0x6de54c,"8d020054","1f2003d5")
        # Both forward passes take their centre and length from the half-length.
        # The twin pass previously centred its texture 18 units past the bumper.
        replace(0x6b4c04,"1050261e","10d0221e")  # single, 5.5
        replace(0x810fa4,"1050261e","1010231e")  # pair, 6
        replace(0x6b4cdc,"05d0221e","0590201e")  # reduce lateral spread
        for address in (0x6b4c54,0x6b4d48):
            for channel in range(3):
                reg=4+channel
                replace(address+4*channel,struct.pack("<I",0x52800000+(168<<5)+reg).hex(),
                        struct.pack("<I",0x52800000+(100<<5)+reg).hex())
    elif name=="Game":
        for addr,old,new in [(0x65e0d4,255,164),(0x65e0cc,240,183),(0x65e0d0,216,229)]:
            replace(addr,struct.pack("<f",old).hex(),struct.pack("<f",new).hex())
        replace(0x5b9d7a,"51d0","00bf")
        replace(0x5b9db6,"2fdd","00bf")
        replace(0x590c54,"f3ee020a","f1ee060a")
        replace(0x65c426,"b3ee026a","b1ee086a")
        replace(0x590d44,"b1ee065a","b0ee045a")
        replace(0x590c72,"a823","6423")
        replace(0x590d7a,"a821","6421")
    elif abi=="arm64-v8a":
        # The multiplayer renderer already limits the shadow to nearby vehicles.
        # Keep the distance cutoff, remove the extra camera-facing test and
        # keep half of the lamp RGB on the normal camera to protect reflective snow.
        # The forward rr_low_ projection already receives neutral RGB from
        # Game. Keep those channels instead of replacing them with server tint.
        replace(0x1b23e8,"d94a0014",struct.pack("<I",0x14000000+((0x1c4f80-0x1b23e8)//4)).hex())
        replace(0x1c50a8,"6cfaff54","1f2003d5")
        replace(0x1c50b4,"08299c52","08008052")
        replace(0x1c50bc,"48dfa772","08e0a772")
    else:
        # Same forward-texture match and camera/visibility path as ARM64.
        replace(0x1239f2,"0ff075bc","0ff08cbc")
        replace(0x13343c,"a4dc","00bf")
        replace(0x13349c,"48e1fa3e",struct.pack("<f",.5).hex())
    return bytes(out)
