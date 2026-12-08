"""Two1024-byte public HTTP ranges only; not Android cache-loader proof."""
import pathlib,json,hashlib,urllib.request,urllib.parse,datetime
H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;O=H/'public241';O.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def fetch_json(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RUSSIA-RP-Independent-Release-QA','Accept':'application/vnd.github+json','Cache-Control':'no-cache'}),timeout=25)as r:return json.load(r)
old=fetch_json('https://api.github.com/repos/kennethlaffelay-art/RUSSIA-RP/releases/tags/russia-rp-v2.4.0');prior=json.loads((V/'public-release/api-after.json').read_text('utf8'))
fields=lambda a:{k:a[k]for k in('id','name','size','digest','state','browser_download_url')}
assert old['id']==prior['id']==473164669 and old['draft']is False and old['prerelease']is True and old['target_commitish']==prior['target_commitish']
assert sorted(map(fields,old['assets']),key=lambda r:r['id'])==sorted(map(fields,prior['assets']),key=lambda r:r['id'])
meta=json.loads((E/'release241-tools/publication/release/2.4.1/metadata.json').read_text('utf8'));ref=meta['resourceReference'];assert ref['sha256']=='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'and ref['bytes']==33933648 and ref['release']=='russia-rp-v2.4.0'
asset=next(a for a in old['assets']if a['browser_download_url']==ref['url']);assert asset['size']==ref['bytes']and asset['digest']=='sha256:'+ref['sha256']
manifest=json.loads((E/'resource-public-manifest.json').read_text('utf8'));parts=manifest['files'];expected=[]
for index,side in[(0,'prefix'),(-1,'tail')]:
 row=parts[index];p=pathlib.Path(row['localFile']);raw=p.read_bytes();assert len(raw)==row['bytes']and sha(raw)==row['sha256'];expected.append(raw[:1024]if side=='prefix'else raw[-1024:])
ranges=[(0,1023),(ref['bytes']-1024,ref['bytes']-1)];rows=[];etag=None
for i,(begin,end)in enumerate(ranges):
 headers={'User-Agent':'RUSSIA-RP-Independent-Release-QA','Accept':'application/octet-stream','Cache-Control':'no-cache','Range':f'bytes={begin}-{end}'}
 if i==1 and etag and not etag.startswith('W/'):headers['If-Range']=etag
 with urllib.request.urlopen(urllib.request.Request(ref['url'],headers=headers),timeout=30)as r:
  raw=r.read(1025);content_range=r.headers.get('Content-Range');length=r.headers.get('Content-Length');current_etag=r.headers.get('ETag');assert r.status==206 and len(raw)==1024 and content_range==f'bytes {begin}-{end}/{ref["bytes"]}'and(length is None or int(length)==1024);assert raw==expected[i]
  if i==0:etag=current_etag
  else:assert current_etag==etag
  rows.append({'range':headers['Range'],'IfRangeUsed':'If-Range'in headers,'status':r.status,'bytesRead':len(raw),'ContentRange':content_range,'ContentLength':length,'ETag':current_etag,'AcceptRanges':r.headers.get('Accept-Ranges'),'finalHost':urllib.parse.urlparse(r.geturl()).hostname,'bodySHA256':sha(raw),'exactLocalPartBytesMatched':True})
result={'schema':'rrp-public-resource-bounded-resume-probe-v1','status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceURL':ref['url'],'resourceReference':ref,'old240ReleaseAndAll24AssetMetadataUnchanged':True,'old240ReleaseID':old['id'],'priorPublicVerificationSHA256':sha((V/'public-release-independent-review.json').read_bytes()),'ranges':rows,'totalResponseBodyBytes':2048,'bothResponsesHTTP206':True,'consistentETag':rows[0]['ETag']==rows[1]['ETag'],'newArtifactFileCreated':False,'limits':['Only server-side bounded partial responses and unchangedpublic metadata verified; not Androidloader/resume/cachemigration or phone proof.','Two1024-byte bodies match frozenlocal prefix/tail parts. This does not re-download/re-hash the complete resource pack; previous full public SHA256 proof remains separately pinned.']}
p=O/'resource-resume-probe.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':2048,'ETag':etag,'receiptSHA256':sha(p.read_bytes())}))
