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


float4 f_rrDiffuse(const uint _s, in float2 _uv, in float _b)
{
float4 _c5632 = gl_texture2D(_s, _uv, _b);
return _c5632;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5650 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5650 / (1.0 + (1.6 * _h5650)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative;
float4 _fcolor5652 = {0, 0, 0, 0};
float4 _diffuseColor5653 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5652 = _diffuseColor5653);
float4 _rrpW_Color5654 = _Out_Color;
float _rrpW_Code5655 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5656 = floor((_rrpW_Code5655 + 0.5));
if ((((_rrpW_Round5656 >= 1.0) && (_rrpW_Round5656 <= 64.0)) && (abs((_rrpW_Code5655 - _rrpW_Round5656)) < 0.001)))
{
float _rrpW_Packed5657 = (_rrpW_Round5656 - 1.0);
float _rrpW_Mask5658 = mod_emu(_rrpW_Packed5657, 8.0);
float _rrpW_Valid5659 = floor((_rrpW_Packed5657 * 0.125));
bool _rrpW_Subset5660 = (((mod_emu(_rrpW_Mask5658, 2.0) <= mod_emu(_rrpW_Valid5659, 2.0)) && (mod_emu(floor((_rrpW_Mask5658 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5659 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5658 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5659 * 0.25)), 2.0)));
float3 _rrpR_N5661 = cross(ddx(_rrpR_World.xyz), ddy(_rrpR_World.xyz));
float _rrpR_NS5662 = max(max(abs(_rrpR_N5661.x), abs(_rrpR_N5661.y)), abs(_rrpR_N5661.z));
float _rrpW_Coverage5663 = clamp((_fcolor5652.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5660 && (_rrpW_Mask5658 > 0.0)) && (_rrpR_World.w > 1e-12)) && (_rrpR_NS5662 > 9.9999997e-21)) && (_rrpW_Coverage5663 > 0.0)))
{
if ((_rrpR_NS5662 > 9.9999997e-21))
{
(_rrpR_N5661 /= _rrpR_NS5662);
(_rrpR_N5661 /= sqrt(dot(_rrpR_N5661, _rrpR_N5661)));
if ((!gl_FrontFacing))
{
(_rrpR_N5661 = (-_rrpR_N5661));
}
}
float3 _rrpW_D5664 = {0.0, 0.0, 0.0};
float _rrpH_Mask5665 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5666 = (((_rrpH_Mask5665 >= 0.0) && (_rrpH_Mask5665 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5665)) < 0.001));
if ((mod_emu(_rrpW_Mask5658, 2.0) > 0.0))
{
if ((_rrpR_NS5662 > 9.9999997e-21))
{
float _rrpW_Radius5667 = _MaterialEmissive.x;
if (((_rrpW_Radius5667 > 9.9999997e-05) && (_rrpW_Radius5667 <= 4096.0)))
{
float3 _rrpR_Light5668 = (_DirLightDirection - _rrpR_CameraOrigin);
float3 _rrpW_To5669 = (_rrpR_Light5668 - _rrpR_World.xyz);
float _rrpW_D25670 = dot(_rrpW_To5669, _rrpW_To5669);
float _rrpW_R25671 = (_rrpW_Radius5667 * _rrpW_Radius5667);
if (((_rrpW_D25670 > 9.9999999e-09) && (_rrpW_D25670 < _rrpW_R25671)))
{
float _rrpW_Att5672 = (1.0 - (_rrpW_D25670 / _rrpW_R25671));
(_rrpW_Att5672 *= _rrpW_Att5672);
float _rrpH_Weight5673 = {0.0};
if (_rrpH_MaskOK5666)
{
(_rrpH_Weight5673 = 1.0);
if ((mod_emu(_rrpH_Mask5665, 2.0) > 0.0))
{
(_rrpH_Weight5673 = 0.0);
float _rrpH_Inner5674 = _rrpH_Cone.x;
float _rrpH_Outer5675 = _rrpH_Spot1.w;
float3 _rrpH_Axis5676 = _rrpH_Spot1.xyz;
float _rrpH_Scale5677 = max(max(abs(_rrpH_Axis5676.x), abs(_rrpH_Axis5676.y)), abs(_rrpH_Axis5676.z));
if ((((((_rrpH_Scale5677 > 1e-12) && (_rrpH_Scale5677 <= 999999995904.0)) && (_rrpH_Outer5675 >= -1.0)) && (_rrpH_Inner5674 <= 1.0)) && ((_rrpH_Inner5674 - _rrpH_Outer5675) >= 9.9999997e-05)))
{
(_rrpH_Axis5676 /= _rrpH_Scale5677);
(_rrpH_Axis5676 /= sqrt(dot(_rrpH_Axis5676, _rrpH_Axis5676)));
float _rrpH_Cos5678 = dot(((-_rrpW_To5669) / sqrt(_rrpW_D25670)), _rrpH_Axis5676);
float _rrpH_T5679 = clamp(((_rrpH_Cos5678 - _rrpH_Outer5675) / (_rrpH_Inner5674 - _rrpH_Outer5675)), 0.0, 1.0);
(_rrpH_Weight5673 = ((_rrpH_T5679 * _rrpH_T5679) * (3.0 - (2.0 * _rrpH_T5679))));
}
}
}
(_rrpW_Att5672 *= _rrpH_Weight5673);
(_rrpW_D5664 += ((max(dot(_rrpR_N5661, (_rrpW_To5669 / sqrt(_rrpW_D25670))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5672));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5658 * 0.5)), 2.0) > 0.0))
{
if ((_rrpR_NS5662 > 9.9999997e-21))
{
float _rrpW_Radius5680 = _MaterialEmissive.y;
if (((_rrpW_Radius5680 > 9.9999997e-05) && (_rrpW_Radius5680 <= 4096.0)))
{
float3 _rrpR_Light5681 = (_DirLight2Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5682 = (_rrpR_Light5681 - _rrpR_World.xyz);
float _rrpW_D25683 = dot(_rrpW_To5682, _rrpW_To5682);
float _rrpW_R25684 = (_rrpW_Radius5680 * _rrpW_Radius5680);
if (((_rrpW_D25683 > 9.9999999e-09) && (_rrpW_D25683 < _rrpW_R25684)))
{
float _rrpW_Att5685 = (1.0 - (_rrpW_D25683 / _rrpW_R25684));
(_rrpW_Att5685 *= _rrpW_Att5685);
float _rrpH_Weight5686 = {0.0};
if (_rrpH_MaskOK5666)
{
(_rrpH_Weight5686 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5665 * 0.5)), 2.0) > 0.0))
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
(_rrpW_D5664 += ((max(dot(_rrpR_N5661, (_rrpW_To5682 / sqrt(_rrpW_D25683))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5685));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5658 * 0.25)), 2.0) > 0.0))
{
if ((_rrpR_NS5662 > 9.9999997e-21))
{
float _rrpW_Radius5693 = _MaterialEmissive.z;
if (((_rrpW_Radius5693 > 9.9999997e-05) && (_rrpW_Radius5693 <= 4096.0)))
{
float3 _rrpR_Light5694 = (_DirLight3Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5695 = (_rrpR_Light5694 - _rrpR_World.xyz);
float _rrpW_D25696 = dot(_rrpW_To5695, _rrpW_To5695);
float _rrpW_R25697 = (_rrpW_Radius5693 * _rrpW_Radius5693);
if (((_rrpW_D25696 > 9.9999999e-09) && (_rrpW_D25696 < _rrpW_R25697)))
{
float _rrpW_Att5698 = (1.0 - (_rrpW_D25696 / _rrpW_R25697));
(_rrpW_Att5698 *= _rrpW_Att5698);
float _rrpH_Weight5699 = {0.0};
if (_rrpH_MaskOK5666)
{
(_rrpH_Weight5699 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5665 * 0.25)), 2.0) > 0.0))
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
(_rrpW_D5664 += ((max(dot(_rrpR_N5661, (_rrpW_To5695 / sqrt(_rrpW_D25696))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5698));
}
}
}
}
(_rrpW_D5664 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5664 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5654.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5664)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5663)), 0.0, 1.0));
}
}
}
(_fcolor5652 *= _rrpW_Color5654);
(gl_Color[0] = _fcolor5652);
return generateOutput();
}

