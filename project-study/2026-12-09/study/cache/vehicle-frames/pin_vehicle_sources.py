"""Pin primary frame/hierarchy/stock vehicle references; do not execute sources."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys, urllib.request
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,limit=768*1024):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RRP-readonly-study/1.0'}),timeout=30)as r:
  b=r.read(limit+1);assert len(b)<=limit;return b
def main():
 r={'schema':'rrp-vehicle-frames-primary-source-pins-v1','readDate':'2026-12-09','retrievedUTC':datetime.now(timezone.utc).isoformat(),'upstreamBodiesRetained':False,'sources':[]}
 configs=[('aap/librw','master',['src/frame.cpp'],['streamRead','streamWrite','FrameList','parent','Matrix::mult']),
 ('Parik27/DragonFF','master',['gtaLib/dff.py'],['class Frame','parent','0x253F2FE','Frame List','56']),
 ('openmultiplayer/web','684317e485f1fc50b1a2fecd4e258dcaf96d3aec',['frontend/docs/scripting/resources/vehicleid.md','frontend/docs/scripting/functions/GetVehicleModelInfo.md'],['400','611','GetVehicleModelInfo','VEHICLE_MODEL_INFO'])]
 for repo,ref,paths,needles in configs:
  api='https://api.github.com/repos/'+repo+'/commits/'+ref;meta=get(api);commit=json.loads(meta)['sha']
  source={'repository':repo,'requestedRef':ref,'commit':commit,'metadataURL':api,'metadataSHA256':sha(meta),'role':'Primary reference code/documentation, not proof of the exact current CRMP native runtime','files':[]}
  for path in paths:
   url='https://raw.githubusercontent.com/'+repo+'/'+commit+'/'+path
   try:
    raw=get(url);text=raw.decode('utf8');lines=text.splitlines()
    source['files'].append({'upstreamPath':path,'url':'https://github.com/'+repo+'/blob/'+commit+'/'+path,'rawURL':url,'bytes':len(raw),'sha256':sha(raw),'lineCount':len(lines),'anchors':[{'literal':n,'lines':[i+1 for i,t in enumerate(lines)if n in t][:40]}for n in needles]})
   except Exception as e:source['files'].append({'upstreamPath':path,'rawURL':url,'error':type(e).__name__+': '+str(e)})
  r['sources'].append(source)
 r['interpretation']=['librw frame streaming is an independently authored RenderWare format reference. It is not asserted to be the closed current Game implementation.',
 'DragonFF supplies a primary DFF authoring/parser reference for frame fields, parent indices and node-name plugin handling; no importer/exporter script runs.',
 'open.mp vehicle IDs and model-info documentation describe stock SA/MP model semantics. They do not prove the appearance, pivots, seat/wheel positions or handling of replaced DFFs in this cache.',
 'Serialized FrameList float/parent/flags layout must remain distinct from the native RwMatrix ABI studied elsewhere.']
 p=OUT/'primary-source-pins.json';p.write_text(json.dumps(r,indent=2)+'\n','utf8')
 print(json.dumps({s['repository']:{'commit':s['commit'],'files':[{'path':f['upstreamPath'],'bytes':f.get('bytes'),'error':f.get('error')}for f in s['files']]}for s in r['sources']}))
if __name__=='__main__':main()
