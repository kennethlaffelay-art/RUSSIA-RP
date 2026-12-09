#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace rrp::materials::secondary_detail {
// Small, self-contained SHA-256 used only once, before installing the bridge.
inline std::string sha256(const std::vector<uint8_t>& input) {
    constexpr uint32_t k[64] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
    };
    std::array<uint32_t,8> h = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    const auto rotate = [](uint32_t x, unsigned n) { return (x>>n)|(x<<(32-n)); };
    const size_t padded = (input.size()+9+63)&~size_t(63);
    std::array<uint8_t,64> block{};
    for (size_t base=0; base<padded; base+=64) {
        for (size_t j=0; j<64; ++j) {
            const size_t p=base+j;
            block[j] = p<input.size()?input[p]:(p==input.size()?0x80:0);
            if (p>=padded-8) block[j]=static_cast<uint8_t>((uint64_t(input.size())*8)>>((padded-1-p)*8));
        }
        uint32_t w[64]{};
        for (unsigned j=0;j<16;++j) w[j]=(uint32_t(block[j*4])<<24)|(uint32_t(block[j*4+1])<<16)|(uint32_t(block[j*4+2])<<8)|block[j*4+3];
        for (unsigned j=16;j<64;++j) {
            const auto s0=rotate(w[j-15],7)^rotate(w[j-15],18)^(w[j-15]>>3);
            const auto s1=rotate(w[j-2],17)^rotate(w[j-2],19)^(w[j-2]>>10);
            w[j]=w[j-16]+s0+w[j-7]+s1;
        }
        auto a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],v=h[7];
        for (unsigned j=0;j<64;++j) {
            const auto s1=rotate(e,6)^rotate(e,11)^rotate(e,25);
            const auto t1=v+s1+((e&f)^(~e&g))+k[j]+w[j];
            const auto s0=rotate(a,2)^rotate(a,13)^rotate(a,22);
            const auto t2=s0+((a&b)^(a&c)^(b&c));
            v=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;
        }
        h[0]+=a;h[1]+=b;h[2]+=c;h[3]+=d;h[4]+=e;h[5]+=f;h[6]+=g;h[7]+=v;
    }
    char result[65]{};
    constexpr char hex[]="0123456789abcdef";
    for (unsigned j=0;j<8;++j)for(unsigned n=0;n<8;++n)result[j*8+n]=hex[(h[j]>>((7-n)*4))&15];
    return result;
}
}
