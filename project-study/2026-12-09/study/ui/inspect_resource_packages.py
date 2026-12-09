"""Read resource-table package identity using bounded headers only."""
from pathlib import Path
import hashlib,json,struct,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def main():
 prior=json.loads((OUT/'source-provenance.json').read_text('utf8'));packages=[]
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  info=z.getinfo('resources.arsc');assert info.file_size<32*1024**2
  with z.open(info)as f:
   typ,header,size,count=struct.unpack('<HHII',f.read(12));assert typ==2 and size==info.file_size
   at=header
   while at<size:
    f.seek(at);kind,h,n=struct.unpack('<HHI',f.read(8));assert h>=8 and n>=h and at+n<=size
    if kind==0x200:
     raw=f.read(min(h-8,280));assert len(raw)>=260
     package_id=struct.unpack_from('<I',raw)[0];name=raw[4:260].decode('utf-16le').split('\0',1)[0]
     packages.append({'id':package_id,'name':name,'chunkOffset':at,'chunkBytes':n})
    at+=n
   assert at==size and len(packages)==count
 result={'schema':'rrp-current-ui-resource-package-inventory-v1','APKPackage':'com.russiarp.client','resourceTableSHA256':prior['actualSelectedPayloadSHA256']['resources.arsc']['sha256'],'resourceTableBytes':info.file_size,'packages':packages,'method':'Bounded resource-table package header reads; resource payload hash inherited from source-provenance streaming pass.','runtimeLookupTested':False}
 target=OUT/'resource-packages.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
