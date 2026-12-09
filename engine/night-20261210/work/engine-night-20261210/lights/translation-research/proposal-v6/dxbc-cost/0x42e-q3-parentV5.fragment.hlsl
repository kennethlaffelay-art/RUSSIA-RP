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
float4 _l5636 = gl_texture2D(_s, _uv, (_b + 1.0));
float _a5637 = (1.0 - smoothstep(0.025, 0.18000001, abs((_l5636.w - _c5635.w))));
(_c5635.xyz = clamp((_c5635.xyz + ((clamp((_c5635.xyz - _l5636.xyz), -0.1, 0.1) * _a5637) * 0.40000001)), 0.0, 1.0));
return _c5635;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5654 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5654 / (1.0 + (1.6 * _h5654)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_Out_FogAmt=input.fog;
float4 _fcolor5656 = {0, 0, 0, 0};
float4 _diffuseColor5657 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5656 = _diffuseColor5657);
float4 _rrpW_Color5658 = _Out_Color;
float _rrpW_Code5659 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5660 = floor((_rrpW_Code5659 + 0.5));
if ((((_rrpW_Round5660 >= 1.0) && (_rrpW_Round5660 <= 64.0)) && (abs((_rrpW_Code5659 - _rrpW_Round5660)) < 0.001)))
{
float _rrpW_Packed5661 = (_rrpW_Round5660 - 1.0);
float _rrpW_Mask5662 = mod_emu(_rrpW_Packed5661, 8.0);
float _rrpW_Valid5663 = floor((_rrpW_Packed5661 * 0.125));
bool _rrpW_Subset5664 = (((mod_emu(_rrpW_Mask5662, 2.0) <= mod_emu(_rrpW_Valid5663, 2.0)) && (mod_emu(floor((_rrpW_Mask5662 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5663 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5662 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5663 * 0.25)), 2.0)));
float3 _rrpW_N5665 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5666 = max(max(abs(_rrpW_N5665.x), abs(_rrpW_N5665.y)), abs(_rrpW_N5665.z));
float _rrpW_Coverage5667 = clamp(((_fcolor5656.w * _Out_Color.w) * _AlphaModulate), 0.0, 1.0);
if (((((_rrpW_Subset5664 && (_rrpW_Mask5662 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5666 > 9.9999997e-21)) && (_rrpW_Coverage5667 > 0.0)))
{
(_rrpW_N5665 /= _rrpW_NS5666);
(_rrpW_N5665 *= rsqrt(dot(_rrpW_N5665, _rrpW_N5665)));
if ((!gl_FrontFacing))
{
(_rrpW_N5665 = (-_rrpW_N5665));
}
float3 _rrpW_D5668 = {0.0, 0.0, 0.0};
float _rrpH_Mask5669 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5670 = (((_rrpH_Mask5669 >= 0.0) && (_rrpH_Mask5669 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5669)) < 0.001));
if ((mod_emu(_rrpW_Mask5662, 2.0) > 0.0))
{
float _rrpW_Radius5671 = _MaterialEmissive.x;
if (((_rrpW_Radius5671 > 9.9999997e-05) && (_rrpW_Radius5671 <= 4096.0)))
{
float3 _rrpW_To5672 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25673 = dot(_rrpW_To5672, _rrpW_To5672);
float _rrpW_R25674 = (_rrpW_Radius5671 * _rrpW_Radius5671);
if (((_rrpW_D25673 > 9.9999999e-09) && (_rrpW_D25673 < _rrpW_R25674)))
{
float _rrpW_Att5675 = (1.0 - (_rrpW_D25673 / _rrpW_R25674));
(_rrpW_Att5675 *= _rrpW_Att5675);
float _rrpH_Weight5676 = {0.0};
if (_rrpH_MaskOK5670)
{
(_rrpH_Weight5676 = 1.0);
if ((mod_emu(_rrpH_Mask5669, 2.0) > 0.0))
{
(_rrpH_Weight5676 = 0.0);
float _rrpH_Inner5677 = _rrpH_Cone.x;
float _rrpH_Outer5678 = _rrpH_Spot1.w;
float3 _rrpH_Axis5679 = _rrpH_Spot1.xyz;
float _rrpH_Scale5680 = max(max(abs(_rrpH_Axis5679.x), abs(_rrpH_Axis5679.y)), abs(_rrpH_Axis5679.z));
if ((((((_rrpH_Scale5680 > 1e-12) && (_rrpH_Scale5680 <= 999999995904.0)) && (_rrpH_Outer5678 >= -1.0)) && (_rrpH_Inner5677 <= 1.0)) && ((_rrpH_Inner5677 - _rrpH_Outer5678) >= 9.9999997e-05)))
{
(_rrpH_Axis5679 /= _rrpH_Scale5680);
(_rrpH_Axis5679 /= sqrt(dot(_rrpH_Axis5679, _rrpH_Axis5679)));
float _rrpH_Cos5681 = dot(((-_rrpW_To5672) / sqrt(_rrpW_D25673)), _rrpH_Axis5679);
float _rrpH_T5682 = clamp(((_rrpH_Cos5681 - _rrpH_Outer5678) / (_rrpH_Inner5677 - _rrpH_Outer5678)), 0.0, 1.0);
(_rrpH_Weight5676 = ((_rrpH_T5682 * _rrpH_T5682) * (3.0 - (2.0 * _rrpH_T5682))));
}
}
}
(_rrpW_Att5675 *= _rrpH_Weight5676);
(_rrpW_D5668 += ((max(dot(_rrpW_N5665, (_rrpW_To5672 * rsqrt(_rrpW_D25673))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5675));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5662 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5683 = _MaterialEmissive.y;
if (((_rrpW_Radius5683 > 9.9999997e-05) && (_rrpW_Radius5683 <= 4096.0)))
{
float3 _rrpW_To5684 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25685 = dot(_rrpW_To5684, _rrpW_To5684);
float _rrpW_R25686 = (_rrpW_Radius5683 * _rrpW_Radius5683);
if (((_rrpW_D25685 > 9.9999999e-09) && (_rrpW_D25685 < _rrpW_R25686)))
{
float _rrpW_Att5687 = (1.0 - (_rrpW_D25685 / _rrpW_R25686));
(_rrpW_Att5687 *= _rrpW_Att5687);
float _rrpH_Weight5688 = {0.0};
if (_rrpH_MaskOK5670)
{
(_rrpH_Weight5688 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5669 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5688 = 0.0);
float _rrpH_Inner5689 = _rrpH_Cone.y;
float _rrpH_Outer5690 = _rrpH_Spot2.w;
float3 _rrpH_Axis5691 = _rrpH_Spot2.xyz;
float _rrpH_Scale5692 = max(max(abs(_rrpH_Axis5691.x), abs(_rrpH_Axis5691.y)), abs(_rrpH_Axis5691.z));
if ((((((_rrpH_Scale5692 > 1e-12) && (_rrpH_Scale5692 <= 999999995904.0)) && (_rrpH_Outer5690 >= -1.0)) && (_rrpH_Inner5689 <= 1.0)) && ((_rrpH_Inner5689 - _rrpH_Outer5690) >= 9.9999997e-05)))
{
(_rrpH_Axis5691 /= _rrpH_Scale5692);
(_rrpH_Axis5691 /= sqrt(dot(_rrpH_Axis5691, _rrpH_Axis5691)));
float _rrpH_Cos5693 = dot(((-_rrpW_To5684) / sqrt(_rrpW_D25685)), _rrpH_Axis5691);
float _rrpH_T5694 = clamp(((_rrpH_Cos5693 - _rrpH_Outer5690) / (_rrpH_Inner5689 - _rrpH_Outer5690)), 0.0, 1.0);
(_rrpH_Weight5688 = ((_rrpH_T5694 * _rrpH_T5694) * (3.0 - (2.0 * _rrpH_T5694))));
}
}
}
(_rrpW_Att5687 *= _rrpH_Weight5688);
(_rrpW_D5668 += ((max(dot(_rrpW_N5665, (_rrpW_To5684 * rsqrt(_rrpW_D25685))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5687));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5662 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5695 = _MaterialEmissive.z;
if (((_rrpW_Radius5695 > 9.9999997e-05) && (_rrpW_Radius5695 <= 4096.0)))
{
float3 _rrpW_To5696 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25697 = dot(_rrpW_To5696, _rrpW_To5696);
float _rrpW_R25698 = (_rrpW_Radius5695 * _rrpW_Radius5695);
if (((_rrpW_D25697 > 9.9999999e-09) && (_rrpW_D25697 < _rrpW_R25698)))
{
float _rrpW_Att5699 = (1.0 - (_rrpW_D25697 / _rrpW_R25698));
(_rrpW_Att5699 *= _rrpW_Att5699);
float _rrpH_Weight5700 = {0.0};
if (_rrpH_MaskOK5670)
{
(_rrpH_Weight5700 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5669 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5700 = 0.0);
float _rrpH_Inner5701 = _rrpH_Cone.z;
float _rrpH_Outer5702 = _rrpH_Spot3.w;
float3 _rrpH_Axis5703 = _rrpH_Spot3.xyz;
float _rrpH_Scale5704 = max(max(abs(_rrpH_Axis5703.x), abs(_rrpH_Axis5703.y)), abs(_rrpH_Axis5703.z));
if ((((((_rrpH_Scale5704 > 1e-12) && (_rrpH_Scale5704 <= 999999995904.0)) && (_rrpH_Outer5702 >= -1.0)) && (_rrpH_Inner5701 <= 1.0)) && ((_rrpH_Inner5701 - _rrpH_Outer5702) >= 9.9999997e-05)))
{
(_rrpH_Axis5703 /= _rrpH_Scale5704);
(_rrpH_Axis5703 /= sqrt(dot(_rrpH_Axis5703, _rrpH_Axis5703)));
float _rrpH_Cos5705 = dot(((-_rrpW_To5696) / sqrt(_rrpW_D25697)), _rrpH_Axis5703);
float _rrpH_T5706 = clamp(((_rrpH_Cos5705 - _rrpH_Outer5702) / (_rrpH_Inner5701 - _rrpH_Outer5702)), 0.0, 1.0);
(_rrpH_Weight5700 = ((_rrpH_T5706 * _rrpH_T5706) * (3.0 - (2.0 * _rrpH_T5706))));
}
}
}
(_rrpW_Att5699 *= _rrpH_Weight5700);
(_rrpW_D5668 += ((max(dot(_rrpW_N5665, (_rrpW_To5696 * rsqrt(_rrpW_D25697))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5699));
}
}
}
(_rrpW_D5668 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5668 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5658.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5668)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5667)), 0.0, 1.0));
}
}
}
(_fcolor5656 *= _rrpW_Color5658);
(_fcolor5656.xyz = lerp(_fcolor5656.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5656);
(gl_Color[0].w *= _AlphaModulate);
return generateOutput();
}

