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
        # StoreCarLightShadow used to drop upright parked bikes in exterior cameras.
        # Submit the same projected shadow as the moving vehicle at that call site.
        replace(0x6de4dc,"e1010054","0f000014")
        # Camera direction must not turn off illumination in front of the vehicle.
        replace(0x6de54c,"8d020054","1f2003d5")
        # DoHeadLightReflectionSingle: 9 m half-length places the bright core
        # close to the front wheel. The previous 18 m put it far down the road.
        replace(0x6b4c04,"1050261e","1050241e")
        # Limit the single lamp on reflective snow while retaining the nearby footprint.
        for address,reg in [(0x6b4c54,4),(0x6b4c58,5),(0x6b4c5c,6)]:
            replace(address,struct.pack("<I",0x52800000+(168<<5)+reg).hex(),
                    struct.pack("<I",0x52800000+(96<<5)+reg).hex())
    elif name=="Game":
        replace(0x5b9d7a,"51d0","00bf")
        replace(0x5b9db6,"2fdd","00bf")
        replace(0x590c54,"f3ee020a","f2ee020a")
        replace(0x590c72,"a823","6023")
    elif abi=="arm64-v8a":
        # The multiplayer renderer already limits the shadow to nearby vehicles.
        # Keep the distance cutoff, remove the extra camera-facing test and
        # keep half of the lamp RGB on the normal camera to protect reflective snow.
        replace(0x1c50a8,"6cfaff54","1f2003d5")
        replace(0x1c50b4,"08299c52","08008052")
        replace(0x1c50bc,"48dfa772","08e0a772")
    else:
        replace(0x13343c,"a4dc","00bf")
        replace(0x13349c,"48e1fa3e",struct.pack("<f",.5).hex())
    return bytes(out)
