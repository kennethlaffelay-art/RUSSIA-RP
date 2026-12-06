"""Read-only IMG v2 / IDE / texture inventory for the pinned RUSSIA RP cache.

This checks containers and model-name candidates, not native runtime rendering.
Only output JSON below --out is written. No payloads are extracted or changed.
"""
import argparse, collections, hashlib, json, pathlib, re, struct, sys

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def img(path, root):
    result={'path':path.relative_to(root).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path)}
    entries=[]; issues=[]; observations=[]
    with path.open('rb') as f:
        header=f.read(8)
        if len(header)!=8 or header[:4]!=b'VER2':
            result.update(format='unrecognized',headerHex=header.hex(),issues=['Not a supported VER2 IMG']);return result,entries
        count=struct.unpack_from('<I',header,4)[0]
        if count>1000000 or 8+count*32>result['bytes']:
            result.update(format='VER2',issues=['Invalid directory size']);return result,entries
        directory=f.read(count*32); floor=(8+count*32+2047)//2048*2048
        names=collections.Counter(); extensions=collections.Counter(); versions=collections.Counter()
        for i in range(count):
            offset,streaming,archive,name=struct.unpack_from('<IHH24s',directory,i*32)
            raw=name.split(b'\0',1)[0]; name=raw.decode('ascii','replace'); size=(streaming or archive)*2048; start=offset*2048
            ent={'name':name,'offset':start,'allocatedBytes':size,'streamingSectors':streaming,'archiveSectors':archive}
            names[name.lower()]+=1;ext=pathlib.PurePosixPath(name).suffix.lower();extensions[ext]+=1
            valid=True
            if not name or '/' in name or '\\' in name or name in ('.','..'):issues.append({'entry':name,'issue':'Unsafe or empty name'});valid=False
            if start<floor or size<=0 or start+size>result['bytes']:issues.append({'entry':name,'issue':'Range outside data area','offset':start,'bytes':size});valid=False
            if valid and ext in ('.dff','.txd'):
                f.seek(start);chunk=f.read(12)
                if len(chunk)==12:
                    cid,length,version=struct.unpack('<III',chunk)
                    ent.update(rootChunk=cid,rootChunkBytes=length,rootVersionHex=hex(version));versions[hex(version)]+=1
                    expected=0x10 if ext=='.dff' else 0x16
                    if cid!=expected:observations.append({'entry':name,'observation':'Nonstandard first chunk; may be native wrapper or prefixed RenderWare stream','expected':expected,'actual':cid,'actualHex':hex(cid)})
                    elif length+12>size:observations.append({'entry':name,'observation':'Root chunk length exceeds allocated entry; requires native format review','bytes':length+12,'allocated':size})
            elif valid and ext=='.col':
                f.seek(start);ent['collisionMagic']=f.read(4).decode('ascii','replace')
                if ent['collisionMagic'] not in ('COLL','COL2','COL3','COL4'):observations.append({'entry':name,'observation':'Unrecognized or empty collision prefix; requires native format review','actual':ent['collisionMagic']})
            entries.append(ent)
        spans=sorted((e['offset'],e['offset']+e['allocatedBytes'],e['name']) for e in entries if e['allocatedBytes']>0)
        for a,b in zip(spans,spans[1:]):
            if a[1]>b[0]:issues.append({'entry':b[2],'issue':'Overlapping allocation','other':a[2]})
        result.update(format='VER2',entryCount=count,extensions=dict(extensions),renderwareRootVersions=dict(versions),duplicateNames={k:v for k,v in names.items() if v>1},issues=issues,payloadObservations=observations)
    return result,entries

def ide(path,root):
    rows=[];section=''
    for line_no,line in enumerate(path.read_text('cp1251',errors='replace').splitlines(),1):
        s=line.split('#',1)[0].strip()
        if not s:continue
        if s.lower()=='end':section='';continue
        if ',' not in s:section=s.lower();continue
        parts=re.split(r'[,\s]+',s)
        if len(parts)<3:continue
        try:mid=int(parts[0])
        except ValueError:continue
        if section not in ('objs','tobj','anim','cars','peds','weap','hier'):continue
        kind={'cars':'vehicle','peds':'ped','hier':'hierarchy','weap':'weapon'}.get(section,'object')
        rows.append({'id':mid,'kind':kind,'model':parts[1].lower(),'txd':parts[2].lower(),'section':section,'source':path.relative_to(root).as_posix(),'line':line_no})
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--cache',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path);p.add_argument('--fail-on-container-or-pin',action='store_true');a=p.parse_args();root=a.cache.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    containers=[];allentries=[]
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower()=='.img':
            info,entries=img(path,root);containers.append(info)
            allentries.extend(dict(e,container=info['path']) for e in entries)
    rows=[]
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower()=='.ide':rows.extend(ide(path,root))
    byid=collections.defaultdict(list);bymodel=collections.defaultdict(list)
    for r in rows:byid[str(r['id'])].append(r);bymodel[r['model']].append(r)
    names=collections.defaultdict(list)
    for e in allentries:names[e['name'].lower()].append(e['container'])
    for path in root.rglob('*'):
        if path.is_file() and path.suffix.lower()=='.dff':names[path.name.lower()].append(path.relative_to(root).as_posix())
    missing=[]
    for r in rows:
        if r['model']+'.dff' not in names:missing.append(r)
    texfiles=[{'path':x.relative_to(root).as_posix(),'bytes':x.stat().st_size} for x in sorted(root.rglob('*')) if x.is_file() and x.suffix.lower() in ('.pvr','.dxt','.etc','.tmb','.toc','.dat','.txt') and '/texdb/' in '/'+x.relative_to(root).as_posix().lower()]
    textures=[]
    for path in sorted((root/'texdb').glob('*/*.txt')):
        explicit=[];aliases=0
        for line in path.read_text('cp1251',errors='replace').splitlines():
            name=re.match(r'^"([^"]+)"',line)
            if not name:continue
            width=re.search(r'\bwidth=(\d+)',line);height=re.search(r'\bheight=(\d+)',line)
            if width and height:explicit.append({'name':name[1],'width':int(width[1]),'height':int(height[1])})
            elif 'affiliate=' in line:aliases+=1
        textures.append({'path':path.relative_to(root).as_posix(),'explicitTextures':len(explicit),'aliases':aliases,'maxDimension':max((max(x['width'],x['height']) for x in explicit),default=0),'dimensions':dict(collections.Counter(str(x['width'])+'x'+str(x['height']) for x in explicit)),'dimensionsFromTextMetadataOnly':True})
    kindcounts=collections.Counter(r['kind'] for r in rows)
    summary={'schema':'rrp-readonly-container-model-audit-v1','cacheRoot':str(root),'runtimeVerified':False,'cacheModified':False,'containers':containers,'containerIssueCount':sum(len(x['issues']) for x in containers),'payloadObservationCount':sum(len(x.get('payloadObservations',[])) for x in containers),'totalEntries':len(allentries),'entryTypes':dict(collections.Counter(pathlib.PurePosixPath(x['name']).suffix.lower() for x in allentries)),'ideRows':len(rows),'ideKinds':dict(kindcounts),'distinctModelIDs':len(byid),'duplicateModelIDs':sum(len(v)>1 for v in byid.values()),'uniqueNameMissingDFF':len({r['model'] for r in missing}),'missingDFFRows':len(missing),'missingDFFByKind':dict(collections.Counter(r['kind'] for r in missing)),'textureFiles':texfiles,'textureMetadata':textures,'limitations':['Checks candidate registries across all IDE files, not effective native load order.','Missing DFF candidates may be supplied by native registration or other proprietary loaders.','Mobile TEXDB dimensions come from shipped text metadata, not decoded GPU payloads. Alpha and native GPU compatibility are not certified.','RenderWare root ranges do not validate geometry, skeletons, materials, texture references or collision semantics.','Nonstandard payload prefixes are observations, not proof of corruption; the closed native loader may support them.','SA model namespaces and cache are not compatible with stock Vice City reVC.','Phone Wake content was not available and has not been inspected.']}
    if a.manifest:
        manifest=json.loads(a.manifest.read_text('utf8'));pinchecks=[]
        for item in manifest['files']:
            path=root.joinpath(*item['path'].split('/')).resolve()
            safe=path.is_relative_to(root)
            actual_bytes=path.stat().st_size if safe and path.is_file() else None
            actual_sha=sha(path) if actual_bytes==item['size'] else None
            pinchecks.append({'path':item['path'],'pass':safe and actual_bytes==item['size'] and actual_sha==item['sha256']})
        summary['pinnedManifest']={'path':str(a.manifest.resolve()),'sha256':sha(a.manifest),'checks':len(pinchecks),'passed':sum(x['pass'] for x in pinchecks),'failures':[x['path'] for x in pinchecks if not x['pass']]}
    for name,value in [('summary.json',summary),('img-entry-index.json',allentries),('ide-model-index.json',rows),('ide-missing-dff-candidates.json',missing)]:
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('containers','textureFiles','textureMetadata','limitations','cacheRoot')}))
    print(json.dumps([{'path':x['path'],'format':x['format'],'entries':x.get('entryCount'),'issues':len(x['issues']),'duplicates':len(x.get('duplicateNames',{}))} for x in containers]))
    if a.fail_on_container_or_pin and (summary['containerIssueCount'] or summary.get('pinnedManifest',{}).get('failures')):sys.exit(2)
if __name__=='__main__':main()
