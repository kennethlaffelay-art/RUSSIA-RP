"""Compare camera-matched road pixels in front of the stationary QA scooter."""
from pathlib import Path
import json
import sys
import subprocess
from zipfile import ZipFile
from PIL import Image

def measure(root,off,on,off_again,bounds,name):
    from PIL import ImageChops
    imgs=[Image.open(root/f"world-{n}.png").convert("L") for n in (off,on,off_again)]
    w,h=imgs[0].size
    rect=tuple(round(v*s) for v,s in zip(bounds,(w,h,w,h)))
    before,lit,after=[im.crop(rect) for im in imgs]
    # Require the same road pixels to brighten and then darken when switched off.
    gain=ImageChops.darker(ImageChops.subtract(lit,before),ImageChops.subtract(lit,after))
    count=sum(gain.histogram()[10:]);fraction=count/(gain.width*gain.height)
    print(name,rect,count,f"{fraction:.2%}",flush=True)
    if fraction<.012:raise ValueError("Insufficient repeatable road illumination in "+name)
    return dict(name=name,area=list(rect),litPixels=count,fraction=fraction)

if __name__=="__main__":
    root=Path(sys.argv[1])
    with ZipFile(sys.argv[2]) as apk:
        endpoints=json.loads(apk.read("assets/classic9/endpoints.json"))
    installed={}
    for path,accepted in endpoints.items():
        result=subprocess.check_output(["adb","shell","sha256sum","/sdcard/RRM9/"+path],text=True).split()[0]
        installed[path]={"actual":result,"verified":result in accepted}
    (root/"installed-map.json").write_text(json.dumps(installed,indent=2))
    print(json.dumps(installed,indent=2),flush=True)
    assert len(installed)==5 and all(r["verified"] for r in installed.values())
    checks=[measure(root,1,2,3,(.28,.29,.72,.53),"behind"),
            measure(root,4,5,6,(.32,.42,.75,.68),"side"),
            measure(root,10,11,12,(.25,.48,.75,.81),"rider")]
    (root/"scooter-road.json").write_text(json.dumps(checks,indent=2))
