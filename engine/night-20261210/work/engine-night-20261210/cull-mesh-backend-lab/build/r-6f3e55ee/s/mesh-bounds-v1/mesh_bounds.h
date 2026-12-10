#pragma once
// OFF component. Owned immutable READABLE spans are a caller precondition.
// Compute once at upload/revision, not each frame. No allocation, GL or Game API.
namespace rrp::night::mesh_bounds_v1 {
using u8=__UINT8_TYPE__;using u32=__UINT32_TYPE__;using u64=__UINT64_TYPE__;using uptr=__UINTPTR_TYPE__;
constexpr u64 MaxSpanBytes=64ull*1024*1024,MaxReferences=1ull<<20;
struct Digest{u8 bytes[32]{};};
struct Vec3{float x{},y{},z{};};
struct PositionSpan{const u8*data{};u64 byteLength{},offset{},stride{},vertexCount{};};
struct IndexSpan{const u8*data{};u64 byteLength{},offset{},indexCount{};};
enum class DrawMode:u32{Arrays=0,ElementsU16=1,ElementsU32=2};
struct DrawRange{DrawMode mode{};u64 first{},count{};};
struct Result{u64 accepted{},referencedCount{};Vec3 minimum{},maximum{},localAbs{};u32 reserved{};Digest semanticSHA256{};};
inline bool add(u64 a,u64 b,u64&out)noexcept{if(b>~u64(0)-a)return false;out=a+b;return true;}
inline bool multiply(u64 a,u64 b,u64&out)noexcept{if(a&&b>~u64(0)/a)return false;out=a*b;return true;}
inline bool inside(u64 offset,u64 size,u64 length)noexcept{return offset<=length&&size<=length-offset;}
inline bool readableSpan(const u8*data,u64 length)noexcept{
 if(!data||!length||length>MaxSpanBytes||length>u64(~uptr(0)))return false;
 const uptr address=reinterpret_cast<uptr>(data);return length<=u64(~uptr(0)-address);
}
inline bool extent(u64 offset,u64 stride,u64 count,u64 element,u64 length)noexcept{
 u64 delta=0,last=0;return count&&stride>=element&&multiply(count-1,stride,delta)&&add(offset,delta,last)&&inside(last,element,length);
}
inline bool read(const u8*data,u64 length,u64 offset,u32 size,u32&word)noexcept{
 if((size!=2&&size!=4)||!inside(offset,size,length))return false;
 word=0;for(u32 i=0;i<size;i++)word|=u32(data[static_cast<uptr>(offset+i)])<<(8*i);return true;
}
// SHA-256 compression constants/rounds match the frozen materials/sha256.h;
// this new streaming adapter has fixed stack storage and no padded vector.
class SHA256{
 u32 state_[8]{0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
 u8 block_[64]{};u32 used_{};u64 bytes_{};
 static u32 rotate(u32 x,u32 n)noexcept{return(x>>n)|(x<<(32-n));}
 void compress()noexcept{
  constexpr u32 k[64]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
  u32 w[64]{};for(u32 j=0;j<16;j++)w[j]=(u32(block_[j*4])<<24)|(u32(block_[j*4+1])<<16)|(u32(block_[j*4+2])<<8)|block_[j*4+3];
  for(u32 j=16;j<64;j++){const u32 s0=rotate(w[j-15],7)^rotate(w[j-15],18)^(w[j-15]>>3),s1=rotate(w[j-2],17)^rotate(w[j-2],19)^(w[j-2]>>10);w[j]=w[j-16]+s0+w[j-7]+s1;}
  u32 a=state_[0],b=state_[1],c=state_[2],d=state_[3],e=state_[4],f=state_[5],g=state_[6],h=state_[7];
  for(u32 j=0;j<64;j++){const u32 t1=h+(rotate(e,6)^rotate(e,11)^rotate(e,25))+((e&f)^(~e&g))+k[j]+w[j],t2=(rotate(a,2)^rotate(a,13)^rotate(a,22))+((a&b)^(a&c)^(b&c));h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;}
  state_[0]+=a;state_[1]+=b;state_[2]+=c;state_[3]+=d;state_[4]+=e;state_[5]+=f;state_[6]+=g;state_[7]+=h;
 }
public:
 void byte(u8 v)noexcept{block_[used_++]=v;++bytes_;if(used_==64){compress();used_=0;}}
 void le32(u32 v)noexcept{for(u32 j=0;j<4;j++)byte(u8(v>>(8*j)));}
 void le64(u64 v)noexcept{for(u32 j=0;j<8;j++)byte(u8(v>>(8*j)));}
 Digest finish()noexcept{const u64 bits=bytes_*8;byte(0x80);while(used_!=56)byte(0);for(u32 i=0;i<8;i++)byte(u8(bits>>(56-8*i)));Digest out{};for(u32 i=0;i<32;i++)out.bytes[i]=u8(state_[i/4]>>(24-8*(i%4)));return out;}
};
inline u32 orderKey(u32 bits)noexcept{return bits&0x80000000u?~bits:bits^0x80000000u;}
inline float fromBits(u32 bits)noexcept{return __builtin_bit_cast(float,bits);}
// Semantic SHA stream: ASCII RRP-MB1\0 (8bytes), LEu32 mode (0arrays,
// 1indexed irrespective of u16/u32 storage), LEu64 reference count; then for
// each ordered reference LEu64 logical vertex index +3 LEu32 raw float bits.
// Descriptor padding/offset/stride and unused data are intentionally excluded.
// +/-0 bits are preserved in SHA; AABB zero endpoints are canonical +0.
inline Result compute(const PositionSpan&p,const IndexSpan&i,const DrawRange&draw,u64 budget=MaxReferences)noexcept{
 if(!budget||budget>MaxReferences||!draw.count||draw.count>budget||!readableSpan(p.data,p.byteLength)||!extent(p.offset,p.stride,p.vertexCount,12,p.byteLength))return {};
 const bool indexed=draw.mode==DrawMode::ElementsU16||draw.mode==DrawMode::ElementsU32;if(!indexed&&draw.mode!=DrawMode::Arrays)return {};
 u64 end=0;if(!add(draw.first,draw.count,end))return {};
 const u32 width=draw.mode==DrawMode::ElementsU16?2:4;
 if(indexed){if(!readableSpan(i.data,i.byteLength)||!extent(i.offset,width,i.indexCount,width,i.byteLength)||end>i.indexCount)return {};}
 else if(end>p.vertexCount)return {};
 SHA256 hash;constexpr u8 domain[8]{'R','R','P','-','M','B','1',0};for(u32 j=0;j<8;j++)hash.byte(domain[j]);hash.le32(indexed?1:0);hash.le64(draw.count);
 u32 minimum[3]{},maximum[3]{},absolute[3]{};
 for(u64 n=0;n<draw.count;n++){
  u64 logical=0;if(!add(draw.first,n,logical))return {};
  if(indexed){u64 delta=0,address=0;u32 word=0;if(!multiply(logical,width,delta)||!add(i.offset,delta,address)||!read(i.data,i.byteLength,address,width,word))return {};logical=word;}
  if(logical>=p.vertexCount)return {};u64 delta=0,address=0;if(!multiply(logical,p.stride,delta)||!add(p.offset,delta,address))return {};
  u32 words[3]{};for(u32 c=0;c<3;c++){u64 component=0;if(!add(address,u64(c)*4,component)||!read(p.data,p.byteLength,component,4,words[c])||(words[c]&0x7f800000u)==0x7f800000u)return {};}
  hash.le64(logical);for(u32 c=0;c<3;c++){hash.le32(words[c]);u32 canonical=words[c];if((canonical&0x7fffffffu)==0)canonical=0;const u32 abs=canonical&0x7fffffffu;if(!n||orderKey(canonical)<orderKey(minimum[c]))minimum[c]=canonical;if(!n||orderKey(canonical)>orderKey(maximum[c]))maximum[c]=canonical;if(abs>absolute[c])absolute[c]=abs;}
 }
 Result out{};out.accepted=1;out.referencedCount=draw.count;out.minimum={fromBits(minimum[0]),fromBits(minimum[1]),fromBits(minimum[2])};out.maximum={fromBits(maximum[0]),fromBits(maximum[1]),fromBits(maximum[2])};out.localAbs={fromBits(absolute[0]),fromBits(absolute[1]),fromBits(absolute[2])};out.semanticSHA256=hash.finish();return out;
}
static_assert(sizeof(float)==4&&sizeof(Digest)==32&&sizeof(Result)==88,"fixed binary32/full SHA payload");
}
