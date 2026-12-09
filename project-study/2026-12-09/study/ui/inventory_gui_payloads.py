"""Static JSON key/use sites for currently registered GUI classes; not a full schema."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
dex=load('ui_payload_dex',W/'work/unified-launch-20261206/client/backend/dex.py')
ops=load('ui_payload_ops',W/'work/full-donor-20261207/interface/audit_factory_flows.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 p=Path(p);b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 registry=json.loads((OUT/'gui-registry-provenance.json').read_text('utf8'))
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('classes3.dex')
 assert sha(raw)==registry['currentDEX_SHA256'];d=dex.Dex(raw);rows=[]
 for route in registry['inheritedRegistry']:
  root=route['class'];families=[c for c in d.classes if c['name']==root or c['name'].startswith(root[:-1]+'$')];methods=[]
  for c in families:
   for m in c['methods']:
    keys=ops.key_sites(d,m);calls=[]
    for r in d.references(m):
     call=r.get('invoke')
     if call and call['class'].startswith('Lcom/wn/blackrussia/game/')and any(k in call['name'].lower()for k in('send','packet','destroy','close')):calls.append(r)
    if keys or calls:methods.append({'class':c['name'],'method':m['name'],'prototype':m['prototype'],'jsonKeySites':keys,'relevantCallReferences':calls})
  rows.append({'UIID':route['id'],'registeredClass':root,'familyClassCount':len(families),'methods':methods})
 result={'schema':'rrp-current-ui-json-key-site-inventory-v1','scope':'Read-only current DEX straight-line literal propagation for8 registered UI families.','DEXSHA256':sha(raw),'routes':rows,'sourceBinding':{'script':bind(__file__),'DEXParser':bind(dex.__file__),'boundedKeySiteAnalysis':bind(ops.__file__),'currentRegistry':bind(OUT/'gui-registry-provenance.json')},'limits':['No DEX/native/game executed. No packet emitted, purchase, auth or state-changing action.','JSON writes are not necessarily network sends; reads are not necessarily receive handlers. Method/call context is retained.','Only literal keys proven within one straight-line basic block are listed; dynamic keys, branches and other helper classes can be missed.','This is not a complete schema or proof of server-side authorization/feature compatibility.']}
 target=OUT/'gui-json-key-sites.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'routes':len(rows),'methods':sum(len(r['methods'])for r in rows),'keySites':sum(len(m['jsonKeySites'])for r in rows for m in r['methods']),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
