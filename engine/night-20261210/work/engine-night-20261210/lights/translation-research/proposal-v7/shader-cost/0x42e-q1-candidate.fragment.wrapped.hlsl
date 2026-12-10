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
float4 _c5635 = gl_texture2D(_s, _uv, _b);
return _c5635;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5653 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5653 / (1.0 + (1.6 * _h5653)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative;_Out_FogAmt=input.fog;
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
float3 _rrpR_N5664 = cross(ddx(_rrpR_World.xyz), ddy(_rrpR_World.xyz));
float _rrpR_NS5665 = max(max(abs(_rrpR_N5664.x), abs(_rrpR_N5664.y)), abs(_rrpR_N5664.z));
float _rrpW_Coverage5666 = clamp(((_fcolor5655.w * _Out_Color.w) * _AlphaModulate), 0.0, 1.0);
if (((((_rrpW_Subset5663 && (_rrpW_Mask5661 > 0.0)) && (_rrpR_World.w > 1e-12)) && (_rrpR_NS5665 > 9.9999997e-21)) && (_rrpW_Coverage5666 > 0.0)))
{
if ((_rrpR_NS5665 > 9.9999997e-21))
{
(_rrpR_N5664 /= _rrpR_NS5665);
(_rrpR_N5664 /= sqrt(dot(_rrpR_N5664, _rrpR_N5664)));
if ((!gl_FrontFacing))
{
(_rrpR_N5664 = (-_rrpR_N5664));
}
}
float3 _rrpW_D5667 = {0.0, 0.0, 0.0};
float _rrpH_Mask5668 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5669 = (((_rrpH_Mask5668 >= 0.0) && (_rrpH_Mask5668 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5668)) < 0.001));
if ((mod_emu(_rrpW_Mask5661, 2.0) > 0.0))
{
if ((_rrpR_NS5665 > 9.9999997e-21))
{
float _rrpW_Radius5670 = _MaterialEmissive.x;
if (((_rrpW_Radius5670 > 9.9999997e-05) && (_rrpW_Radius5670 <= 4096.0)))
{
float3 _rrpR_Light5671 = (_DirLightDirection - _rrpR_CameraOrigin);
float3 _rrpW_To5672 = (_rrpR_Light5671 - _rrpR_World.xyz);
float _rrpW_D25673 = dot(_rrpW_To5672, _rrpW_To5672);
float _rrpW_R25674 = (_rrpW_Radius5670 * _rrpW_Radius5670);
if (((_rrpW_D25673 > 9.9999999e-09) && (_rrpW_D25673 < _rrpW_R25674)))
{
float _rrpW_Att5675 = (1.0 - (_rrpW_D25673 / _rrpW_R25674));
(_rrpW_Att5675 *= _rrpW_Att5675);
float _rrpH_Weight5676 = {0.0};
if (_rrpH_MaskOK5669)
{
(_rrpH_Weight5676 = 1.0);
if ((mod_emu(_rrpH_Mask5668, 2.0) > 0.0))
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
(_rrpW_D5667 += ((max(dot(_rrpR_N5664, (_rrpW_To5672 / sqrt(_rrpW_D25673))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5675));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5661 * 0.5)), 2.0) > 0.0))
{
if ((_rrpR_NS5665 > 9.9999997e-21))
{
float _rrpW_Radius5683 = _MaterialEmissive.y;
if (((_rrpW_Radius5683 > 9.9999997e-05) && (_rrpW_Radius5683 <= 4096.0)))
{
float3 _rrpR_Light5684 = (_DirLight2Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5685 = (_rrpR_Light5684 - _rrpR_World.xyz);
float _rrpW_D25686 = dot(_rrpW_To5685, _rrpW_To5685);
float _rrpW_R25687 = (_rrpW_Radius5683 * _rrpW_Radius5683);
if (((_rrpW_D25686 > 9.9999999e-09) && (_rrpW_D25686 < _rrpW_R25687)))
{
float _rrpW_Att5688 = (1.0 - (_rrpW_D25686 / _rrpW_R25687));
(_rrpW_Att5688 *= _rrpW_Att5688);
float _rrpH_Weight5689 = {0.0};
if (_rrpH_MaskOK5669)
{
(_rrpH_Weight5689 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5668 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5689 = 0.0);
float _rrpH_Inner5690 = _rrpH_Cone.y;
float _rrpH_Outer5691 = _rrpH_Spot2.w;
float3 _rrpH_Axis5692 = _rrpH_Spot2.xyz;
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
(_rrpW_D5667 += ((max(dot(_rrpR_N5664, (_rrpW_To5685 / sqrt(_rrpW_D25686))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5688));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5661 * 0.25)), 2.0) > 0.0))
{
if ((_rrpR_NS5665 > 9.9999997e-21))
{
float _rrpW_Radius5696 = _MaterialEmissive.z;
if (((_rrpW_Radius5696 > 9.9999997e-05) && (_rrpW_Radius5696 <= 4096.0)))
{
float3 _rrpR_Light5697 = (_DirLight3Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5698 = (_rrpR_Light5697 - _rrpR_World.xyz);
float _rrpW_D25699 = dot(_rrpW_To5698, _rrpW_To5698);
float _rrpW_R25700 = (_rrpW_Radius5696 * _rrpW_Radius5696);
if (((_rrpW_D25699 > 9.9999999e-09) && (_rrpW_D25699 < _rrpW_R25700)))
{
float _rrpW_Att5701 = (1.0 - (_rrpW_D25699 / _rrpW_R25700));
(_rrpW_Att5701 *= _rrpW_Att5701);
float _rrpH_Weight5702 = {0.0};
if (_rrpH_MaskOK5669)
{
(_rrpH_Weight5702 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5668 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5702 = 0.0);
float _rrpH_Inner5703 = _rrpH_Cone.z;
float _rrpH_Outer5704 = _rrpH_Spot3.w;
float3 _rrpH_Axis5705 = _rrpH_Spot3.xyz;
float _rrpH_Scale5706 = max(max(abs(_rrpH_Axis5705.x), abs(_rrpH_Axis5705.y)), abs(_rrpH_Axis5705.z));
if ((((((_rrpH_Scale5706 > 1e-12) && (_rrpH_Scale5706 <= 999999995904.0)) && (_rrpH_Outer5704 >= -1.0)) && (_rrpH_Inner5703 <= 1.0)) && ((_rrpH_Inner5703 - _rrpH_Outer5704) >= 9.9999997e-05)))
{
(_rrpH_Axis5705 /= _rrpH_Scale5706);
(_rrpH_Axis5705 /= sqrt(dot(_rrpH_Axis5705, _rrpH_Axis5705)));
float _rrpH_Cos5707 = dot(((-_rrpW_To5698) / sqrt(_rrpW_D25699)), _rrpH_Axis5705);
float _rrpH_T5708 = clamp(((_rrpH_Cos5707 - _rrpH_Outer5704) / (_rrpH_Inner5703 - _rrpH_Outer5704)), 0.0, 1.0);
(_rrpH_Weight5702 = ((_rrpH_T5708 * _rrpH_T5708) * (3.0 - (2.0 * _rrpH_T5708))));
}
}
}
(_rrpW_Att5701 *= _rrpH_Weight5702);
(_rrpW_D5667 += ((max(dot(_rrpR_N5664, (_rrpW_To5698 / sqrt(_rrpW_D25699))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5701));
}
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
(gl_Color[0].w *= _AlphaModulate);
return generateOutput();
}

