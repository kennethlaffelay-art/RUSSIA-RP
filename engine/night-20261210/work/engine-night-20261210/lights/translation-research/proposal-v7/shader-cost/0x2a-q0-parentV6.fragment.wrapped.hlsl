// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float3 _rrpR_CameraOrigin : register(c0);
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
static  float4 _Out_Color = {0, 0, 0, 0};
static  float4 _rrpW_World = {0, 0, 0, 0};
static  float3 _rrpW_Base = {0, 0, 0};
static  float3 _rrpR_World = {0, 0, 0};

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
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative.xyz;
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
float3 _rrpR_N5658 = cross(ddx(_rrpR_World), ddy(_rrpR_World));
float _rrpR_NS5659 = max(max(abs(_rrpR_N5658.x), abs(_rrpR_N5658.y)), abs(_rrpR_N5658.z));
float _rrpW_Coverage5660 = clamp((_fcolor5647.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5655 && (_rrpW_Mask5653 > 0.0)) && (_rrpW_World.w > 1e-12)) && ((_rrpW_NS5657 > 9.9999997e-21) || (_rrpR_NS5659 > 9.9999997e-21))) && (_rrpW_Coverage5660 > 0.0)))
{
if ((_rrpW_NS5657 > 9.9999997e-21))
{
(_rrpW_N5656 /= _rrpW_NS5657);
(_rrpW_N5656 *= rsqrt(dot(_rrpW_N5656, _rrpW_N5656)));
if ((!gl_FrontFacing))
{
(_rrpW_N5656 = (-_rrpW_N5656));
}
}
if ((_rrpR_NS5659 > 9.9999997e-21))
{
(_rrpR_N5658 /= _rrpR_NS5659);
(_rrpR_N5658 /= sqrt(dot(_rrpR_N5658, _rrpR_N5658)));
if ((!gl_FrontFacing))
{
(_rrpR_N5658 = (-_rrpR_N5658));
}
}
float3 _rrpW_D5661 = {0.0, 0.0, 0.0};
float _rrpH_Mask5662 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5663 = (((_rrpH_Mask5662 >= 0.0) && (_rrpH_Mask5662 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5662)) < 0.001));
if ((mod_emu(_rrpW_Mask5653, 2.0) > 0.0))
{
bool _rrpR_Spot5664 = (_rrpH_MaskOK5663 && (mod_emu(_rrpH_Mask5662, 2.0) > 0.0));
if (((_rrpR_Spot5664 && (_rrpR_NS5659 > 9.9999997e-21)) || ((!_rrpR_Spot5664) && (_rrpW_NS5657 > 9.9999997e-21))))
{
float _rrpW_Radius5665 = _MaterialEmissive.x;
if (((_rrpW_Radius5665 > 9.9999997e-05) && (_rrpW_Radius5665 <= 4096.0)))
{
float3 _rrpW_To5666 = (_DirLightDirection - _rrpW_World.xyz);
if (_rrpR_Spot5664)
{
float3 _rrpR_Light5667 = (_DirLightDirection - _rrpR_CameraOrigin);
(_rrpW_To5666 = (_rrpR_Light5667 - _rrpR_World));
}
float _rrpW_D25668 = dot(_rrpW_To5666, _rrpW_To5666);
float _rrpW_R25669 = (_rrpW_Radius5665 * _rrpW_Radius5665);
if (((_rrpW_D25668 > 9.9999999e-09) && (_rrpW_D25668 < _rrpW_R25669)))
{
float _rrpW_Att5670 = (1.0 - (_rrpW_D25668 / _rrpW_R25669));
(_rrpW_Att5670 *= _rrpW_Att5670);
float _rrpH_Weight5671 = {0.0};
if (_rrpH_MaskOK5663)
{
(_rrpH_Weight5671 = 1.0);
if ((mod_emu(_rrpH_Mask5662, 2.0) > 0.0))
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
float _rrpH_Cos5676 = dot(((-_rrpW_To5666) / sqrt(_rrpW_D25668)), _rrpH_Axis5674);
float _rrpH_T5677 = clamp(((_rrpH_Cos5676 - _rrpH_Outer5673) / (_rrpH_Inner5672 - _rrpH_Outer5673)), 0.0, 1.0);
(_rrpH_Weight5671 = ((_rrpH_T5677 * _rrpH_T5677) * (3.0 - (2.0 * _rrpH_T5677))));
}
}
}
(_rrpW_Att5670 *= _rrpH_Weight5671);
if (_rrpR_Spot5664)
{
(_rrpW_D5661 += ((max(dot(_rrpR_N5658, (_rrpW_To5666 / sqrt(_rrpW_D25668))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5670));
}
else
{
(_rrpW_D5661 += ((max(dot(_rrpW_N5656, (_rrpW_To5666 * rsqrt(_rrpW_D25668))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5670));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5653 * 0.5)), 2.0) > 0.0))
{
bool _rrpR_Spot5678 = (_rrpH_MaskOK5663 && (mod_emu(floor((_rrpH_Mask5662 * 0.5)), 2.0) > 0.0));
if (((_rrpR_Spot5678 && (_rrpR_NS5659 > 9.9999997e-21)) || ((!_rrpR_Spot5678) && (_rrpW_NS5657 > 9.9999997e-21))))
{
float _rrpW_Radius5679 = _MaterialEmissive.y;
if (((_rrpW_Radius5679 > 9.9999997e-05) && (_rrpW_Radius5679 <= 4096.0)))
{
float3 _rrpW_To5680 = (_DirLight2Direction - _rrpW_World.xyz);
if (_rrpR_Spot5678)
{
float3 _rrpR_Light5681 = (_DirLight2Direction - _rrpR_CameraOrigin);
(_rrpW_To5680 = (_rrpR_Light5681 - _rrpR_World));
}
float _rrpW_D25682 = dot(_rrpW_To5680, _rrpW_To5680);
float _rrpW_R25683 = (_rrpW_Radius5679 * _rrpW_Radius5679);
if (((_rrpW_D25682 > 9.9999999e-09) && (_rrpW_D25682 < _rrpW_R25683)))
{
float _rrpW_Att5684 = (1.0 - (_rrpW_D25682 / _rrpW_R25683));
(_rrpW_Att5684 *= _rrpW_Att5684);
float _rrpH_Weight5685 = {0.0};
if (_rrpH_MaskOK5663)
{
(_rrpH_Weight5685 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5662 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5685 = 0.0);
float _rrpH_Inner5686 = _rrpH_Cone.y;
float _rrpH_Outer5687 = _rrpH_Spot2.w;
float3 _rrpH_Axis5688 = _rrpH_Spot2.xyz;
float _rrpH_Scale5689 = max(max(abs(_rrpH_Axis5688.x), abs(_rrpH_Axis5688.y)), abs(_rrpH_Axis5688.z));
if ((((((_rrpH_Scale5689 > 1e-12) && (_rrpH_Scale5689 <= 999999995904.0)) && (_rrpH_Outer5687 >= -1.0)) && (_rrpH_Inner5686 <= 1.0)) && ((_rrpH_Inner5686 - _rrpH_Outer5687) >= 9.9999997e-05)))
{
(_rrpH_Axis5688 /= _rrpH_Scale5689);
(_rrpH_Axis5688 /= sqrt(dot(_rrpH_Axis5688, _rrpH_Axis5688)));
float _rrpH_Cos5690 = dot(((-_rrpW_To5680) / sqrt(_rrpW_D25682)), _rrpH_Axis5688);
float _rrpH_T5691 = clamp(((_rrpH_Cos5690 - _rrpH_Outer5687) / (_rrpH_Inner5686 - _rrpH_Outer5687)), 0.0, 1.0);
(_rrpH_Weight5685 = ((_rrpH_T5691 * _rrpH_T5691) * (3.0 - (2.0 * _rrpH_T5691))));
}
}
}
(_rrpW_Att5684 *= _rrpH_Weight5685);
if (_rrpR_Spot5678)
{
(_rrpW_D5661 += ((max(dot(_rrpR_N5658, (_rrpW_To5680 / sqrt(_rrpW_D25682))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5684));
}
else
{
(_rrpW_D5661 += ((max(dot(_rrpW_N5656, (_rrpW_To5680 * rsqrt(_rrpW_D25682))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5684));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5653 * 0.25)), 2.0) > 0.0))
{
bool _rrpR_Spot5692 = (_rrpH_MaskOK5663 && (mod_emu(floor((_rrpH_Mask5662 * 0.25)), 2.0) > 0.0));
if (((_rrpR_Spot5692 && (_rrpR_NS5659 > 9.9999997e-21)) || ((!_rrpR_Spot5692) && (_rrpW_NS5657 > 9.9999997e-21))))
{
float _rrpW_Radius5693 = _MaterialEmissive.z;
if (((_rrpW_Radius5693 > 9.9999997e-05) && (_rrpW_Radius5693 <= 4096.0)))
{
float3 _rrpW_To5694 = (_DirLight3Direction - _rrpW_World.xyz);
if (_rrpR_Spot5692)
{
float3 _rrpR_Light5695 = (_DirLight3Direction - _rrpR_CameraOrigin);
(_rrpW_To5694 = (_rrpR_Light5695 - _rrpR_World));
}
float _rrpW_D25696 = dot(_rrpW_To5694, _rrpW_To5694);
float _rrpW_R25697 = (_rrpW_Radius5693 * _rrpW_Radius5693);
if (((_rrpW_D25696 > 9.9999999e-09) && (_rrpW_D25696 < _rrpW_R25697)))
{
float _rrpW_Att5698 = (1.0 - (_rrpW_D25696 / _rrpW_R25697));
(_rrpW_Att5698 *= _rrpW_Att5698);
float _rrpH_Weight5699 = {0.0};
if (_rrpH_MaskOK5663)
{
(_rrpH_Weight5699 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5662 * 0.25)), 2.0) > 0.0))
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
float _rrpH_Cos5704 = dot(((-_rrpW_To5694) / sqrt(_rrpW_D25696)), _rrpH_Axis5702);
float _rrpH_T5705 = clamp(((_rrpH_Cos5704 - _rrpH_Outer5701) / (_rrpH_Inner5700 - _rrpH_Outer5701)), 0.0, 1.0);
(_rrpH_Weight5699 = ((_rrpH_T5705 * _rrpH_T5705) * (3.0 - (2.0 * _rrpH_T5705))));
}
}
}
(_rrpW_Att5698 *= _rrpH_Weight5699);
if (_rrpR_Spot5692)
{
(_rrpW_D5661 += ((max(dot(_rrpR_N5658, (_rrpW_To5694 / sqrt(_rrpW_D25696))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5698));
}
else
{
(_rrpW_D5661 += ((max(dot(_rrpW_N5656, (_rrpW_To5694 * rsqrt(_rrpW_D25696))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5698));
}
}
}
}
}
(_rrpW_D5661 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5661 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5649.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5661)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5660)), 0.0, 1.0));
}
}
}
(_fcolor5647 *= _rrpW_Color5649);
(gl_Color[0] = _fcolor5647);
return generateOutput();
}

