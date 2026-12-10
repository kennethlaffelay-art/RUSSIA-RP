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


float3 f_rrpW_Curve(in float3 _c)
{
return clamp(_c, 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative.xyz;_Out_FogAmt=input.fog;
float4 _fcolor5650 = {0, 0, 0, 0};
float4 _diffuseColor5651 = gl_texture2D(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5650 = _diffuseColor5651);
float4 _rrpW_Color5652 = _Out_Color;
float _rrpW_Code5653 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5654 = floor((_rrpW_Code5653 + 0.5));
if ((((_rrpW_Round5654 >= 1.0) && (_rrpW_Round5654 <= 64.0)) && (abs((_rrpW_Code5653 - _rrpW_Round5654)) < 0.001)))
{
float _rrpW_Packed5655 = (_rrpW_Round5654 - 1.0);
float _rrpW_Mask5656 = mod_emu(_rrpW_Packed5655, 8.0);
float _rrpW_Valid5657 = floor((_rrpW_Packed5655 * 0.125));
bool _rrpW_Subset5658 = (((mod_emu(_rrpW_Mask5656, 2.0) <= mod_emu(_rrpW_Valid5657, 2.0)) && (mod_emu(floor((_rrpW_Mask5656 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5657 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5656 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5657 * 0.25)), 2.0)));
float3 _rrpW_N5659 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5660 = max(max(abs(_rrpW_N5659.x), abs(_rrpW_N5659.y)), abs(_rrpW_N5659.z));
float3 _rrpR_N5661 = cross(ddx(_rrpR_World), ddy(_rrpR_World));
float _rrpR_NS5662 = max(max(abs(_rrpR_N5661.x), abs(_rrpR_N5661.y)), abs(_rrpR_N5661.z));
float _rrpW_Coverage5663 = clamp(((_fcolor5650.w * _Out_Color.w) * _AlphaModulate), 0.0, 1.0);
if (((((_rrpW_Subset5658 && (_rrpW_Mask5656 > 0.0)) && (_rrpW_World.w > 1e-12)) && ((_rrpW_NS5660 > 9.9999997e-21) || (_rrpR_NS5662 > 9.9999997e-21))) && (_rrpW_Coverage5663 > 0.0)))
{
if ((_rrpW_NS5660 > 9.9999997e-21))
{
(_rrpW_N5659 /= _rrpW_NS5660);
(_rrpW_N5659 *= rsqrt(dot(_rrpW_N5659, _rrpW_N5659)));
if ((!gl_FrontFacing))
{
(_rrpW_N5659 = (-_rrpW_N5659));
}
}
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
if ((mod_emu(_rrpW_Mask5656, 2.0) > 0.0))
{
bool _rrpR_Spot5667 = (_rrpH_MaskOK5666 && (mod_emu(_rrpH_Mask5665, 2.0) > 0.0));
if (((_rrpR_Spot5667 && (_rrpR_NS5662 > 9.9999997e-21)) || ((!_rrpR_Spot5667) && (_rrpW_NS5660 > 9.9999997e-21))))
{
float _rrpW_Radius5668 = _MaterialEmissive.x;
if (((_rrpW_Radius5668 > 9.9999997e-05) && (_rrpW_Radius5668 <= 4096.0)))
{
float3 _rrpW_To5669 = (_DirLightDirection - _rrpW_World.xyz);
if (_rrpR_Spot5667)
{
float3 _rrpR_Light5670 = (_DirLightDirection - _rrpR_CameraOrigin);
(_rrpW_To5669 = (_rrpR_Light5670 - _rrpR_World));
}
float _rrpW_D25671 = dot(_rrpW_To5669, _rrpW_To5669);
float _rrpW_R25672 = (_rrpW_Radius5668 * _rrpW_Radius5668);
if (((_rrpW_D25671 > 9.9999999e-09) && (_rrpW_D25671 < _rrpW_R25672)))
{
float _rrpW_Att5673 = (1.0 - (_rrpW_D25671 / _rrpW_R25672));
(_rrpW_Att5673 *= _rrpW_Att5673);
float _rrpH_Weight5674 = {0.0};
if (_rrpH_MaskOK5666)
{
(_rrpH_Weight5674 = 1.0);
if ((mod_emu(_rrpH_Mask5665, 2.0) > 0.0))
{
(_rrpH_Weight5674 = 0.0);
float _rrpH_Inner5675 = _rrpH_Cone.x;
float _rrpH_Outer5676 = _rrpH_Spot1.w;
float3 _rrpH_Axis5677 = _rrpH_Spot1.xyz;
float _rrpH_Scale5678 = max(max(abs(_rrpH_Axis5677.x), abs(_rrpH_Axis5677.y)), abs(_rrpH_Axis5677.z));
if ((((((_rrpH_Scale5678 > 1e-12) && (_rrpH_Scale5678 <= 999999995904.0)) && (_rrpH_Outer5676 >= -1.0)) && (_rrpH_Inner5675 <= 1.0)) && ((_rrpH_Inner5675 - _rrpH_Outer5676) >= 9.9999997e-05)))
{
(_rrpH_Axis5677 /= _rrpH_Scale5678);
(_rrpH_Axis5677 /= sqrt(dot(_rrpH_Axis5677, _rrpH_Axis5677)));
float _rrpH_Cos5679 = dot(((-_rrpW_To5669) / sqrt(_rrpW_D25671)), _rrpH_Axis5677);
float _rrpH_T5680 = clamp(((_rrpH_Cos5679 - _rrpH_Outer5676) / (_rrpH_Inner5675 - _rrpH_Outer5676)), 0.0, 1.0);
(_rrpH_Weight5674 = ((_rrpH_T5680 * _rrpH_T5680) * (3.0 - (2.0 * _rrpH_T5680))));
}
}
}
(_rrpW_Att5673 *= _rrpH_Weight5674);
if (_rrpR_Spot5667)
{
(_rrpW_D5664 += ((max(dot(_rrpR_N5661, (_rrpW_To5669 / sqrt(_rrpW_D25671))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5673));
}
else
{
(_rrpW_D5664 += ((max(dot(_rrpW_N5659, (_rrpW_To5669 * rsqrt(_rrpW_D25671))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5673));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5656 * 0.5)), 2.0) > 0.0))
{
bool _rrpR_Spot5681 = (_rrpH_MaskOK5666 && (mod_emu(floor((_rrpH_Mask5665 * 0.5)), 2.0) > 0.0));
if (((_rrpR_Spot5681 && (_rrpR_NS5662 > 9.9999997e-21)) || ((!_rrpR_Spot5681) && (_rrpW_NS5660 > 9.9999997e-21))))
{
float _rrpW_Radius5682 = _MaterialEmissive.y;
if (((_rrpW_Radius5682 > 9.9999997e-05) && (_rrpW_Radius5682 <= 4096.0)))
{
float3 _rrpW_To5683 = (_DirLight2Direction - _rrpW_World.xyz);
if (_rrpR_Spot5681)
{
float3 _rrpR_Light5684 = (_DirLight2Direction - _rrpR_CameraOrigin);
(_rrpW_To5683 = (_rrpR_Light5684 - _rrpR_World));
}
float _rrpW_D25685 = dot(_rrpW_To5683, _rrpW_To5683);
float _rrpW_R25686 = (_rrpW_Radius5682 * _rrpW_Radius5682);
if (((_rrpW_D25685 > 9.9999999e-09) && (_rrpW_D25685 < _rrpW_R25686)))
{
float _rrpW_Att5687 = (1.0 - (_rrpW_D25685 / _rrpW_R25686));
(_rrpW_Att5687 *= _rrpW_Att5687);
float _rrpH_Weight5688 = {0.0};
if (_rrpH_MaskOK5666)
{
(_rrpH_Weight5688 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5665 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5688 = 0.0);
float _rrpH_Inner5689 = _rrpH_Cone.y;
float _rrpH_Outer5690 = _rrpH_Spot2.w;
float3 _rrpH_Axis5691 = _rrpH_Spot2.xyz;
float _rrpH_Scale5692 = max(max(abs(_rrpH_Axis5691.x), abs(_rrpH_Axis5691.y)), abs(_rrpH_Axis5691.z));
if ((((((_rrpH_Scale5692 > 1e-12) && (_rrpH_Scale5692 <= 999999995904.0)) && (_rrpH_Outer5690 >= -1.0)) && (_rrpH_Inner5689 <= 1.0)) && ((_rrpH_Inner5689 - _rrpH_Outer5690) >= 9.9999997e-05)))
{
(_rrpH_Axis5691 /= _rrpH_Scale5692);
(_rrpH_Axis5691 /= sqrt(dot(_rrpH_Axis5691, _rrpH_Axis5691)));
float _rrpH_Cos5693 = dot(((-_rrpW_To5683) / sqrt(_rrpW_D25685)), _rrpH_Axis5691);
float _rrpH_T5694 = clamp(((_rrpH_Cos5693 - _rrpH_Outer5690) / (_rrpH_Inner5689 - _rrpH_Outer5690)), 0.0, 1.0);
(_rrpH_Weight5688 = ((_rrpH_T5694 * _rrpH_T5694) * (3.0 - (2.0 * _rrpH_T5694))));
}
}
}
(_rrpW_Att5687 *= _rrpH_Weight5688);
if (_rrpR_Spot5681)
{
(_rrpW_D5664 += ((max(dot(_rrpR_N5661, (_rrpW_To5683 / sqrt(_rrpW_D25685))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5687));
}
else
{
(_rrpW_D5664 += ((max(dot(_rrpW_N5659, (_rrpW_To5683 * rsqrt(_rrpW_D25685))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5687));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5656 * 0.25)), 2.0) > 0.0))
{
bool _rrpR_Spot5695 = (_rrpH_MaskOK5666 && (mod_emu(floor((_rrpH_Mask5665 * 0.25)), 2.0) > 0.0));
if (((_rrpR_Spot5695 && (_rrpR_NS5662 > 9.9999997e-21)) || ((!_rrpR_Spot5695) && (_rrpW_NS5660 > 9.9999997e-21))))
{
float _rrpW_Radius5696 = _MaterialEmissive.z;
if (((_rrpW_Radius5696 > 9.9999997e-05) && (_rrpW_Radius5696 <= 4096.0)))
{
float3 _rrpW_To5697 = (_DirLight3Direction - _rrpW_World.xyz);
if (_rrpR_Spot5695)
{
float3 _rrpR_Light5698 = (_DirLight3Direction - _rrpR_CameraOrigin);
(_rrpW_To5697 = (_rrpR_Light5698 - _rrpR_World));
}
float _rrpW_D25699 = dot(_rrpW_To5697, _rrpW_To5697);
float _rrpW_R25700 = (_rrpW_Radius5696 * _rrpW_Radius5696);
if (((_rrpW_D25699 > 9.9999999e-09) && (_rrpW_D25699 < _rrpW_R25700)))
{
float _rrpW_Att5701 = (1.0 - (_rrpW_D25699 / _rrpW_R25700));
(_rrpW_Att5701 *= _rrpW_Att5701);
float _rrpH_Weight5702 = {0.0};
if (_rrpH_MaskOK5666)
{
(_rrpH_Weight5702 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5665 * 0.25)), 2.0) > 0.0))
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
float _rrpH_Cos5707 = dot(((-_rrpW_To5697) / sqrt(_rrpW_D25699)), _rrpH_Axis5705);
float _rrpH_T5708 = clamp(((_rrpH_Cos5707 - _rrpH_Outer5704) / (_rrpH_Inner5703 - _rrpH_Outer5704)), 0.0, 1.0);
(_rrpH_Weight5702 = ((_rrpH_T5708 * _rrpH_T5708) * (3.0 - (2.0 * _rrpH_T5708))));
}
}
}
(_rrpW_Att5701 *= _rrpH_Weight5702);
if (_rrpR_Spot5695)
{
(_rrpW_D5664 += ((max(dot(_rrpR_N5661, (_rrpW_To5697 / sqrt(_rrpW_D25699))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5701));
}
else
{
(_rrpW_D5664 += ((max(dot(_rrpW_N5659, (_rrpW_To5697 * rsqrt(_rrpW_D25699))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5701));
}
}
}
}
}
(_rrpW_D5664 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5664 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5652.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5664)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5663)), 0.0, 1.0));
}
}
}
(_fcolor5650 *= _rrpW_Color5652);
(_fcolor5650.xyz = lerp(_fcolor5650.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5650);
(gl_Color[0].w *= _AlphaModulate);
return generateOutput();
}

