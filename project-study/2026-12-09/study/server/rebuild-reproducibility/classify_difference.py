"""Read-only explanation of the one rebuild; never compiles or prints data literals."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
PRIVATE_BASE=Path.home()/'.codex/private/russia-rp-unified/project-study-20261209'
BASE=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server/gamemodes/rrp-purchase-services-final.amx'
def sha(b):return hashlib.sha256(b).hexdigest()
def prefix(path):
 with path.open('rb')as f:
  h=f.read(56);size=struct.unpack_from('<I',h)[0];flags=struct.unpack_from('<H',h,8)[0];cod,dat,hea=struct.unpack_from('<3I',h,12)
  assert flags&4 and cod<=dat<=hea and size<=64*1024**2
  f.seek(cod);pos=cod;offset=cod;first=True;value=0;cells=[];digest=hashlib.sha256();buffer=bytearray();start=cod;done=False
  while pos<size and not done:
   data=f.read(min(1024**2,size-pos));assert data
   for byte in data:
    if first:start=pos;value=-1 if byte&0x40 else 0;first=False
    value=(value<<7)|(byte&0x7f);pos+=1
    if byte&0x80:continue
    cell=value&0xffffffff
    if offset<dat:
     buffer.extend(struct.pack('<I',cell))
     if len(buffer)>=65536:digest.update(buffer);buffer.clear()
    else:cells.append({'offset':offset,'value':cell,'compressedStart':start,'compressedEnd':pos})
    offset+=4;first=True
    if offset>=dat+512:done=True;break
  if buffer:digest.update(buffer)
  assert done and first
 return {'codeSHA256':digest.hexdigest(),'prefixCells':cells}
def temporal_fields(cells):
 result=[];run=[]
 for c in cells:
  if 32<=c['value']<=126:run.append(c)
  else:
   if c['value']==0 and run:
    text=''.join(chr(r['value'])for r in run)
    kind='__time'if re.fullmatch(r'\d{2}:\d{2}:\d{2}',text)else'__date'if re.fullmatch(r'\d{2} [A-Z][a-z]{2} \d{4}',text)else None
    if kind:result.append({'kind':kind,'characters':len(text),'valueSHA256':sha(text.encode('ascii')),
      'compressedStart':run[0]['compressedStart'],'compressedEnd':c['compressedEnd']})
   run=[]
 return result
def masked_hash(path,ranges):
 h=hashlib.sha256();position=0
 with path.open('rb')as f:
  while block:=f.read(1024**2):
   data=bytearray(block)
   for begin,end in ranges:
    a=max(begin,position)-position;b=min(end,position+len(data))-position
    if a<b:data[a:b]=b'\0'*(b-a)
   h.update(data);position+=len(data)
 return h.hexdigest()
def main():
 run=Path(json.loads((OUT/'private-run-locator.json').read_text('utf8'))['privateRun']).resolve();assert run.is_relative_to(PRIVATE_BASE.resolve())
 state=json.loads((run/'STATE.json').read_text('utf8'));assert state['compilerInvocations']==1 and state['exitCode']==0
 candidate=run/'source/gamemodes/rrp-purchase-services-final.amx';assert candidate.stat().st_size==BASE.stat().st_size
 differences=[]
 with BASE.open('rb')as a,candidate.open('rb')as b:
  offset=0
  while x:=a.read(1024**2):
   y=b.read(len(x));assert len(x)==len(y)
   if x!=y:differences.extend(offset+i for i,(l,r)in enumerate(zip(x,y))if l!=r)
   offset+=len(x)
 assert len(differences)<10000,'Unexpected large difference; do not dump bytes.'
 old=prefix(BASE);new=prefix(candidate);oldfields=temporal_fields(old['prefixCells']);newfields=temporal_fields(new['prefixCells'])
 oldby={r['kind']:r for r in oldfields};newby={r['kind']:r for r in newfields}
 exact_kinds=set(oldby)==set(newby)=={'__time','__date'}
 same_spans=exact_kinds and all((oldby[k]['compressedStart'],oldby[k]['compressedEnd'])==(newby[k]['compressedStart'],newby[k]['compressedEnd'])for k in oldby)
 ranges=[(r['compressedStart'],r['compressedEnd'])for r in oldfields]if same_spans else[]
 explained=same_spans and all(any(a<=off<b for a,b in ranges)for off in differences)
 if same_spans:normalized_before=masked_hash(BASE,ranges);normalized_after=masked_hash(candidate,ranges)
 else:normalized_before=normalized_after=None
 plan=json.loads((run/'PLAN.json').read_text('utf8'));token_sites=[]
 for r in plan['sourceFiles']:
  p=run/'source'/r['path']
  with p.open('r',encoding='cp1251')as f:
   for n,line in enumerate(f,1):
    tokens=sorted(set(re.findall(r'\b__(?:date|time)(?:__)?\b',line)))
    if tokens:token_sites.append({'path':r['path'],'line':n,'tokens':tokens})
 result={'schema':'rrp-single-rebuild-difference-classification-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'compilerInvocations':state['compilerInvocations'],'fullByteExact':False,'differentPhysicalByteCount':len(differences),
  'expandedCodeSHA256':{'baseline':old['codeSHA256'],'rebuilt':new['codeSHA256'],'equal':old['codeSHA256']==new['codeSHA256']},
  'twoPrefixLiteralsMatchCompilerTemporalGrammar':exact_kinds,'sameCompressedFieldBoundaries':same_spans,
  'allPhysicalDifferencesWithinTemporalFields':explained,'wholeAMXMaskedTemporalSHA256':{
    'baseline':normalized_before,'rebuilt':normalized_after,'equal':normalized_before==normalized_after if same_spans else False},
  'temporalLiteralMetadata':[{'kind':k,'characters':oldby[k]['characters'],'baselineValueSHA256':oldby[k]['valueSHA256'],
    'rebuiltValueSHA256':newby[k]['valueSHA256'],'changed':oldby[k]['valueSHA256']!=newby[k]['valueSHA256']}for k in sorted(oldby.keys()&newby.keys())],
  'literalTemporalTokenReferencesIn195SourceFiles':len(token_sites),
  'compilerSourceBasis':{'version':'v3.10.10','GitBlobSHA':'04193eee71a89b111a5c9a9ff98439b985021e6d',
    'url':'https://github.com/pawn-lang/compiler/blob/v3.10.10/source/compiler/sc1.c#L1593',
    'claim':'setstringconstants creates __time/__date from time(NULL)/localtime, independent of source literal references.'},
  'status':'differences_explained_by_compiler_temporal_literals'if explained and old['codeSHA256']==new['codeSHA256']and normalized_before==normalized_after else'differences_require_further_static_review',
  'limits':['No second compiler invocation and no AMX execution. No literal values or source bodies are printed or published.',
    'Masked hash is an explicitly normalized comparison, not the physical AMX hash and not a replacement artifact.',
    'Same code and temporal-normalized bytes do not establish native/runtime/DB/gameplay compatibility.']}
 (OUT/'difference-classification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 (run/'PRIVATE-difference-offsets.json').write_text(json.dumps({'physicalOffsets':differences,'sourceTemporalTokenSites':token_sites},indent=2)+'\n','utf8')
 print(json.dumps({'status':result['status'],'changedByteCount':len(differences),'codeEqual':result['expandedCodeSHA256']['equal'],
  'temporalNormalizedEqual':result['wholeAMXMaskedTemporalSHA256']['equal'],'sourceLiteralTemporalTokenReferences':len(token_sites)},ensure_ascii=True))
if __name__=='__main__':main()
