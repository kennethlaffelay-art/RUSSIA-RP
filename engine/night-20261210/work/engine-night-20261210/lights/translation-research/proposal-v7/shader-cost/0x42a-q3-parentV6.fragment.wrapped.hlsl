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
float4 _c5634 = gl_texture2D(_s, _uv, _b);
float4 _l5635 = gl_texture2D(_s, _uv, (_b + 1.0));
float _a5636 = (1.0 - smoothstep(0.025, 0.18000001, abs((_l5635.w - _c5634.w))));
(_c5634.xyz = clamp((_c5634.xyz + ((clamp((_c5634.xyz - _l5635.xyz), -0.1, 0.1) * _a5636) * 0.40000001)), 0.0, 1.0));
return _c5634;
}
float3 f_rrpW_Curve(in float3 _c)
{
float3 _h5655 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5655 / (1.0 + (1.6 * _h5655)))), 0.0, 1.0);
}
struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float4 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}

PS_OUTPUT main(PS_INPUT input,bool front:SV_IsFrontFace){
_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;_rrpR_World=input.relative.xyz;_Out_FogAmt=input.fog;
float4 _fcolor5657 = {0, 0, 0, 0};
float4 _diffuseColor5658 = f_rrDiffuse(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5657 = _diffuseColor5658);
float4 _rrpW_Color5659 = _Out_Color;
float _rrpW_Code5660 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5661 = floor((_rrpW_Code5660 + 0.5));
if ((((_rrpW_Round5661 >= 1.0) && (_rrpW_Round5661 <= 64.0)) && (abs((_rrpW_Code5660 - _rrpW_Round5661)) < 0.001)))
{
float _rrpW_Packed5662 = (_rrpW_Round5661 - 1.0);
float _rrpW_Mask5663 = mod_emu(_rrpW_Packed5662, 8.0);
float _rrpW_Valid5664 = floor((_rrpW_Packed5662 * 0.125));
bool _rrpW_Subset5665 = (((mod_emu(_rrpW_Mask5663, 2.0) <= mod_emu(_rrpW_Valid5664, 2.0)) && (mod_emu(floor((_rrpW_Mask5663 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5664 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5663 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5664 * 0.25)), 2.0)));
float3 _rrpW_N5666 = cross(ddx(_rrpW_World.xyz), ddy(_rrpW_World.xyz));
float _rrpW_NS5667 = max(max(abs(_rrpW_N5666.x), abs(_rrpW_N5666.y)), abs(_rrpW_N5666.z));
float3 _rrpR_N5668 = cross(ddx(_rrpR_World), ddy(_rrpR_World));
float _rrpR_NS5669 = max(max(abs(_rrpR_N5668.x), abs(_rrpR_N5668.y)), abs(_rrpR_N5668.z));
float _rrpW_Coverage5670 = clamp((_fcolor5657.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5665 && (_rrpW_Mask5663 > 0.0)) && (_rrpW_World.w > 1e-12)) && ((_rrpW_NS5667 > 9.9999997e-21) || (_rrpR_NS5669 > 9.9999997e-21))) && (_rrpW_Coverage5670 > 0.0)))
{
if ((_rrpW_NS5667 > 9.9999997e-21))
{
(_rrpW_N5666 /= _rrpW_NS5667);
(_rrpW_N5666 *= rsqrt(dot(_rrpW_N5666, _rrpW_N5666)));
if ((!gl_FrontFacing))
{
(_rrpW_N5666 = (-_rrpW_N5666));
}
}
if ((_rrpR_NS5669 > 9.9999997e-21))
{
(_rrpR_N5668 /= _rrpR_NS5669);
(_rrpR_N5668 /= sqrt(dot(_rrpR_N5668, _rrpR_N5668)));
if ((!gl_FrontFacing))
{
(_rrpR_N5668 = (-_rrpR_N5668));
}
}
float3 _rrpW_D5671 = {0.0, 0.0, 0.0};
float _rrpH_Mask5672 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5673 = (((_rrpH_Mask5672 >= 0.0) && (_rrpH_Mask5672 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5672)) < 0.001));
if ((mod_emu(_rrpW_Mask5663, 2.0) > 0.0))
{
bool _rrpR_Spot5674 = (_rrpH_MaskOK5673 && (mod_emu(_rrpH_Mask5672, 2.0) > 0.0));
if (((_rrpR_Spot5674 && (_rrpR_NS5669 > 9.9999997e-21)) || ((!_rrpR_Spot5674) && (_rrpW_NS5667 > 9.9999997e-21))))
{
float _rrpW_Radius5675 = _MaterialEmissive.x;
if (((_rrpW_Radius5675 > 9.9999997e-05) && (_rrpW_Radius5675 <= 4096.0)))
{
float3 _rrpW_To5676 = (_DirLightDirection - _rrpW_World.xyz);
if (_rrpR_Spot5674)
{
float3 _rrpR_Light5677 = (_DirLightDirection - _rrpR_CameraOrigin);
(_rrpW_To5676 = (_rrpR_Light5677 - _rrpR_World));
}
float _rrpW_D25678 = dot(_rrpW_To5676, _rrpW_To5676);
float _rrpW_R25679 = (_rrpW_Radius5675 * _rrpW_Radius5675);
if (((_rrpW_D25678 > 9.9999999e-09) && (_rrpW_D25678 < _rrpW_R25679)))
{
float _rrpW_Att5680 = (1.0 - (_rrpW_D25678 / _rrpW_R25679));
(_rrpW_Att5680 *= _rrpW_Att5680);
float _rrpH_Weight5681 = {0.0};
if (_rrpH_MaskOK5673)
{
(_rrpH_Weight5681 = 1.0);
if ((mod_emu(_rrpH_Mask5672, 2.0) > 0.0))
{
(_rrpH_Weight5681 = 0.0);
float _rrpH_Inner5682 = _rrpH_Cone.x;
float _rrpH_Outer5683 = _rrpH_Spot1.w;
float3 _rrpH_Axis5684 = _rrpH_Spot1.xyz;
float _rrpH_Scale5685 = max(max(abs(_rrpH_Axis5684.x), abs(_rrpH_Axis5684.y)), abs(_rrpH_Axis5684.z));
if ((((((_rrpH_Scale5685 > 1e-12) && (_rrpH_Scale5685 <= 999999995904.0)) && (_rrpH_Outer5683 >= -1.0)) && (_rrpH_Inner5682 <= 1.0)) && ((_rrpH_Inner5682 - _rrpH_Outer5683) >= 9.9999997e-05)))
{
(_rrpH_Axis5684 /= _rrpH_Scale5685);
(_rrpH_Axis5684 /= sqrt(dot(_rrpH_Axis5684, _rrpH_Axis5684)));
float _rrpH_Cos5686 = dot(((-_rrpW_To5676) / sqrt(_rrpW_D25678)), _rrpH_Axis5684);
float _rrpH_T5687 = clamp(((_rrpH_Cos5686 - _rrpH_Outer5683) / (_rrpH_Inner5682 - _rrpH_Outer5683)), 0.0, 1.0);
(_rrpH_Weight5681 = ((_rrpH_T5687 * _rrpH_T5687) * (3.0 - (2.0 * _rrpH_T5687))));
}
}
}
(_rrpW_Att5680 *= _rrpH_Weight5681);
if (_rrpR_Spot5674)
{
(_rrpW_D5671 += ((max(dot(_rrpR_N5668, (_rrpW_To5676 / sqrt(_rrpW_D25678))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5680));
}
else
{
(_rrpW_D5671 += ((max(dot(_rrpW_N5666, (_rrpW_To5676 * rsqrt(_rrpW_D25678))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5680));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5663 * 0.5)), 2.0) > 0.0))
{
bool _rrpR_Spot5688 = (_rrpH_MaskOK5673 && (mod_emu(floor((_rrpH_Mask5672 * 0.5)), 2.0) > 0.0));
if (((_rrpR_Spot5688 && (_rrpR_NS5669 > 9.9999997e-21)) || ((!_rrpR_Spot5688) && (_rrpW_NS5667 > 9.9999997e-21))))
{
float _rrpW_Radius5689 = _MaterialEmissive.y;
if (((_rrpW_Radius5689 > 9.9999997e-05) && (_rrpW_Radius5689 <= 4096.0)))
{
float3 _rrpW_To5690 = (_DirLight2Direction - _rrpW_World.xyz);
if (_rrpR_Spot5688)
{
float3 _rrpR_Light5691 = (_DirLight2Direction - _rrpR_CameraOrigin);
(_rrpW_To5690 = (_rrpR_Light5691 - _rrpR_World));
}
float _rrpW_D25692 = dot(_rrpW_To5690, _rrpW_To5690);
float _rrpW_R25693 = (_rrpW_Radius5689 * _rrpW_Radius5689);
if (((_rrpW_D25692 > 9.9999999e-09) && (_rrpW_D25692 < _rrpW_R25693)))
{
float _rrpW_Att5694 = (1.0 - (_rrpW_D25692 / _rrpW_R25693));
(_rrpW_Att5694 *= _rrpW_Att5694);
float _rrpH_Weight5695 = {0.0};
if (_rrpH_MaskOK5673)
{
(_rrpH_Weight5695 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5672 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5695 = 0.0);
float _rrpH_Inner5696 = _rrpH_Cone.y;
float _rrpH_Outer5697 = _rrpH_Spot2.w;
float3 _rrpH_Axis5698 = _rrpH_Spot2.xyz;
float _rrpH_Scale5699 = max(max(abs(_rrpH_Axis5698.x), abs(_rrpH_Axis5698.y)), abs(_rrpH_Axis5698.z));
if ((((((_rrpH_Scale5699 > 1e-12) && (_rrpH_Scale5699 <= 999999995904.0)) && (_rrpH_Outer5697 >= -1.0)) && (_rrpH_Inner5696 <= 1.0)) && ((_rrpH_Inner5696 - _rrpH_Outer5697) >= 9.9999997e-05)))
{
(_rrpH_Axis5698 /= _rrpH_Scale5699);
(_rrpH_Axis5698 /= sqrt(dot(_rrpH_Axis5698, _rrpH_Axis5698)));
float _rrpH_Cos5700 = dot(((-_rrpW_To5690) / sqrt(_rrpW_D25692)), _rrpH_Axis5698);
float _rrpH_T5701 = clamp(((_rrpH_Cos5700 - _rrpH_Outer5697) / (_rrpH_Inner5696 - _rrpH_Outer5697)), 0.0, 1.0);
(_rrpH_Weight5695 = ((_rrpH_T5701 * _rrpH_T5701) * (3.0 - (2.0 * _rrpH_T5701))));
}
}
}
(_rrpW_Att5694 *= _rrpH_Weight5695);
if (_rrpR_Spot5688)
{
(_rrpW_D5671 += ((max(dot(_rrpR_N5668, (_rrpW_To5690 / sqrt(_rrpW_D25692))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5694));
}
else
{
(_rrpW_D5671 += ((max(dot(_rrpW_N5666, (_rrpW_To5690 * rsqrt(_rrpW_D25692))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5694));
}
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5663 * 0.25)), 2.0) > 0.0))
{
bool _rrpR_Spot5702 = (_rrpH_MaskOK5673 && (mod_emu(floor((_rrpH_Mask5672 * 0.25)), 2.0) > 0.0));
if (((_rrpR_Spot5702 && (_rrpR_NS5669 > 9.9999997e-21)) || ((!_rrpR_Spot5702) && (_rrpW_NS5667 > 9.9999997e-21))))
{
float _rrpW_Radius5703 = _MaterialEmissive.z;
if (((_rrpW_Radius5703 > 9.9999997e-05) && (_rrpW_Radius5703 <= 4096.0)))
{
float3 _rrpW_To5704 = (_DirLight3Direction - _rrpW_World.xyz);
if (_rrpR_Spot5702)
{
float3 _rrpR_Light5705 = (_DirLight3Direction - _rrpR_CameraOrigin);
(_rrpW_To5704 = (_rrpR_Light5705 - _rrpR_World));
}
float _rrpW_D25706 = dot(_rrpW_To5704, _rrpW_To5704);
float _rrpW_R25707 = (_rrpW_Radius5703 * _rrpW_Radius5703);
if (((_rrpW_D25706 > 9.9999999e-09) && (_rrpW_D25706 < _rrpW_R25707)))
{
float _rrpW_Att5708 = (1.0 - (_rrpW_D25706 / _rrpW_R25707));
(_rrpW_Att5708 *= _rrpW_Att5708);
float _rrpH_Weight5709 = {0.0};
if (_rrpH_MaskOK5673)
{
(_rrpH_Weight5709 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5672 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5709 = 0.0);
float _rrpH_Inner5710 = _rrpH_Cone.z;
float _rrpH_Outer5711 = _rrpH_Spot3.w;
float3 _rrpH_Axis5712 = _rrpH_Spot3.xyz;
float _rrpH_Scale5713 = max(max(abs(_rrpH_Axis5712.x), abs(_rrpH_Axis5712.y)), abs(_rrpH_Axis5712.z));
if ((((((_rrpH_Scale5713 > 1e-12) && (_rrpH_Scale5713 <= 999999995904.0)) && (_rrpH_Outer5711 >= -1.0)) && (_rrpH_Inner5710 <= 1.0)) && ((_rrpH_Inner5710 - _rrpH_Outer5711) >= 9.9999997e-05)))
{
(_rrpH_Axis5712 /= _rrpH_Scale5713);
(_rrpH_Axis5712 /= sqrt(dot(_rrpH_Axis5712, _rrpH_Axis5712)));
float _rrpH_Cos5714 = dot(((-_rrpW_To5704) / sqrt(_rrpW_D25706)), _rrpH_Axis5712);
float _rrpH_T5715 = clamp(((_rrpH_Cos5714 - _rrpH_Outer5711) / (_rrpH_Inner5710 - _rrpH_Outer5711)), 0.0, 1.0);
(_rrpH_Weight5709 = ((_rrpH_T5715 * _rrpH_T5715) * (3.0 - (2.0 * _rrpH_T5715))));
}
}
}
(_rrpW_Att5708 *= _rrpH_Weight5709);
if (_rrpR_Spot5702)
{
(_rrpW_D5671 += ((max(dot(_rrpR_N5668, (_rrpW_To5704 / sqrt(_rrpW_D25706))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5708));
}
else
{
(_rrpW_D5671 += ((max(dot(_rrpW_N5666, (_rrpW_To5704 * rsqrt(_rrpW_D25706))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5708));
}
}
}
}
}
(_rrpW_D5671 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5671 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5659.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5671)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5670)), 0.0, 1.0));
}
}
}
(_fcolor5657 *= _rrpW_Color5659);
(_fcolor5657.xyz = lerp(_fcolor5657.xyz, _FogColor, (_Out_FogAmt * 0.92000002)));
(gl_Color[0] = _fcolor5657);
return generateOutput();
}

