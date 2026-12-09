"""Static opcode-boundary analysis of the already-built private AMX; no execution.
Only opcode names/counts/hashes are public. Operands/offsets remain private.
"""
from pathlib import Path
from datetime import datetime,timezone
from array import array
import hashlib,json,struct
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
PRIVATE_BASE=Path.home()/'.codex/private/russia-rp-unified/project-study-20261209'
BASE=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server/gamemodes/rrp-purchase-services-final.amx'
def sha(b):return hashlib.sha256(b).hexdigest()
def read_code(path,diffs):
 with path.open('rb')as f:
  h=f.read(56);size=struct.unpack_from('<I',h)[0];cod,dat=struct.unpack_from('<2I',h,12)
  assert 0<dat-cod<8*1024**2
  f.seek(cod);pos=cod;offset=cod;first=True;data=bytearray();mapped=[];start=cod
  while offset<dat:
   block=f.read(min(1024**2,size-pos));assert block
   for byte in block:
    if first:start=pos;value=-1 if byte&0x40 else 0;first=False
    value=(value<<7)|(byte&0x7f);pos+=1
    if byte&0x80:continue
    cell=value&0xffffffff
    if any(start<=v<pos for v in diffs):mapped.append({'cellIndex':(offset-cod)//4,'value':cell,'compressedStart':start,'compressedEnd':pos})
    data.extend(struct.pack('<I',cell));offset+=4;first=True
    if offset==dat:break
  assert first and len(data)==dat-cod
 values=array('I');values.frombytes(data)
 return values,mapped,sha(data)
def instructions(values,ops):
 at=0;rows=[]
 while at<len(values):
  opcode=values[at];assert opcode in ops and ops[opcode]['name']is not None,('Unknown opcode',opcode)
  spec=ops[opcode];reader=spec['operandReader']
  if reader.startswith('parm'):width=1+int(reader[4:])
  elif reader=='do_proc':width=1
  elif reader in ('do_call','do_jump','do_sysreq'):width=2
  elif reader=='do_casetbl':width=3+2*values[at+1]
  else:raise AssertionError('Unknown operand-reader metadata')
  assert 0<width<=len(values)-at
  rows.append((at,width,spec['name']));at+=width
 assert at==len(values)
 return rows
def main():
 run=Path(json.loads((OUT/'private-run-locator.json').read_text('utf8'))['privateRun']).resolve();assert run.is_relative_to(PRIVATE_BASE.resolve())
 state=json.loads((run/'STATE.json').read_text('utf8'));assert state['compilerInvocations']==1
 target=run/'source/gamemodes/rrp-purchase-services-final.amx'
 diffs=json.loads((run/'PRIVATE-difference-offsets.json').read_text('utf8'))['physicalOffsets']
 metadata=json.loads((OUT/'opcode-metadata.json').read_text('utf8'));ops={r['opcode']:r for r in metadata['rows']}
 a,am,ah=read_code(BASE,diffs);b,bm,bh=read_code(target,diffs);assert len(a)==len(b)
 ai=instructions(a,ops);bi=instructions(b,ops);same_boundaries=ai==bi
 changes=[i for i,(l,r)in enumerate(zip(a,b))if l!=r];private=[]
 for cell in changes:
  at,width,name=next(r for r in ai if r[0]<=cell<r[0]+r[1]);proc=max((r[0]for r in ai if r[0]<=cell and r[2]=='proc'),default=0)
  xor=a[cell]^b[cell]
  private.append({'cellIndex':cell,'opcodeCellIndex':at,'mnemonic':name,'operandIndexIncludingOpcode':cell-at,
   'baselineWord':a[cell],'rebuiltWord':b[cell],'xor':xor,'priorProcCellIndex':proc,
   'baselineNearbyWords':list(a[max(0,at-8):at+width+8]),'rebuiltNearbyWords':list(b[max(0,at-8):at+width+8])})
 (run/'PRIVATE-opcode-differences.json').write_text(json.dumps({'mappedBefore':am,'mappedAfter':bm,'changes':private},indent=2)+'\n','utf8')
 result={'schema':'rrp-bounded-static-rebuild-opcode-differences-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'compilerInvocations':state['compilerInvocations'],'AMXExecuted':False,'codeCells':len(a),'instructionCount':len(ai),
  'opcodeMetadataGitBlobSHA':metadata['upstreamGitBlobSHA'],'entireCodeParsedToBoundary':True,
  'entireOpcodeNamesAndWidthsEqual':same_boundaries,'changedCodeCells':len(changes),
  'expandedCodeSHA256':{'baseline':ah,'rebuilt':bh,'equal':ah==bh},
  'changedInstructionKinds':sorted(set(r['mnemonic']for r in private)),
  'changedOpcodeWords':sum(r['operandIndexIncludingOpcode']==0 for r in private),
  'changedOperandWords':sum(r['operandIndexIncludingOpcode']!=0 for r in private),
  'allChangedWordsOneBitApart':all(r['xor']and r['xor']&(r['xor']-1)==0 for r in private),
  'operandsAndOffsetsPublished':False,'privateAnalysis':'PRIVATE-opcode-differences.json',
  'limits':['A parsed unchanged instruction layout is not proof identical operand semantics or gameplay.',
   'Operand values and nearby code remain private. Public report retains counts/opcode names/hashes only.',
   'No disassembler executable, AMX/native/server or second compiler invocation executed.']}
 (OUT/'opcode-difference-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({k:v for k,v in result.items()if k in ('instructionCount','entireOpcodeNamesAndWidthsEqual','changedCodeCells','changedInstructionKinds','changedOpcodeWords','changedOperandWords','allChangedWordsOneBitApart')},ensure_ascii=True))
if __name__=='__main__':main()
