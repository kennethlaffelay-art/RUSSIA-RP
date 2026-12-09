"""Read exact mapped ELF symbols and bounded anonymous helper slices."""
from pathlib import Path
import importlib.util,json,mmap,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bootstrap_reader',OUT/'inspect_bootstrap.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
report={}
prior=json.loads((OUT/'bootstrap-inventory.json').read_text())
for lib,row in prior['libraries'].items():
    with (b.W/row['matchingExistingELF']['path']).open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
        e=b.m.ELF(mm)
        matches=[s for s in e.symbols if any(t in s['name']for t in ('tolower','Lower','Case','case','Storage','File','LoadObject','AddAtomicModel','AddPedModel','AddVehicleModel','InitialiseGame'))]
        slices={}
        for addr,size in ((0x1c6348,256),(0x1dd2ac,164),(0x1a33e8,100)) if lib=='libmultiplayer.so' else ():
            slices[hex(addr)]={'method':'bounded slice; no implied full symbol extent','instructions':b.m.disassemble(e,{'address':addr,'size':size})}
        report[lib]={'sha256':row['actualAPKPayloadSHA256'],'symbols':matches,'anonymousSlices':slices}
(OUT/'bootstrap-symbol-queries.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
for lib,row in report.items():
    print(lib)
    for s in row['symbols']:
        if any(t in s['name']for t in ('tolower','Lower','Case','case','LoadObject','AddAtomicModel','AddPedModel','AddVehicleModel')):print(s['name'],hex(s['address']),s['size'])
    for addr,sl in row['anonymousSlices'].items():
        print(addr)
        for i in sl['instructions']:print(i['address'],i['op'],i['args'])
