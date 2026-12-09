"""Bind editable Java and historical GUI ABI proof to released 2.4.3 metadata."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 p=Path(p);b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 inventory=OUT/'apk-inventory.json';inv=json.loads(inventory.read_text('utf8'))
 patch=W/'work/engine-upgrade-20261208/assets/client-patch/cachegate-patch-report.json';p=json.loads(patch.read_text('utf8'))
 protocol=W/'work/full-donor-20261207/native/current-jni-rpc-action-dialog-proof.json';old=json.loads(protocol.read_text('utf8'))
 rows=[];base=W/'work/resource-import-20261207/client/src/main/java'
 for name,pin in p['baselineCompiledSources'].items():
  if name=='com/russiarp/unified/CacheGate.java':continue
  source=base/name;row=bind(source);row['expectedSHA256']=pin;row['matchesCompiledBaseline']=row['sha256']==pin;rows.append(row)
 source=W/p['source']['path'];row=bind(source);row['expectedSHA256']=p['source']['sha256'];row['matchesCompiledBaseline']=row['sha256']==row['expectedSHA256'];rows.append(row)
 actual={r['entry']:r['sha256']for r in inv['DEX']}
 olddex=[{'entry':n,'actualSHA256':actual.get(n),'proofSHA256':digest,'identicalToHistoricalProtocolProof':actual.get(n)==digest}for n,digest in old['dexSHA256'].items()if n!='classes15.dex']
 assert all(r['matchesCompiledBaseline']for r in rows)
 assert all(r['identicalToHistoricalProtocolProof']for r in olddex if r['entry']!='classes3.dex')
 prefix=W/'work/resource-import-20261207/shop-restore/full-dex-prefix-verification.json';prefix_report=json.loads(prefix.read_text('utf8'))
 assert actual['classes3.dex']==prefix_report['replacementSHA256']
 assert prefix_report['originalSHA256']==old['dexSHA256']['classes3.dex']
 assert prefix_report['all7677SmaliFilesExceptEntityLoadUnchanged'] is True
 assert actual['classes15.dex']==p['candidateDEX']['sha256']=='72e0f1ae335cdac104090bc21e4975cde5f12d084fa84f209fc24c1171a645d7'
 hashes={};method_checks=[]
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  spec=importlib.util.spec_from_file_location('ui_study_current_dex',W/'work/unified-launch-20261206/client/backend/dex.py');dex=importlib.util.module_from_spec(spec);spec.loader.exec_module(dex)
  current=dex.Dex(z.read('classes3.dex'))
  methods={m['class']+'->'+m['name']+m['prototype']:m for c in current.classes for m in c['methods']}
  for key,prior in old['methods'].items():
   if prior['dex']!='classes3.dex':continue
   assert key in methods,key
   actual_refs=current.references(methods[key]);same=actual_refs==prior['references'];assert same,key
   method_checks.append({'method':key,'referencesIdentical':same,'actualNative':bool(methods[key]['access']&0x100),'codeWords':len(current.code(methods[key]))})
  for name in('resources.arsc','lib/arm64-v8a/libmultiplayer.so','lib/armeabi-v7a/libmultiplayer.so'):
   h=hashlib.sha256();count=0
   with z.open(name)as f:
    for data in iter(lambda:f.read(1048576),b''):count+=len(data);h.update(data)
   hashes[name]={'bytes':count,'sha256':h.hexdigest()}
 assert hashes['lib/arm64-v8a/libmultiplayer.so']['sha256']==old['arm64MP_SHA256']
 build=json.loads((W/'work/engine-late-20261208/build/game/243-full-build-report.json').read_text('utf8'))
 assert hashes['resources.arsc']['sha256']==build['preservedEntries']['resources.arsc']['sha256']
 out={'schema':'rrp-morning-ui-source-provenance-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'inventory':bind(inventory),'patchReport':bind(patch),'historicalProtocolProof':bind(protocol),'editableSources':rows,'historicalDEXComparison':olddex,'classes3NarrowPatchProof':bind(prefix),'currentProtocolMethodReferenceChecks':method_checks,'actualSelectedPayloadSHA256':hashes,'currentClasses15SHA256':actual['classes15.dex'],'baselineOther121SmaliByteIdentityClaim':p['all121OtherSmaliClassesByteExact'],'scope':'Actual source digests, actual APK DEX and small native/resource stream hashes bind frozen historical reports to current2.4.3.','limits':['This pass does not recompile Java, rerun smali comparison or execute historical native disassembly/VM tests.','classes3 is deliberately different: the inherited full-smali proof attributes the sole change to EntitySnaps.load; current critical method references are separately checked, not whole control-flow equivalence.','Modern packet254 semantics inherited from an ARM64 native proof; this pass does not independently prove ARM32 wire behavior or actual server deployment.','No Game, Android installation, JNI resolution, live UI appearance or account actions executed.']}
 target=OUT/'source-provenance.json';target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','editableSources':len(rows),'unchangedHistoricalDEX':sum(r['identicalToHistoricalProtocolProof']for r in olddex),'currentMethodReferencesChecked':len(method_checks),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
