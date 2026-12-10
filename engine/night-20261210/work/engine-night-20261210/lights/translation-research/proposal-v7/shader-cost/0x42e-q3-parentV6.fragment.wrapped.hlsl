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
float4 _l5636 = gl_texture2D(_s, _uv, (_b + 1.0));
float _a5637 = (1.0 - smoothstep(0.025, 0.18000001, abs((_l5636.w - _c5635.w))));
(_c5635.xyz = clamp((_c5635.xyz + ((clamp((_c5635.xyz - _l5636.xyz), -0.1, 0.1) * _a5637) * 0.40000001)), 0.0, 1.0));
return _c5635;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5656 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5656 / (1.0 + (1.6 * _h5656)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative.xyz;_Out_FogAmt=input.fog;
float4 _fcolor5658 = {0, 0, 0, 0};
float4 _diffuseColor5659 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5658 = _diffuseColor5659);
float4 _rrpW_Color5660 = _Out_Color;
float _rrpW_Code5661 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5662 = floor((_rrpW_Code5661 + 0.5));
if ((((_rrpW_Round5662 >= 1.0) && (_rrpW_Round5662 <= 64.0)) && (abs((_rrpW_Code5661 - _rrpW_Round5662)) < 0.001)))
{
float _rrpW_Packed5663 = (_rrpW_Round5662 - 1.0);
float _rrpW_Mask5664 = mod_emu(_rrpW_Packed5663, 8.0);
float _rrpW_Valid5665 = floor((_rrpW_Packed5663 * 0.125));
bool _rrpW_Subset5666 = (((mod_emu(_rrpW_Mask5664, 2.0) <= mod_emu(_rrpW_Valid5665, 2.0)) && (mod_emu(floor((_rrpW_Mask5664 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5665 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5664 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5665 * 0.25)), 2.0)));
float3 _rrpW_N5667 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5668 = max(max(abs(_rrpW_N5667.x), abs(_rrpW_N5667.y)), abs(_rrpW_N5667.z));
float3 _rrpR_N5669 = cross(ddx(_rrpR_World), ddy(_rrpR_World));
float _rrpR_NS5670 = max(max(abs(_rrpR_N5669.x), abs(_rrpR_N5669.y)), abs(_rrpR_N5669.z));
float _rrpW_Coverage5671 = clamp(((_fcolor5658.w * _Out_Color.w) * _AlphaModulate), 0.0, 1.0);
if (((((_rrpW_Subset5666 && (_rrpW_Mask5664 > 0.0)) && (_rrpW_World.w > 1e-12)) && ((_rrpW_NS5668 > 9.9999997e-21) || (_rrpR_NS5670 > 9.9999997e-21))) && (_rrpW_Coverage5671 > 0.0)))
{
if ((_rrpW_NS5668 > 9.9999997e-21))
{
(_rrpW_N5667 /= _rrpW_NS5668);
(_rrpW_N5667 *= rsqrt(dot(_rrpW_N5667, _rrpW_N5667)));
if ((!gl_FrontFacing))
{
(_rrpW_N5667 = (-_rrpW_N5667));
}
}
if ((_rrpR_NS5670 > 9.9999997e-21))
{
(_rrpR_N5669 /= _rrpR_NS5670);
(_rrpR_N5669 /= sqrt(dot(_rrpR_N5669, _rrpR_N5669)));
if ((!gl_FrontFacing))
{
(_rrpR_N5669 = (-_rrpR_N5669));
}
}
float3 _rrpW_D5672 = {0.0, 0.0, 0.0};
float _rrpH_Mask5673 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5674 = (((_rrpH_Mask5673 >= 0.0) && (_rrpH_Mask5673 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5673)) < 0.001));
if ((mod_emu(_rrpW_Mask5664, 2.0) > 0.0))
{
bool _rrpR_Spot5675 = (_rrpH_MaskOK5674 && (mod_emu(_rrpH_Mask5673, 2.0) > 0.0));
if (((_rrpR_Spot5675 && (_rrpR_NS5670 > 9.9999997e-21)) || ((!_rrpR_Spot5675) && (_rrpW_NS5668 > 9.9999997e-21))))
{
float _rrpW_Radius5676 = _MaterialEmissive.x;
if (((_rrpW_Radius5676 > 9.9999997e-05) && (_rrpW_Radius5676 <= 4096.0)))
{
float3 _rrpW_To5677 = (_DirLightDirection - _rrpW_World.xyz);
if (_rrpR_Spot5675)
{
float3 _rrpR_Light5678 = (_DirLightDirection - _rrpR_CameraOrigin);
(_rrpW_To5677 = (_rrpR_Light5678 - _rrpR_World));
}
float _rrpW_D25679 = dot(_rrpW_To5677, _rrpW_To5677);
float _rrpW_R25680 = (_rrpW_Radius5676 * _rrpW_Radius5676);
if (((_rrpW_D25679 > 9.9999999e-09) && (_rrpW_D25679 < _rrpW_R25680)))
{
float _rrpW_Att5681 = (1.0 - (_rrpW_D25679 / _rrpW_R25680));
(_rrpW_Att5681 *= _rrpW_Att5681);
float _rrpH_Weight5682 = {0.0};
if (_rrpH_MaskOK5674)
{
(_rrpH_Weight5682 = 1.0);
if ((mod_emu(_rrpH_Mask5673, 2.0) > 0.0))
{
(_rrpH_Weight5682 = 0.0);
float _rrpH_Inner5683 = _rrpH_Cone.x;
float _rrpH_Outer5684 = _rrpH_Spot1.w;
float3 _rrpH_Axis5685 = _rrpH_Spot1.xyz;
float _rrpH_Scale5686 = max(max(abs(_rrpH_Axis5685.x), abs(_rrpH_Axis5685.y)), abs(_rrpH_Axis5685.z));
if ((((((_rrpH_Scale5686 > 1e-12) && (_rrpH_Scale5686 <= 999999995904.0)) && (_rrpH_Outer5684 >= -1.0)) && (_rrpH_Inner5683 <= 1.0)) && ((_rrpH_Inner5683 - _rrpH_Outer5684) >= 9.9999997e-05)))
{
(_rrpH_Axis5685 /= _rrpH_Scale5686);
(_rrpH_Axis5685 /= sqrt(dot(_rrpH_Axis5685, _rrpH_Axis5685)));
float _rrpH_Cos5687 = dot(((-_rrpW_To5677) / sqrt(_rrpW_D25679)), _rrpH_Axis5685);
float _rrpH_T5688 = clamp(((_rrpH_Cos5687 - _rrpH_Outer5684) / (_rrpH_Inner5683 - _rrpH_Outer5684)), 0.0, 1.0);
(_rrpH_Weight5682 = ((_rrpH_T5688 * _rrpH_T5688) * (3.0 - (2.0 * _rrpH_T5688))));
}
}
}
(_rrpW_Att5681 *= _rrpH_Weight5682);
if (_rrpR_Spot5675)
{
(_rrpW_D5672 += ((max(dot(_rrpR_N5669, (_rrpW_To5677 / sqrt(_rrpW_D25679))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5681));
}
else
{
(_rrpW_D5672 += ((max(dot(_rrpW_N5667, (_rrpW_To5677 * rsqrt(_rrpW_D25679))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5681));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5664 * 0.5)), 2.0) > 0.0))
{
bool _rrpR_Spot5689 = (_rrpH_MaskOK5674 && (mod_emu(floor((_rrpH_Mask5673 * 0.5)), 2.0) > 0.0));
if (((_rrpR_Spot5689 && (_rrpR_NS5670 > 9.9999997e-21)) || ((!_rrpR_Spot5689) && (_rrpW_NS5668 > 9.9999997e-21))))
{
float _rrpW_Radius5690 = _MaterialEmissive.y;
if (((_rrpW_Radius5690 > 9.9999997e-05) && (_rrpW_Radius5690 <= 4096.0)))
{
float3 _rrpW_To5691 = (_DirLight2Direction - _rrpW_World.xyz);
if (_rrpR_Spot5689)
{
float3 _rrpR_Light5692 = (_DirLight2Direction - _rrpR_CameraOrigin);
(_rrpW_To5691 = (_rrpR_Light5692 - _rrpR_World));
}
float _rrpW_D25693 = dot(_rrpW_To5691, _rrpW_To5691);
float _rrpW_R25694 = (_rrpW_Radius5690 * _rrpW_Radius5690);
if (((_rrpW_D25693 > 9.9999999e-09) && (_rrpW_D25693 < _rrpW_R25694)))
{
float _rrpW_Att5695 = (1.0 - (_rrpW_D25693 / _rrpW_R25694));
(_rrpW_Att5695 *= _rrpW_Att5695);
float _rrpH_Weight5696 = {0.0};
if (_rrpH_MaskOK5674)
{
(_rrpH_Weight5696 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5673 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5696 = 0.0);
float _rrpH_Inner5697 = _rrpH_Cone.y;
float _rrpH_Outer5698 = _rrpH_Spot2.w;
float3 _rrpH_Axis5699 = _rrpH_Spot2.xyz;
float _rrpH_Scale5700 = max(max(abs(_rrpH_Axis5699.x), abs(_rrpH_Axis5699.y)), abs(_rrpH_Axis5699.z));
if ((((((_rrpH_Scale5700 > 1e-12) && (_rrpH_Scale5700 <= 999999995904.0)) && (_rrpH_Outer5698 >= -1.0)) && (_rrpH_Inner5697 <= 1.0)) && ((_rrpH_Inner5697 - _rrpH_Outer5698) >= 9.9999997e-05)))
{
(_rrpH_Axis5699 /= _rrpH_Scale5700);
(_rrpH_Axis5699 /= sqrt(dot(_rrpH_Axis5699, _rrpH_Axis5699)));
float _rrpH_Cos5701 = dot(((-_rrpW_To5691) / sqrt(_rrpW_D25693)), _rrpH_Axis5699);
float _rrpH_T5702 = clamp(((_rrpH_Cos5701 - _rrpH_Outer5698) / (_rrpH_Inner5697 - _rrpH_Outer5698)), 0.0, 1.0);
(_rrpH_Weight5696 = ((_rrpH_T5702 * _rrpH_T5702) * (3.0 - (2.0 * _rrpH_T5702))));
}
}
}
(_rrpW_Att5695 *= _rrpH_Weight5696);
if (_rrpR_Spot5689)
{
(_rrpW_D5672 += ((max(dot(_rrpR_N5669, (_rrpW_To5691 / sqrt(_rrpW_D25693))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5695));
}
else
{
(_rrpW_D5672 += ((max(dot(_rrpW_N5667, (_rrpW_To5691 * rsqrt(_rrpW_D25693))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5695));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5664 * 0.25)), 2.0) > 0.0))
{
bool _rrpR_Spot5703 = (_rrpH_MaskOK5674 && (mod_emu(floor((_rrpH_Mask5673 * 0.25)), 2.0) > 0.0));
if (((_rrpR_Spot5703 && (_rrpR_NS5670 > 9.9999997e-21)) || ((!_rrpR_Spot5703) && (_rrpW_NS5668 > 9.9999997e-21))))
{
float _rrpW_Radius5704 = _MaterialEmissive.z;
if (((_rrpW_Radius5704 > 9.9999997e-05) && (_rrpW_Radius5704 <= 4096.0)))
{
float3 _rrpW_To5705 = (_DirLight3Direction - _rrpW_World.xyz);
if (_rrpR_Spot5703)
{
float3 _rrpR_Light5706 = (_DirLight3Direction - _rrpR_CameraOrigin);
(_rrpW_To5705 = (_rrpR_Light5706 - _rrpR_World));
}
float _rrpW_D25707 = dot(_rrpW_To5705, _rrpW_To5705);
float _rrpW_R25708 = (_rrpW_Radius5704 * _rrpW_Radius5704);
if (((_rrpW_D25707 > 9.9999999e-09) && (_rrpW_D25707 < _rrpW_R25708)))
{
float _rrpW_Att5709 = (1.0 - (_rrpW_D25707 / _rrpW_R25708));
(_rrpW_Att5709 *= _rrpW_Att5709);
float _rrpH_Weight5710 = {0.0};
if (_rrpH_MaskOK5674)
{
(_rrpH_Weight5710 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5673 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5710 = 0.0);
float _rrpH_Inner5711 = _rrpH_Cone.z;
float _rrpH_Outer5712 = _rrpH_Spot3.w;
float3 _rrpH_Axis5713 = _rrpH_Spot3.xyz;
float _rrpH_Scale5714 = max(max(abs(_rrpH_Axis5713.x), abs(_rrpH_Axis5713.y)), abs(_rrpH_Axis5713.z));
if ((((((_rrpH_Scale5714 > 1e-12) && (_rrpH_Scale5714 <= 999999995904.0)) && (_rrpH_Outer5712 >= -1.0)) && (_rrpH_Inner5711 <= 1.0)) && ((_rrpH_Inner5711 - _rrpH_Outer5712) >= 9.9999997e-05)))
{
(_rrpH_Axis5713 /= _rrpH_Scale5714);
(_rrpH_Axis5713 /= sqrt(dot(_rrpH_Axis5713, _rrpH_Axis5713)));
float _rrpH_Cos5715 = dot(((-_rrpW_To5705) / sqrt(_rrpW_D25707)), _rrpH_Axis5713);
float _rrpH_T5716 = clamp(((_rrpH_Cos5715 - _rrpH_Outer5712) / (_rrpH_Inner5711 - _rrpH_Outer5712)), 0.0, 1.0);
(_rrpH_Weight5710 = ((_rrpH_T5716 * _rrpH_T5716) * (3.0 - (2.0 * _rrpH_T5716))));
}
}
}
(_rrpW_Att5709 *= _rrpH_Weight5710);
if (_rrpR_Spot5703)
{
(_rrpW_D5672 += ((max(dot(_rrpR_N5669, (_rrpW_To5705 / sqrt(_rrpW_D25707))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5709));
}
else
{
(_rrpW_D5672 += ((max(dot(_rrpW_N5667, (_rrpW_To5705 * rsqrt(_rrpW_D25707))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5709));
}
}
}
}
}
(_rrpW_D5672 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5672 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5660.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5672)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5671)), 0.0, 1.0));
}
}
}
(_fcolor5658 *= _rrpW_Color5660);
(_fcolor5658.xyz = lerp(_fcolor5658.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5658);
(gl_Color[0].w *= _AlphaModulate);
return generateOutput();
}

