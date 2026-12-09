// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float4 _MaterialEmissive : register(c0);
uniform float4 _MaterialDiffuse : register(c1);
uniform float3 _DirLightDirection : register(c2);
uniform float3 _DirLightDiffuseColor : register(c3);
uniform float3 _DirLight2Direction : register(c4);
uniform float3 _DirLight2DiffuseColor : register(c5);
uniform float3 _DirLight3Direction : register(c6);
uniform float3 _DirLight3DiffuseColor : register(c7);
uniform float4 _rrpH_Spot1 : register(c8);
uniform float4 _rrpH_Spot2 : register(c9);
uniform float4 _rrpH_Spot3 : register(c10);
uniform float4 _rrpH_Cone : register(c11);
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


float3 f_rrpW_Curve(in float3 _c)
{
return clamp(_c, 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;
float4 _fcolor5645 = {0, 0, 0, 0};
float4 _diffuseColor5646 = gl_texture2D(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5645 = _diffuseColor5646);
float4 _rrpW_Color5647 = _Out_Color;
float _rrpW_Code5648 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5649 = floor((_rrpW_Code5648 + 0.5));
if ((((_rrpW_Round5649 >= 1.0) && (_rrpW_Round5649 <= 64.0)) && (abs((_rrpW_Code5648 - _rrpW_Round5649)) < 0.001)))
{
float _rrpW_Packed5650 = (_rrpW_Round5649 - 1.0);
float _rrpW_Mask5651 = mod_emu(_rrpW_Packed5650, 8.0);
float _rrpW_Valid5652 = floor((_rrpW_Packed5650 * 0.125));
bool _rrpW_Subset5653 = (((mod_emu(_rrpW_Mask5651, 2.0) <= mod_emu(_rrpW_Valid5652, 2.0)) && (mod_emu(floor((_rrpW_Mask5651 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5652 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5651 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5652 * 0.25)), 2.0)));
float3 _rrpW_N5654 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5655 = max(max(abs(_rrpW_N5654.x), abs(_rrpW_N5654.y)), abs(_rrpW_N5654.z));
float _rrpW_Coverage5656 = clamp((_fcolor5645.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5653 && (_rrpW_Mask5651 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5655 > 9.9999997e-21)) && (_rrpW_Coverage5656 > 0.0)))
{
(_rrpW_N5654 /= _rrpW_NS5655);
(_rrpW_N5654 *= rsqrt(dot(_rrpW_N5654, _rrpW_N5654)));
if ((!gl_FrontFacing))
{
(_rrpW_N5654 = (-_rrpW_N5654));
}
float3 _rrpW_D5657 = {0.0, 0.0, 0.0};
float _rrpH_Mask5658 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5659 = (((_rrpH_Mask5658 >= 0.0) && (_rrpH_Mask5658 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5658)) < 0.001));
if ((mod_emu(_rrpW_Mask5651, 2.0) > 0.0))
{
float _rrpW_Radius5660 = _MaterialEmissive.x;
if (((_rrpW_Radius5660 > 9.9999997e-05) && (_rrpW_Radius5660 <= 4096.0)))
{
float3 _rrpW_To5661 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25662 = dot(_rrpW_To5661, _rrpW_To5661);
float _rrpW_R25663 = (_rrpW_Radius5660 * _rrpW_Radius5660);
if (((_rrpW_D25662 > 9.9999999e-09) && (_rrpW_D25662 < _rrpW_R25663)))
{
float _rrpW_Att5664 = (1.0 - (_rrpW_D25662 / _rrpW_R25663));
(_rrpW_Att5664 *= _rrpW_Att5664);
float _rrpH_Weight5665 = {0.0};
if (_rrpH_MaskOK5659)
{
(_rrpH_Weight5665 = 1.0);
if ((mod_emu(_rrpH_Mask5658, 2.0) > 0.0))
{
(_rrpH_Weight5665 = 0.0);
float _rrpH_Inner5666 = _rrpH_Cone.x;
float _rrpH_Outer5667 = _rrpH_Spot1.w;
float3 _rrpH_Axis5668 = _rrpH_Spot1.xyz;
float _rrpH_Scale5669 = max(max(abs(_rrpH_Axis5668.x), abs(_rrpH_Axis5668.y)), abs(_rrpH_Axis5668.z));
if ((((((_rrpH_Scale5669 > 1e-12) && (_rrpH_Scale5669 <= 999999995904.0)) && (_rrpH_Outer5667 >= -1.0)) && (_rrpH_Inner5666 <= 1.0)) && ((_rrpH_Inner5666 - _rrpH_Outer5667) >= 9.9999997e-05)))
{
(_rrpH_Axis5668 /= _rrpH_Scale5669);
(_rrpH_Axis5668 /= sqrt(dot(_rrpH_Axis5668, _rrpH_Axis5668)));
float _rrpH_Cos5670 = dot(((-_rrpW_To5661) / sqrt(_rrpW_D25662)), _rrpH_Axis5668);
float _rrpH_T5671 = clamp(((_rrpH_Cos5670 - _rrpH_Outer5667) / (_rrpH_Inner5666 - _rrpH_Outer5667)), 0.0, 1.0);
(_rrpH_Weight5665 = ((_rrpH_T5671 * _rrpH_T5671) * (3.0 - (2.0 * _rrpH_T5671))));
}
}
}
(_rrpW_Att5664 *= _rrpH_Weight5665);
(_rrpW_D5657 += ((max(dot(_rrpW_N5654, (_rrpW_To5661 * rsqrt(_rrpW_D25662))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5664));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5651 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5672 = _MaterialEmissive.y;
if (((_rrpW_Radius5672 > 9.9999997e-05) && (_rrpW_Radius5672 <= 4096.0)))
{
float3 _rrpW_To5673 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25674 = dot(_rrpW_To5673, _rrpW_To5673);
float _rrpW_R25675 = (_rrpW_Radius5672 * _rrpW_Radius5672);
if (((_rrpW_D25674 > 9.9999999e-09) && (_rrpW_D25674 < _rrpW_R25675)))
{
float _rrpW_Att5676 = (1.0 - (_rrpW_D25674 / _rrpW_R25675));
(_rrpW_Att5676 *= _rrpW_Att5676);
float _rrpH_Weight5677 = {0.0};
if (_rrpH_MaskOK5659)
{
(_rrpH_Weight5677 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5658 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5677 = 0.0);
float _rrpH_Inner5678 = _rrpH_Cone.y;
float _rrpH_Outer5679 = _rrpH_Spot2.w;
float3 _rrpH_Axis5680 = _rrpH_Spot2.xyz;
float _rrpH_Scale5681 = max(max(abs(_rrpH_Axis5680.x), abs(_rrpH_Axis5680.y)), abs(_rrpH_Axis5680.z));
if ((((((_rrpH_Scale5681 > 1e-12) && (_rrpH_Scale5681 <= 999999995904.0)) && (_rrpH_Outer5679 >= -1.0)) && (_rrpH_Inner5678 <= 1.0)) && ((_rrpH_Inner5678 - _rrpH_Outer5679) >= 9.9999997e-05)))
{
(_rrpH_Axis5680 /= _rrpH_Scale5681);
(_rrpH_Axis5680 /= sqrt(dot(_rrpH_Axis5680, _rrpH_Axis5680)));
float _rrpH_Cos5682 = dot(((-_rrpW_To5673) / sqrt(_rrpW_D25674)), _rrpH_Axis5680);
float _rrpH_T5683 = clamp(((_rrpH_Cos5682 - _rrpH_Outer5679) / (_rrpH_Inner5678 - _rrpH_Outer5679)), 0.0, 1.0);
(_rrpH_Weight5677 = ((_rrpH_T5683 * _rrpH_T5683) * (3.0 - (2.0 * _rrpH_T5683))));
}
}
}
(_rrpW_Att5676 *= _rrpH_Weight5677);
(_rrpW_D5657 += ((max(dot(_rrpW_N5654, (_rrpW_To5673 * rsqrt(_rrpW_D25674))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5676));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5651 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5684 = _MaterialEmissive.z;
if (((_rrpW_Radius5684 > 9.9999997e-05) && (_rrpW_Radius5684 <= 4096.0)))
{
float3 _rrpW_To5685 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25686 = dot(_rrpW_To5685, _rrpW_To5685);
float _rrpW_R25687 = (_rrpW_Radius5684 * _rrpW_Radius5684);
if (((_rrpW_D25686 > 9.9999999e-09) && (_rrpW_D25686 < _rrpW_R25687)))
{
float _rrpW_Att5688 = (1.0 - (_rrpW_D25686 / _rrpW_R25687));
(_rrpW_Att5688 *= _rrpW_Att5688);
float _rrpH_Weight5689 = {0.0};
if (_rrpH_MaskOK5659)
{
(_rrpH_Weight5689 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5658 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5689 = 0.0);
float _rrpH_Inner5690 = _rrpH_Cone.z;
float _rrpH_Outer5691 = _rrpH_Spot3.w;
float3 _rrpH_Axis5692 = _rrpH_Spot3.xyz;
float _rrpH_Scale5693 = max(max(abs(_rrpH_Axis5692.x), abs(_rrpH_Axis5692.y)), abs(_rrpH_Axis5692.z));
if ((((((_rrpH_Scale5693 > 1e-12) && (_rrpH_Scale5693 <= 999999995904.0)) && (_rrpH_Outer5691 >= -1.0)) && (_rrpH_Inner5690 <= 1.0)) && ((_rrpH_Inner5690 - _rrpH_Outer5691) >= 9.9999997e-05)))
{
(_rrpH_Axis5692 /= _rrpH_Scale5693);
(_rrpH_Axis5692 /= sqrt(dot(_rrpH_Axis5692, _rrpH_Axis5692)));
float _rrpH_Cos5694 = dot(((-_rrpW_To5685) / sqrt(_rrpW_D25686)), _rrpH_Axis5692);
float _rrpH_T5695 = clamp(((_rrpH_Cos5694 - _rrpH_Outer5691) / (_rrpH_Inner5690 - _rrpH_Outer5691)), 0.0, 1.0);
(_rrpH_Weight5689 = ((_rrpH_T5695 * _rrpH_T5695) * (3.0 - (2.0 * _rrpH_T5695))));
}
}
}
(_rrpW_Att5688 *= _rrpH_Weight5689);
(_rrpW_D5657 += ((max(dot(_rrpW_N5654, (_rrpW_To5685 * rsqrt(_rrpW_D25686))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5688));
}
}
}
(_rrpW_D5657 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5657 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5647.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5657)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5656)), 0.0, 1.0));
}
}
}
(_fcolor5645 *= _rrpW_Color5647);
(gl_Color[0] = _fcolor5645);
return generateOutput();
}

