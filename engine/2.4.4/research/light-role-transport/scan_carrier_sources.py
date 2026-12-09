"""Read exact captured original/lit/unlit stage uses of material vec4 lanes."""
from pathlib import Path
import hashlib,json,re
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];W=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 manifests=[ROOT/'research/world-dynamic-fragment/reference-manifest.json',ROOT/'research/graphics-audit/matte-profile-manifest.json',ROOT/'research/prelit-matte-inventory/prelit-profile-manifest.json',ROOT/'research/headlight-feasibility/baseline-manifest.json',ROOT/'research/car-feasibility/capture-proof.json',ROOT/'research/car-feasibility/final-capture-proof.json']
 # Discovery is limited to these named captured original/reference directories;
 # new owned world candidate source files are intentionally outside this census.
 paths={};sources=[]
 for manifest in manifests:
  if not manifest.exists():continue
  raw=manifest.read_bytes();doc=json.loads(raw);sources.append({'path':manifest.relative_to(W).as_posix(),'sha256':sha(raw)})
  for row in doc.get('profiles',[]):
   for container in('stages','rawStages'):
    for desc in row.get(container,{}).values():
     name=desc.get('path',desc.get('file'))
     if not name or not name.endswith('.glsl'):continue
     path=W/name if name.startswith('work/')else manifest.parent/name
     if not path.exists():continue
     body=path.read_bytes();assert desc['sha256']==sha(body)and desc['bytes']==len(body);paths[path.relative_to(W).as_posix()]=body
 rows=[];conflicts={'MaterialAmbient':[],'MaterialEmissive':[]};all_uses={'MaterialAmbient':0,'MaterialEmissive':0}
 for name,raw in sorted(paths.items()):
  text=raw.decode('ascii');usage={}
  for symbol in conflicts:
   found=[]
   for match in re.finditer(r'\b'+symbol+r'\b',text):
    start,end=match.span();tail=text[end:]
    declaration=bool(re.search(r'\buniform\s+(?:(?:lowp|mediump|highp)\s+)?vec4\s*$',text[max(0,start-128):start]))and bool(re.match(r'\s*;',tail))
    swizzle=re.match(r'\s*\.\s*([A-Za-z]+)',tail);token=swizzle.group(1)if swizzle else None
    all_uses[symbol]+=1
    if not declaration and token not in('xyz','rgb'):
     item={'path':name,'sha256':sha(raw),'byteOffset':start,'use':text[max(0,start-48):min(len(text),end+48)],'swizzle':token};conflicts[symbol].append(item)
    found.append({'declaration':declaration,'swizzle':token})
   usage[symbol]=found
  rows.append({'path':name,'sha256':sha(raw),'bytes':len(raw),'uses':usage})
 assert paths and conflicts['MaterialAmbient']and not conflicts['MaterialEmissive']
 report={'schema':'rrp-captured-material-role-lane-scan-v1','status':'passed-scoped-source-scan','manifestBindings':sources,'extractorSHA256':sha(Path(__file__).read_bytes()),'fileCount':len(rows),'uniqueSourceBodies':len({r['sha256']for r in rows}),'symbolOccurrences':all_uses,'conflictsOutsideRGB':conflicts,'files':rows,'MaterialAmbientWRejectedForUnlitAlpha':True,'MaterialEmissiveWNoUseObserved':True,'runtimeEnabled':False,'actualGLDriver':False,'limits':['Only exact named captured original/reference/baseline shader files, not arbitrary future or foreign programs. Uniform declarations alone do not prove physical driver active-location behavior.','No claim that native MaterialEmissive.w writers or every uncaptured shader omit this lane. Producer must remain gated to an owned extension until writer/lifecycle/activation proof closes.']}
 target=OUT/'carrier-source-scan.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'files':len(rows),'uniqueSources':report['uniqueSourceBodies'],'ambientConflicts':len(conflicts['MaterialAmbient']),'emissiveConflicts':len(conflicts['MaterialEmissive']),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
