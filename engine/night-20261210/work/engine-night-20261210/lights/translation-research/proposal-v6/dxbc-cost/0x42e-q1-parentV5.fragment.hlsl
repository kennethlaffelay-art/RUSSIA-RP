// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float3 _FogColor : register(c0);
uniform float _AlphaModulate : register(c1);
uniform float4 _MaterialEmissive : register(c2);
uniform float4 _MaterialDiffuse : register(c3);
uniform float3 _DirLightDirection : register(c4);
uniform float3 _DirLightDiffuseColor : register(c5);
uniform float3 _DirLight2Direction : register(c6);
uniform float3 _DirLight2DiffuseColor : register(c7);
uniform float3 _DirLight3Direction : register(c8);
uniform float3 _DirLight3DiffuseColor : register(c9);
uniform float4 _rrpH_Spot1 : register(c10);
uniform float4 _rrpH_Spot2 : register(c11);
uniform float4 _rrpH_Spot3 : register(c12);
uniform float4 _rrpH_Cone : register(c13);
static const uint _Diffuse = 0;
uniform Texture2D<float4> textures2D[1] : register(t0);
uniform SamplerState samplers2D[1] : register(s0);
#ifdef ANGLE_ENABLE_LOOP_FLATTEN
#define LOOP [loop]
#define FLATTEN [flatten]
#else
#define LOOP
#define FLATTEN
#endif

#define ATOMIC_COUNTER_ARRAY_STRIDE 4

// Varyings
static  float2 _Out_Tex0 = {0, 0};
static  float _Out_FogAmt = {0};
static  float4 _Out_Color = {0, 0, 0, 0};
static  float4 _rrpW_World = {0, 0, 0, 0};
static  float3 _rrpW_Base = {0, 0, 0};

static float4 gl_Color[1] =
{
    float4(0, 0, 0, 0)
};
static bool gl_FrontFacing = false;

cbuffer DriverConstants : register(b1)
{
    float3 dx_DepthFront : packoffset(c2);
    uint dx_Misc : packoffset(c2.w);
    struct SamplerMetadata
    {
        int baseLevel;
        int wrapModes;
        int2 padding;
        int4 intBorderColor;
    };
    SamplerMetadata samplerMetadata[1] : packoffset(c4);
};

#define GL_USES_FRAG_COLOR
float4 gl_texture2D(uint samplerIndex, float2 t, float bias)
{
    return textures2D[samplerIndex].SampleBias(samplers2D[samplerIndex], float2(t.x, t.y), bias);
}

#define GL_USES_FRONT_FACING
float mod_emu(float x, float y)
{
    return x - y * floor(x / y);
}


float4 f_rrDiffuse(const uint _s, in float2 _uv, in float _b)
{
float4 _c5635 = gl_texture2D(_s, _uv, _b);
return _c5635;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5652 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5652 / (1.0 + (1.6 * _h5652)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_Out_FogAmt=input.fog;
float4 _fcolor5654 = {0, 0, 0, 0};
float4 _diffuseColor5655 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5654 = _diffuseColor5655);
float4 _rrpW_Color5656 = _Out_Color;
float _rrpW_Code5657 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5658 = floor((_rrpW_Code5657 + 0.5));
if ((((_rrpW_Round5658 >= 1.0) && (_rrpW_Round5658 <= 64.0)) && (abs((_rrpW_Code5657 - _rrpW_Round5658)) < 0.001)))
{
float _rrpW_Packed5659 = (_rrpW_Round5658 - 1.0);
float _rrpW_Mask5660 = mod_emu(_rrpW_Packed5659, 8.0);
float _rrpW_Valid5661 = floor((_rrpW_Packed5659 * 0.125));
bool _rrpW_Subset5662 = (((mod_emu(_rrpW_Mask5660, 2.0) <= mod_emu(_rrpW_Valid5661, 2.0)) && (mod_emu(floor((_rrpW_Mask5660 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5661 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5660 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5661 * 0.25)), 2.0)));
float3 _rrpW_N5663 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5664 = max(max(abs(_rrpW_N5663.x), abs(_rrpW_N5663.y)), abs(_rrpW_N5663.z));
float _rrpW_Coverage5665 = clamp(((_fcolor5654.w * _Out_Color.w) * _AlphaModulate), 0.0, 1.0);
if (((((_rrpW_Subset5662 && (_rrpW_Mask5660 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5664 > 9.9999997e-21)) && (_rrpW_Coverage5665 > 0.0)))
{
(_rrpW_N5663 /= _rrpW_NS5664);
(_rrpW_N5663 *= rsqrt(dot(_rrpW_N5663, _rrpW_N5663)));
if ((!gl_FrontFacing))
{
(_rrpW_N5663 = (-_rrpW_N5663));
}
float3 _rrpW_D5666 = {0.0, 0.0, 0.0};
float _rrpH_Mask5667 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5668 = (((_rrpH_Mask5667 >= 0.0) && (_rrpH_Mask5667 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5667)) < 0.001));
if ((mod_emu(_rrpW_Mask5660, 2.0) > 0.0))
{
float _rrpW_Radius5669 = _MaterialEmissive.x;
if (((_rrpW_Radius5669 > 9.9999997e-05) && (_rrpW_Radius5669 <= 4096.0)))
{
float3 _rrpW_To5670 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25671 = dot(_rrpW_To5670, _rrpW_To5670);
float _rrpW_R25672 = (_rrpW_Radius5669 * _rrpW_Radius5669);
if (((_rrpW_D25671 > 9.9999999e-09) && (_rrpW_D25671 < _rrpW_R25672)))
{
float _rrpW_Att5673 = (1.0 - (_rrpW_D25671 / _rrpW_R25672));
(_rrpW_Att5673 *= _rrpW_Att5673);
float _rrpH_Weight5674 = {0.0};
if (_rrpH_MaskOK5668)
{
(_rrpH_Weight5674 = 1.0);
if ((mod_emu(_rrpH_Mask5667, 2.0) > 0.0))
{
(_rrpH_Weight5674 = 0.0);
float _rrpH_Inner5675 = _rrpH_Cone.x;
float _rrpH_Outer5676 = _rrpH_Spot1.w;
float3 _rrpH_Axis5677 = _rrpH_Spot1.xyz;
float _rrpH_Scale5678 = max(max(abs(_rrpH_Axis5677.x), abs(_rrpH_Axis5677.y)), abs(_rrpH_Axis5677.z));
if ((((((_rrpH_Scale5678 > 1e-12) && (_rrpH_Scale5678 <= 999999995904.0)) && (_rrpH_Outer5676 >= -1.0)) && (_rrpH_Inner5675 <= 1.0)) && ((_rrpH_Inner5675 - _rrpH_Outer5676) >= 9.9999997e-05)))
{
(_rrpH_Axis5677 /= _rrpH_Scale5678);
(_rrpH_Axis5677 /= sqrt(dot(_rrpH_Axis5677, _rrpH_Axis5677)));
float _rrpH_Cos5679 = dot(((-_rrpW_To5670) / sqrt(_rrpW_D25671)), _rrpH_Axis5677);
float _rrpH_T5680 = clamp(((_rrpH_Cos5679 - _rrpH_Outer5676) / (_rrpH_Inner5675 - _rrpH_Outer5676)), 0.0, 1.0);
(_rrpH_Weight5674 = ((_rrpH_T5680 * _rrpH_T5680) * (3.0 - (2.0 * _rrpH_T5680))));
}
}
}
(_rrpW_Att5673 *= _rrpH_Weight5674);
(_rrpW_D5666 += ((max(dot(_rrpW_N5663, (_rrpW_To5670 * rsqrt(_rrpW_D25671))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5673));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5660 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5681 = _MaterialEmissive.y;
if (((_rrpW_Radius5681 > 9.9999997e-05) && (_rrpW_Radius5681 <= 4096.0)))
{
float3 _rrpW_To5682 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25683 = dot(_rrpW_To5682, _rrpW_To5682);
float _rrpW_R25684 = (_rrpW_Radius5681 * _rrpW_Radius5681);
if (((_rrpW_D25683 > 9.9999999e-09) && (_rrpW_D25683 < _rrpW_R25684)))
{
float _rrpW_Att5685 = (1.0 - (_rrpW_D25683 / _rrpW_R25684));
(_rrpW_Att5685 *= _rrpW_Att5685);
float _rrpH_Weight5686 = {0.0};
if (_rrpH_MaskOK5668)
{
(_rrpH_Weight5686 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5667 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5686 = 0.0);
float _rrpH_Inner5687 = _rrpH_Cone.y;
float _rrpH_Outer5688 = _rrpH_Spot2.w;
float3 _rrpH_Axis5689 = _rrpH_Spot2.xyz;
float _rrpH_Scale5690 = max(max(abs(_rrpH_Axis5689.x), abs(_rrpH_Axis5689.y)), abs(_rrpH_Axis5689.z));
if ((((((_rrpH_Scale5690 > 1e-12) && (_rrpH_Scale5690 <= 999999995904.0)) && (_rrpH_Outer5688 >= -1.0)) && (_rrpH_Inner5687 <= 1.0)) && ((_rrpH_Inner5687 - _rrpH_Outer5688) >= 9.9999997e-05)))
{
(_rrpH_Axis5689 /= _rrpH_Scale5690);
(_rrpH_Axis5689 /= sqrt(dot(_rrpH_Axis5689, _rrpH_Axis5689)));
float _rrpH_Cos5691 = dot(((-_rrpW_To5682) / sqrt(_rrpW_D25683)), _rrpH_Axis5689);
float _rrpH_T5692 = clamp(((_rrpH_Cos5691 - _rrpH_Outer5688) / (_rrpH_Inner5687 - _rrpH_Outer5688)), 0.0, 1.0);
(_rrpH_Weight5686 = ((_rrpH_T5692 * _rrpH_T5692) * (3.0 - (2.0 * _rrpH_T5692))));
}
}
}
(_rrpW_Att5685 *= _rrpH_Weight5686);
(_rrpW_D5666 += ((max(dot(_rrpW_N5663, (_rrpW_To5682 * rsqrt(_rrpW_D25683))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5685));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5660 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5693 = _MaterialEmissive.z;
if (((_rrpW_Radius5693 > 9.9999997e-05) && (_rrpW_Radius5693 <= 4096.0)))
{
float3 _rrpW_To5694 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25695 = dot(_rrpW_To5694, _rrpW_To5694);
float _rrpW_R25696 = (_rrpW_Radius5693 * _rrpW_Radius5693);
if (((_rrpW_D25695 > 9.9999999e-09) && (_rrpW_D25695 < _rrpW_R25696)))
{
float _rrpW_Att5697 = (1.0 - (_rrpW_D25695 / _rrpW_R25696));
(_rrpW_Att5697 *= _rrpW_Att5697);
float _rrpH_Weight5698 = {0.0};
if (_rrpH_MaskOK5668)
{
(_rrpH_Weight5698 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5667 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5698 = 0.0);
float _rrpH_Inner5699 = _rrpH_Cone.z;
float _rrpH_Outer5700 = _rrpH_Spot3.w;
float3 _rrpH_Axis5701 = _rrpH_Spot3.xyz;
float _rrpH_Scale5702 = max(max(abs(_rrpH_Axis5701.x), abs(_rrpH_Axis5701.y)), abs(_rrpH_Axis5701.z));
if ((((((_rrpH_Scale5702 > 1e-12) && (_rrpH_Scale5702 <= 999999995904.0)) && (_rrpH_Outer5700 >= -1.0)) && (_rrpH_Inner5699 <= 1.0)) && ((_rrpH_Inner5699 - _rrpH_Outer5700) >= 9.9999997e-05)))
{
(_rrpH_Axis5701 /= _rrpH_Scale5702);
(_rrpH_Axis5701 /= sqrt(dot(_rrpH_Axis5701, _rrpH_Axis5701)));
float _rrpH_Cos5703 = dot(((-_rrpW_To5694) / sqrt(_rrpW_D25695)), _rrpH_Axis5701);
float _rrpH_T5704 = clamp(((_rrpH_Cos5703 - _rrpH_Outer5700) / (_rrpH_Inner5699 - _rrpH_Outer5700)), 0.0, 1.0);
(_rrpH_Weight5698 = ((_rrpH_T5704 * _rrpH_T5704) * (3.0 - (2.0 * _rrpH_T5704))));
}
}
}
(_rrpW_Att5697 *= _rrpH_Weight5698);
(_rrpW_D5666 += ((max(dot(_rrpW_N5663, (_rrpW_To5694 * rsqrt(_rrpW_D25695))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5697));
}
}
}
(_rrpW_D5666 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5666 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5656.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5666)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5665)), 0.0, 1.0));
}
}
}
(_fcolor5654 *= _rrpW_Color5656);
(_fcolor5654.xyz = lerp(_fcolor5654.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5654);
(gl_Color[0].w *= _AlphaModulate);
return generateOutput();
}

