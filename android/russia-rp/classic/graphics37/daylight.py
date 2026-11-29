"""Weather-aware exterior daylight and UV-matched clear, cloudy and blurred sky domes."""
import re
from io import BytesIO
import numpy as np
from PIL import Image

def sky(data,phase):
    im=Image.open(BytesIO(data)).convert('RGB')
    a=np.array(im)
    for y in range(0,im.height,96):
        v=a[y:y+96].astype(np.float32)
        lum=v@np.array([.2126,.7152,.0722],np.float32)
        gain={'Day':(.075,.11,.095),'Rasv':(.15,.085,.04),'Zakat':(.14,.065,.035),'Nght':(.025,.04,.075)}[phase]
        v=lum[:,:,None]+(v-lum[:,:,None])*(1.15 if phase!='Nght' else 1.05)
        v+=np.minimum(lum,255-lum)[:,:,None]*gain
        a[y:y+96]=np.clip(v,0,255).astype(np.uint8)
    out=BytesIO();Image.fromarray(a).save(out,'PNG',compress_level=4);return out.getvalue()

def timecycle(raw):
    result=[];weather=b'';slot=0
    for line in raw.splitlines(keepends=True):
        m=re.match(rb'^/{4,}\s*(\w+)',line)
        if m:weather=m[1];slot=0
        if not re.match(rb'^\s*\d',line) or weather.startswith((b'UNDERWATER',b'EXTRACOLOURS')):
            result.append(line);continue
        a=line.split()
        if len(a) not in (51,52) or slot>=8:raise ValueError('Unexpected timecycle row')
        day=(.04,.12,.57,.94,1,.62,.23,.04)[slot]
        bad=any(k in weather for k in (b'RAIN',b'FOG',b'SAND',b'CLOUD'))
        k=day*(.6 if bad else 1)
        for start,boost in [(0,(20,22,23)),(3,(12,12,13)),(6,(17,13,7)),(9,(-4,5,15)),(12,(11,11,14)),(30,(7,10,13)),(33,(11,9,7))]:
            for j,v in enumerate(boost):
                a[start+j]=str(round(np.clip(float(a[start+j])+v*k,0,251))).encode()
        vals=iter(a);result.append(re.sub(rb'\S+',lambda _:next(vals),line));slot+=1
    return b''.join(result)

def colour(raw):
    output=[]
    for i,line in enumerate(raw.splitlines(keepends=True)):
        if i>=160:output.append(line);continue
        matrix=np.fromstring(line.decode(),sep=' ').reshape(3,4)
        strength=(.02,.06,.12,.17,.18,.13,.07,.02)[i%8]
        # Pull the existing weather correction towards neutral to lift the grey midtones.
        matrix=matrix*(1-strength)+np.eye(3,4)*strength
        output.append((' '.join(f'{v:.6f}' for v in matrix.flat)+'\n').encode())
    return b''.join(output)
