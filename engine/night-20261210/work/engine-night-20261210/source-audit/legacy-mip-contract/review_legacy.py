"""Read-only real-header/static native mip contract. No native decoder/upload."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=R.parents[3];A=N/'skin-real-assets';OLD=W/'work/engine-upgrade-20261208';CACHE=W/'work/unified-launch-20261206/cache/materialized-g20-r2/texdb'
def sha(b):return hashlib.sha256(b).hexdigest()
def stream_sha(file):
 h=hashlib.sha256()
 for b in iter(lambda:file.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def expanded_length_only(body,block,limit):
 # Count legal encoded groups without producing/decoding a payload buffer.
 assert len(body)>=4
 if body[:4]==b'\0'*4:assert len(body)-4<=limit;return len(body)-4,{'uncompressedBody':True,'literalGroups':0,'runGroups':0}
 marker=body[0];offset=4;size=0;literal=runs=0
 while offset<len(body):
  if body[offset]==marker:
   assert offset+2+block<=len(body)and body[offset+1]>0;count=body[offset+1];offset+=2+block;runs+=1
  else:assert offset+block<=len(body);count=1;offset+=block;literal+=1
  size+=count*block;assert size<=limit
 assert offset==len(body);return size,{'uncompressedBody':False,'literalGroups':literal,'runGroups':runs}
def sizes(w,h):
 out=[]
 while True:
  out.append({'width':w,'height':h,'bytes':max(4,w)*max(4,h)//2})
  if w==h==1:return out
  w,h=max(1,w//2),max(1,h//2)
def main():
 textureMeta=A/'textures-v2.json';meta=json.loads(textureMeta.read_bytes());staticPath=OLD/'assets-next/mp-loader/loader-static-proof.json';static=json.loads(staticPath.read_bytes());forcePath=OLD/'assets-next/mip-force/mip-force-proof.json';force=json.loads(forcePath.read_bytes());compatPath=OLD/'assets-next/mp-loader/size-compatibility-proof.json';compat=json.loads(compatPath.read_bytes());pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(textureMeta,staticPath,forcePath,compatPath,OLD/'assets/texture_mips.py',Path(__file__))};rows=[]
 for name,pin in meta['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;pins[name]=pin
 for name,row in meta['found'].items():
  file=A/row['recordFile'];raw=file.read_bytes();assert len(raw)==row['recordBytes']and sha(raw)==row['recordSHA256'];pins[file.relative_to(W).as_posix()]=sha(raw);key,fmt,w,hf,length=struct.unpack_from('<HHHHI',raw);h=hf&0x7fff;assert fmt==0x83f0 and hf&0x8000 and length==len(raw)-12 and 0<w<=4096 and 0<h<=4096 and not w&(w-1)and not h&(h-1);mips=sizes(w,h);logical=sum(x['bytes']for x in mips);decoded,count=expanded_length_only(raw[12:],8,logical);assert decoded==row['decodedBytes'];prefix=[i+1 for i in range(len(mips))if sum(x['bytes']for x in mips[:i+1])==decoded];assert prefix==[row['storedMipLevels']]and len(mips)==row['fullMipLevels'];assert decoded<logical
  folder=CACHE/row['bank'];tocPath=folder/(row['bank']+'.dxt.toc');dat=folder/(row['bank']+'.dxt.dat');textPath=folder/(row['bank']+'.txt');bank=next(x for x in meta['checkedBanks']if x['bank']==row['bank']);toc=tocPath.read_bytes();assert sha(toc)==bank['tocSHA256']and sha(textPath.read_bytes())==bank['metadataSHA256'];assert struct.unpack_from('<I',toc,4*(row['row']+1))[0]==row['recordOffset'];assert dat.stat().st_size==bank['datBytes']and row['recordOffset']+len(raw)<=dat.stat().st_size
  with dat.open('rb')as f:f.seek(row['recordOffset']);assert f.read(len(raw))==raw
  pins[tocPath.relative_to(W).as_posix()]=sha(toc);pins[textPath.relative_to(W).as_posix()]=bank['metadataSHA256'];pointer=0;uploads=[]
  for i,level in enumerate(mips):
   uploads.append({'logicalLevel':i,**level,'coalescedPayloadOffset':pointer,'endExclusive':pointer+level['bytes'],'coveredByStoredPayload':pointer+level['bytes']<=decoded})
   if i+1<len(mips)and level['bytes']>mips[i+1]['bytes']:pointer+=level['bytes']
  span=max(x['endExclusive']for x in uploads);assert span<=decoded<=logical;minimum4Count=next(i+1 for i,x in enumerate(mips)if max(x['width'],x['height'])<=4);rows.append({'name':name,'recordSHA256':sha(raw),'recordBytes':len(raw),'header':{'firstKey16':hex(key),'format':hex(fmt),'width':w,'height':h,'heightMipFlagWord':hex(hf),'encodedBodyBytes':length},'RLEExpandedLengthCountOnly':decoded,'RLECounter':count,'storedStrictMipPrefixLevels':prefix[0],'logicalNativeCountWithMipFlag':len(mips),'MPForcedCountTrue':1,'hypotheticalStopAtMaximumDimension4Count':minimum4Count,'strictCompleteChainParserWouldAccept':False,'fullLogicalMipBytes':logical,'coalescedAddressReadSpanBytes':span,'storedPayloadCoversReviewedAddressSpan':True,'logicalAllocationSizeCoversStoredPayload':True,'extraStoredBytesBeyondCoalescedSpan':decoded-span,'missingLogicalTailLevels':len(mips)-prefix[0],'uploadsFromPureSizeModel':uploads,'originalDATBoundedEntryExact':True})
 nativeProofs={}
 for abi in('arm64-v8a','armeabi-v7a'):
  game=static['abis'][abi]['libGame.so'];mp=static['abis'][abi]['libmultiplayer.so'];gc=game['functions']['_ZNK14TextureListing11GetMipCountEv'];mc=force['ABIs'][abi]['predicate'];assert not gc['calls'];assert force['ABIs'][abi]['multiplayerSHA256']==mp['sha256'];assert compat['ABIs'][abi]['GameSHA256']==game['sha256']and compat['ABIs'][abi]['MPSHA256']==mp['sha256'];assert compat['ABIs'][abi]['mipSizeComparisons']>0
  create=game['functions']['_ZNK23TextureListingContainer12CreateRasterERK20TextureDatabaseEntry'];lo,hi=(0x285370,0x2853a0)if abi=='arm64-v8a'else(0x1e8e2a,0x1e8e46);plateau=[x for x in create['disassembly']if lo<=int(x['address'],16)<hi];assert any(x['op']in('b.ls','bls')for x in plateau)and any(x['op']=='add'for x in plateau)
  nativeProofs[abi]={'GameSHA256':game['sha256'],'MPSHA256':mp['sha256'],'GameMipCount':gc,'MPMipCount':mc,'nativeMinimumBlockPointerAdvanceStaticWindow':plateau,'GameMipSizeSymbol':game['functions']['_ZNK14TextureListing10GetMipSizeEj']['address'],'GameTotalSizeSymbol':game['functions']['_ZNK14TextureListing12GetTotalSizeEv']['address'],'MPGameTotalSizeIsDynamicBridge':True,'prior243CompleteRecordPurePredicateProofSHA256':sha(compatPath.read_bytes())}
 # Verify these exact inspected libraries remain in the current signed full246
 # workspace APK. Zip decompression/hash only; no native code is loaded.
 apk=W/'outputs/RUSSIA-RP-2.4.6.apk';expected='0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7'
 with apk.open('rb')as f:assert stream_sha(f)==expected
 current={}
 with zipfile.ZipFile(apk)as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   current[abi]={}
   for library in('libGame.so','libmultiplayer.so'):
    with z.open('lib/'+abi+'/'+library)as f:actual=stream_sha(f)
    assert actual==static['abis'][abi][library]['sha256'];current[abi][library]=actual
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-real-legacy-mip-static-compatibility-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'bounded-static-compatible-for-reviewed-address-model','sourceBinding':pins,'records':rows,'nativeStaticBindings':nativeProofs,'current246FullAPK_SHA256':expected,'current246PackagedNativeLibrarySHA256':current,
  'findings':['Native logical GetMipCount does not stop at4px. With the height mip flag, Game and MP-force-false halve both dimensions to1x1:10levels and9levels for these two actual headers.','GetMipCount does not read firstKey16, format, encoded record length or an explicit stored mip count. The firstkey meaning is not otherwise established here.','BC1 GetMipSize clamps storage dimensions to at least4. Reviewed CreateRaster increments its source pointer only when current byte size exceeds next byte size; equal minimum-block sizes therefore reuse one8-byte source block.','These two legitimate legacy prefixes cover the coalesced address span despite failing the strict independent-full-chain byte-sum parser. Petrovich stores9logical-prefix blocks but reads shared-tail span8bytes shorter; COP stores7 and exactly covers shared-tail span.','The metadata observations do not support one universal exporter stop-at4 rule: Petrovich contains an additional2x2 prefix level, while COP ends at2x4.','Game logical total-size arithmetic sums all full logical levels. It is not equal to these stored prefix lengths, but the reviewed logical total exceeds both stored length and modeled source span.'],
  'compatibilityContract':['Keep full logical mip count separate from physical payload layout/prefix count. A mip flag is not an explicit stored-level count.','For these BC1 power-of-two records only, independently validate encoded groups/length, exact record bounds, logical per-level block sizes and coalesced source span before labeling compatible with this reviewed native addressing model.','Do not reinterpret every short chain as valid: the two selected original prefixes are sufficient under the reviewed model. This does not admit arbitrary missing data, formats or dimensions.','Do not change original cache records, force flags, native loader or earlier complete243-record qualification. Root level0 preview remains GL_LINEAR with partial-chain limitation explicit.'],
  'unresolvedRuntimeConditions':['Actual disableMipChainForce after startup/settings is not known; true forces1in the inspected MP predicate. Initial zero BSS alone does not establish runtime state.','Dynamic symbol resolution/interposition, exact active loader/backend/fallback and actual physical GPU upload behavior are not proven by this static/pure-size review.','No claim that firstKey16 has no other runtime meaning; only these mip-count predicates are shown not to consult it.','Actual lower-level pixel filtering/quality for shared minimum blocks is not equal to independent correctly filtered full-chain pixels and is not qualified here.'],
  'safetyScope':{'recordOutputLengthCountedWithoutPayloadExpansion':True,'nativeDecoderExecuted':False,'nativeCodeExecutedOrEmulated':False,'GPUUploadExecuted':False,'unsafeConsumerOrOOBExecuted':False,'compressionPixelDecoderExecuted':False,'entireDATReadOrCopied':False},'cacheChanged':False,'productionFilesChanged':False,'ADBUsed':False,'GLExecuted':False,'actualGame':False,'physicalGPU':False};target=R/'compatibility-contract.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'records':[{k:r[k]for k in('name','storedStrictMipPrefixLevels','logicalNativeCountWithMipFlag','fullLogicalMipBytes','RLEExpandedLengthCountOnly','coalescedAddressReadSpanBytes','extraStoredBytesBeyondCoalescedSpan')}for r in rows],'nativeCodeExecuted':False}))
if __name__=='__main__':main()
