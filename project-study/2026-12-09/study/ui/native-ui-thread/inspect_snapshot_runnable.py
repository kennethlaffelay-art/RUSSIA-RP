"""Read exact current EntitySnaps Runnable capture fields; no class loading."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, sys, zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_ui_runnable_reader',OUT.parent/'resource-resolution/scan_java_paths.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 prior=json.loads((OUT.parent/'resource-resolution/java-paths-raw.json').read_text('utf8'));pin=prior['DEX']['classes3.dex']
 with zipfile.ZipFile(old.W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('classes3.dex')
 assert len(raw)==pin['bytes']and sha(raw)==pin['sha256'];d=old.dex.Dex(raw)
 classes={c['name']:{'super':c['super'],'fields':c['fields'],'methods':[old.life.method_report(d,m)for m in c['methods']]}for c in d.classes if c['name'].startswith('Lcom/wn/blackrussia/game/ui/util/EntitySnaps$$')}
 assert 'Lcom/wn/blackrussia/game/ui/util/EntitySnaps$$ExternalSyntheticLambda0;'in classes
 report={'schema':'rrp-current-snapshot-runnable-capture-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'APK':'outputs/RUSSIA-RP-2.4.3.apk','DEX':{'classes3.dex':pin},'classes':classes,
 'limits':['Static DEX capture fields and constructor/run bodies only. No class, Android View or Runnable is executed.','A captured Java object reference keeps the object reachable while its Runnable is retained; this does not prove that the detached proxy View ever attaches or its action queue drains.'],
 'readerPins':[old.life.pin(Path(__file__))]if hasattr(old.life,'pin')else[]}
 p=OUT/'snapshot-runnable-captures.json';p.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({n:{'fields':c['fields'],'methods':[m['method']['name']+m['method']['prototype']for m in c['methods']]}for n,c in classes.items()}))
if __name__=='__main__':main()
