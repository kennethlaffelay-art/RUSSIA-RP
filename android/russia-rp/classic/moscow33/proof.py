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
    rgb=Image.open(root/f"world-{on}.png").convert("RGB").crop(rect)
    clipped=sum(delta>=10 and min(color)>=246 for delta,color in zip(gain.getdata(),rgb.getdata()))
    ratio=clipped/max(1,count)
    print(name,"white fraction",round(ratio,4),flush=True)
    if ratio>.13:raise ValueError("Snow highlight clipping in "+name)
    return dict(name=name,area=list(rect),litPixels=count,fraction=fraction,clippedFraction=ratio)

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
    assert len(installed)==8 and all(r["verified"] for r in installed.values())
    checks=[measure(root,1,2,3,(.28,.29,.72,.53),"behind"),
            measure(root,4,5,6,(.32,.42,.75,.68),"side"),
            measure(root,10,11,12,(.25,.48,.75,.81),"rider")]
    checks.append(measure(root,13,14,15,(.24,.18,.76,.82),"car"))
    from PIL import ImageChops
    samples=[(1,2,3,(.28,.29,.72,.53)),(4,5,6,(.32,.42,.75,.68)),
             (10,11,12,(.25,.48,.75,.81)),(13,14,15,(.25,.20,.75,.76))]
    for check,(before,on,after,box) in zip(checks,samples):
        frames=[Image.open(root/f"world-{i}.png").convert("RGB") for i in (before,on,after)]
        gain=ImageChops.darker(ImageChops.subtract(frames[1],frames[0]),ImageChops.subtract(frames[1],frames[2]))
        w,h=gain.size
        region=gain.crop(tuple(round(s*f) for f,s in zip(box,(w,h,w,h))))
        lit=[v for v in region.getdata() if min(v)>=12]
        assert len(lit)>200,("Missing headlight projection",check["name"])
        channels=[sum(v[i] for v in lit)/len(lit) for i in range(3)]
        check["rgbGain"]=channels
        print(check["name"],"RGB road-light gain",channels,flush=True)
        if min(channels)/max(channels)<.73:raise ValueError("Visible road tint in "+check["name"])
        if check["name"]=="car":
            def coverage(top,bottom):
                band=gain.crop((w//3,round(h*top),2*w//3,round(h*bottom))).convert("L")
                return sum(band.histogram()[10:])/(band.width*band.height)
            near,far=coverage(.36,.7),coverage(.06,.24)
            check["nearCoverage"],check["farCoverage"]=near,far
            assert far<max(.004,near*.10),("Beam extends beyond the near road",near,far)
    with ZipFile(sys.argv[2]) as apk:
        assert not any(n.startswith("assets/classic9/terrain/") for n in apk.namelist())
        for n in apk.namelist():
            if n.endswith(".dex"):
                assert b"Lcom/russiarp/map/RoadRadar;" not in apk.read(n),n
    # Positive controls prove the same scene can actually display each text colour.
    def color_counts(stage):
        with Image.open(root/f"world-{stage}.png") as im:
            w,h=im.size
            pixels=im.convert("RGB").crop((w//4,h//4,3*w//4,4*h//5)).getdata()
            pink=sum(r>170 and b>170 and g<100 for r,g,b in pixels)
            cyan=sum(g>170 and b>170 and r<100 for r,g,b in pixels)
            return pink,cyan
    observed={i:color_counts(i) for i in range(16,21)}
    print("Storefront colour controls",observed,flush=True)
    empty=observed[16]
    assert observed[20][0]>empty[0]+15,("Missing unrelated control label",observed)
    assert observed[19][1]>empty[1]+15,("Missing store name",observed)
    for frame in (17,18):
        assert observed[frame][0]<=empty[0]+4,("Entrance instruction visible",frame,observed)
    assert abs(observed[18][1]-observed[19][1])<=max(12,observed[19][1]*.15),("Store name changed",observed)
    for filename in ("join-window.txt","minimap-window.txt","map-window.txt","menu-window.txt"):
        tree=(root/filename).read_text()
        assert "RoadRadar" not in tree and "Закрыть карту" not in tree and "Навигация" not in tree
    map_xml=(root/"map-window.txt").read_text()
    legend_xml=(root/"menu-window.txt").read_text()
    assert "PlacesView" not in (root/"join-window.txt").read_text()
    assert "PlacesView" in (root/"minimap-window.txt").read_text()
    assert "Раскрыть легенду" in map_xml
    assert "Свернуть легенду" in legend_xml and "Государственные фракции" in legend_xml
    for tree in (map_xml,legend_xml):
        assert "PlacesView" not in tree and "Сервер МОСКВА" not in tree
    pause=root/"pause-window.txt"
    if pause.exists():
        assert "PlacesView" not in pause.read_text()
    closed=(root/"map-closed.txt").read_text()
    assert "SurfaceView" in closed and "легенду" not in closed and "RoadRadar" not in closed
    (root/"scooter-road.json").write_text(json.dumps(checks,indent=2))
    from PIL import ImageDraw, ImageFont
    labels=[("before-game.png","Выбор сервера"),("minimap-before.png","Мини-карта в игре"),
            ("scene-22.png","Штатная карта"),("scene-23.png","Легенда на штатной карте"),
            ("scene-18.png","Вывеска магазина"),("scene-7.png","Управление транспортом")]
    sheet=Image.new("RGB",(1280,3*392),(26,28,35))
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",18)
    pen=ImageDraw.Draw(sheet)
    for i,(file,title) in enumerate(labels):
        x=(i%2)*640;y=(i//2)*392
        with Image.open(root/file) as im:
            sheet.paste(im.convert("RGB").resize((640,360),Image.Resampling.LANCZOS),(x,y+32))
        pen.text((x+12,y+4),title,font=font,fill=(252,252,255))
    sheet.save(root/"Moscow-1.7.36-Android.jpg",quality=91)
