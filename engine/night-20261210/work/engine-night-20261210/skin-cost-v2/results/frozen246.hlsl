// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
float3 vec3_ctor(float x0, float x1, float x2)
{
    return float3(x0, x1, x2);
}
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
static float2 _TexCoord0 = {0, 0};
static float4 _GlobalColor = {0, 0, 0, 0};
static float4 _BoneWeight = {0, 0, 0, 0};
static float4 _BoneIndices = {0, 0, 0, 0};

static float4 gl_Position = float4(0, 0, 0, 0);

// Varyings
static  float2 _Out_Tex0 = {0, 0};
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
float3 _magnitude5658 = max(max(abs(_m[0]), abs(_m[1])), abs(_m[2]));
float _scale5659 = max(max(_magnitude5658.x, _magnitude5658.y), _magnitude5658.z);
if ((!(_scale5659 > 0.0)))
{
return float3(0.0, 0.0, 0.0);
}
float3x3 _a5660 = (_m / max(_scale5659, 9.9999997e-21));
float3 _c05661 = cross(_a5660[1], _a5660[2]);
float3 _c15662 = cross(_a5660[2], _a5660[0]);
float3 _c25663 = cross(_a5660[0], _a5660[1]);
float _determinant5664 = dot(_a5660[0], _c05661);
if ((abs(_determinant5664) > 0.0))
{
float s163c = {0};
if ((_determinant5664 < 0.0))
{
(s163c = -1.0);
}
else
{
(s163c = 1.0);
}
return (mul(transpose(mat3_ctor(_c05661, _c15662, _c25663)), _n) * s163c);
}
return mul(transpose(_a5660), _n);
}
float3 f_rrpN_SkinTransform(in float3x3 _objectMatrix, in float3x3 _boneRows, in float3 _normal)
{
float3 _result5669 = {0.0, 0.0, 0.0};
bool _corrected5670 = {false};
float3 _om5671 = max(max(abs(_objectMatrix[0]), abs(_objectMatrix[1])), abs(_objectMatrix[2]));
float3 _bm5672 = max(max(abs(_boneRows[0]), abs(_boneRows[1])), abs(_boneRows[2]));
float _os5673 = max(max(_om5671.x, _om5671.y), _om5671.z);
float _bs5674 = max(max(_bm5672.x, _bm5672.y), _bm5672.z);
if (((_os5673 > 0.0) && (_bs5674 > 0.0)))
{
float3x3 _b5675 = (_boneRows / _bs5674);
float3x3 _bt5676 = mat3_ctor(vec3_ctor(_b5675[0].x, _b5675[1].x, _b5675[2].x), vec3_ctor(_b5675[0].y, _b5675[1].y, _b5675[2].y), vec3_ctor(_b5675[0].z, _b5675[1].z, _b5675[2].z));
float3x3 _combined5677 = transpose(mul(transpose((_objectMatrix / _os5673)), transpose(_bt5676)));
float3 _mm5678 = max(max(abs(_combined5677[0]), abs(_combined5677[1])), abs(_combined5677[2]));
float _ms5679 = max(max(_mm5678.x, _mm5678.y), _mm5678.z);
if ((_ms5679 > 0.0))
{
float3x3 _a5680 = (_combined5677 / _ms5679);
float3 _c05681 = cross(_a5680[1], _a5680[2]);
float3 _c15682 = cross(_a5680[2], _a5680[0]);
float3 _c25683 = cross(_a5680[0], _a5680[1]);
float _determinant5684 = dot(_a5680[0], _c05681);
if ((abs(_determinant5684) > 1e-06))
{
float s163d = {0};
if ((_determinant5684 < 0.0))
{
(s163d = -1.0);
}
else
{
(s163d = 1.0);
}
(_result5669 = (mul(transpose(mat3_ctor(_c05681, _c15682, _c25683)), _normal) * s163d));
(_corrected5670 = true);
}
}
}
if ((!_corrected5670))
{
(_result5669 = f_rrpN_Transform(_objectMatrix, mul(_normal, transpose(_boneRows))));
}
return _result5669;
}
struct VS_INPUT{float3 position:POSITION0;float3 normal:NORMAL0;float4 color:COLOR0;float2 uv:TEXCOORD0;float4 weights:BLENDWEIGHT0;float4 indices:BLENDINDICES0;};

struct VS_OUTPUT{float4 position:SV_POSITION;float3 normal:TEXCOORD0;float3 view:TEXCOORD1;float4 color:COLOR0;float2 uv:TEXCOORD2;};VS_OUTPUT generateOutput(VS_INPUT input){VS_OUTPUT o;o.position=gl_Position;o.normal=_rrpS_Normal;o.view=_rrpS_View;o.color=_Out_Color;o.uv=_Out_Tex0;return o;}

VS_OUTPUT main(VS_INPUT input){
_Position=input.position;_Normal=input.normal;_GlobalColor=input.color;_TexCoord0=input.uv;_BoneWeight=input.weights;_BoneIndices=input.indices;
int4 _BlendIndexArray5686 = ivec4_ctor_float4(_BoneIndices);
float4x4 _Btl5687 = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
(_Btl5687[0] = (_Bones[(_BlendIndexArray5686.x * 3)] * _BoneWeight.x));
(_Btl5687[1] = (_Bones[((_BlendIndexArray5686.x * 3) + 1)] * _BoneWeight.x));
(_Btl5687[2] = (_Bones[((_BlendIndexArray5686.x * 3) + 2)] * _BoneWeight.x));
(_Btl5687[3] = float4(0.0, 0.0, 0.0, 1.0));
(_Btl5687[0] += (_Bones[(_BlendIndexArray5686.y * 3)] * _BoneWeight.y));
(_Btl5687[1] += (_Bones[((_BlendIndexArray5686.y * 3) + 1)] * _BoneWeight.y));
(_Btl5687[2] += (_Bones[((_BlendIndexArray5686.y * 3) + 2)] * _BoneWeight.y));
(_Btl5687[0] += (_Bones[(_BlendIndexArray5686.z * 3)] * _BoneWeight.z));
(_Btl5687[1] += (_Bones[((_BlendIndexArray5686.z * 3) + 1)] * _BoneWeight.z));
(_Btl5687[2] += (_Bones[((_BlendIndexArray5686.z * 3) + 2)] * _BoneWeight.z));
(_Btl5687[0] += (_Bones[(_BlendIndexArray5686.w * 3)] * _BoneWeight.w));
(_Btl5687[1] += (_Bones[((_BlendIndexArray5686.w * 3) + 1)] * _BoneWeight.w));
(_Btl5687[2] += (_Bones[((_BlendIndexArray5686.w * 3) + 2)] * _BoneWeight.w));
float4 _WorldPos5688 = mul(transpose(_ObjMatrix), mul(vec4_ctor(_Position, 1.0), transpose(_Btl5687)));
float4 _ViewPos5689 = mul(transpose(_ViewMatrix), _WorldPos5688);
(gl_Position = mul(transpose(_ProjMatrix), _ViewPos5689));
float3 _WorldNormal5690 = f_rrpN_SkinTransform(mat3_ctor(_ObjMatrix), mat3_ctor(_Btl5687), _Normal);
float _rrpS_NS5691 = max(max(abs(_WorldNormal5690.x), abs(_WorldNormal5690.y)), abs(_WorldNormal5690.z));
if ((_rrpS_NS5691 > 0.0))
{
(_WorldNormal5690 /= _rrpS_NS5691);
(_WorldNormal5690 *= rsqrt(dot(_WorldNormal5690, _WorldNormal5690)));
}
(_Out_Tex0 = _TexCoord0);
(_rrpS_Normal = _WorldNormal5690);
(_rrpS_View = (_WorldPos5688.xyz - _CameraPosition.xyz));
(_Out_Color = vec4_ctor(0.0, 0.0, 0.0, clamp((_MaterialAmbient.w * _GlobalColor.w), 0.0, 1.0)));
return generateOutput(input);
}

