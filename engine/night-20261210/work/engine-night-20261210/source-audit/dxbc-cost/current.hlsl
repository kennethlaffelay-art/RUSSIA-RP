// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
float3x3 mat3_ctor(float3 x0, float3 x1, float3 x2)
{
    return float3x3(x0, x1, x2);
}
float3x3 mat3_ctor(float4x4 x0)
{
    return float3x3(x0[0][0], x0[0][1], x0[0][2], x0[1][0], x0[1][1], x0[1][2], x0[2][0], x0[2][1], x0[2][2]);
}
float4 vec4_ctor(float x0, float x1, float x2, float x3)
{
    return float4(x0, x1, x2, x3);
}
float4 vec4_ctor(float3 x0, float x1)
{
    return float4(x0, x1);
}
int4 ivec4_ctor_float4(float4 x0)
{
    return int4(x0);
}
// Uniforms

uniform float4x4 _ProjMatrix : register(c0);
uniform float4x4 _ViewMatrix : register(c4);
uniform float4x4 _ObjMatrix : register(c8);
uniform float4 _MaterialAmbient : register(c12);
uniform float4 _Bones[96] : register(c13);
uniform float3 _CameraPosition : register(c109);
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
static float3 _Normal = {0, 0, 0};
static float4 _GlobalColor = {0, 0, 0, 0};
static float4 _BoneWeight = {0, 0, 0, 0};
static float4 _BoneIndices = {0, 0, 0, 0};

static float4 gl_Position = float4(0, 0, 0, 0);

// Varyings
static  float3 _rrpS_Normal = {0, 0, 0};
static  float4 _Out_Color = {0, 0, 0, 0};
static  float3 _rrpS_View = {0, 0, 0};

cbuffer DriverConstants : register(b1)
{
    float4 dx_ViewAdjust : packoffset(c1);
    float2 dx_ViewCoords : packoffset(c2);
    float2 dx_ViewScale  : packoffset(c3);
    float clipControlOrigin : packoffset(c3.z);
    float clipControlZeroToOne : packoffset(c3.w);
};

float3 f_rrpN_Transform(in float3x3 _m, in float3 _n)
{
float3 _magnitude5649 = max(max(abs(_m[0]), abs(_m[1])), abs(_m[2]));
float _scale5650 = max(max(_magnitude5649.x, _magnitude5649.y), _magnitude5649.z);
if ((!(_scale5650 > 0.0)))
{
return float3(0.0, 0.0, 0.0);
}
float3x3 _a5651 = (_m / max(_scale5650, 9.9999997e-21));
float3 _c05652 = cross(_a5651[1], _a5651[2]);
float3 _c15653 = cross(_a5651[2], _a5651[0]);
float3 _c25654 = cross(_a5651[0], _a5651[1]);
float _determinant5655 = dot(_a5651[0], _c05652);
if ((abs(_determinant5655) > 0.0))
{
float s161f = {0};
if ((_determinant5655 < 0.0))
{
(s161f = -1.0);
}
else
{
(s161f = 1.0);
}
return (mul(transpose(mat3_ctor(_c05652, _c15653, _c25654)), _n) * s161f);
}
return mul(transpose(_a5651), _n);
}
struct VS_INPUT{float3 position:POSITION0;float3 normal:NORMAL0;float4 color:COLOR0;float4 weights:BLENDWEIGHT0;float4 indices:BLENDINDICES0;};

struct VS_OUTPUT{float4 position:SV_POSITION;float3 normal:TEXCOORD0;float3 view:TEXCOORD1;float4 color:COLOR0;};VS_OUTPUT generateOutput(VS_INPUT input){VS_OUTPUT o;o.position=gl_Position;o.normal=_rrpS_Normal;o.view=_rrpS_View;o.color=_Out_Color;return o;}

VS_OUTPUT main(VS_INPUT input){
_Position=input.position;_Normal=input.normal;_GlobalColor=input.color;_BoneWeight=input.weights;_BoneIndices=input.indices;
int4 _BlendIndexArray5657 = ivec4_ctor_float4(_BoneIndices);
float4x4 _Btl5658 = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
(_Btl5658[0] = (_Bones[(_BlendIndexArray5657.x * 3)] * _BoneWeight.x));
(_Btl5658[1] = (_Bones[((_BlendIndexArray5657.x * 3) + 1)] * _BoneWeight.x));
(_Btl5658[2] = (_Bones[((_BlendIndexArray5657.x * 3) + 2)] * _BoneWeight.x));
(_Btl5658[3] = float4(0.0, 0.0, 0.0, 1.0));
(_Btl5658[0] += (_Bones[(_BlendIndexArray5657.y * 3)] * _BoneWeight.y));
(_Btl5658[1] += (_Bones[((_BlendIndexArray5657.y * 3) + 1)] * _BoneWeight.y));
(_Btl5658[2] += (_Bones[((_BlendIndexArray5657.y * 3) + 2)] * _BoneWeight.y));
(_Btl5658[0] += (_Bones[(_BlendIndexArray5657.z * 3)] * _BoneWeight.z));
(_Btl5658[1] += (_Bones[((_BlendIndexArray5657.z * 3) + 1)] * _BoneWeight.z));
(_Btl5658[2] += (_Bones[((_BlendIndexArray5657.z * 3) + 2)] * _BoneWeight.z));
float4 _WorldPos5659 = mul(transpose(_ObjMatrix), mul(vec4_ctor(_Position, 1.0), transpose(_Btl5658)));
float4 _ViewPos5660 = mul(transpose(_ViewMatrix), _WorldPos5659);
(gl_Position = mul(transpose(_ProjMatrix), _ViewPos5660));
float3 _WorldNormal5661 = f_rrpN_Transform(mat3_ctor(_ObjMatrix), mul(_Normal, transpose(mat3_ctor(_Btl5658))));
float _rrpS_NS5662 = max(max(abs(_WorldNormal5661.x), abs(_WorldNormal5661.y)), abs(_WorldNormal5661.z));
if ((_rrpS_NS5662 > 0.0))
{
(_WorldNormal5661 /= _rrpS_NS5662);
(_WorldNormal5661 *= rsqrt(dot(_WorldNormal5661, _WorldNormal5661)));
}
(_rrpS_Normal = _WorldNormal5661);
(_rrpS_View = (_WorldPos5659.xyz - _CameraPosition.xyz));
(_Out_Color = vec4_ctor(0.0, 0.0, 0.0, clamp((_MaterialAmbient.w * _GlobalColor.w), 0.0, 1.0)));
return generateOutput(input);
}

