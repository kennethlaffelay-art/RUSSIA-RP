"""Small legacy-file framing diagnostic and declarative reachability only.
No repair/resynchronizing loader, native execution or asset export.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, struct, zipfile
OUT = Path(__file__).resolve().parent
AUDIT = OUT.parent
WS = AUDIT.parents[4]
def sha(b): return hashlib.sha256(b).hexdigest()
def bind(p):
 b = p.read_bytes(); return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 inv = json.loads((AUDIT/'source-inventory.json').read_text('utf8'))
 source = next(r for r in inv['smallFiles'] if r['targetPath']=='models/coll/peds.col')
 raw = (WS/source['path']).read_bytes(); assert sha(raw)==source['sha256'] and source['currentTargetPinMatched']
 candidates = []; p = 0
 while True:
  p = raw.find(b'COLL',p)
  if p < 0: break
  if p+72<=len(raw):
   declared = struct.unpack_from('<I',raw,p+4)[0]+8
   text = raw[p+8:p+30].split(b'\0',1)[0]
   clean = all(32<=b<127 for b in text)
   candidates.append({'candidateOffset':p,'declaredTotalBytes':declared,
      'ASCIINameCandidate':text.decode('ascii') if clean else None,'nameIsPrintableASCII':clean,
      'candidateOnlyNotLoaderResynchronization':True})
  p += 4
 for i,row in enumerate(candidates[:-1]):
  row['nextSignatureGapRelativeToDeclaredEnd'] = candidates[i+1]['candidateOffset']-(row['candidateOffset']+row['declaredTotalBytes'])
 mismatch = [r for r in candidates[:-1] if r['nextSignatureGapRelativeToDeclaredEnd'] != 0]
 cachefile = AUDIT.parent/'evidence.json'; cache = json.loads(cachefile.read_text('utf8'))
 with zipfile.ZipFile(WS/cache['APK']['path']) as z:
  targetraw = z.read('assets/unified/target-manifest.json'); assert sha(targetraw)==cache['cacheTarget']['PIN']
  target = {r['path']:r for r in json.loads(targetraw)['files']}
 default = WS/'work/unified-launch-20261206/cache/materialized-g20-r2/data/default.dat'
 defaultdata = default.read_bytes(); expected = target['data/default.dat']
 assert (len(defaultdata),sha(defaultdata))==(expected['size'],expected['sha256'])
 refs = []
 for i,line in enumerate(defaultdata.decode('cp1251').splitlines(),1):
  content = line.split('#',1)[0].strip()
  if content.upper().startswith('COLFILE '): refs.append({'source':'data/default.dat','line':i,'text':content})
 otherrefs = []
 for name,config in cache['configurations'].items():
  for row in config['active']:
   if 'peds.col' in json.dumps(row).lower(): otherrefs.append({'source':name,'reference':row})
 result = {'schema':'rrp-legacy-peds-framing-and-config-scope-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'conventional_framing_mismatch_active_load_unproven','pedsFile':source,
  'summary':{'signatureCandidates':len(candidates),'nonzeroCandidateBoundaryGaps':len(mismatch),
     'gapValues':[r['nextSignatureGapRelativeToDeclaredEnd'] for r in mismatch],
     'defaultCOLFILECount':len(refs),'pedsReferenceInExaminedDefault':any('peds.col' in r['text'].lower() for r in refs),
     'pedsReferenceInOtherFourPinnedConfigs':bool(otherrefs),'nativeHardcodedLoadObserved':False},
  'signatureCandidates':candidates,'boundaryGapCandidates':mismatch,
  'defaultConfig':dict(bind(default),currentTargetPinMatched=True),'defaultCOLFILE':refs,
  'otherConfigPedsReferences':otherrefs,'otherConfigSourceEvidence':bind(cachefile),
  'limits':['Signature scanning is diagnostic only: it does not certify 30 valid records or authorize repairing lengths/bytes.',
    'Conventional declared-length framing is inconsistent at three candidate boundaries; a real native load/crash was not observed.',
    'Current target presence and matching hash are distinct from loader reachability and supported runtime format.',
    'No declarative peds reference in five examined configs does not exclude hardcoded, implicit or later native loading.',
    'No byte restoration, asset rewrite, conversion, Game/native/VM/GPU execution or binary export.']}
 (OUT/'framing-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(result['summary']))
if __name__ == '__main__': main()
