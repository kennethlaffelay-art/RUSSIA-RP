"""Bind numeric R fields to compiled entries without initializing Android classes."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
helper=load('resolution_encoded',OUT.parent/'gui-lifecycle/inspect_ui_resource_ids.py')
dex=helper.a.dex
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('classes3.dex')
 d=dex.Dex(raw);count,off=struct.unpack_from('<II',raw,96);wanted={
  'Lcom/wn/blackrussia/R$id;':('brHudMoney','brHudRoot','ui_layout','main_fl_root','snap_model_tag','brDonateTileImage'),
  'Lcom/wn/blackrussia/R$drawable;':('back2','tuning_back')};result=[]
 entries=json.loads((OUT/'resource-entry-proof.json').read_text('utf8'))
 for i in range(count):
  row=struct.unpack_from('<8I',raw,off+i*32);name=d.types[row[0]]
  if name not in wanted:continue
  at=row[6];counts=[]
  for _ in range(4):v,at=dex.uleb(raw,at);counts.append(v)
  fields=[];index=0
  for _ in range(counts[0]):
   delta,at=dex.uleb(raw,at);access,at=dex.uleb(raw,at);index+=delta;fields.append({**d.fields[index],'access':access})
  n,at=dex.uleb(raw,row[7]);assert n<=len(fields)
  for field in fields[:n]:
   value,at=helper.encoded(raw,at)
   if field['name']not in wanted[name]:continue
   assert isinstance(value,int)and field['type']=='I'
   hits=[r for r in entries['selectedByNumericID']+entries['selectedByLiteralEntryName']if r['id']==f'0x{value:08x}'and r['name']==field['name']]
   assert hits,(name,field['name'],hex(value))
   result.append({'field':field,'encodedInteger':value,'hex':f'0x{value:08x}','ARSCEntry':hits[0]['fullyQualifiedName']})
  cls=next(c for c in d.classes if c['name']==name);assert not any(m['name']=='<clinit>'for m in cls['methods'])
 assert len(result)==8
 report={'schema':'rrp-current-r-field-resource-entry-bindings-v1','DEX':'classes3.dex','sha256':hashlib.sha256(raw).hexdigest(),
         'classInitialized':False,'classInitializerPresent':False,'fields':result,
         'limits':['Encoded static integer fields and ARSC names only; no Android findViewById, inflation or runtime remapping tested.']}
 (OUT/'r-field-bindings.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({r['field']['name']:r['hex']for r in result}))
if __name__=='__main__':main()
