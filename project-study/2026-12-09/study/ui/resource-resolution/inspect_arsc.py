"""Read exact resource entry names/IDs from the small current resource table.

Supports dense/sparse/offset16 type entries and compact/full entries, with bounds.
Names are read from compiled ARSC pools, independently of DEX R$field names.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
import hashlib,json,struct,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
EXPECTED={0x7f090130:'brHudMoney',0x7f090132:'brHudRoot',0x7f0904cc:'ui_layout',
          0x7f0902f8:'main_fl_root',0x7f090417:'snap_model_tag',0x7f09011e:'brDonateTileImage'}
def sha(b):return hashlib.sha256(b).hexdigest()
def u16(b,a):return struct.unpack_from('<H',b,a)[0]
def u32(b,a):return struct.unpack_from('<I',b,a)[0]
def chunks(b,start,end):
 at=start
 while at<end:
  assert at+8<=end
  kind,head,size=struct.unpack_from('<HHI',b,at);assert 8<=head<=size and at+size<=end
  yield at,kind,head,size;at+=size
 assert at==end
def pool(b,start):
 kind,head,size,count,styles,flags,texts,styleAt=struct.unpack_from('<HHIIIIII',b,start)
 assert kind==1 and head>=28 and head+4*(count+styles)<=size
 end=start+(styleAt or size);result=[]
 def len8(at):
  v=b[at];at+=1
  if v&0x80:v=((v&0x7f)<<8)|b[at];at+=1
  return v,at
 def len16(at):
  v=u16(b,at);at+=2
  if v&0x8000:v=((v&0x7fff)<<16)|u16(b,at);at+=2
  return v,at
 for n in range(count):
  at=start+texts+u32(b,start+head+n*4);assert start<=at<end
  if flags&0x100:
   _,at=len8(at);length,at=len8(at);assert at+length+1<=end
   text=b[at:at+length].decode('utf8');assert b[at+length]==0
  else:
   length,at=len16(at);assert at+length*2+2<=end
   text=b[at:at+length*2].decode('utf-16le');assert u16(b,at+length*2)==0
  result.append(text)
 return result
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  assert z.getinfo('resources.arsc').file_size<4*1024*1024;b=z.read('resources.arsc')
  imageRaw=z.read('assets/json/donate-items.json');imageItems=json.loads(imageRaw)['array']
 imageFields=Counter(row['imageId']for row in imageItems if'imageId'in row)
 literalNames=set(EXPECTED.values())|{'back2','tuning_back','image_test','image_test4'}
 literalNames.update(value.split('/',1)[-1]for value in imageFields if isinstance(value,str)and value)
 kind,head,size,count=struct.unpack_from('<HHII',b);assert kind==2 and size==len(b)
 packages=[];typeCounts=Counter();flagCounts=Counter();seen={};nameMap={};selected=[];literal=[];weapons=[]
 for at,kind,head,size in chunks(b,head,len(b)):
  if kind!=0x200:continue
  pkg=u32(b,at+8);name=b[at+12:at+268].decode('utf-16le').split('\0',1)[0]
  types=pool(b,at+u32(b,at+268));keys=pool(b,at+u32(b,at+276));typeOffset=u32(b,at+284)if head>=288 else 0
  packages.append({'id':pkg,'name':name,'chunkOffset':at,'chunkBytes':size,'typeIdOffset':typeOffset,
                   'typeNames':types,'keyCount':len(keys),'literalKeys':[k for k in keys if k in EXPECTED.values()]})
  for sub,kind,h,n in chunks(b,at+head,at+size):
   if kind!=0x201:continue
   typ=b[sub+8];flags=b[sub+9];entryCount=u32(b,sub+12);entriesStart=u32(b,sub+16)
   assert typ and typ<=len(types)and h<=entriesStart<=n and flags&~3==0
   configSize=u32(b,sub+20);assert 20+configSize<=h
   config=b[sub+20:sub+20+configSize].hex();flagCounts[str(flags)]+=1
   width=4 if flags&1 or not flags&2 else 2;assert h+width*entryCount<=entriesStart
   for i in range(entryCount):
    raw=u32(b,sub+h+4*i)if width==4 else u16(b,sub+h+2*i)
    if flags&1:idx=raw&0xffff;off=(raw>>16)*4
    elif flags&2:idx=i;off=0xffffffff if raw==0xffff else raw*4
    else:idx=i;off=raw
    if off==0xffffffff:continue
    entry=sub+entriesStart+off;assert entry+8<=sub+n
    sizeOrKey,ef,keyOrValue=struct.unpack_from('<HHI',b,entry)
    key=sizeOrKey if ef&8 else keyOrValue;assert key<len(keys)
    rid=(pkg<<24)|((typ+typeOffset)<<16)|idx;typeName=types[typ-1];entryName=keys[key]
    old=seen.setdefault(rid,(typeName,entryName));assert old==(typeName,entryName),hex(rid)
    fqname=name+':'+typeName+'/'+entryName;oldID=nameMap.setdefault(fqname,rid);assert oldID==rid
    typeCounts[typeName]+=1
    row={'id':f'0x{rid:08x}','package':name,'type':typeName,'name':entryName,'fullyQualifiedName':name+':'+typeName+'/'+entryName,
         'chunkOffset':sub,'entryOffset':entry,'keyPoolIndex':key,'flags':ef,'configHex':config}
    if rid in EXPECTED:row['DEXFieldLabel']=EXPECTED[rid];selected.append(row)
    if entryName in literalNames:literal.append(row)
    if typeName=='drawable'and entryName.startswith('weapon_'):weapons.append(row)
 assert len(packages)==count
 imageBindings=[]
 for value,count in sorted(imageFields.items()):
  assert isinstance(value,str)
  qualified=':'in value
  lookup=value if qualified else'com.russiarp.client:drawable/'+value
  alternative=value if qualified else'com.russiarp.hudx:drawable/'+value
  imageBindings.append({'JSONimageId':value,'rows':count,'JSONtypes':dict(Counter(str(row['type'])for row in imageItems if row.get('imageId')==value)),
                        'hasExplicitPackage':qualified,
                        'onlyAPKTableLookupWithAppDefault':f'0x{nameMap[lookup]:08x}'if lookup in nameMap else None,
                        'onlyAPKTableLookupWithHudxDefault':f'0x{nameMap[alternative]:08x}'if alternative in nameMap else None})
 result={'schema':'rrp-current-compiled-resource-entry-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'APK':'outputs/RUSSIA-RP-2.4.3.apk','resourcesARSCBytes':len(b),'resourcesARSC_SHA256':sha(b),
         'packages':packages,'uniqueResourceIDs':len(seen),'entryVariantsByType':dict(typeCounts),'typeChunkFlags':dict(flagCounts),
         'selectedByNumericID':selected,'selectedByLiteralEntryName':literal,
         'weaponDrawableEntries':weapons,
         'donateImageNames':{'asset':'assets/json/donate-items.json','bytes':len(imageRaw),'sha256':sha(imageRaw),'rows':len(imageItems),
                             'rowsWithImageIdField':sum(imageFields.values()),'rowsMissingImageIdField':sum('imageId'not in row for row in imageItems),
                             'qualifiedRows':sum(count for value,count in imageFields.items()if':'in value),
                             'unqualifiedRows':sum(count for value,count in imageFields.items()if':'not in value),'bindings':imageBindings,
                             'missingFieldTypes':dict(Counter(str(row['type'])for row in imageItems if'imageId'not in row)),
                             'scope':'Only image name strings inspected; no price, entitlement or billing analysis. Table lookup is conditional on only the inventoried APK resource table, not a measured Android getIdentifier result.'},
         'selectedMissingIDs':[f'0x{rid:08x}'for rid in EXPECTED if rid not in seen],
         'limits':['Actual compiled names and entry IDs only; no Android AssetManager or View inflation executed.',
                   'All type configurations are enumerated, but this is not complete resource value/overlay/config resolution.',
                   'DEX field labels can differ from resource entry names; no automatic equivalence is assumed.',
                   'Missing JSON imageId fields are counted as absent; no claim about model/Gson runtime defaults or actual UI branch from absence alone.']}
 (OUT/'resource-entry-proof.json').write_text(json.dumps(result,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'packageNames':[r['name']for r in packages],
                   'selected':[{k:r[k]for k in('id','name')}for r in selected],
                   'literalNameHits':len(literal),'uniqueIDs':len(seen),'imageNameCounts':len(imageBindings),
                   'qualifiedImageRows':result['donateImageNames']['qualifiedRows'],
                   'shortImageRows':result['donateImageNames']['unqualifiedRows'],
                   'missingImageFields':result['donateImageNames']['rowsMissingImageIdField']},ensure_ascii=True))
if __name__=='__main__':main()
