"""Bounded straight-line constants at the eight registered NativeGui constructors."""
from pathlib import Path
import json
OUT=Path(__file__).resolve().parent
def signed(v,bits):return v-(1<<bits)if v&(1<<(bits-1))else v
def main():
    data=json.loads((OUT/'current-lifecycle-bytecode.json').read_text('utf8'))
    registry=json.loads((OUT.parent/'gui-registry-provenance.json').read_text('utf8'))['inheritedRegistry'];result=[]
    for route in registry:
        cls=route['class'];constructor=next(m for m in data['classes'][cls]['methods']if m['method']['name']=='<init>'and m['method']['prototype']=='()V')
        known={};pending=None
        for ins in constructor['instructions']:
            op=int(ins['opcode'],16);w=ins['words'];target=None
            if op==0x1c:known[w[0]>>8]=ins['type']
            elif op==0x12:known[(w[0]>>8)&15]=signed(w[0]>>12,4)
            elif op==0x13:known[w[0]>>8]=signed(w[1],16)
            elif op==0x14:known[w[0]>>8]=signed(w[1]|w[2]<<16,32)
            elif op in(1,4,7):known[(w[0]>>8)&15]=known.get(w[0]>>12)
            elif op in(2,5,8):known[w[0]>>8]=known.get(w[1])
            elif op==0x0c:known[w[0]>>8]=pending;pending=None
            if 'invoke'in ins:
                call=ins['invoke'];args=ins['argumentRegisters']
                if call['class']=='Lkotlin/jvm/internal/Reflection;'and call['name']=='getOrCreateKotlinClass':pending=known.get(args[0])
                elif call['class']=='Lcom/wn/blackrussia/game/ui/NativeGui;'and call['name']=='<init>':
                    vals=[known.get(reg)for reg in args[1:]];assert all(v is not None for v in vals[:4]),(cls,vals)
                    binding,hud,chat,inUI=vals[:4];mask=vals[4]if len(vals)>4 else 0
                    assert isinstance(mask,int)
                    resolved={'hud':True if mask&2 else bool(hud),'chat':True if mask&4 else bool(chat),'inUiView':True if mask&8 else bool(inUI)}
                    result.append({'UIID':route['id'],'class':cls,'bindingClass':binding,'constructorWord':ins['word'],
                                   'providedFlags':{'hud':hud,'chat':chat,'inUiView':inUI},'defaultMask':mask,'resolvedFlags':resolved,
                                   'parentContainer':'ui_layout'if resolved['inUiView']else'main_fl_root'});break
        else:raise AssertionError(('No base constructor',cls))
    (OUT/'constructor-state.json').write_text(json.dumps({'schema':'rrp-eight-gui-constructor-state-v1','method':'Literal/move propagation before first NativeGui super constructor; Kotlin mask defaults verified from current base constructor.','routes':result},indent=2)+'\n','utf8')
    print(json.dumps(result))
if __name__=='__main__':main()
