"""Pin the local inventory HTML bridge, without loading WebView or executing JS."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    member='assets/russia/inventory.html'
    with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
        info=z.getinfo(member);assert info.file_size<2*1024*1024;raw=z.read(member)
    text=raw.decode('utf8');lines=text.splitlines();anchors=[]
    for token in ('__GAME_DATA__','rrp-inv://','bagBack','applyInventoryModel'):
        hits=[i+1 for i,line in enumerate(lines)if token in line];assert hits,token
        anchors.append({'literal':token,'lines':hits})
    report={'schema':'rrp-local-inventory-web-bridge-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
            'APKMember':member,'bytes':len(raw),'sha256':sha(raw),'scriptExecuted':False,'WebViewLoaded':False,
            'anchors':anchors,'URIConstantsObserved':sorted(set(re.findall(r'rrp-inv://[^\s\x27\x22<>`]*',text))),
            'javascriptFunctionNamesObserved':sorted(set(re.findall(r'(?:function\s+|window\.)([A-Za-z_$][\w$]*)',text))),
            'limits':['Literal/function-name inventory only, not a complete DOM/callback schema.','No browser, WebView, external URL, image/native renderer or server used.','Keep local template+Java bridge+dialog reply ID together when porting.']}
    (OUT/'inventory-web-contract.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps({'bytes':len(raw),'sha256':sha(raw),'bridgeURIs':report['URIConstantsObserved'],'functions':report['javascriptFunctionNamesObserved']}))
if __name__=='__main__':main()
