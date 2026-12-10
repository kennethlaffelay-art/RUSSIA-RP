#pragma once
#include "backend.h"
namespace rrp::night::lights::v7_backend {
constexpr u8 hexNibble(char c)noexcept{return u8(c<='9'?c-'0':c-'a'+10);}
constexpr Digest digest(const char*text)noexcept{Digest out{};for(usize i=0;i<32;i++)out.bytes[i]=u8(hexNibble(text[i*2])*16+hexNibble(text[i*2+1]));return out;}
static constexpr SourcePolicy QualifiedSources[]={
{1,{digest("3165cc20bde499a247a8ef1db271bbf56288ab12bf2acf867f5d590980f158e9"),digest("a94aaaec056e9b150b1483ff648829470b58014156e4d8f726efe69506724f8e")},{digest("351ef7b20fb8b8e8414a2fe8f1e5821a764676af26f374e33c0055bc48bf1ddd"),digest("805a53b0b8444e62d18f27c8bce94080eb632a5d4486ee69a20847f80fd41777")}},
{2,{digest("91431f2e301f14e552742e568b0c016e1efeb2580e808f3ab8cfdabf9ec521ff"),digest("651bcfe9b70ab42e2b51ccf34a1fc1759bde7e291eac273d9fdd7faca1700e10")},{digest("dfc9ddae82540f302a38dd00f548dda14f186762c44bed899b5cb2fa26e1c1e7"),digest("0a04522d907194778c9bc6b4e40a31aa25bd5d122d859bd5437bcb12936608fe")}},
{3,{digest("91431f2e301f14e552742e568b0c016e1efeb2580e808f3ab8cfdabf9ec521ff"),digest("e63f65ae18ac23a8c3966fc31de24721a17c5a9747e07e0a90289e280fcb6938")},{digest("dfc9ddae82540f302a38dd00f548dda14f186762c44bed899b5cb2fa26e1c1e7"),digest("e49e493a82d0c46575d8f59eaf3ef212936ec8c6bf93cf0f6dabb7231b760750")}},
{4,{digest("91431f2e301f14e552742e568b0c016e1efeb2580e808f3ab8cfdabf9ec521ff"),digest("7414c0911b8f574f32b8ad2f14a9015534c1690c6cf48b5738dffdb85a1a6d87")},{digest("dfc9ddae82540f302a38dd00f548dda14f186762c44bed899b5cb2fa26e1c1e7"),digest("ba780ca71a7376ede6d3c854f74c8bb3db52169ff1e04e6bdf8aa48242a971f0")}},
{5,{digest("f978823ae362615dfd7e2fa74b927fed7f58f6afb5321d3fe23ba72a6ef755ca"),digest("c61b01acd86fdab9d57c951da5919c39cb22968e908ae70c48539dfcfd3fde0e")},{digest("b13fb2d9134fc5fc28515ad4309669aca81ae7f782f2d6dabc00497aaaafb627"),digest("54aa4d4fbb3a73aa0d0c397a46a67bc0a0938784cdec7565316bbc16a9e322a4")}},
{6,{digest("c56ec499aed92e5941f0a22d418c811ba436f45d1a4cdebc2009c3de4f7ad91a"),digest("7894c346b7dbc94724f9c7cd9288e4ce05c6a34779ed1dd50f08cd462335e43b")},{digest("4589c337d25e1b605747fb998eec98e98f692d87cbf8f64df1967f1c590a3adb"),digest("21c421f86206b7a634be20f3273668446c23fc25f06a932a21619fc1e0f4e875")}},
{7,{digest("c56ec499aed92e5941f0a22d418c811ba436f45d1a4cdebc2009c3de4f7ad91a"),digest("fef88ccf06159550c5ff0f344980cf255787872084dc25e6113bd1f38849c18e")},{digest("4589c337d25e1b605747fb998eec98e98f692d87cbf8f64df1967f1c590a3adb"),digest("02f536b9e3da4a23a0c9c89f86cffd0d8a00c0b4395fd731347e1f092d1a1661")}},
{8,{digest("c56ec499aed92e5941f0a22d418c811ba436f45d1a4cdebc2009c3de4f7ad91a"),digest("5698efd8418a80f5d93c91f55ea0614d66556cfbb139d35b12eba0b4e1c25c1b")},{digest("4589c337d25e1b605747fb998eec98e98f692d87cbf8f64df1967f1c590a3adb"),digest("42e6ac93cdbabaa6527cc5aee3e1ce3f374d0d2a7a557bf6bdcc135bf6792788")}},
{9,{digest("f978823ae362615dfd7e2fa74b927fed7f58f6afb5321d3fe23ba72a6ef755ca"),digest("6cf06e78d32b1d18fdcb6b3a3d039f6f76b6add5fa840ed621cc98bf29b3ab11")},{digest("b13fb2d9134fc5fc28515ad4309669aca81ae7f782f2d6dabc00497aaaafb627"),digest("3fc67cda102e4956ca560ee28d65a3a21b69e8726cf48dafbd50077fcd0a566e")}},
{10,{digest("c56ec499aed92e5941f0a22d418c811ba436f45d1a4cdebc2009c3de4f7ad91a"),digest("55bb616ad005ea9ba8534ba6accce61d2943831792ea1cc8d3c8ccbbb77e62eb")},{digest("4589c337d25e1b605747fb998eec98e98f692d87cbf8f64df1967f1c590a3adb"),digest("94e7a72fc2f0df7024eef09970cb8d1a7b8d7bb6cc804936ea6653387a07f1d6")}},
{11,{digest("c56ec499aed92e5941f0a22d418c811ba436f45d1a4cdebc2009c3de4f7ad91a"),digest("d791fecc0808b73169ac5c3a76480f91729c4f28ca1d543a261d5466155d9dd0")},{digest("4589c337d25e1b605747fb998eec98e98f692d87cbf8f64df1967f1c590a3adb"),digest("3b6a3f9b3d3088dbbca0021b8ab48de12efec497ac9ef78599962d58a59fdff6")}},
{12,{digest("c56ec499aed92e5941f0a22d418c811ba436f45d1a4cdebc2009c3de4f7ad91a"),digest("70f174877a81294a47e97d7bff6d3cc787043e51f1dcc187b7dfc4a6e2365b62")},{digest("4589c337d25e1b605747fb998eec98e98f692d87cbf8f64df1967f1c590a3adb"),digest("5b9456baddd1c62ffb53aa1aba065afffc5d822bf05e10c28170c7c94f4bd18e")}},
};
constexpr u32 QualifiedSourceCount=sizeof(QualifiedSources)/sizeof(QualifiedSources[0]);
}
