"""Readable view of selected actual-DEX instructions; unknown words stay explicit."""
from pathlib import Path
import json
OUT=Path(__file__).resolve().parent
def sig(m):return m['class']+'->'+m['name']+m.get('prototype',':'+m.get('type',''))
def signed(n,bits):return n-(1<<bits)if n&(1<<(bits-1))else n
names={0:'nop',1:'move',2:'move/from16',3:'move/16',4:'move-wide',5:'move-wide/from16',6:'move-wide/16',7:'move-object',8:'move-object/from16',9:'move-object/16',10:'move-result',11:'move-result-wide',12:'move-result-object',13:'move-exception',14:'return-void',15:'return',16:'return-wide',17:'return-object',18:'const/4',19:'const/16',20:'const',21:'const/high16',26:'const-string',27:'const-string/jumbo',28:'const-class',31:'check-cast',32:'instance-of',33:'array-length',34:'new-instance',35:'new-array',39:'throw',40:'goto',41:'goto/16',42:'goto/32',43:'packed-switch',44:'sparse-switch'}
for op,name in enumerate(('if-eq','if-ne','if-lt','if-ge','if-gt','if-le','if-eqz','if-nez','if-ltz','if-gez','if-gtz','if-lez'),0x32):names[op]=name
for op,name in enumerate(('iget','iget-wide','iget-object','iget-boolean','iget-byte','iget-char','iget-short','iput','iput-wide','iput-object','iput-boolean','iput-byte','iput-char','iput-short','sget','sget-wide','sget-object','sget-boolean','sget-byte','sget-char','sget-short','sput','sput-wide','sput-object','sput-boolean','sput-byte','sput-char','sput-short'),0x52):names[op]=name
for op,name in enumerate(('invoke-virtual','invoke-super','invoke-direct','invoke-static','invoke-interface'),0x6e):names[op]=name
for op,name in enumerate(('invoke-virtual/range','invoke-super/range','invoke-direct/range','invoke-static/range','invoke-interface/range'),0x74):names[op]=name
def render(i):
    op=int(i['opcode'],16);w=i['words'];at=i['word'];name=names.get(op,'op'+hex(op));args=''
    if 'invoke'in i:args='{'+','.join('v'+str(v)for v in i['argumentRegisters'])+'}, '+sig(i['invoke'])
    elif 'field'in i:
        reg=(w[0]>>8)&15 if op<0x60 else w[0]>>8;args='v'+str(reg)
        if op<0x60:args+=',v'+str(w[0]>>12)
        args+=', '+sig(i['field'])
    elif 'string'in i:
        val=i['string'];args='v'+str(w[0]>>8)+', '+json.dumps(val[:400],ensure_ascii=True)+(' [truncated string]'if len(val)>400 else'')
    elif 'type'in i:
        args=('v'+str((w[0]>>8)&15)+',v'+str(w[0]>>12))if op in(0x20,0x23)else'v'+str(w[0]>>8)
        args+=', '+i['type']
    elif op==0x21:args=f'v{(w[0]>>8)&15},v{w[0]>>12}'
    elif op in(1,4,7):args=f'v{(w[0]>>8)&15},v{w[0]>>12}'
    elif op in(2,5,8):args=f'v{w[0]>>8},v{w[1]}'
    elif op in(3,6,9):args=f'v{w[1]},v{w[2]}'
    elif op==18:args=f'v{(w[0]>>8)&15},#{signed(w[0]>>12,4)}'
    elif op==19:args=f'v{w[0]>>8},#{signed(w[1],16)}'
    elif op==20:args=f'v{w[0]>>8},#{signed(w[1]|w[2]<<16,32)}'
    elif op in range(10,18)and op!=14:args='v'+str(w[0]>>8)
    elif op in range(0x32,0x38):args=f'v{(w[0]>>8)&15},v{w[0]>>12} -> @{at+signed(w[1],16):04x}'
    elif op in range(0x38,0x3e):args=f'v{w[0]>>8} -> @{at+signed(w[1],16):04x}'
    elif op==40:args=f'@{at+signed(w[0]>>8,8):04x}'
    elif op==41:args=f'@{at+signed(w[1],16):04x}'
    elif op==42:args=f'@{at+signed(w[1]|w[2]<<16,32):04x}'
    else:args=' '.join(f'{v:04x}'for v in w)
    return f'@{at:04x} {name:23s} {args}'
def main():
    source=json.loads((OUT/'current-lifecycle-bytecode.json').read_text('utf8'));lines=[]
    for cls,row in source['classes'].items():
        cleanup_only=cls.startswith('Lcom/wn/blackrussia/game/ui/')and not cls.startswith(('Lcom/wn/blackrussia/game/ui/NativeGui','Lcom/wn/blackrussia/game/ui/BrDialogWindow','Lcom/wn/blackrussia/game/ui/util/EntitySnaps'))
        chosen=[m for m in row['methods']if not cleanup_only or m['method']['name']in('destroy','closeWindow','clearStatusForAllMenu','stepDiagnostic','stepDiagnostic$lambda$27','stepDiagnostic$lambda$28')]
        if not chosen:continue
        lines.append('\nCLASS '+cls+' DEX='+row['DEX']+' SUPER='+str(row['super']))
        for field in row['fields']:
            if not cleanup_only or field['name']in('handler','refresh','progressStatus','statusDiagnostic'):lines.append('FIELD '+sig(field))
        for m in chosen:
            lines.append('\nMETHOD '+sig(m['method'])+' HEADER='+json.dumps(m['header']))
            lines.extend(render(i)for i in m['instructions'])
    (OUT/'selected-bytecode.txt').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps({'lines':len(lines),'bytes':(OUT/'selected-bytecode.txt').stat().st_size}))
if __name__=='__main__':main()
