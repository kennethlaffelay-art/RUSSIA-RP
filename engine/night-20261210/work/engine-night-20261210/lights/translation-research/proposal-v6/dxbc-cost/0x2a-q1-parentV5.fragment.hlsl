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


float4 f_rrDiffuse(const uint _s, in float2 _uv, in float _b)
{
float4 _c5632 = gl_texture2D(_s, _uv, _b);
return _c5632;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5649 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5649 / (1.0 + (1.6 * _h5649)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;
float4 _fcolor5651 = {0, 0, 0, 0};
float4 _diffuseColor5652 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5651 = _diffuseColor5652);
float4 _rrpW_Color5653 = _Out_Color;
float _rrpW_Code5654 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5655 = floor((_rrpW_Code5654 + 0.5));
if ((((_rrpW_Round5655 >= 1.0) && (_rrpW_Round5655 <= 64.0)) && (abs((_rrpW_Code5654 - _rrpW_Round5655)) < 0.001)))
{
float _rrpW_Packed5656 = (_rrpW_Round5655 - 1.0);
float _rrpW_Mask5657 = mod_emu(_rrpW_Packed5656, 8.0);
float _rrpW_Valid5658 = floor((_rrpW_Packed5656 * 0.125));
bool _rrpW_Subset5659 = (((mod_emu(_rrpW_Mask5657, 2.0) <= mod_emu(_rrpW_Valid5658, 2.0)) && (mod_emu(floor((_rrpW_Mask5657 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5658 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5657 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5658 * 0.25)), 2.0)));
float3 _rrpW_N5660 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5661 = max(max(abs(_rrpW_N5660.x), abs(_rrpW_N5660.y)), abs(_rrpW_N5660.z));
float _rrpW_Coverage5662 = clamp((_fcolor5651.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5659 && (_rrpW_Mask5657 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5661 > 9.9999997e-21)) && (_rrpW_Coverage5662 > 0.0)))
{
(_rrpW_N5660 /= _rrpW_NS5661);
(_rrpW_N5660 *= rsqrt(dot(_rrpW_N5660, _rrpW_N5660)));
if ((!gl_FrontFacing))
{
(_rrpW_N5660 = (-_rrpW_N5660));
}
float3 _rrpW_D5663 = {0.0, 0.0, 0.0};
float _rrpH_Mask5664 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5665 = (((_rrpH_Mask5664 >= 0.0) && (_rrpH_Mask5664 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5664)) < 0.001));
if ((mod_emu(_rrpW_Mask5657, 2.0) > 0.0))
{
float _rrpW_Radius5666 = _MaterialEmissive.x;
if (((_rrpW_Radius5666 > 9.9999997e-05) && (_rrpW_Radius5666 <= 4096.0)))
{
float3 _rrpW_To5667 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25668 = dot(_rrpW_To5667, _rrpW_To5667);
float _rrpW_R25669 = (_rrpW_Radius5666 * _rrpW_Radius5666);
if (((_rrpW_D25668 > 9.9999999e-09) && (_rrpW_D25668 < _rrpW_R25669)))
{
float _rrpW_Att5670 = (1.0 - (_rrpW_D25668 / _rrpW_R25669));
(_rrpW_Att5670 *= _rrpW_Att5670);
float _rrpH_Weight5671 = {0.0};
if (_rrpH_MaskOK5665)
{
(_rrpH_Weight5671 = 1.0);
if ((mod_emu(_rrpH_Mask5664, 2.0) > 0.0))
{
(_rrpH_Weight5671 = 0.0);
float _rrpH_Inner5672 = _rrpH_Cone.x;
float _rrpH_Outer5673 = _rrpH_Spot1.w;
float3 _rrpH_Axis5674 = _rrpH_Spot1.xyz;
float _rrpH_Scale5675 = max(max(abs(_rrpH_Axis5674.x), abs(_rrpH_Axis5674.y)), abs(_rrpH_Axis5674.z));
if ((((((_rrpH_Scale5675 > 1e-12) && (_rrpH_Scale5675 <= 999999995904.0)) && (_rrpH_Outer5673 >= -1.0)) && (_rrpH_Inner5672 <= 1.0)) && ((_rrpH_Inner5672 - _rrpH_Outer5673) >= 9.9999997e-05)))
{
(_rrpH_Axis5674 /= _rrpH_Scale5675);
(_rrpH_Axis5674 /= sqrt(dot(_rrpH_Axis5674, _rrpH_Axis5674)));
float _rrpH_Cos5676 = dot(((-_rrpW_To5667) / sqrt(_rrpW_D25668)), _rrpH_Axis5674);
float _rrpH_T5677 = clamp(((_rrpH_Cos5676 - _rrpH_Outer5673) / (_rrpH_Inner5672 - _rrpH_Outer5673)), 0.0, 1.0);
(_rrpH_Weight5671 = ((_rrpH_T5677 * _rrpH_T5677) * (3.0 - (2.0 * _rrpH_T5677))));
}
}
}
(_rrpW_Att5670 *= _rrpH_Weight5671);
(_rrpW_D5663 += ((max(dot(_rrpW_N5660, (_rrpW_To5667 * rsqrt(_rrpW_D25668))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5670));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5657 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5678 = _MaterialEmissive.y;
if (((_rrpW_Radius5678 > 9.9999997e-05) && (_rrpW_Radius5678 <= 4096.0)))
{
float3 _rrpW_To5679 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25680 = dot(_rrpW_To5679, _rrpW_To5679);
float _rrpW_R25681 = (_rrpW_Radius5678 * _rrpW_Radius5678);
if (((_rrpW_D25680 > 9.9999999e-09) && (_rrpW_D25680 < _rrpW_R25681)))
{
float _rrpW_Att5682 = (1.0 - (_rrpW_D25680 / _rrpW_R25681));
(_rrpW_Att5682 *= _rrpW_Att5682);
float _rrpH_Weight5683 = {0.0};
if (_rrpH_MaskOK5665)
{
(_rrpH_Weight5683 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5664 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5683 = 0.0);
float _rrpH_Inner5684 = _rrpH_Cone.y;
float _rrpH_Outer5685 = _rrpH_Spot2.w;
float3 _rrpH_Axis5686 = _rrpH_Spot2.xyz;
float _rrpH_Scale5687 = max(max(abs(_rrpH_Axis5686.x), abs(_rrpH_Axis5686.y)), abs(_rrpH_Axis5686.z));
if ((((((_rrpH_Scale5687 > 1e-12) && (_rrpH_Scale5687 <= 999999995904.0)) && (_rrpH_Outer5685 >= -1.0)) && (_rrpH_Inner5684 <= 1.0)) && ((_rrpH_Inner5684 - _rrpH_Outer5685) >= 9.9999997e-05)))
{
(_rrpH_Axis5686 /= _rrpH_Scale5687);
(_rrpH_Axis5686 /= sqrt(dot(_rrpH_Axis5686, _rrpH_Axis5686)));
float _rrpH_Cos5688 = dot(((-_rrpW_To5679) / sqrt(_rrpW_D25680)), _rrpH_Axis5686);
float _rrpH_T5689 = clamp(((_rrpH_Cos5688 - _rrpH_Outer5685) / (_rrpH_Inner5684 - _rrpH_Outer5685)), 0.0, 1.0);
(_rrpH_Weight5683 = ((_rrpH_T5689 * _rrpH_T5689) * (3.0 - (2.0 * _rrpH_T5689))));
}
}
}
(_rrpW_Att5682 *= _rrpH_Weight5683);
(_rrpW_D5663 += ((max(dot(_rrpW_N5660, (_rrpW_To5679 * rsqrt(_rrpW_D25680))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5682));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5657 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5690 = _MaterialEmissive.z;
if (((_rrpW_Radius5690 > 9.9999997e-05) && (_rrpW_Radius5690 <= 4096.0)))
{
float3 _rrpW_To5691 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25692 = dot(_rrpW_To5691, _rrpW_To5691);
float _rrpW_R25693 = (_rrpW_Radius5690 * _rrpW_Radius5690);
if (((_rrpW_D25692 > 9.9999999e-09) && (_rrpW_D25692 < _rrpW_R25693)))
{
float _rrpW_Att5694 = (1.0 - (_rrpW_D25692 / _rrpW_R25693));
(_rrpW_Att5694 *= _rrpW_Att5694);
float _rrpH_Weight5695 = {0.0};
if (_rrpH_MaskOK5665)
{
(_rrpH_Weight5695 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5664 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5695 = 0.0);
float _rrpH_Inner5696 = _rrpH_Cone.z;
float _rrpH_Outer5697 = _rrpH_Spot3.w;
float3 _rrpH_Axis5698 = _rrpH_Spot3.xyz;
float _rrpH_Scale5699 = max(max(abs(_rrpH_Axis5698.x), abs(_rrpH_Axis5698.y)), abs(_rrpH_Axis5698.z));
if ((((((_rrpH_Scale5699 > 1e-12) && (_rrpH_Scale5699 <= 999999995904.0)) && (_rrpH_Outer5697 >= -1.0)) && (_rrpH_Inner5696 <= 1.0)) && ((_rrpH_Inner5696 - _rrpH_Outer5697) >= 9.9999997e-05)))
{
(_rrpH_Axis5698 /= _rrpH_Scale5699);
(_rrpH_Axis5698 /= sqrt(dot(_rrpH_Axis5698, _rrpH_Axis5698)));
float _rrpH_Cos5700 = dot(((-_rrpW_To5691) / sqrt(_rrpW_D25692)), _rrpH_Axis5698);
float _rrpH_T5701 = clamp(((_rrpH_Cos5700 - _rrpH_Outer5697) / (_rrpH_Inner5696 - _rrpH_Outer5697)), 0.0, 1.0);
(_rrpH_Weight5695 = ((_rrpH_T5701 * _rrpH_T5701) * (3.0 - (2.0 * _rrpH_T5701))));
}
}
}
(_rrpW_Att5694 *= _rrpH_Weight5695);
(_rrpW_D5663 += ((max(dot(_rrpW_N5660, (_rrpW_To5691 * rsqrt(_rrpW_D25692))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5694));
}
}
}
(_rrpW_D5663 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5663 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5653.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5663)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5662)), 0.0, 1.0));
}
}
}
(_fcolor5651 *= _rrpW_Color5653);
(gl_Color[0] = _fcolor5651);
return generateOutput();
}

