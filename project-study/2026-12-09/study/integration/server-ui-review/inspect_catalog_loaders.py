"""Read DEX metadata for four known bundled catalog filenames. Does not execute DEX."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 parser=W/'work/unified-launch-20261206/client/backend/dex.py'
 assert bind(parser)['sha256']=='b7d617180ef291acff263614dd5db80ff4f894183d6f9160aec2a40992622d24'
 s=importlib.util.spec_from_file_location('rrp_review_dex',parser);dmod=importlib.util.module_from_spec(s);s.loader.exec_module(dmod)
 needles={'donate-items.json','donate-items-test.json','black-pass.json','black-pass-test.json'}
 rows=[];related=[];dex_entries=[]
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for info in z.infolist():
   if not re.fullmatch(r'classes\d*\.dex',info.filename):continue
   assert info.file_size<32*1024**2
   raw=z.read(info);present={n for n in needles if n.encode('ascii')in raw}
   dex_entries.append({'entry':info.filename,'bytes':len(raw),'sha256':sha(raw),'filenameBytesPresent':sorted(present)})
   if not present:continue
   d=dmod.Dex(raw)
   for c in d.classes:
    for m in c['methods']:
     refs=d.references(m)
     if c['name']=='Lcom/wn/blackrussia/game/ui/util/AssetsJson;'and m['name']in ('read','text') or c['name']=='Lcom/wn/blackrussia/game/ui/donate/DonateCatalog;'and any(r.get('field',{}).get('name')=='byId'for r in refs):
      words=d.code(m)
      related.append({'DEX':info.filename,'class':c['name'],'method':m['name'],'prototype':m['prototype'],
       'references':refs,'codeWordCount':len(words),'codeWords':words if len(words)<=1024 else None})
     hits=[r for r in refs if any(n in r.get('string','')for n in needles)]
     if not hits:continue
     words=d.code(m)
     rows.append({'DEX':info.filename,'class':c['name'],'method':m['name'],'prototype':m['prototype'],
       'filenameReferences':hits,'references':refs,'codeWordCount':len(words),
       'codeWords':words if len(words)<=1024 else None})
   del d,raw
 result={'schema':'rrp-catalog-filename-loader-sites-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'parser':bind(parser),'script':bind(Path(__file__)),'APK':'outputs/RUSSIA-RP-2.4.3.apk','actualExecution':False,
  'DEXEntries':dex_entries,'sites':rows,'relatedMethods':related,
  'limits':['Literal filename reference search only. A reference does not prove a runtime call, chosen path or network override.',
    'DEX code words and metadata are retained for independent branch review; no Java/DEX/Game executed.',
    'Dynamic filename construction, native/resource selection and remotely delivered overrides are outside this search.']}
 target=OUT/'catalog-loader-sites.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'filenameMethodSites':len(rows),'sites':[{'DEX':r['DEX'],'class':r['class'],'method':r['method'],'strings':[v['string']for v in r['filenameReferences']]}for r in rows]},ensure_ascii=True))
if __name__=='__main__':main()
