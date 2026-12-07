from pathlib import Path
import json,hashlib,re
R=Path(__file__).resolve().parent;W=R.parents[2]
H=W/'work/miniapp-crmp-20261207'
S=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
def read(p):return json.loads(Path(p).read_text('utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=read(H/'account-admin-mapping.json');p=read(H/'property-vehicle-mapping.json');v=read(H/'vehicle-models.json')
assert sha(S/'gamemodes/reBR.pwn')=='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
proof={}
for path in ('gamemodes/supreme_admin.inc','gamemodes/supreme_admin_data.inc','gamemodes/supreme_admin_commands.inc','gamemodes/dx_services.inc','gamemodes/mirage_owner.inc','pawno/include/brblackpass.inc'):
 assert sha(S/path)==a['sourceHashes'][path];proof[path]=sha(S/path)
assert sha(S/'include/system/vehicle.pwn')==v['sourceSHA256']
supreme=a['admin']['systems'][0]
old=(W/'work/full-donor-20261207/server/expansion-v2/stage/gamemodes/reBR.pwn').read_bytes()
current=(S/'gamemodes/reBR.pwn').read_bytes()
for name in ('g_house_type','crSteps'):
 pattern=rb'new[^\r\n]*\b'+name.encode()+rb'[^\r\n]*[\r\n]+.*?^[ \t]*};'
 before=re.search(pattern,old,re.M|re.S);after=re.search(pattern,current,re.M|re.S)
 assert before and after and before[0]==after[0],name+' catalog changed'
 proof['inline:'+name]=hashlib.sha256(after[0]).hexdigest()
catalog={'schema':'rrp-miniapp-current-public-catalog-v1','canonicalMainSHA256':sha(S/'gamemodes/reBR.pwn'),'sourceHashes':proof,'vehicleSourceSHA256':v['sourceSHA256'],
 'vehicles':[{k:row[k]for k in('model_id','name','catalog_price_game_rub','configured_donate_rub','vi_type_raw','class_label')}for row in v['models']],
 'houseTypes':[{k:row[k]for k in('type','name','interior','rooms')}for row in p['houseInteriorTypes']],
 'businessTypes':[{k:row[k]for k in('type','label')}for row in p['businesses']['typeCatalog']],
 'supremeRanks':supreme['rankNames'],'careerRanks':a['admin']['systems'][1]['rankNames'],
 'commands':[{k:row[k]for k in('command','descriptionRU','minimumSupremeRank','packageIndex','usesStandardTargetGuard')}for row in supreme['registry']],
 'ownerCanonicalNickname':'Russia_Boss','ownerLegacyRank':13}
for row in catalog['careerRanks']:row.pop('evidence',None)
assert len(catalog['commands'])==55 and len(catalog['vehicles'])==212
(R/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'vehicles':212,'commands':55,'catalogSHA256':sha(R/'catalog.json')}))
