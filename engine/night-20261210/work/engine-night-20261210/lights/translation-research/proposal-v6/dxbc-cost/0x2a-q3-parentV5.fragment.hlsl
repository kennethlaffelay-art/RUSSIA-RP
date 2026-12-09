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
float4 _l5633 = gl_texture2D(_s, _uv, (_b + 1.0));
float _a5634 = (1.0 - smoothstep(0.025, 0.18000001, abs((_l5633.w - _c5632.w))));
(_c5632.xyz = clamp((_c5632.xyz + ((clamp((_c5632.xyz - _l5633.xyz), -0.1, 0.1) * _a5634) * 0.40000001)), 0.0, 1.0));
return _c5632;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5651 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5651 / (1.0 + (1.6 * _h5651)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;
float4 _fcolor5653 = {0, 0, 0, 0};
float4 _diffuseColor5654 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5653 = _diffuseColor5654);
float4 _rrpW_Color5655 = _Out_Color;
float _rrpW_Code5656 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5657 = floor((_rrpW_Code5656 + 0.5));
if ((((_rrpW_Round5657 >= 1.0) && (_rrpW_Round5657 <= 64.0)) && (abs((_rrpW_Code5656 - _rrpW_Round5657)) < 0.001)))
{
float _rrpW_Packed5658 = (_rrpW_Round5657 - 1.0);
float _rrpW_Mask5659 = mod_emu(_rrpW_Packed5658, 8.0);
float _rrpW_Valid5660 = floor((_rrpW_Packed5658 * 0.125));
bool _rrpW_Subset5661 = (((mod_emu(_rrpW_Mask5659, 2.0) <= mod_emu(_rrpW_Valid5660, 2.0)) && (mod_emu(floor((_rrpW_Mask5659 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5660 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5659 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5660 * 0.25)), 2.0)));
float3 _rrpW_N5662 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5663 = max(max(abs(_rrpW_N5662.x), abs(_rrpW_N5662.y)), abs(_rrpW_N5662.z));
float _rrpW_Coverage5664 = clamp((_fcolor5653.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5661 && (_rrpW_Mask5659 > 0.0)) && (_rrpW_World.w > 1e-12)) && (_rrpW_NS5663 > 9.9999997e-21)) && (_rrpW_Coverage5664 > 0.0)))
{
(_rrpW_N5662 /= _rrpW_NS5663);
(_rrpW_N5662 *= rsqrt(dot(_rrpW_N5662, _rrpW_N5662)));
if ((!gl_FrontFacing))
{
(_rrpW_N5662 = (-_rrpW_N5662));
}
float3 _rrpW_D5665 = {0.0, 0.0, 0.0};
float _rrpH_Mask5666 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5667 = (((_rrpH_Mask5666 >= 0.0) && (_rrpH_Mask5666 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5666)) < 0.001));
if ((mod_emu(_rrpW_Mask5659, 2.0) > 0.0))
{
float _rrpW_Radius5668 = _MaterialEmissive.x;
if (((_rrpW_Radius5668 > 9.9999997e-05) && (_rrpW_Radius5668 <= 4096.0)))
{
float3 _rrpW_To5669 = (_DirLightDirection - _rrpW_World.xyz);
float _rrpW_D25670 = dot(_rrpW_To5669, _rrpW_To5669);
float _rrpW_R25671 = (_rrpW_Radius5668 * _rrpW_Radius5668);
if (((_rrpW_D25670 > 9.9999999e-09) && (_rrpW_D25670 < _rrpW_R25671)))
{
float _rrpW_Att5672 = (1.0 - (_rrpW_D25670 / _rrpW_R25671));
(_rrpW_Att5672 *= _rrpW_Att5672);
float _rrpH_Weight5673 = {0.0};
if (_rrpH_MaskOK5667)
{
(_rrpH_Weight5673 = 1.0);
if ((mod_emu(_rrpH_Mask5666, 2.0) > 0.0))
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
(_rrpW_D5665 += ((max(dot(_rrpW_N5662, (_rrpW_To5669 * rsqrt(_rrpW_D25670))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5672));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5659 * 0.5)), 2.0) > 0.0))
{
float _rrpW_Radius5680 = _MaterialEmissive.y;
if (((_rrpW_Radius5680 > 9.9999997e-05) && (_rrpW_Radius5680 <= 4096.0)))
{
float3 _rrpW_To5681 = (_DirLight2Direction - _rrpW_World.xyz);
float _rrpW_D25682 = dot(_rrpW_To5681, _rrpW_To5681);
float _rrpW_R25683 = (_rrpW_Radius5680 * _rrpW_Radius5680);
if (((_rrpW_D25682 > 9.9999999e-09) && (_rrpW_D25682 < _rrpW_R25683)))
{
float _rrpW_Att5684 = (1.0 - (_rrpW_D25682 / _rrpW_R25683));
(_rrpW_Att5684 *= _rrpW_Att5684);
float _rrpH_Weight5685 = {0.0};
if (_rrpH_MaskOK5667)
{
(_rrpH_Weight5685 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5666 * 0.5)), 2.0) > 0.0))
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
float _rrpH_Cos5690 = dot(((-_rrpW_To5681) / sqrt(_rrpW_D25682)), _rrpH_Axis5688);
float _rrpH_T5691 = clamp(((_rrpH_Cos5690 - _rrpH_Outer5687) / (_rrpH_Inner5686 - _rrpH_Outer5687)), 0.0, 1.0);
(_rrpH_Weight5685 = ((_rrpH_T5691 * _rrpH_T5691) * (3.0 - (2.0 * _rrpH_T5691))));
}
}
}
(_rrpW_Att5684 *= _rrpH_Weight5685);
(_rrpW_D5665 += ((max(dot(_rrpW_N5662, (_rrpW_To5681 * rsqrt(_rrpW_D25682))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5684));
}
}
}
if ((mod_emu(floor((_rrpW_Mask5659 * 0.25)), 2.0) > 0.0))
{
float _rrpW_Radius5692 = _MaterialEmissive.z;
if (((_rrpW_Radius5692 > 9.9999997e-05) && (_rrpW_Radius5692 <= 4096.0)))
{
float3 _rrpW_To5693 = (_DirLight3Direction - _rrpW_World.xyz);
float _rrpW_D25694 = dot(_rrpW_To5693, _rrpW_To5693);
float _rrpW_R25695 = (_rrpW_Radius5692 * _rrpW_Radius5692);
if (((_rrpW_D25694 > 9.9999999e-09) && (_rrpW_D25694 < _rrpW_R25695)))
{
float _rrpW_Att5696 = (1.0 - (_rrpW_D25694 / _rrpW_R25695));
(_rrpW_Att5696 *= _rrpW_Att5696);
float _rrpH_Weight5697 = {0.0};
if (_rrpH_MaskOK5667)
{
(_rrpH_Weight5697 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5666 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5697 = 0.0);
float _rrpH_Inner5698 = _rrpH_Cone.z;
float _rrpH_Outer5699 = _rrpH_Spot3.w;
float3 _rrpH_Axis5700 = _rrpH_Spot3.xyz;
float _rrpH_Scale5701 = max(max(abs(_rrpH_Axis5700.x), abs(_rrpH_Axis5700.y)), abs(_rrpH_Axis5700.z));
if ((((((_rrpH_Scale5701 > 1e-12) && (_rrpH_Scale5701 <= 999999995904.0)) && (_rrpH_Outer5699 >= -1.0)) && (_rrpH_Inner5698 <= 1.0)) && ((_rrpH_Inner5698 - _rrpH_Outer5699) >= 9.9999997e-05)))
{
(_rrpH_Axis5700 /= _rrpH_Scale5701);
(_rrpH_Axis5700 /= sqrt(dot(_rrpH_Axis5700, _rrpH_Axis5700)));
float _rrpH_Cos5702 = dot(((-_rrpW_To5693) / sqrt(_rrpW_D25694)), _rrpH_Axis5700);
float _rrpH_T5703 = clamp(((_rrpH_Cos5702 - _rrpH_Outer5699) / (_rrpH_Inner5698 - _rrpH_Outer5699)), 0.0, 1.0);
(_rrpH_Weight5697 = ((_rrpH_T5703 * _rrpH_T5703) * (3.0 - (2.0 * _rrpH_T5703))));
}
}
}
(_rrpW_Att5696 *= _rrpH_Weight5697);
(_rrpW_D5665 += ((max(dot(_rrpW_N5662, (_rrpW_To5693 * rsqrt(_rrpW_D25694))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5696));
}
}
}
(_rrpW_D5665 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5665 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5655.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5665)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5664)), 0.0, 1.0));
}
}
}
(_fcolor5653 *= _rrpW_Color5655);
(gl_Color[0] = _fcolor5653);
return generateOutput();
}

