"""Read exact DEX encoded static resource-ID constants without class initialization."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lifecycle_reader',OUT/'inspect_lifecycle.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def encoded(data,at):
    header=data[at];at+=1;typ=header&31;arg=header>>5
    if typ==0x1e:return None,at
    if typ==0x1f:return bool(arg),at
    assert typ in (0x00,0x02,0x03,0x04,0x06,0x10,0x11,0x17,0x18,0x19,0x1a,0x1b),hex(typ)
    width=arg+1;value=int.from_bytes(data[at:at+width],'little');at+=width
    if typ in(0x00,0x02,0x04,0x06)and value&(1<<(width*8-1)):value-=1<<(width*8)
    return value,at
def main():
    with zipfile.ZipFile(a.W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('classes3.dex')
    d=a.dex.Dex(raw);count,off=struct.unpack_from('<II',raw,96);found=None
    for i in range(count):
        row=struct.unpack_from('<8I',raw,off+i*32)
        if d.types[row[0]]=='Lcom/wn/blackrussia/R$id;':found=row;break
    assert found
    at=found[6];counts=[]
    for _ in range(4):v,at=a.dex.uleb(raw,at);counts.append(v)
    static=[];index=0
    for _ in range(counts[0]):
        delta,at=a.dex.uleb(raw,at);flags,at=a.dex.uleb(raw,at);index+=delta;static.append(d.fields[index])
    n,at=a.dex.uleb(raw,found[7]);assert n<=len(static);values={}
    for field in static[:n]:v,at=encoded(raw,at);values[field['name']]=v
    wanted=('ui_layout','main_fl_root','snap_model_tag','brHudMoney','brHudRoot')
    result={'schema':'rrp-current-dex-static-ui-resource-ids-v1','DEX':'classes3.dex','DEX_SHA256':hashlib.sha256(raw).hexdigest(),
            'class':'Lcom/wn/blackrussia/R$id;','classInitialized':False,
            'constants':{name:{'decimal':values[name],'hex':hex(values[name])}for name in wanted},
            'resourcePackageAuthority':'../resource-packages.json, separately pinned compiled resources.arsc header',
            'limits':['Encoded static integer values only; no Android resource lookup or UI inflated.','ID existence/type at runtime and package-qualified lookup require separate Android/resource verification.']}
    (OUT/'ui-resource-ids.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps(result['constants']))
if __name__=='__main__':main()
