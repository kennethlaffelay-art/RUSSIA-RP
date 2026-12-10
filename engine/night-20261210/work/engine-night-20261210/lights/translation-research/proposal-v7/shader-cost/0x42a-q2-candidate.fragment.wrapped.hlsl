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


float4 f_rrDiffuse(const uint _s, in float2 _uv, in float _b)
{
float4 _c5634 = gl_texture2D(_s, _uv, _b);
float4 _l5635 = gl_texture2D(_s, _uv, (_b + 1.0));
float _a5636 = (1.0 - smoothstep(0.025, 0.18000001, abs((_l5635.w - _c5634.w))));
(_c5634.xyz = clamp((_c5634.xyz + ((clamp((_c5634.xyz - _l5635.xyz), -0.1, 0.1) * _a5636) * 0.25999999)), 0.0, 1.0));
return _c5634;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5654 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5654 / (1.0 + (1.6 * _h5654)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative;_Out_FogAmt=input.fog;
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
float3 _rrpR_N5665 = cross(ddx(_rrpR_World.xyz), ddy(_rrpR_World.xyz));
float _rrpR_NS5666 = max(max(abs(_rrpR_N5665.x), abs(_rrpR_N5665.y)), abs(_rrpR_N5665.z));
float _rrpW_Coverage5667 = clamp((_fcolor5656.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5664 && (_rrpW_Mask5662 > 0.0)) && (_rrpR_World.w > 1e-12)) && (_rrpR_NS5666 > 9.9999997e-21)) && (_rrpW_Coverage5667 > 0.0)))
{
if ((_rrpR_NS5666 > 9.9999997e-21))
{
(_rrpR_N5665 /= _rrpR_NS5666);
(_rrpR_N5665 /= sqrt(dot(_rrpR_N5665, _rrpR_N5665)));
if ((!gl_FrontFacing))
{
(_rrpR_N5665 = (-_rrpR_N5665));
}
}
float3 _rrpW_D5668 = {0.0, 0.0, 0.0};
float _rrpH_Mask5669 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5670 = (((_rrpH_Mask5669 >= 0.0) && (_rrpH_Mask5669 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5669)) < 0.001));
if ((mod_emu(_rrpW_Mask5662, 2.0) > 0.0))
{
if ((_rrpR_NS5666 > 9.9999997e-21))
{
float _rrpW_Radius5671 = _MaterialEmissive.x;
if (((_rrpW_Radius5671 > 9.9999997e-05) && (_rrpW_Radius5671 <= 4096.0)))
{
float3 _rrpR_Light5672 = (_DirLightDirection - _rrpR_CameraOrigin);
float3 _rrpW_To5673 = (_rrpR_Light5672 - _rrpR_World.xyz);
float _rrpW_D25674 = dot(_rrpW_To5673, _rrpW_To5673);
float _rrpW_R25675 = (_rrpW_Radius5671 * _rrpW_Radius5671);
if (((_rrpW_D25674 > 9.9999999e-09) && (_rrpW_D25674 < _rrpW_R25675)))
{
float _rrpW_Att5676 = (1.0 - (_rrpW_D25674 / _rrpW_R25675));
(_rrpW_Att5676 *= _rrpW_Att5676);
float _rrpH_Weight5677 = {0.0};
if (_rrpH_MaskOK5670)
{
(_rrpH_Weight5677 = 1.0);
if ((mod_emu(_rrpH_Mask5669, 2.0) > 0.0))
{
(_rrpH_Weight5677 = 0.0);
float _rrpH_Inner5678 = _rrpH_Cone.x;
float _rrpH_Outer5679 = _rrpH_Spot1.w;
float3 _rrpH_Axis5680 = _rrpH_Spot1.xyz;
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
(_rrpW_D5668 += ((max(dot(_rrpR_N5665, (_rrpW_To5673 / sqrt(_rrpW_D25674))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5676));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5662 * 0.5)), 2.0) > 0.0))
{
if ((_rrpR_NS5666 > 9.9999997e-21))
{
float _rrpW_Radius5684 = _MaterialEmissive.y;
if (((_rrpW_Radius5684 > 9.9999997e-05) && (_rrpW_Radius5684 <= 4096.0)))
{
float3 _rrpR_Light5685 = (_DirLight2Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5686 = (_rrpR_Light5685 - _rrpR_World.xyz);
float _rrpW_D25687 = dot(_rrpW_To5686, _rrpW_To5686);
float _rrpW_R25688 = (_rrpW_Radius5684 * _rrpW_Radius5684);
if (((_rrpW_D25687 > 9.9999999e-09) && (_rrpW_D25687 < _rrpW_R25688)))
{
float _rrpW_Att5689 = (1.0 - (_rrpW_D25687 / _rrpW_R25688));
(_rrpW_Att5689 *= _rrpW_Att5689);
float _rrpH_Weight5690 = {0.0};
if (_rrpH_MaskOK5670)
{
(_rrpH_Weight5690 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5669 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5690 = 0.0);
float _rrpH_Inner5691 = _rrpH_Cone.y;
float _rrpH_Outer5692 = _rrpH_Spot2.w;
float3 _rrpH_Axis5693 = _rrpH_Spot2.xyz;
float _rrpH_Scale5694 = max(max(abs(_rrpH_Axis5693.x), abs(_rrpH_Axis5693.y)), abs(_rrpH_Axis5693.z));
if ((((((_rrpH_Scale5694 > 1e-12) && (_rrpH_Scale5694 <= 999999995904.0)) && (_rrpH_Outer5692 >= -1.0)) && (_rrpH_Inner5691 <= 1.0)) && ((_rrpH_Inner5691 - _rrpH_Outer5692) >= 9.9999997e-05)))
{
(_rrpH_Axis5693 /= _rrpH_Scale5694);
(_rrpH_Axis5693 /= sqrt(dot(_rrpH_Axis5693, _rrpH_Axis5693)));
float _rrpH_Cos5695 = dot(((-_rrpW_To5686) / sqrt(_rrpW_D25687)), _rrpH_Axis5693);
float _rrpH_T5696 = clamp(((_rrpH_Cos5695 - _rrpH_Outer5692) / (_rrpH_Inner5691 - _rrpH_Outer5692)), 0.0, 1.0);
(_rrpH_Weight5690 = ((_rrpH_T5696 * _rrpH_T5696) * (3.0 - (2.0 * _rrpH_T5696))));
}
}
}
(_rrpW_Att5689 *= _rrpH_Weight5690);
(_rrpW_D5668 += ((max(dot(_rrpR_N5665, (_rrpW_To5686 / sqrt(_rrpW_D25687))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5689));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5662 * 0.25)), 2.0) > 0.0))
{
if ((_rrpR_NS5666 > 9.9999997e-21))
{
float _rrpW_Radius5697 = _MaterialEmissive.z;
if (((_rrpW_Radius5697 > 9.9999997e-05) && (_rrpW_Radius5697 <= 4096.0)))
{
float3 _rrpR_Light5698 = (_DirLight3Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5699 = (_rrpR_Light5698 - _rrpR_World.xyz);
float _rrpW_D25700 = dot(_rrpW_To5699, _rrpW_To5699);
float _rrpW_R25701 = (_rrpW_Radius5697 * _rrpW_Radius5697);
if (((_rrpW_D25700 > 9.9999999e-09) && (_rrpW_D25700 < _rrpW_R25701)))
{
float _rrpW_Att5702 = (1.0 - (_rrpW_D25700 / _rrpW_R25701));
(_rrpW_Att5702 *= _rrpW_Att5702);
float _rrpH_Weight5703 = {0.0};
if (_rrpH_MaskOK5670)
{
(_rrpH_Weight5703 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5669 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5703 = 0.0);
float _rrpH_Inner5704 = _rrpH_Cone.z;
float _rrpH_Outer5705 = _rrpH_Spot3.w;
float3 _rrpH_Axis5706 = _rrpH_Spot3.xyz;
float _rrpH_Scale5707 = max(max(abs(_rrpH_Axis5706.x), abs(_rrpH_Axis5706.y)), abs(_rrpH_Axis5706.z));
if ((((((_rrpH_Scale5707 > 1e-12) && (_rrpH_Scale5707 <= 999999995904.0)) && (_rrpH_Outer5705 >= -1.0)) && (_rrpH_Inner5704 <= 1.0)) && ((_rrpH_Inner5704 - _rrpH_Outer5705) >= 9.9999997e-05)))
{
(_rrpH_Axis5706 /= _rrpH_Scale5707);
(_rrpH_Axis5706 /= sqrt(dot(_rrpH_Axis5706, _rrpH_Axis5706)));
float _rrpH_Cos5708 = dot(((-_rrpW_To5699) / sqrt(_rrpW_D25700)), _rrpH_Axis5706);
float _rrpH_T5709 = clamp(((_rrpH_Cos5708 - _rrpH_Outer5705) / (_rrpH_Inner5704 - _rrpH_Outer5705)), 0.0, 1.0);
(_rrpH_Weight5703 = ((_rrpH_T5709 * _rrpH_T5709) * (3.0 - (2.0 * _rrpH_T5709))));
}
}
}
(_rrpW_Att5702 *= _rrpH_Weight5703);
(_rrpW_D5668 += ((max(dot(_rrpR_N5665, (_rrpW_To5699 / sqrt(_rrpW_D25700))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5702));
}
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
return generateOutput();
}

