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

uniform float3 _rrpR_ObjectOriginRelative : register(c0);
uniform float4x4 _ProjMatrix : register(c1);
uniform float4x4 _ViewMatrix : register(c5);
uniform float4x4 _ObjMatrix : register(c9);
uniform float3 _AmbientLightColor : register(c13);
uniform float4 _MaterialAmbient : register(c14);
uniform float3 _CameraPosition : register(c15);
uniform float3 _FogDistances : register(c16);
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
static  float3 _rrpR_World = {0, 0, 0};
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
float3 _h5649 = max((_c - 0.75), 0.0);
return clamp((min(_c, 0.75) + (_h5649 / (1.0 + (1.6 * _h5649)))), 0.0, 1.0);
}
@@ VERTEX ATTRIBUTES @@

@@ VERTEX OUTPUT @@

VS_OUTPUT main(VS_INPUT input){
@@ MAIN PROLOGUE @@
float4 _WorldPos5651 = mul(transpose(_ObjMatrix), vec4_ctor(_Position, 1.0));
float3x3 _rrpW_M5652 = mat3_ctor(_ObjMatrix);
(_rrpW_World = vec4_ctor(_WorldPos5651.xyz, dot(cross(_rrpW_M5652[0], _rrpW_M5652[1]), _rrpW_M5652[2])));
(_rrpR_World = (mul(transpose(mat3_ctor(_ObjMatrix)), _Position) + _rrpR_ObjectOriginRelative));
float4 _ViewPos5653 = mul(transpose(_ViewMatrix), _WorldPos5651);
(gl_Position = mul(transpose(_ProjMatrix), _ViewPos5653));
float _fogDist5655 = clamp(((length((_WorldPos5651.xyz - _CameraPosition.xyz)) - _FogDistances.x) * _FogDistances.z), 0.0, 1.0);
float _fogHeight5656 = clamp(((160.0 - _WorldPos5651.z) / 155.0), 0.0, 1.0);
(_fogHeight5656 = pow(_fogHeight5656, 1.6));
(_Out_FogAmt = (_fogDist5655 * _fogHeight5656));
(_Out_Tex0 = _TexCoord0);
float3 _ambEmissLight5657 = {0.0, 0.0, 0.0};
float3 _diffColor5658 = {0.0, 0.0, 0.0};
(_ambEmissLight5657 = ((_AmbientLightColor * _MaterialAmbient.xyz) + _GlobalColor.xyz));
(_rrpW_Base = _ambEmissLight5657);
(_Out_Color = vec4_ctor((_ambEmissLight5657 + _diffColor5658), (_MaterialAmbient.w * _GlobalColor.w)));
(_Out_Color = vec4_ctor(f_rrShoulder(_Out_Color.xyz), clamp(_Out_Color.w, 0.0, 1.0)));
return generateOutput(input);
}

// GLSL
//
// #version 100
// precision highp float;
// varying highp vec4 rrpW_World;varying highp vec3 rrpW_Base;
// varying highp vec3 rrpR_World;
// uniform highp vec3 rrpR_ObjectOriginRelative;
// 
// uniform mat4 ProjMatrix;
// uniform mat4 ViewMatrix;
// uniform mat4 ObjMatrix;
// uniform lowp vec3 AmbientLightColor;
// uniform highp vec4 MaterialEmissive;
// uniform lowp vec4 MaterialAmbient;
// uniform lowp vec4 MaterialDiffuse;
// attribute vec3 Position;
// attribute vec3 Normal;
// attribute vec2 TexCoord0;
// attribute vec4 GlobalColor;
// varying mediump vec2 Out_Tex0;
// uniform vec3 CameraPosition;
// varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
// vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
// void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);mat3 rrpW_M=mat3(ObjMatrix);rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight = AmbientLightColor * MaterialAmbient.xyz + GlobalColor.xyz;rrpW_Base=ambEmissLight;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));}

// INITIAL HLSL END



// VERTEX SHADER END
