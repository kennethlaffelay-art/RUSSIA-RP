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


float3 f_rrpW_Curve(in float3 _c)
{
return clamp(_c, 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_Out_FogAmt=input.fog;
float4 _fcolor5647 = {0, 0, 0, 0};
float4 _diffuseColor5648 = gl_texture2D(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5647 = _diffuseColor5648);
float4 _rrpW_Color5649 = _Out_Color;
float _rrpW_Code5650 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5651 = floor((_rrpW_Code5650 + 0.5));
if ((((_rrpW_Round5651 >= 1.0) && (_rrpW_Round5651 <= 64.0)) && (abs((_rrpW_Code5650 - _rrpW_Round5651)) < 0.001)))
{
float _rrpW_Packed5652 = (_rrpW_Round5651 - 1.0);
float _rrpW_Mask5653 = mod_emu(_rrpW_Packed5652, 8.0);
float _rrpW_Valid5654 = floor((_rrpW_Packed5652 * 0.125));
bool _rrpW_Subset5655 = (((mod_emu(_rrpW_Mask5653, 2.0) <= mod_emu(_rrpW_Valid5654, 2.0)) && (mod_emu(floor((_rrpW_Mask5653 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5654 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5653 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5654 * 0.25)), 2.0)));
float3 _rrpW_N5656 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5657 = max(max(abs(_rrpW_N5656.x), abs(_rrpW_N5656.y)), abs(_rrpW_N5656.z));
float _rrpW_Coverage5658 = clamp((_fcolor5647.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5655 && (_rrpW_Mask5653 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5657 > 9.9999997e-21)) && (_rrpW_Coverage5658 > 0.0)))
{
(_rrpW_N5656 /= _rrpW_NS5657);
(_rrpW_N5656 *= rsqrt(dot(_rrpW_N5656, _rrpW_N5656)));
if ((!gl_FrontFacing))
{
(_rrpW_N5656 = (-_rrpW_N5656));
}
float3 _rrpW_D5659 = {0.0, 0.0, 0.0};
float _rrpH_Mask5660 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5661 = (((_rrpH_Mask5660 >= 0.0) && (_rrpH_Mask5660 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5660)) < 0.001));
if ((mod_emu(_rrpW_Mask5653, 2.0) > 0.0))
{
float _rrpW_Radius5662 = _MaterialEmissive.x;
if (((_rrpW_Radius5662 > 9.9999997e-05) && (_rrpW_Radius5662 <= 4096.0)))
{
float3 _rrpW_To5663 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25664 = dot(_rrpW_To5663, _rrpW_To5663);
float _rrpW_R25665 = (_rrpW_Radius5662 * _rrpW_Radius5662);
if (((_rrpW_D25664 > 9.9999999e-09) && (_rrpW_D25664 < _rrpW_R25665)))
{
float _rrpW_Att5666 = (1.0 - (_rrpW_D25664 / _rrpW_R25665));
(_rrpW_Att5666 *= _rrpW_Att5666);
float _rrpH_Weight5667 = {0.0};
if (_rrpH_MaskOK5661)
{
(_rrpH_Weight5667 = 1.0);
if ((mod_emu(_rrpH_Mask5660, 2.0) > 0.0))
{
(_rrpH_Weight5667 = 0.0);
float _rrpH_Inner5668 = _rrpH_Cone.x;
float _rrpH_Outer5669 = _rrpH_Spot1.w;
float3 _rrpH_Axis5670 = _rrpH_Spot1.xyz;
float _rrpH_Scale5671 = max(max(abs(_rrpH_Axis5670.x), abs(_rrpH_Axis5670.y)), abs(_rrpH_Axis5670.z));
if ((((((_rrpH_Scale5671 > 1e-12) && (_rrpH_Scale5671 <= 999999995904.0)) && (_rrpH_Outer5669 >= -1.0)) && (_rrpH_Inner5668 <= 1.0)) && ((_rrpH_Inner5668 - _rrpH_Outer5669) >= 9.9999997e-05)))
{
(_rrpH_Axis5670 /= _rrpH_Scale5671);
(_rrpH_Axis5670 /= sqrt(dot(_rrpH_Axis5670, _rrpH_Axis5670)));
float _rrpH_Cos5672 = dot(((-_rrpW_To5663) / sqrt(_rrpW_D25664)), _rrpH_Axis5670);
float _rrpH_T5673 = clamp(((_rrpH_Cos5672 - _rrpH_Outer5669) / (_rrpH_Inner5668 - _rrpH_Outer5669)), 0.0, 1.0);
(_rrpH_Weight5667 = ((_rrpH_T5673 * _rrpH_T5673) * (3.0 - (2.0 * _rrpH_T5673))));
}
}
}
(_rrpW_Att5666 *= _rrpH_Weight5667);
(_rrpW_D5659 += ((max(dot(_rrpW_N5656, (_rrpW_To5663 * rsqrt(_rrpW_D25664))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5666));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5653 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5674 = _MaterialEmissive.y;
if (((_rrpW_Radius5674 > 9.9999997e-05) && (_rrpW_Radius5674 <= 4096.0)))
{
float3 _rrpW_To5675 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25676 = dot(_rrpW_To5675, _rrpW_To5675);
float _rrpW_R25677 = (_rrpW_Radius5674 * _rrpW_Radius5674);
if (((_rrpW_D25676 > 9.9999999e-09) && (_rrpW_D25676 < _rrpW_R25677)))
{
float _rrpW_Att5678 = (1.0 - (_rrpW_D25676 / _rrpW_R25677));
(_rrpW_Att5678 *= _rrpW_Att5678);
float _rrpH_Weight5679 = {0.0};
if (_rrpH_MaskOK5661)
{
(_rrpH_Weight5679 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5660 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5679 = 0.0);
float _rrpH_Inner5680 = _rrpH_Cone.y;
float _rrpH_Outer5681 = _rrpH_Spot2.w;
float3 _rrpH_Axis5682 = _rrpH_Spot2.xyz;
float _rrpH_Scale5683 = max(max(abs(_rrpH_Axis5682.x), abs(_rrpH_Axis5682.y)), abs(_rrpH_Axis5682.z));
if ((((((_rrpH_Scale5683 > 1e-12) && (_rrpH_Scale5683 <= 999999995904.0)) && (_rrpH_Outer5681 >= -1.0)) && (_rrpH_Inner5680 <= 1.0)) && ((_rrpH_Inner5680 - _rrpH_Outer5681) >= 9.9999997e-05)))
{
(_rrpH_Axis5682 /= _rrpH_Scale5683);
(_rrpH_Axis5682 /= sqrt(dot(_rrpH_Axis5682, _rrpH_Axis5682)));
float _rrpH_Cos5684 = dot(((-_rrpW_To5675) / sqrt(_rrpW_D25676)), _rrpH_Axis5682);
float _rrpH_T5685 = clamp(((_rrpH_Cos5684 - _rrpH_Outer5681) / (_rrpH_Inner5680 - _rrpH_Outer5681)), 0.0, 1.0);
(_rrpH_Weight5679 = ((_rrpH_T5685 * _rrpH_T5685) * (3.0 - (2.0 * _rrpH_T5685))));
}
}
}
(_rrpW_Att5678 *= _rrpH_Weight5679);
(_rrpW_D5659 += ((max(dot(_rrpW_N5656, (_rrpW_To5675 * rsqrt(_rrpW_D25676))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5678));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5653 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5686 = _MaterialEmissive.z;
if (((_rrpW_Radius5686 > 9.9999997e-05) && (_rrpW_Radius5686 <= 4096.0)))
{
float3 _rrpW_To5687 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25688 = dot(_rrpW_To5687, _rrpW_To5687);
float _rrpW_R25689 = (_rrpW_Radius5686 * _rrpW_Radius5686);
if (((_rrpW_D25688 > 9.9999999e-09) && (_rrpW_D25688 < _rrpW_R25689)))
{
float _rrpW_Att5690 = (1.0 - (_rrpW_D25688 / _rrpW_R25689));
(_rrpW_Att5690 *= _rrpW_Att5690);
float _rrpH_Weight5691 = {0.0};
if (_rrpH_MaskOK5661)
{
(_rrpH_Weight5691 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5660 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5691 = 0.0);
float _rrpH_Inner5692 = _rrpH_Cone.z;
float _rrpH_Outer5693 = _rrpH_Spot3.w;
float3 _rrpH_Axis5694 = _rrpH_Spot3.xyz;
float _rrpH_Scale5695 = max(max(abs(_rrpH_Axis5694.x), abs(_rrpH_Axis5694.y)), abs(_rrpH_Axis5694.z));
if ((((((_rrpH_Scale5695 > 1e-12) && (_rrpH_Scale5695 <= 999999995904.0)) && (_rrpH_Outer5693 >= -1.0)) && (_rrpH_Inner5692 <= 1.0)) && ((_rrpH_Inner5692 - _rrpH_Outer5693) >= 9.9999997e-05)))
{
(_rrpH_Axis5694 /= _rrpH_Scale5695);
(_rrpH_Axis5694 /= sqrt(dot(_rrpH_Axis5694, _rrpH_Axis5694)));
float _rrpH_Cos5696 = dot(((-_rrpW_To5687) / sqrt(_rrpW_D25688)), _rrpH_Axis5694);
float _rrpH_T5697 = clamp(((_rrpH_Cos5696 - _rrpH_Outer5693) / (_rrpH_Inner5692 - _rrpH_Outer5693)), 0.0, 1.0);
(_rrpH_Weight5691 = ((_rrpH_T5697 * _rrpH_T5697) * (3.0 - (2.0 * _rrpH_T5697))));
}
}
}
(_rrpW_Att5690 *= _rrpH_Weight5691);
(_rrpW_D5659 += ((max(dot(_rrpW_N5656, (_rrpW_To5687 * rsqrt(_rrpW_D25688))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5690));
}
}
}
(_rrpW_D5659 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5659 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5649.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5659)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5658)), 0.0, 1.0));
}
}
}
(_fcolor5647 *= _rrpW_Color5649);
(_fcolor5647.xyz = lerp(_fcolor5647.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5647);
return generateOutput();
}

