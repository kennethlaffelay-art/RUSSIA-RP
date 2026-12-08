from pathlib import Path
import ctypes as C
ROOT=Path(__file__).resolve().parent
U=C.c_uint;I=C.c_int;F=C.c_float;P=C.c_void_p
class Api(C.Structure):
 _fields_=[(n,P)for n in('originalParameteri','parameterf','getString','getFloatv','getIntegerv','getCurrentContext','getTexParameterfv')]
class Result(C.Structure):
 _fields_=[('reason',U),('requested',F),('binding',I),('major',I),('previous',F)]
REASONS=['Applied','MissingOriginal','Ineligible','MissingApi','NoContext','InvalidVersion','MissingExtension','InvalidLimit','NoTexture','BoundSampler','InvalidExisting','AlreadySufficient']
def load():
 dll=C.CDLL(str(ROOT/'sampler_test.dll'));f=dll.rrp_sampler_apply;f.restype=None;f.argtypes=[C.POINTER(Api),U,U,I,C.POINTER(Result)];return dll,f
def ptr(f):return C.cast(f,P).value
def apply(f,api,target=0xde1,pname=0x2801,value=0x2703):
 result=Result();f(C.byref(api),target,pname,value,C.byref(result));return result
