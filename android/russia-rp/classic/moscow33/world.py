"""Recover road surfaces from the installed map collision models and IPL instances."""
import re
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from resources import img_index

PAVEMENT = re.compile(r'^(?:TARMAC|CONCRETE_PAVEMENT|GRAVEL|PAVEMENT|PAVED|ROAD|CARPARK|RUMBLE_STRIP)')
ROAD_MODEL = re.compile(r"(road|dorog|asfalt|trass|most[0-9_])", re.I)
WORLD_FILE = re.compile(r'^map\d+_stream\d+\.ipl$',re.I)


def projected_roads(root):
    names = [s.split()[0] for s in (root/"data/surfinfo.dat").read_text("latin1").splitlines()
             if s.strip() and not s.lstrip().startswith(("#",";","//")) and len(s.split())>=15]
    allowed = np.array([i for i,n in enumerate(names) if PAVEMENT.match(n.upper())])
    if not len(allowed): raise ValueError("Missing driving-surface definitions")
    ids={}
    for ide in root.rglob("*.ide"):
        for row in ide.read_text("latin1").splitlines():
            fields=row.lower().split(",")
            if len(fields)>=4 and fields[0].strip().isdigit():ids[int(fields[0])]=fields[1].strip()
    locations=defaultdict(list)
    for p in root.rglob("*.ipl"):
        if p.stem.lower().startswith(("interior","paths")):continue
        for row in p.read_text("latin1").splitlines():
            f=[x.strip() for x in row.split(",")]
            if len(f)==11 and f[0].isdigit() and f[2]=="0":
                locations[f[1].lower()].append(tuple(map(float,f[3:10])))
    shapes={}
    for archive in sorted((root/"texdb").glob("*.img")):
        with archive.open("rb") as bank:
            index=img_index(bank)
            print(archive.name, len(index), [n for n in index if n.endswith(".col")][:6], [n for n in index if n.endswith(".ipl")][:6],flush=True)
            for name,(at,size) in index.items():
                if not name.endswith((".col",".ipl")):continue
                bank.seek(at);data=bank.read(size)
                if name in ("arzamas.col","batyrevo.col","map0_stream0.ipl"):print(name,repr(data[:32]),flush=True)
                if name.endswith(".ipl"):
                    if data[:4]!=b"bnry" or "interior" in name:continue
                    count=struct.unpack_from("<I",data,4)[0]
                    start=struct.unpack_from("<I",data,28)[0]
                    if start<32 or start+count*40>size:raise ValueError("Invalid IPL "+name)
                    for *transform,model,interior,lod in struct.iter_unpack("<7fiii",data[start:start+count*40]):
                        if interior&255==0 and model in ids:locations[ids[model]].append(transform)
                    continue
                pos=0
                while data[pos:pos+4] in (b"COLL",b"COL2",b"COL3",b"COL4"):
                    length=struct.unpack_from("<I",data,pos+4)[0]+8
                    if length<80 or pos+length>len(data):raise ValueError("Invalid collision record "+name)
                    model=data[pos+8:pos+30].split(b"\0")[0].decode("latin1").lower()
                    if data[pos:pos+4]==b"COLL":
                        at=pos+72
                        spheres=struct.unpack_from("<I",data,at)[0];at+=8+20*spheres
                        boxes=struct.unpack_from("<I",data,at)[0];at+=4+28*boxes
                        count=struct.unpack_from("<I",data,at)[0];at+=4
                        verts=np.frombuffer(data,dtype="<f4",count=count*3,offset=at).reshape(-1,3)
                        at+=12*count
                        count=struct.unpack_from("<I",data,at)[0];at+=4
                        fs=np.frombuffer(data,dtype="<u4",count=count*4,offset=at).reshape(-1,4)
                        selected=fs[np.isin(fs[:,3]&255,allowed),:3]
                        if selected.size:shapes[model]=verts[selected]
                    else:
                        faces=struct.unpack_from("<H",data,pos+76)[0]
                        vo,fo=struct.unpack_from("<II",data,pos+96)
                        if faces and vo and fo:
                            face=np.frombuffer(data,dtype=np.dtype([('idx','<u2',(3,)),('mat','u1'),('light','u1')]),count=faces,offset=pos+4+fo)
                            selected=face['idx'] if ROAD_MODEL.search(model) else face['idx'][np.isin(face['mat'],allowed)]
                            if len(selected):
                                vertices=np.frombuffer(data,dtype='<i2',count=3*(1+int(selected.max())),offset=pos+4+vo).reshape(-1,3)/128.
                                shapes[model]=vertices[selected]
                    pos+=length
    print("Common models",len(set(shapes)&set(locations)),list(shapes)[:18],flush=True)
    result=[]
    for model,transforms in locations.items():
        if model not in shapes or model.startswith("lod"):continue
        triangles=shapes[model]
        for x,y,z,qx,qy,qz,qw in transforms:
            if abs(x)>3300 or abs(y)>3300 or z>400:continue
            q=np.array([qx,qy,qz])
            # IPL rotations are stored as the world-to-model quaternion.
            t=triangles-2*qw*np.cross(q,triangles)+2*np.cross(q,np.cross(q,triangles))
            areas=np.abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])
            visible=(areas>1.2)&(areas<120000)
            if np.any(visible):result.append(t[visible,:,:2]+np.array([x,y]))
    if len(result)<50:raise ValueError(f"No road geometry: {len(locations)} placements, {len(shapes)} collision meshes, surfaces {names[:12]}")
    triangles=np.concatenate(result)
    print("Real map pavement:",len(triangles),"triangles in",len(result),"instances",flush=True)
    return triangles
