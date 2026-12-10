// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float3 _FogColor : register(c0);
uniform float _AlphaModulate : register(c1);
uniform float3 _rrpR_CameraOrigin : register(c2);
uniform float4 _MaterialEmissive : register(c3);
uniform float4 _MaterialDiffuse : register(c4);
uniform float3 _DirLightDirection : register(c5);
uniform float3 _DirLightDiffuseColor : register(c6);
uniform float3 _DirLight2Direction : register(c7);
uniform float3 _DirLight2DiffuseColor : register(c8);
uniform float3 _DirLight3Direction : register(c9);
uniform float3 _DirLight3DiffuseColor : register(c10);
uniform float4 _rrpH_Spot1 : register(c11);
uniform float4 _rrpH_Spot2 : register(c12);
uniform float4 _rrpH_Spot3 : register(c13);
uniform float4 _rrpH_Cone : register(c14);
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


float4 f_rrDiffuse(const uint _s, in float2 _uv, in float _b)
{
float4 _c5635 = gl_texture2D(_s, _uv, _b);
return _c5635;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5654 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5654 / (1.0 + (1.6 * _h5654)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative.xyz;_Out_FogAmt=input.fog;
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
float3 _rrpR_N5667 = cross(ddx(_rrpR_World), ddy(_rrpR_World));
float _rrpR_NS5668 = max(max(abs(_rrpR_N5667.x), abs(_rrpR_N5667.y)), abs(_rrpR_N5667.z));
float _rrpW_Coverage5669 = clamp(((_fcolor5656.w * _Out_Color.w) * _AlphaModulate), 0.0, 1.0);
if (((((_rrpW_Subset5664 && (_rrpW_Mask5662 > 0.0)) && (_rrpW_World.w > 1e-12)) && ((_rrpW_NS5666 > 9.9999997e-21) || (_rrpR_NS5668 > 9.9999997e-21))) && (_rrpW_Coverage5669 > 0.0)))
{
if ((_rrpW_NS5666 > 9.9999997e-21))
{
(_rrpW_N5665 /= _rrpW_NS5666);
(_rrpW_N5665 *= rsqrt(dot(_rrpW_N5665, _rrpW_N5665)));
if ((!gl_FrontFacing))
{
(_rrpW_N5665 = (-_rrpW_N5665));
}
}
if ((_rrpR_NS5668 > 9.9999997e-21))
{
(_rrpR_N5667 /= _rrpR_NS5668);
(_rrpR_N5667 /= sqrt(dot(_rrpR_N5667, _rrpR_N5667)));
if ((!gl_FrontFacing))
{
(_rrpR_N5667 = (-_rrpR_N5667));
}
}
float3 _rrpW_D5670 = {0.0, 0.0, 0.0};
float _rrpH_Mask5671 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5672 = (((_rrpH_Mask5671 >= 0.0) && (_rrpH_Mask5671 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5671)) < 0.001));
if ((mod_emu(_rrpW_Mask5662, 2.0) > 0.0))
{
bool _rrpR_Spot5673 = (_rrpH_MaskOK5672 && (mod_emu(_rrpH_Mask5671, 2.0) > 0.0));
if (((_rrpR_Spot5673 && (_rrpR_NS5668 > 9.9999997e-21)) || ((!_rrpR_Spot5673) && (_rrpW_NS5666 > 9.9999997e-21))))
{
float _rrpW_Radius5674 = _MaterialEmissive.x;
if (((_rrpW_Radius5674 > 9.9999997e-05) && (_rrpW_Radius5674 <= 4096.0)))
{
float3 _rrpW_To5675 = (_DirLightDirection - _rrpW_World.xyz);
if (_rrpR_Spot5673)
{
float3 _rrpR_Light5676 = (_DirLightDirection - _rrpR_CameraOrigin);
(_rrpW_To5675 = (_rrpR_Light5676 - _rrpR_World));
}
float _rrpW_D25677 = dot(_rrpW_To5675, _rrpW_To5675);
float _rrpW_R25678 = (_rrpW_Radius5674 * _rrpW_Radius5674);
if (((_rrpW_D25677 > 9.9999999e-09) && (_rrpW_D25677 < _rrpW_R25678)))
{
float _rrpW_Att5679 = (1.0 - (_rrpW_D25677 / _rrpW_R25678));
(_rrpW_Att5679 *= _rrpW_Att5679);
float _rrpH_Weight5680 = {0.0};
if (_rrpH_MaskOK5672)
{
(_rrpH_Weight5680 = 1.0);
if ((mod_emu(_rrpH_Mask5671, 2.0) > 0.0))
{
(_rrpH_Weight5680 = 0.0);
float _rrpH_Inner5681 = _rrpH_Cone.x;
float _rrpH_Outer5682 = _rrpH_Spot1.w;
float3 _rrpH_Axis5683 = _rrpH_Spot1.xyz;
float _rrpH_Scale5684 = max(max(abs(_rrpH_Axis5683.x), abs(_rrpH_Axis5683.y)), abs(_rrpH_Axis5683.z));
if ((((((_rrpH_Scale5684 > 1e-12) && (_rrpH_Scale5684 <= 999999995904.0)) && (_rrpH_Outer5682 >= -1.0)) && (_rrpH_Inner5681 <= 1.0)) && ((_rrpH_Inner5681 - _rrpH_Outer5682) >= 9.9999997e-05)))
{
(_rrpH_Axis5683 /= _rrpH_Scale5684);
(_rrpH_Axis5683 /= sqrt(dot(_rrpH_Axis5683, _rrpH_Axis5683)));
float _rrpH_Cos5685 = dot(((-_rrpW_To5675) / sqrt(_rrpW_D25677)), _rrpH_Axis5683);
float _rrpH_T5686 = clamp(((_rrpH_Cos5685 - _rrpH_Outer5682) / (_rrpH_Inner5681 - _rrpH_Outer5682)), 0.0, 1.0);
(_rrpH_Weight5680 = ((_rrpH_T5686 * _rrpH_T5686) * (3.0 - (2.0 * _rrpH_T5686))));
}
}
}
(_rrpW_Att5679 *= _rrpH_Weight5680);
if (_rrpR_Spot5673)
{
(_rrpW_D5670 += ((max(dot(_rrpR_N5667, (_rrpW_To5675 / sqrt(_rrpW_D25677))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5679));
}
else
{
(_rrpW_D5670 += ((max(dot(_rrpW_N5665, (_rrpW_To5675 * rsqrt(_rrpW_D25677))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5679));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5662 * 0.5)), 2.0) > 0.0))
{
bool _rrpR_Spot5687 = (_rrpH_MaskOK5672 && (mod_emu(floor((_rrpH_Mask5671 * 0.5)), 2.0) > 0.0));
if (((_rrpR_Spot5687 && (_rrpR_NS5668 > 9.9999997e-21)) || ((!_rrpR_Spot5687) && (_rrpW_NS5666 > 9.9999997e-21))))
{
float _rrpW_Radius5688 = _MaterialEmissive.y;
if (((_rrpW_Radius5688 > 9.9999997e-05) && (_rrpW_Radius5688 <= 4096.0)))
{
float3 _rrpW_To5689 = (_DirLight2Direction - _rrpW_World.xyz);
if (_rrpR_Spot5687)
{
float3 _rrpR_Light5690 = (_DirLight2Direction - _rrpR_CameraOrigin);
(_rrpW_To5689 = (_rrpR_Light5690 - _rrpR_World));
}
float _rrpW_D25691 = dot(_rrpW_To5689, _rrpW_To5689);
float _rrpW_R25692 = (_rrpW_Radius5688 * _rrpW_Radius5688);
if (((_rrpW_D25691 > 9.9999999e-09) && (_rrpW_D25691 < _rrpW_R25692)))
{
float _rrpW_Att5693 = (1.0 - (_rrpW_D25691 / _rrpW_R25692));
(_rrpW_Att5693 *= _rrpW_Att5693);
float _rrpH_Weight5694 = {0.0};
if (_rrpH_MaskOK5672)
{
(_rrpH_Weight5694 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5671 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5694 = 0.0);
float _rrpH_Inner5695 = _rrpH_Cone.y;
float _rrpH_Outer5696 = _rrpH_Spot2.w;
float3 _rrpH_Axis5697 = _rrpH_Spot2.xyz;
float _rrpH_Scale5698 = max(max(abs(_rrpH_Axis5697.x), abs(_rrpH_Axis5697.y)), abs(_rrpH_Axis5697.z));
if ((((((_rrpH_Scale5698 > 1e-12) && (_rrpH_Scale5698 <= 999999995904.0)) && (_rrpH_Outer5696 >= -1.0)) && (_rrpH_Inner5695 <= 1.0)) && ((_rrpH_Inner5695 - _rrpH_Outer5696) >= 9.9999997e-05)))
{
(_rrpH_Axis5697 /= _rrpH_Scale5698);
(_rrpH_Axis5697 /= sqrt(dot(_rrpH_Axis5697, _rrpH_Axis5697)));
float _rrpH_Cos5699 = dot(((-_rrpW_To5689) / sqrt(_rrpW_D25691)), _rrpH_Axis5697);
float _rrpH_T5700 = clamp(((_rrpH_Cos5699 - _rrpH_Outer5696) / (_rrpH_Inner5695 - _rrpH_Outer5696)), 0.0, 1.0);
(_rrpH_Weight5694 = ((_rrpH_T5700 * _rrpH_T5700) * (3.0 - (2.0 * _rrpH_T5700))));
}
}
}
(_rrpW_Att5693 *= _rrpH_Weight5694);
if (_rrpR_Spot5687)
{
(_rrpW_D5670 += ((max(dot(_rrpR_N5667, (_rrpW_To5689 / sqrt(_rrpW_D25691))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5693));
}
else
{
(_rrpW_D5670 += ((max(dot(_rrpW_N5665, (_rrpW_To5689 * rsqrt(_rrpW_D25691))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5693));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5662 * 0.25)), 2.0) > 0.0))
{
bool _rrpR_Spot5701 = (_rrpH_MaskOK5672 && (mod_emu(floor((_rrpH_Mask5671 * 0.25)), 2.0) > 0.0));
if (((_rrpR_Spot5701 && (_rrpR_NS5668 > 9.9999997e-21)) || ((!_rrpR_Spot5701) && (_rrpW_NS5666 > 9.9999997e-21))))
{
float _rrpW_Radius5702 = _MaterialEmissive.z;
if (((_rrpW_Radius5702 > 9.9999997e-05) && (_rrpW_Radius5702 <= 4096.0)))
{
float3 _rrpW_To5703 = (_DirLight3Direction - _rrpW_World.xyz);
if (_rrpR_Spot5701)
{
float3 _rrpR_Light5704 = (_DirLight3Direction - _rrpR_CameraOrigin);
(_rrpW_To5703 = (_rrpR_Light5704 - _rrpR_World));
}
float _rrpW_D25705 = dot(_rrpW_To5703, _rrpW_To5703);
float _rrpW_R25706 = (_rrpW_Radius5702 * _rrpW_Radius5702);
if (((_rrpW_D25705 > 9.9999999e-09) && (_rrpW_D25705 < _rrpW_R25706)))
{
float _rrpW_Att5707 = (1.0 - (_rrpW_D25705 / _rrpW_R25706));
(_rrpW_Att5707 *= _rrpW_Att5707);
float _rrpH_Weight5708 = {0.0};
if (_rrpH_MaskOK5672)
{
(_rrpH_Weight5708 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5671 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5708 = 0.0);
float _rrpH_Inner5709 = _rrpH_Cone.z;
float _rrpH_Outer5710 = _rrpH_Spot3.w;
float3 _rrpH_Axis5711 = _rrpH_Spot3.xyz;
float _rrpH_Scale5712 = max(max(abs(_rrpH_Axis5711.x), abs(_rrpH_Axis5711.y)), abs(_rrpH_Axis5711.z));
if ((((((_rrpH_Scale5712 > 1e-12) && (_rrpH_Scale5712 <= 999999995904.0)) && (_rrpH_Outer5710 >= -1.0)) && (_rrpH_Inner5709 <= 1.0)) && ((_rrpH_Inner5709 - _rrpH_Outer5710) >= 9.9999997e-05)))
{
(_rrpH_Axis5711 /= _rrpH_Scale5712);
(_rrpH_Axis5711 /= sqrt(dot(_rrpH_Axis5711, _rrpH_Axis5711)));
float _rrpH_Cos5713 = dot(((-_rrpW_To5703) / sqrt(_rrpW_D25705)), _rrpH_Axis5711);
float _rrpH_T5714 = clamp(((_rrpH_Cos5713 - _rrpH_Outer5710) / (_rrpH_Inner5709 - _rrpH_Outer5710)), 0.0, 1.0);
(_rrpH_Weight5708 = ((_rrpH_T5714 * _rrpH_T5714) * (3.0 - (2.0 * _rrpH_T5714))));
}
}
}
(_rrpW_Att5707 *= _rrpH_Weight5708);
if (_rrpR_Spot5701)
{
(_rrpW_D5670 += ((max(dot(_rrpR_N5667, (_rrpW_To5703 / sqrt(_rrpW_D25705))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5707));
}
else
{
(_rrpW_D5670 += ((max(dot(_rrpW_N5665, (_rrpW_To5703 * rsqrt(_rrpW_D25705))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5707));
}
}
}
}
}
(_rrpW_D5670 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5670 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5658.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5670)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5669)), 0.0, 1.0));
}
}
}
(_fcolor5656 *= _rrpW_Color5658);
(_fcolor5656.xyz = lerp(_fcolor5656.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5656);
(gl_Color[0].w *= _AlphaModulate);
return generateOutput();
}

