// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float3 _FogColor : register(c0);
uniform float3 _rrpR_CameraOrigin : register(c1);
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
static  float3 _rrpW_Base = {0, 0, 0};
static  float4 _rrpR_World = {0, 0, 0, 0};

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
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative;_Out_FogAmt=input.fog;
float4 _fcolor5648 = {0, 0, 0, 0};
float4 _diffuseColor5649 = gl_texture2D(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5648 = _diffuseColor5649);
float4 _rrpW_Color5650 = _Out_Color;
float _rrpW_Code5651 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5652 = floor((_rrpW_Code5651 + 0.5));
if ((((_rrpW_Round5652 >= 1.0) && (_rrpW_Round5652 <= 64.0)) && (abs((_rrpW_Code5651 - _rrpW_Round5652)) < 0.001)))
{
float _rrpW_Packed5653 = (_rrpW_Round5652 - 1.0);
float _rrpW_Mask5654 = mod_emu(_rrpW_Packed5653, 8.0);
float _rrpW_Valid5655 = floor((_rrpW_Packed5653 * 0.125));
bool _rrpW_Subset5656 = (((mod_emu(_rrpW_Mask5654, 2.0) <= mod_emu(_rrpW_Valid5655, 2.0)) && (mod_emu(floor((_rrpW_Mask5654 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5655 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5654 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5655 * 0.25)), 2.0)));
float3 _rrpR_N5657 = cross(ddx(_rrpR_World.xyz), ddy(_rrpR_World.xyz));
float _rrpR_NS5658 = max(max(abs(_rrpR_N5657.x), abs(_rrpR_N5657.y)), abs(_rrpR_N5657.z));
float _rrpW_Coverage5659 = clamp((_fcolor5648.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5656 && (_rrpW_Mask5654 > 0.0)) && (_rrpR_World.w > 1e-12)) && (_rrpR_NS5658 > 9.9999997e-21)) && (_rrpW_Coverage5659 > 0.0)))
{
if ((_rrpR_NS5658 > 9.9999997e-21))
{
(_rrpR_N5657 /= _rrpR_NS5658);
(_rrpR_N5657 /= sqrt(dot(_rrpR_N5657, _rrpR_N5657)));
if ((!gl_FrontFacing))
{
(_rrpR_N5657 = (-_rrpR_N5657));
}
}
float3 _rrpW_D5660 = {0.0, 0.0, 0.0};
float _rrpH_Mask5661 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5662 = (((_rrpH_Mask5661 >= 0.0) && (_rrpH_Mask5661 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5661)) < 0.001));
if ((mod_emu(_rrpW_Mask5654, 2.0) > 0.0))
{
if ((_rrpR_NS5658 > 9.9999997e-21))
{
float _rrpW_Radius5663 = _MaterialEmissive.x;
if (((_rrpW_Radius5663 > 9.9999997e-05) && (_rrpW_Radius5663 <= 4096.0)))
{
float3 _rrpR_Light5664 = (_DirLightDirection - _rrpR_CameraOrigin);
float3 _rrpW_To5665 = (_rrpR_Light5664 - _rrpR_World.xyz);
float _rrpW_D25666 = dot(_rrpW_To5665, _rrpW_To5665);
float _rrpW_R25667 = (_rrpW_Radius5663 * _rrpW_Radius5663);
if (((_rrpW_D25666 > 9.9999999e-09) && (_rrpW_D25666 < _rrpW_R25667)))
{
float _rrpW_Att5668 = (1.0 - (_rrpW_D25666 / _rrpW_R25667));
(_rrpW_Att5668 *= _rrpW_Att5668);
float _rrpH_Weight5669 = {0.0};
if (_rrpH_MaskOK5662)
{
(_rrpH_Weight5669 = 1.0);
if ((mod_emu(_rrpH_Mask5661, 2.0) > 0.0))
{
(_rrpH_Weight5669 = 0.0);
float _rrpH_Inner5670 = _rrpH_Cone.x;
float _rrpH_Outer5671 = _rrpH_Spot1.w;
float3 _rrpH_Axis5672 = _rrpH_Spot1.xyz;
float _rrpH_Scale5673 = max(max(abs(_rrpH_Axis5672.x), abs(_rrpH_Axis5672.y)), abs(_rrpH_Axis5672.z));
if ((((((_rrpH_Scale5673 > 1e-12) && (_rrpH_Scale5673 <= 999999995904.0)) && (_rrpH_Outer5671 >= -1.0)) && (_rrpH_Inner5670 <= 1.0)) && ((_rrpH_Inner5670 - _rrpH_Outer5671) >= 9.9999997e-05)))
{
(_rrpH_Axis5672 /= _rrpH_Scale5673);
(_rrpH_Axis5672 /= sqrt(dot(_rrpH_Axis5672, _rrpH_Axis5672)));
float _rrpH_Cos5674 = dot(((-_rrpW_To5665) / sqrt(_rrpW_D25666)), _rrpH_Axis5672);
float _rrpH_T5675 = clamp(((_rrpH_Cos5674 - _rrpH_Outer5671) / (_rrpH_Inner5670 - _rrpH_Outer5671)), 0.0, 1.0);
(_rrpH_Weight5669 = ((_rrpH_T5675 * _rrpH_T5675) * (3.0 - (2.0 * _rrpH_T5675))));
}
}
}
(_rrpW_Att5668 *= _rrpH_Weight5669);
(_rrpW_D5660 += ((max(dot(_rrpR_N5657, (_rrpW_To5665 / sqrt(_rrpW_D25666))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5668));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5654 * 0.5)), 2.0) > 0.0))
{
if ((_rrpR_NS5658 > 9.9999997e-21))
{
float _rrpW_Radius5676 = _MaterialEmissive.y;
if (((_rrpW_Radius5676 > 9.9999997e-05) && (_rrpW_Radius5676 <= 4096.0)))
{
float3 _rrpR_Light5677 = (_DirLight2Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5678 = (_rrpR_Light5677 - _rrpR_World.xyz);
float _rrpW_D25679 = dot(_rrpW_To5678, _rrpW_To5678);
float _rrpW_R25680 = (_rrpW_Radius5676 * _rrpW_Radius5676);
if (((_rrpW_D25679 > 9.9999999e-09) && (_rrpW_D25679 < _rrpW_R25680)))
{
float _rrpW_Att5681 = (1.0 - (_rrpW_D25679 / _rrpW_R25680));
(_rrpW_Att5681 *= _rrpW_Att5681);
float _rrpH_Weight5682 = {0.0};
if (_rrpH_MaskOK5662)
{
(_rrpH_Weight5682 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5661 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5682 = 0.0);
float _rrpH_Inner5683 = _rrpH_Cone.y;
float _rrpH_Outer5684 = _rrpH_Spot2.w;
float3 _rrpH_Axis5685 = _rrpH_Spot2.xyz;
float _rrpH_Scale5686 = max(max(abs(_rrpH_Axis5685.x), abs(_rrpH_Axis5685.y)), abs(_rrpH_Axis5685.z));
if ((((((_rrpH_Scale5686 > 1e-12) && (_rrpH_Scale5686 <= 999999995904.0)) && (_rrpH_Outer5684 >= -1.0)) && (_rrpH_Inner5683 <= 1.0)) && ((_rrpH_Inner5683 - _rrpH_Outer5684) >= 9.9999997e-05)))
{
(_rrpH_Axis5685 /= _rrpH_Scale5686);
(_rrpH_Axis5685 /= sqrt(dot(_rrpH_Axis5685, _rrpH_Axis5685)));
float _rrpH_Cos5687 = dot(((-_rrpW_To5678) / sqrt(_rrpW_D25679)), _rrpH_Axis5685);
float _rrpH_T5688 = clamp(((_rrpH_Cos5687 - _rrpH_Outer5684) / (_rrpH_Inner5683 - _rrpH_Outer5684)), 0.0, 1.0);
(_rrpH_Weight5682 = ((_rrpH_T5688 * _rrpH_T5688) * (3.0 - (2.0 * _rrpH_T5688))));
}
}
}
(_rrpW_Att5681 *= _rrpH_Weight5682);
(_rrpW_D5660 += ((max(dot(_rrpR_N5657, (_rrpW_To5678 / sqrt(_rrpW_D25679))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5681));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5654 * 0.25)), 2.0) > 0.0))
{
if ((_rrpR_NS5658 > 9.9999997e-21))
{
float _rrpW_Radius5689 = _MaterialEmissive.z;
if (((_rrpW_Radius5689 > 9.9999997e-05) && (_rrpW_Radius5689 <= 4096.0)))
{
float3 _rrpR_Light5690 = (_DirLight3Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5691 = (_rrpR_Light5690 - _rrpR_World.xyz);
float _rrpW_D25692 = dot(_rrpW_To5691, _rrpW_To5691);
float _rrpW_R25693 = (_rrpW_Radius5689 * _rrpW_Radius5689);
if (((_rrpW_D25692 > 9.9999999e-09) && (_rrpW_D25692 < _rrpW_R25693)))
{
float _rrpW_Att5694 = (1.0 - (_rrpW_D25692 / _rrpW_R25693));
(_rrpW_Att5694 *= _rrpW_Att5694);
float _rrpH_Weight5695 = {0.0};
if (_rrpH_MaskOK5662)
{
(_rrpH_Weight5695 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5661 * 0.25)), 2.0) > 0.0))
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
(_rrpW_D5660 += ((max(dot(_rrpR_N5657, (_rrpW_To5691 / sqrt(_rrpW_D25692))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5694));
}
}
}
}
(_rrpW_D5660 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5660 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5650.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5660)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5659)), 0.0, 1.0));
}
}
}
(_fcolor5648 *= _rrpW_Color5650);
(_fcolor5648.xyz = lerp(_fcolor5648.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5648);
return generateOutput();
}

