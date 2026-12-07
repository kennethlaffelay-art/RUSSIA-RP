// Bounded SHA-256/HMAC-SHA256 using Pawn integer operations only.
// Bytes are unpacked cells 0..255; digests are lowercase ASCII hex.
#if defined _tgl_sha256_included
    #endinput
#endif
#define _tgl_sha256_included
#define TGL_SHA_MAX_BYTES 768

static const TGL_SHA_K[64] = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
};

stock TGL_Ror(value, shift) { return (value >>> shift) | (value << (32-shift)); }

stock bool:TGL_SHA256Bytes(const bytes[], size, digest[32])
{
    if(size<0 || size>TGL_SHA_MAX_BYTES) return false;
    new hashState[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    new blocks=(size+9+63)/64, words[64], block[64];
    for(new n=0;n<blocks;n++) {
        for(new i=0;i<64;i++) {
            new position=n*64+i;
            if(position<size) {
                if(bytes[position]<0 || bytes[position]>255) return false;
                block[i]=bytes[position];
            } else block[i]=(position==size)?0x80:0;
        }
        if(n==blocks-1) {
            // Input bound fits a 32-bit bit count, with a zero high word.
            new bits=size*8;
            for(new i=0;i<4;i++)block[63-i]=(bits >>> (i*8))&255;
        }
        for(new i=0;i<16;i++)words[i]=(block[i*4]<<24)|(block[i*4+1]<<16)|(block[i*4+2]<<8)|block[i*4+3];
        for(new i=16;i<64;i++) {
            new s0=TGL_Ror(words[i-15],7)^TGL_Ror(words[i-15],18)^(words[i-15]>>>3);
            new s1=TGL_Ror(words[i-2],17)^TGL_Ror(words[i-2],19)^(words[i-2]>>>10);
            words[i]=words[i-16]+s0+words[i-7]+s1;
        }
        new a=hashState[0],b=hashState[1],c=hashState[2],d=hashState[3],e=hashState[4],f=hashState[5],g=hashState[6],h=hashState[7];
        for(new i=0;i<64;i++) {
            new upper=TGL_Ror(e,6)^TGL_Ror(e,11)^TGL_Ror(e,25);
            new choose=(e&f)^((~e)&g), t1=h+upper+choose+TGL_SHA_K[i]+words[i];
            new lower=TGL_Ror(a,2)^TGL_Ror(a,13)^TGL_Ror(a,22);
            new majority=(a&b)^(a&c)^(b&c), t2=lower+majority;
            h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;
        }
        hashState[0]+=a;hashState[1]+=b;hashState[2]+=c;hashState[3]+=d;hashState[4]+=e;hashState[5]+=f;hashState[6]+=g;hashState[7]+=h;
    }
    for(new i=0;i<32;i++)digest[i]=(hashState[i/4] >>> (24-(i%4)*8))&255;
    return true;
}

stock TGL_DigestHex(const digest[32], output[65])
{
    static const hex[]="0123456789abcdef";
    for(new i=0;i<32;i++){output[2*i]=hex[(digest[i]>>>4)&15];output[2*i+1]=hex[digest[i]&15];}
    output[64]=0;return 1;
}

stock bool:TGL_SHA256ASCII(const input[], output[65])
{
    new size=strlen(input), digest[32];
    if(size>TGL_SHA_MAX_BYTES || !TGL_SHA256Bytes(input,size,digest))return false;
    TGL_DigestHex(digest,output);return true;
}

stock bool:TGL_HMACBytes(const key[], keySize, const message[], messageSize, output[65])
{
    if(keySize<0 || keySize>TGL_SHA_MAX_BYTES || messageSize<0 || messageSize>TGL_SHA_MAX_BYTES-64)return false;
    new normalized[64], digest[32];
    if(keySize>64) {
        if(!TGL_SHA256Bytes(key,keySize,digest))return false;
        for(new i=0;i<32;i++)normalized[i]=digest[i];
    } else for(new i=0;i<keySize;i++) {
        if(key[i]<0 || key[i]>255)return false;
        normalized[i]=key[i];
    }
    new inner[TGL_SHA_MAX_BYTES], outer[96];
    for(new i=0;i<64;i++){inner[i]=normalized[i]^0x36;outer[i]=normalized[i]^0x5c;}
    for(new i=0;i<messageSize;i++)inner[64+i]=message[i];
    if(!TGL_SHA256Bytes(inner,64+messageSize,digest))return false;
    for(new i=0;i<32;i++)outer[64+i]=digest[i];
    if(!TGL_SHA256Bytes(outer,96,digest))return false;
    TGL_DigestHex(digest,output);return true;
}

stock bool:TGL_HMACASCII(const key[], const message[], output[65])
{
    return TGL_HMACBytes(key,strlen(key),message,strlen(message),output);
}

stock bool:TGL_IsHex64(const text[])
{
    if(strlen(text)!=64)return false;
    for(new i=0;i<64;i++)if(!(text[i]>='0'&&text[i]<='9')&&!(text[i]>='a'&&text[i]<='f'))return false;
    return true;
}

stock bool:TGL_EqualMAC(const first[], const second[])
{
    if(!TGL_IsHex64(first)||!TGL_IsHex64(second))return false;
    new difference;for(new i=0;i<64;i++)difference|=first[i]^second[i];
    return difference==0;
}
