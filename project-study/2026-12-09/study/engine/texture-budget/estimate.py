"""Read-only logical upload-payload budgets, not measured VRAM/RSS/residency.
Pins actual generation23 bank; never decodes images or changes cache content.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re,struct
R=Path(__file__).resolve().parent;W=R.parents[4]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def dims(w,h,mips):
 yield w,h
 while mips and (w,h)!=(1,1):
  w=max(1,w//2);h=max(1,h//2);yield w,h
def payload(fmt,w,h):
 if fmt==0x8363:return w*h*2
 assert fmt in(0x83f0,0x83f3)
 return ((w+3)//4)*((h+3)//4)*(8 if fmt==0x83f0 else 16)
def decoded_length(body,block):
 assert 4<=len(body)<=16*1024**2
 if body[:4]==b'\0'*4:return len(body)-4
 marker=body[0];pos=4;n=0
 while pos<len(body):
  if body[pos]==marker:
   assert pos+2+block<=len(body)and body[pos+1]
   n+=body[pos+1]*block;pos+=2+block
  else:assert pos+block<=len(body);n+=block;pos+=block
  assert n<=64*1024**2
 return n
def aggregate(rows):
 keys=('declaredRecordBytes','directOrATCPayloadBytes','raw16PayloadBytes','directOrATCTopOnlyBytes','raw16TopOnlyBytes','hypotheticalDoubleDimensionsDirectOrATCBytes','hypotheticalDoubleDimensionsRaw16Bytes')
 return {'logicalRecords':len(rows),'formatCounts':dict(collections.Counter(r['GLFormat']for r in rows)),'dimensionCounts':dict(collections.Counter(f"{r['width']}x{r['height']}"for r in rows)),'recordsWithMips':sum(r['hasMips']for r in rows),'totals':{k:sum(r[k]for r in rows)for k in keys}}
def main():
 ref=W/'work/project-study-20261209/study/cache/native-format-samples.json';d=json.loads(ref.read_text('utf8'));pins={}
 for name,p in d['sourceFiles'].items():
  local=W/p['local'];assert local.stat().st_size==p['bytes']and sha(local)==p['sha256'];pins[name]=p
 txt=W/pins['texdb/loader_skin/loader_skin.txt']['local'];toc=W/pins['texdb/loader_skin/loader_skin.etc.toc']['local'];dat=W/pins['texdb/loader_skin/loader_skin.etc.dat']['local']
 names=[m[1]for line in txt.read_text('cp1251').splitlines()if(m:=re.match(r'^"([^"\r\n]+)"',line))]
 words=struct.unpack('<'+'I'*(toc.stat().st_size//4),toc.read_bytes());assert len(words)==len(names)+1 and words[0]==dat.stat().st_size
 candidate=W/'work/engine-upgrade-20261208/assets/candidate-report.json';c=json.loads(candidate.read_text('utf8'))
 selected={r['name']for r in c['opaqueRecords']if r['variant']=='etc'};assert len(selected)==74
 rows=[];missing=[];selected_rows=[]
 with dat.open('rb')as f:
  for index,(name,offset)in enumerate(zip(names,words[1:])):
   if offset==0xffffffff:missing.append(index);continue
   assert offset+12<=words[0];f.seek(offset);head=f.read(12);key,fmt,w,hf,n=struct.unpack('<HHHHI',head);h=hf&0x7fff;mips=bool(hf&0x8000)
   assert fmt in(0x83f0,0x83f3,0x8363)and 1<=w<=4096 and 1<=h<=4096 and 4<=n<=16*1024**2 and offset+12+n<=words[0]
   levels=list(dims(w,h,mips));direct=sum(payload(fmt,x,y)for x,y in levels);raw16=sum(x*y*2 for x,y in levels)
   doubled=list(dims(w*2,h*2,mips))
   row={'index':index,'name':name,'recordOffset':offset,'key':key,'GLFormat':hex(fmt),'width':w,'height':h,'hasMips':mips,'levels':len(levels),'declaredRecordBytes':12+n,'directOrATCPayloadBytes':direct,'raw16PayloadBytes':raw16,'directOrATCTopOnlyBytes':payload(fmt,w,h),'raw16TopOnlyBytes':w*h*2,'hypotheticalDoubleDimensionsDirectOrATCBytes':sum(payload(fmt,x,y)for x,y in doubled),'hypotheticalDoubleDimensionsRaw16Bytes':sum(x*y*2 for x,y in doubled)}
   if name in selected:
    body=f.read(n);assert len(body)==n and decoded_length(body,8 if fmt==0x83f0 else 16 if fmt==0x83f3 else 4)==direct
    row.update(selectedRawLengthValidated=True,recordSHA256=hashlib.sha256(head+body).hexdigest());selected_rows.append(row)
   rows.append(row)
 assert len(selected_rows)==74 and {r['name']for r in selected_rows}==selected
 assert collections.Counter(r['GLFormat']for r in rows)==collections.Counter(d['formatCounts'])
 offsets=collections.Counter(r['recordOffset']for r in rows)
 result={'schema':'rrp-cache23-logical-texture-payload-budget-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceFiles':pins,'sampleReference':{'path':ref.relative_to(W).as_posix(),'sha256':sha(ref)},'selectionReference':{'path':candidate.relative_to(W).as_posix(),'sha256':sha(candidate)},'entireOneVariantBank':aggregate(rows),'selected74OpaqueRecords':aggregate(selected_rows),'uniqueRecordOffsets':len(offsets),'aliasedOffsetCount':sum(n>1 for n in offsets.values()),'missingTOCSlots':len(missing),'selectedRecords':selected_rows,'scope':{'allBankHeadersRead':True,'allThreeInputFilesRehashed':True,'selected74RLELengthsValidated':True,'otherRecordPayloadsDecoded':False,'imagesDecoded':False,'GPUDriverOrGameExecuted':False,'measuredVRAM_RSS_Residency':False,'logicalNameRowsNotDeduplicated':True,'onlyEtcNamedVariantCounted':True,'hypotheticalDoubleDimensionsGeneratedOrRecommended':False,'excludes':['driver tiling/alignment/metadata','allocator overhead','streaming/residency/deduplication','CPU decode buffers and queue copies','other texdb banks/variants','shader/framebuffer/depth/MSAA allocation','geometry/skin/animation pools']},'sources':[{'url':'https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_s3tc.txt','readUTC':'2026-12-09','role':'block payload formula, ceil(w/4)*ceil(h/4)*8 or16'},{'url':'https://developer.android.com/games/optimize/textures','readUTC':'2026-12-09','role':'general mipmapping and texture-size tradeoffs; exact small/rectangular totals computed here'}]}
 (R/'payload-budget-v1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:result[k]for k in('entireOneVariantBank','selected74OpaqueRecords','uniqueRecordOffsets','aliasedOffsetCount','missingTOCSlots')}))
if __name__=='__main__':main()
