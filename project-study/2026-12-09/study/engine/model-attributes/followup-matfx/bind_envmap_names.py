"""Bind small TXT metadata to current APK target. Name presence is not runtime lookup."""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re,zipfile
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 evidence=json.loads((OUT/'matfx-evidence.json').read_text('utf8'))
 cache=json.loads((AUDIT/'cache-provenance.json').read_text('utf8'))
 with zipfile.ZipFile(WS/cache['APK']['path'])as z:
  raw=z.read('assets/unified/target-manifest.json');assert len(raw)<1024**2 and sha(raw)==cache['cacheTarget']['PIN']
  target={r['path']:r for r in json.loads(raw)['files']}
 candidates=[
  ('texdb/loader_car/loader_car.txt',WS/'work/resource-import-20261207/models-audit/candidate-production-overlay/texdb/loader_car/loader_car.txt'),
  ('texdb/txd/txd.txt',WS/'work/unified-launch-20261206/cache/materialized-g20-r2/texdb/txd/txd.txt'),
  ('texdb/txd/txd.txt',WS/'work/graphics-upgrade-20261206/audit-engine-assets/materialized-hd/texdb/txd/txd.txt')]
 needed=set(evidence['summary']['nestedTextureNames']);files=[];presence={n:[]for n in sorted(needed)}
 for name,p in candidates:
  b=p.read_bytes();assert len(b)<8*1024**2;item=target[name]
  pinmatch=(len(b),sha(b))==(item['size'],item['sha256'])
  witness=dict(bind(p),targetPath=name,currentTargetPinMatched=pinmatch,currentTargetExpected=item,matches=[])
  for i,line in enumerate(b.decode('utf8').splitlines(),1):
   m=re.match(r'^"([^"\r\n]+)"',line)
   if m and m.group(1)in needed:
    row={'line':i,'name':m.group(1),'text':line};witness['matches'].append(row)
    presence[m.group(1)].append({'metadataTarget':name,'line':i,'exactCase':True,'currentTargetPinMatched':pinmatch})
  files.append(witness)
 all_pinned=all(any(r['currentTargetPinMatched']for r in rows)for rows in presence.values())
 fx=[(m,r,e['MatFX'])for m in evidence['models']for r in m['materialChunks']for e in r['extensionPayloads']if'MatFX'in e]
 env=[s for m,r,e in fx for s in e['slots']if s['type']==2]
 summary={'materialMatFXModels':len({m['targetID']for m,r,e in fx}),
   'materialMatFXModelKinds':dict(collections.Counter(m['kind']for m,r,e in fx)),
   'envCoefficientHistogram':dict(collections.Counter(str(s['coefficient'])for s in env)),
   'envFrameBufferAlphaHistogram':dict(collections.Counter(str(s['useFrameBufferAlpha'])for s in env)),
   'envTextureReferenceHistogram':dict(collections.Counter(str(s['environmentTexture']['texture'])for s in env)),
   'nullTextureAndZeroCoefficient':sum(s['environmentTexture']['texture']is None and s['coefficient']==0 for s in env),
   'all4NestedNamesPresentInCurrentPinnedMetadata':all_pinned}
 result={'schema':'rrp-selected94-matfx-envmap-name-witness-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'passed_name_presence_not_runtime_lookup'if all_pinned else'partial_current_pins_not_runtime_lookup','summary':summary,'namePresence':presence,'files':files,
  'APKTargetManifestSHA256':sha(raw),'materialEvidence':bind(OUT/'matfx-evidence.json'),
  'limits':['Only small TXT metadata files read and hashed; no DAT/TOC/TMB or texture image read by this follow-up.',
   'Historical-looking local path accepted only because complete current target size/hash matched.',
   'Name presence does not establish bank registration, lookup priority, decoded pixels, GPU upload or reflected appearance.',
   'Unknown custom/GTA material plugins and SAMP/CRMP runtime MatFX behavior remain unqualified.']}
 (OUT/'envmap-name-witness.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(dict(summary,metadataPinChecks=[{'targetPath':r['targetPath'],'matched':r['currentTargetPinMatched'],
       'actualSHA256':r['sha256'],'expectedSHA256':r['currentTargetExpected']['sha256']}for r in files]),ensure_ascii=True))
if __name__=='__main__':main()
