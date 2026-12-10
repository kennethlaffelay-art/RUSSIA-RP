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

@@ VERTEX ATTRIBUTES @@

@@ VERTEX OUTPUT @@

VS_OUTPUT main(VS_INPUT input){
@@ MAIN PROLOGUE @@
float4 _WorldPos5646 = mul(transpose(_ObjMatrix), vec4_ctor(_Position, 1.0));
float3x3 _rrpW_M5647 = mat3_ctor(_ObjMatrix);
(_rrpW_World = vec4_ctor(_WorldPos5646.xyz, dot(cross(_rrpW_M5647[0], _rrpW_M5647[1]), _rrpW_M5647[2])));
(_rrpR_World = (mul(transpose(mat3_ctor(_ObjMatrix)), _Position) + _rrpR_ObjectOriginRelative));
float4 _ViewPos5648 = mul(transpose(_ViewMatrix), _WorldPos5646);
(gl_Position = mul(transpose(_ProjMatrix), _ViewPos5648));
float _fogDist5650 = clamp(((length((_WorldPos5646.xyz - _CameraPosition.xyz)) - _FogDistances.x) * _FogDistances.z), 0.0, 1.0);
float _fogHeight5651 = clamp(((160.0 - _WorldPos5646.z) / 155.0), 0.0, 1.0);
(_fogHeight5651 = pow(_fogHeight5651, 1.6));
(_Out_FogAmt = (_fogDist5650 * _fogHeight5651));
(_Out_Tex0 = _TexCoord0);
float3 _ambEmissLight5652 = {0.0, 0.0, 0.0};
float3 _diffColor5653 = {0.0, 0.0, 0.0};
(_ambEmissLight5652 = ((_AmbientLightColor * _MaterialAmbient.xyz) + _GlobalColor.xyz));
(_rrpW_Base = _ambEmissLight5652);
(_Out_Color = vec4_ctor((_ambEmissLight5652 + _diffColor5653), (_MaterialAmbient.w * _GlobalColor.w)));
(_Out_Color = clamp(_Out_Color, 0.0, 1.0));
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
// varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);mat3 rrpW_M=mat3(ObjMatrix);rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight = AmbientLightColor * MaterialAmbient.xyz + GlobalColor.xyz;rrpW_Base=ambEmissLight;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);}

// INITIAL HLSL END



// VERTEX SHADER END
