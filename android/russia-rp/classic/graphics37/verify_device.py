"""Verify the hashes actually loaded on Android and inspect the recorded drive."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageChops,ImageStat,ImageDraw,ImageFont

root,checks=map(Path,sys.argv[1:3])
world_dir=sys.argv[3] if len(sys.argv)>3 else 'RMHD'
assert world_dir in ('RMHD','RMLT')
def shell(*args):return subprocess.check_output(['adb','shell',*args],text=True).strip()
expected=json.loads((checks/'verified-endpoints.json').read_text())
checked={}
for path,accepted in expected.items():
    actual=shell('sha256sum',f'/sdcard/{world_dir}/'+path).split()[0]
    assert actual in accepted,(path,actual,accepted)
    checked[path]=actual
assert len(checked)>=30
old=(root/'weik-before.txt').read_text().split()
after=shell('cd /sdcard/Weik && sha256sum data/timecyc.dat texdb/gta3/gta3.dxt.dat').split()
assert old==after
assert 'Раскрыть легенду' in (root/'map-window.txt').read_text()
assert 'Свернуть легенду' in (root/'menu-window.txt').read_text()
assert 'легенду' not in (root/'map-closed.txt').read_text()
assert 'RoadRadar' not in (root/'join-window.txt').read_text()
assert 'FATAL EXCEPTION' not in (root/'crash.txt').read_text()
screen=Image.open(root/'scene-1.png').size
world=Image.open(root/'world-1.png').size
assert screen==(1280,720) and world==(2560,1440),(screen,world)
capture=root/'drive-samples';capture.mkdir(exist_ok=True)
subprocess.run(['ffmpeg','-v','error','-y','-i',str(root/'motion.mp4'),'-vf','fps=8,scale=320:180',str(capture/'%03d.png')],check=True)
frames=sorted(capture.glob('*.png'));assert len(frames)>=24
changes=[];previous=None
for f in frames:
    with Image.open(f) as im:
        roi=im.convert('RGB').crop((72,30,249,138))
        if previous is not None:changes.append(sum(ImageStat.Stat(ImageChops.difference(roi,previous)).mean)/3)
        previous=roi
assert max(changes)>1.5 and sum(d>.55 for d in changes)>=4,changes
summary={'viewport':screen,'gameSurface':world,'checkedFiles':checked,'movingSamples':sum(d>.55 for d in changes),'motionSamples':len(changes)}
(root/'device.json').write_text(json.dumps(summary,indent=2))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
sheet=Image.new('RGB',(1280,3*391),(26,28,35));pen=ImageDraw.Draw(sheet)
for i,(n,title) in enumerate([(1,'День'),(2,'Автомобиль'),(3,'Во время движения'),(4,'Вечер'),(5,'Штатная карта'),(6,'Легенда')]):
    x=i%2*640;y=i//2*391
    with Image.open(root/f'scene-{n}.png') as im:sheet.paste(im.convert('RGB').resize((640,360),Image.Resampling.LANCZOS),(x,y+31))
    pen.text((x+12,y+3),title,font=font,fill='white')
sheet.save(root/'Moscow-HD-Android.jpg',quality=92)
