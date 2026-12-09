"""Passive little-endian ELF section/dynsym/relocation view, no native loading.
Internal addresses support static inspection only; callers sanitize public outputs.
"""
import struct
class ELFView:
 def __init__(self,data):
  self.data=data
  assert data[:4]==b'\x7fELF' and data[5]==1 and data[4] in (1,2)
  self.bits=32 if data[4]==1 else 64
  h=struct.unpack_from('<HHIIIIIHHHHHH' if self.bits==32 else '<HHIQQQIHHHHHH',data,16)
  self.machine=h[1]
  sfmt='<IIIIIIIIII' if self.bits==32 else '<IIQQQQIIQQ'
  assert h[10]>=struct.calcsize(sfmt) and h[11]<10000 and h[5]+h[10]*h[11]<=len(data)
  self.sections=[struct.unpack_from(sfmt,data,h[5]+i*h[10]) for i in range(h[11])]
  self.symbols=[]; self.by_name={}; self.dynsym_tables={}
  for si,s in enumerate(self.sections):
   if s[1]!=11: continue
   assert s[4]+s[5]<=len(data) and s[9] and s[5]%s[9]==0
   strings=self.sections[s[6]]; table=data[strings[4]:strings[4]+strings[5]]; entries=[]
   for off in range(s[4],s[4]+s[5],s[9]):
    if self.bits==64: name,info,other,section,value,size=struct.unpack_from('<IBBHQQ',data,off)
    else: name,value,size,info,other,section=struct.unpack_from('<IIIBBH',data,off)
    assert name<len(table); end=table.find(b'\0',name); assert end>=name
    name=table[name:end].decode('utf8')
    symbol={'name':name,'value':value,'size':size,'section':section,'type':info&15,'binding':info>>4,'visibility':other&3}
    entries.append(symbol); self.symbols.append(symbol)
    if name:self.by_name[name]=symbol
   self.dynsym_tables[si]=entries
  self.relocations={}
  for s in self.sections:
   if s[1] not in (4,9) or s[6] not in self.dynsym_tables: continue
   entries=self.dynsym_tables[s[6]]; assert s[4]+s[5]<=len(data) and s[9]
   for off in range(s[4],s[4]+s[5],s[9]):
    if self.bits==64:
     target,info,addend=struct.unpack_from('<QQq',data,off); sym=info>>32; rtype=info&0xffffffff
    else:
     target,info=struct.unpack_from('<II',data,off); addend=None; sym=info>>8; rtype=info&255
    assert sym<len(entries)
    self.relocations[target]={'symbol':entries[sym]['name'],'type':rtype,'addend':addend}
 def symbol_bytes(self,name):
  s=self.by_name[name]; assert s['section'] and s['section']<len(self.sections)
  sec=self.sections[s['section']]
  assert sec[3]<=s['value'] and s['value']+s['size']<=sec[3]+sec[5]
  if sec[1]==8:return bytes(s['size'])
  off=sec[4]+s['value']-sec[3]; assert off+s['size']<=len(self.data)
  return self.data[off:off+s['size']]
 def at(self,address,size):
  for s in self.sections:
   if s[3]<=address and address+size<=s[3]+s[5] and s[1]!=8:
    off=s[4]+address-s[3]; assert off+size<=len(self.data); return self.data[off:off+size]
  return None
