"""Readable selected actual-DEX paths, using the sealed lifecycle disassembler."""
from pathlib import Path
import importlib.util,json,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrender',OUT.parent/'gui-lifecycle/render_bytecode.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def main():
 data=json.loads((OUT/'java-paths-raw.json').read_text('utf8'));lines=[]
 for name,c in data['selectedClasses'].items():
  if name.startswith(('Lcom/russiarp/inventory/','Lcom/wn/blackrussia/game/ui/util/EntitySnaps')):methods=c['methods']
  elif name.startswith('Landroidx/'):methods=[m for m in c['methods']if m['method']['name']in('getResources','getIdentifier','shouldBeUsed')]
  elif name=='Lcom/wn/blackrussia/game/ui/donate/DonateTileAdapter;':methods=[m for m in c['methods']if m['method']['name']=='bindImage']
  else:continue
  lines.append('\nCLASS '+name+' DEX='+c['DEX']+' SUPER='+str(c['super']))
  for field in c['fields']:lines.append('FIELD '+r.sig(field)+' ACCESS='+str(field['access']))
  for m in methods:
   lines.append('\nMETHOD '+r.sig(m['method'])+' SHA='+m['codeWordsSHA256'])
   lines.extend(r.render(i)for i in m['instructions'])
 for m in data['gameDynamicLookupBodies']:
  if m['method']['class'].startswith('Lcom/russiarp/inventory/'):continue
  lines.append('\nMETHOD '+r.sig(m['method'])+' SHA='+m['codeWordsSHA256'])
  lines.extend(r.render(i)for i in m['instructions'])
 (OUT/'snapshot-resource-bytecode.txt').write_text('\n'.join(lines)+'\n','utf8')
 print(json.dumps({'listLines':len(lines),'bytes':(OUT/'snapshot-resource-bytecode.txt').stat().st_size}))
if __name__=='__main__':main()
