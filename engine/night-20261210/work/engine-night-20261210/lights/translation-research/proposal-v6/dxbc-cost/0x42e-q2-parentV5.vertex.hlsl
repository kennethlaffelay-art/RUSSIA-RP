// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
float3x3 mat3_ctor(float4x4 x0)
{
    return float3x3(x0[0][0], x0[0][1], x0[0][2], x0[1][0], x0[1][1], x0[1][2], x0[2][0], x0[2][1], x0[2][2]);
}
float4 vec4_ctor(float3 x0, float x1)
{
    return float4(x0, x1);
}
// Uniforms

uniform float4x4 _ProjMatrix : register(c0);
uniform float4x4 _ViewMatrix : register(c4);
uniform float4x4 _ObjMatrix : register(c8);
uniform float3 _AmbientLightColor : register(c12);
uniform float4 _MaterialAmbient : register(c13);
uniform float3 _CameraPosition : register(c14);
uniform float3 _FogDistances : register(c15);
#ifdef ANGLE_ENABLE_LOOP_FLATTEN
#define LOOP [loop]
#define FLATTEN [flatten]
#else
#define LOOP
#define FLATTEN
#endif

#define ATOMIC_COUNTER_ARRAY_STRIDE 4

// Attributes
static float3 _Position = {0, 0, 0};
static float2 _TexCoord0 = {0, 0};
static float4 _GlobalColor = {0, 0, 0, 0};

static float4 gl_Position = float4(0, 0, 0, 0);

// Varyings
static  float4 _rrpW_World = {0, 0, 0, 0};
static  float3 _rrpW_Base = {0, 0, 0};
static  float2 _Out_Tex0 = {0, 0};
static  float _Out_FogAmt = {0};
static  float4 _Out_Color = {0, 0, 0, 0};

cbuffer DriverConstants : register(b1)
{
    float4 dx_ViewAdjust : packoffset(c1);
    float2 dx_ViewCoords : packoffset(c2);
    float2 dx_ViewScale  : packoffset(c3);
    float clipControlOrigin : packoffset(c3.z);
    float clipControlZeroToOne : packoffset(c3.w);
};

float3 f_rrShoulder(in float3 _c)
{
float3 _h5647 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5647 / (1.0 + (1.6 * _h5647)))), 0.0, 1.0);
}
struct VS_INPUT{float3 position:POSITION0;float3 normal:NORMAL0;float4 color:COLOR0;float2 uv:TEXCOORD0;};

struct VS_OUTPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};VS_OUTPUT generateOutput(VS_INPUT input){VS_OUTPUT o;o.position=gl_Position;o.world=_rrpW_World;o.base=_rrpW_Base;o.relative=float3(0,0,0);o.color=_Out_Color;o.uv=_Out_Tex0;o.fog=_Out_FogAmt;return o;}

VS_OUTPUT main(VS_INPUT input){
_Position=input.position;_GlobalColor=input.color;_TexCoord0=input.uv;
float4 _WorldPos5649 = mul(transpose(_ObjMatrix), vec4_ctor(_Position, 1.0));
float3x3 _rrpW_M5650 = mat3_ctor(_ObjMatrix);
(_rrpW_World = vec4_ctor(_WorldPos5649.xyz, dot(cross(_rrpW_M5650[0], _rrpW_M5650[1]), _rrpW_M5650[2])));
float4 _ViewPos5651 = mul(transpose(_ViewMatrix), _WorldPos5649);
(gl_Position = mul(transpose(_ProjMatrix), _ViewPos5651));
float _fogDist5653 = clamp(((length((_WorldPos5649.xyz - _CameraPosition.xyz)) - _FogDistances.x) * _FogDistances.z), 0.0, 1.0);
float _fogHeight5654 = clamp(((160.0 - _WorldPos5649.z) / 155.0), 0.0, 1.0);
(_fogHeight5654 = pow(_fogHeight5654, 1.6));
(_Out_FogAmt = (_fogDist5653 * _fogHeight5654));
(_Out_Tex0 = _TexCoord0);
float3 _ambEmissLight5655 = {0.0, 0.0, 0.0};
float3 _diffColor5656 = {0.0, 0.0, 0.0};
(_ambEmissLight5655 = ((_AmbientLightColor * _MaterialAmbient.xyz) + _GlobalColor.xyz));
(_rrpW_Base = _ambEmissLight5655);
(_Out_Color = vec4_ctor((_ambEmissLight5655 + _diffColor5656), (_MaterialAmbient.w * _GlobalColor.w)));
(_Out_Color = vec4_ctor(f_rrShoulder(_Out_Color.xyz), clamp(_Out_Color.w, 0.0, 1.0)));
return generateOutput(input);
}

