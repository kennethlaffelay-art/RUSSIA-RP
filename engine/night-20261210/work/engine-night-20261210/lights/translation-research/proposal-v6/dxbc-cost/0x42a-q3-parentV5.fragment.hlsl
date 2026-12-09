// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float3 _FogColor : register(c0);
uniform float4 _MaterialEmissive : register(c1);
uniform float4 _MaterialDiffuse : register(c2);
uniform float3 _DirLightDirection : register(c3);
uniform float3 _DirLightDiffuseColor : register(c4);
uniform float3 _DirLight2Direction : register(c5);
uniform float3 _DirLight2DiffuseColor : register(c6);
uniform float3 _DirLight3Direction : register(c7);
uniform float3 _DirLight3DiffuseColor : register(c8);
uniform float4 _rrpH_Spot1 : register(c9);
uniform float4 _rrpH_Spot2 : register(c10);
uniform float4 _rrpH_Spot3 : register(c11);
uniform float4 _rrpH_Cone : register(c12);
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
float4 _c5634 = gl_texture2D(_s, _uv, _b);
float4 _l5635 = gl_texture2D(_s, _uv, (_b + 1.0));
float _a5636 = (1.0 - smoothstep(0.025, 0.18000001, abs((_l5635.w - _c5634.w))));
(_c5634.xyz = clamp((_c5634.xyz + ((clamp((_c5634.xyz - _l5635.xyz), -0.1, 0.1) * _a5636) * 0.40000001)), 0.0, 1.0));
return _c5634;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5653 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5653 / (1.0 + (1.6 * _h5653)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_Out_FogAmt=input.fog;
float4 _fcolor5655 = {0, 0, 0, 0};
float4 _diffuseColor5656 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5655 = _diffuseColor5656);
float4 _rrpW_Color5657 = _Out_Color;
float _rrpW_Code5658 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5659 = floor((_rrpW_Code5658 + 0.5));
if ((((_rrpW_Round5659 >= 1.0) && (_rrpW_Round5659 <= 64.0)) && (abs((_rrpW_Code5658 - _rrpW_Round5659)) < 0.001)))
{
float _rrpW_Packed5660 = (_rrpW_Round5659 - 1.0);
float _rrpW_Mask5661 = mod_emu(_rrpW_Packed5660, 8.0);
float _rrpW_Valid5662 = floor((_rrpW_Packed5660 * 0.125));
bool _rrpW_Subset5663 = (((mod_emu(_rrpW_Mask5661, 2.0) <= mod_emu(_rrpW_Valid5662, 2.0)) && (mod_emu(floor((_rrpW_Mask5661 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5662 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5661 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5662 * 0.25)), 2.0)));
float3 _rrpW_N5664 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5665 = max(max(abs(_rrpW_N5664.x), abs(_rrpW_N5664.y)), abs(_rrpW_N5664.z));
float _rrpW_Coverage5666 = clamp((_fcolor5655.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5663 && (_rrpW_Mask5661 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5665 > 9.9999997e-21)) && (_rrpW_Coverage5666 > 0.0)))
{
(_rrpW_N5664 /= _rrpW_NS5665);
(_rrpW_N5664 *= rsqrt(dot(_rrpW_N5664, _rrpW_N5664)));
if ((!gl_FrontFacing))
{
(_rrpW_N5664 = (-_rrpW_N5664));
}
float3 _rrpW_D5667 = {0.0, 0.0, 0.0};
float _rrpH_Mask5668 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5669 = (((_rrpH_Mask5668 >= 0.0) && (_rrpH_Mask5668 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5668)) < 0.001));
if ((mod_emu(_rrpW_Mask5661, 2.0) > 0.0))
{
float _rrpW_Radius5670 = _MaterialEmissive.x;
if (((_rrpW_Radius5670 > 9.9999997e-05) && (_rrpW_Radius5670 <= 4096.0)))
{
float3 _rrpW_To5671 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25672 = dot(_rrpW_To5671, _rrpW_To5671);
float _rrpW_R25673 = (_rrpW_Radius5670 * _rrpW_Radius5670);
if (((_rrpW_D25672 > 9.9999999e-09) && (_rrpW_D25672 < _rrpW_R25673)))
{
float _rrpW_Att5674 = (1.0 - (_rrpW_D25672 / _rrpW_R25673));
(_rrpW_Att5674 *= _rrpW_Att5674);
float _rrpH_Weight5675 = {0.0};
if (_rrpH_MaskOK5669)
{
(_rrpH_Weight5675 = 1.0);
if ((mod_emu(_rrpH_Mask5668, 2.0) > 0.0))
{
(_rrpH_Weight5675 = 0.0);
float _rrpH_Inner5676 = _rrpH_Cone.x;
float _rrpH_Outer5677 = _rrpH_Spot1.w;
float3 _rrpH_Axis5678 = _rrpH_Spot1.xyz;
float _rrpH_Scale5679 = max(max(abs(_rrpH_Axis5678.x), abs(_rrpH_Axis5678.y)), abs(_rrpH_Axis5678.z));
if ((((((_rrpH_Scale5679 > 1e-12) && (_rrpH_Scale5679 <= 999999995904.0)) && (_rrpH_Outer5677 >= -1.0)) && (_rrpH_Inner5676 <= 1.0)) && ((_rrpH_Inner5676 - _rrpH_Outer5677) >= 9.9999997e-05)))
{
(_rrpH_Axis5678 /= _rrpH_Scale5679);
(_rrpH_Axis5678 /= sqrt(dot(_rrpH_Axis5678, _rrpH_Axis5678)));
float _rrpH_Cos5680 = dot(((-_rrpW_To5671) / sqrt(_rrpW_D25672)), _rrpH_Axis5678);
float _rrpH_T5681 = clamp(((_rrpH_Cos5680 - _rrpH_Outer5677) / (_rrpH_Inner5676 - _rrpH_Outer5677)), 0.0, 1.0);
(_rrpH_Weight5675 = ((_rrpH_T5681 * _rrpH_T5681) * (3.0 - (2.0 * _rrpH_T5681))));
}
}
}
(_rrpW_Att5674 *= _rrpH_Weight5675);
(_rrpW_D5667 += ((max(dot(_rrpW_N5664, (_rrpW_To5671 * rsqrt(_rrpW_D25672))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5674));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5661 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5682 = _MaterialEmissive.y;
if (((_rrpW_Radius5682 > 9.9999997e-05) && (_rrpW_Radius5682 <= 4096.0)))
{
float3 _rrpW_To5683 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25684 = dot(_rrpW_To5683, _rrpW_To5683);
float _rrpW_R25685 = (_rrpW_Radius5682 * _rrpW_Radius5682);
if (((_rrpW_D25684 > 9.9999999e-09) && (_rrpW_D25684 < _rrpW_R25685)))
{
float _rrpW_Att5686 = (1.0 - (_rrpW_D25684 / _rrpW_R25685));
(_rrpW_Att5686 *= _rrpW_Att5686);
float _rrpH_Weight5687 = {0.0};
if (_rrpH_MaskOK5669)
{
(_rrpH_Weight5687 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5668 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5687 = 0.0);
float _rrpH_Inner5688 = _rrpH_Cone.y;
float _rrpH_Outer5689 = _rrpH_Spot2.w;
float3 _rrpH_Axis5690 = _rrpH_Spot2.xyz;
float _rrpH_Scale5691 = max(max(abs(_rrpH_Axis5690.x), abs(_rrpH_Axis5690.y)), abs(_rrpH_Axis5690.z));
if ((((((_rrpH_Scale5691 > 1e-12) && (_rrpH_Scale5691 <= 999999995904.0)) && (_rrpH_Outer5689 >= -1.0)) && (_rrpH_Inner5688 <= 1.0)) && ((_rrpH_Inner5688 - _rrpH_Outer5689) >= 9.9999997e-05)))
{
(_rrpH_Axis5690 /= _rrpH_Scale5691);
(_rrpH_Axis5690 /= sqrt(dot(_rrpH_Axis5690, _rrpH_Axis5690)));
float _rrpH_Cos5692 = dot(((-_rrpW_To5683) / sqrt(_rrpW_D25684)), _rrpH_Axis5690);
float _rrpH_T5693 = clamp(((_rrpH_Cos5692 - _rrpH_Outer5689) / (_rrpH_Inner5688 - _rrpH_Outer5689)), 0.0, 1.0);
(_rrpH_Weight5687 = ((_rrpH_T5693 * _rrpH_T5693) * (3.0 - (2.0 * _rrpH_T5693))));
}
}
}
(_rrpW_Att5686 *= _rrpH_Weight5687);
(_rrpW_D5667 += ((max(dot(_rrpW_N5664, (_rrpW_To5683 * rsqrt(_rrpW_D25684))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5686));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5661 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5694 = _MaterialEmissive.z;
if (((_rrpW_Radius5694 > 9.9999997e-05) && (_rrpW_Radius5694 <= 4096.0)))
{
float3 _rrpW_To5695 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25696 = dot(_rrpW_To5695, _rrpW_To5695);
float _rrpW_R25697 = (_rrpW_Radius5694 * _rrpW_Radius5694);
if (((_rrpW_D25696 > 9.9999999e-09) && (_rrpW_D25696 < _rrpW_R25697)))
{
float _rrpW_Att5698 = (1.0 - (_rrpW_D25696 / _rrpW_R25697));
(_rrpW_Att5698 *= _rrpW_Att5698);
float _rrpH_Weight5699 = {0.0};
if (_rrpH_MaskOK5669)
{
(_rrpH_Weight5699 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5668 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5699 = 0.0);
float _rrpH_Inner5700 = _rrpH_Cone.z;
float _rrpH_Outer5701 = _rrpH_Spot3.w;
float3 _rrpH_Axis5702 = _rrpH_Spot3.xyz;
float _rrpH_Scale5703 = max(max(abs(_rrpH_Axis5702.x), abs(_rrpH_Axis5702.y)), abs(_rrpH_Axis5702.z));
if ((((((_rrpH_Scale5703 > 1e-12) && (_rrpH_Scale5703 <= 999999995904.0)) && (_rrpH_Outer5701 >= -1.0)) && (_rrpH_Inner5700 <= 1.0)) && ((_rrpH_Inner5700 - _rrpH_Outer5701) >= 9.9999997e-05)))
{
(_rrpH_Axis5702 /= _rrpH_Scale5703);
(_rrpH_Axis5702 /= sqrt(dot(_rrpH_Axis5702, _rrpH_Axis5702)));
float _rrpH_Cos5704 = dot(((-_rrpW_To5695) / sqrt(_rrpW_D25696)), _rrpH_Axis5702);
float _rrpH_T5705 = clamp(((_rrpH_Cos5704 - _rrpH_Outer5701) / (_rrpH_Inner5700 - _rrpH_Outer5701)), 0.0, 1.0);
(_rrpH_Weight5699 = ((_rrpH_T5705 * _rrpH_T5705) * (3.0 - (2.0 * _rrpH_T5705))));
}
}
}
(_rrpW_Att5698 *= _rrpH_Weight5699);
(_rrpW_D5667 += ((max(dot(_rrpW_N5664, (_rrpW_To5695 * rsqrt(_rrpW_D25696))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5698));
}
}
}
(_rrpW_D5667 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5667 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5657.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5667)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5666)), 0.0, 1.0));
}
}
}
(_fcolor5655 *= _rrpW_Color5657);
(_fcolor5655.xyz = lerp(_fcolor5655.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5655);
return generateOutput();
}

