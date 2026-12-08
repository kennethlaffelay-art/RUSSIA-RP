import pathlib,json,hashlib,datetime
V=pathlib.Path(__file__).resolve().parent;W=V.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def binding(p):return {'path':str(p.relative_to(W)).replace('\\','/'),'sha256':sha(p),'bytes':p.stat().st_size}
old=V/'historical/integration-before-unused-pin-prune.json';oldbuild=V/'historical/wrapper-before-unused-pin-prune-build-report.json';b=V/'wrapper/build-report.json'
s=json.loads(old.read_text());before=json.loads(oldbuild.read_text());after=json.loads(b.read_text());assert before['binarySHA256']==after['binarySHA256']=='14a87926eaf4f5c410170c864a427c8488aeb20ff68acb553a62f2df64ae52fa';assert before['ownFixtureSourceSHA256']==after['ownFixtureSourceSHA256']
removed=set(before['sourcePins'])-set(after['sourcePins']);assert len(removed)==2 and all('/lighting/gradient-next/'in x.replace('\\','/')for x in removed)
for p,d in after['sourcePins'].items():assert sha(W/p)==d
s['sourceBinding']={p.replace('\\','/'):d for p,d in after['sourcePins'].items()};s['artifactBinding']['build']=binding(b);s['artifactBinding']['builder']=binding(V/'build_wrapper.py')
s['pinningDerivation']={'reason':'Removed two unused gradient prototype header pins. They were never included or linked by this fixture. Actual runtime sources, generated C++ and resulting executable are byte-identical; original GPU results apply without retesting.','historicalSeal':binding(old),'historicalBuild':binding(oldbuild),'removedUnusedHeaders':sorted(removed),'fixtureELFByteIdentical':True};s['createdUTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();p=V/'qualification/integration-independent-qualification.json';assert sha(p)==sha(old);p.write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');print(json.dumps(binding(p)))
