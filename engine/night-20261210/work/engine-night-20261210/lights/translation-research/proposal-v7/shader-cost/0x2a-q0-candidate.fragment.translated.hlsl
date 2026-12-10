// INITIAL HLSL BEGIN

#pragma warning( disable: 3556 3571 )
// Uniforms

uniform float3 _rrpR_CameraOrigin : register(c0);
uniform float4 _MaterialEmissive : register(c1);
uniform float4 _MaterialDiffuse : register(c2);
uniform float3 _DirLightDirection : register(c3);
uniform float3 _DirLightDiffuseColor : register(c4);
uniform float3 _DirLight2Direction : register(c5);
uniform float3 _DirLight2DiffuseColor : register(c6);
uniform float3 _DirLight3Direction : register(c7);
uniform float3 _DirLight3DiffuseColor : register(c8);
uniform float4 _rrpH_Spot1 : register(c9);
uniform float4 _rrpH_Spot2 : register(c10);
uniform float4 _rrpH_Spot3 : register(c11);
uniform float4 _rrpH_Cone : register(c12);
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


float3 f_rrpW_Curve(in float3 _c)
{
return clamp(_c, 0.0, 1.0);
}
@@ PIXEL OUTPUT @@

PS_OUTPUT main(@@ PIXEL MAIN PARAMETERS @@){
@@ MAIN PROLOGUE @@
float4 _fcolor5646 = {0, 0, 0, 0};
float4 _diffuseColor5647 = gl_texture2D(_Diffuse, _Out_Tex0, -0.18000001);
(_fcolor5646 = _diffuseColor5647);
float4 _rrpW_Color5648 = _Out_Color;
float _rrpW_Code5649 = (-128.0 * _MaterialEmissive.w);
float _rrpW_Round5650 = floor((_rrpW_Code5649 + 0.5));
if ((((_rrpW_Round5650 >= 1.0) && (_rrpW_Round5650 <= 64.0)) && (abs((_rrpW_Code5649 - _rrpW_Round5650)) < 0.001)))
{
float _rrpW_Packed5651 = (_rrpW_Round5650 - 1.0);
float _rrpW_Mask5652 = mod_emu(_rrpW_Packed5651, 8.0);
float _rrpW_Valid5653 = floor((_rrpW_Packed5651 * 0.125));
bool _rrpW_Subset5654 = (((mod_emu(_rrpW_Mask5652, 2.0) <= mod_emu(_rrpW_Valid5653, 2.0)) && (mod_emu(floor((_rrpW_Mask5652 * 0.5)), 2.0) <= mod_emu(floor((_rrpW_Valid5653 * 0.5)), 2.0))) && (mod_emu(floor((_rrpW_Mask5652 * 0.25)), 2.0) <= mod_emu(floor((_rrpW_Valid5653 * 0.25)), 2.0)));
float3 _rrpR_N5655 = cross(ddx(_rrpR_World.xyz), ddy(_rrpR_World.xyz));
float _rrpR_NS5656 = max(max(abs(_rrpR_N5655.x), abs(_rrpR_N5655.y)), abs(_rrpR_N5655.z));
float _rrpW_Coverage5657 = clamp((_fcolor5646.w * _Out_Color.w), 0.0, 1.0);
if (((((_rrpW_Subset5654 && (_rrpW_Mask5652 > 0.0)) && (_rrpR_World.w > 1e-12)) && (_rrpR_NS5656 > 9.9999997e-21)) && (_rrpW_Coverage5657 > 0.0)))
{
if ((_rrpR_NS5656 > 9.9999997e-21))
{
(_rrpR_N5655 /= _rrpR_NS5656);
(_rrpR_N5655 /= sqrt(dot(_rrpR_N5655, _rrpR_N5655)));
if ((!gl_FrontFacing))
{
(_rrpR_N5655 = (-_rrpR_N5655));
}
}
float3 _rrpW_D5658 = {0.0, 0.0, 0.0};
float _rrpH_Mask5659 = floor((_rrpH_Cone.w + 0.5));
bool _rrpH_MaskOK5660 = (((_rrpH_Mask5659 >= 0.0) && (_rrpH_Mask5659 <= 7.0)) && (abs((_rrpH_Cone.w - _rrpH_Mask5659)) < 0.001));
if ((mod_emu(_rrpW_Mask5652, 2.0) > 0.0))
{
if ((_rrpR_NS5656 > 9.9999997e-21))
{
float _rrpW_Radius5661 = _MaterialEmissive.x;
if (((_rrpW_Radius5661 > 9.9999997e-05) && (_rrpW_Radius5661 <= 4096.0)))
{
float3 _rrpR_Light5662 = (_DirLightDirection - _rrpR_CameraOrigin);
float3 _rrpW_To5663 = (_rrpR_Light5662 - _rrpR_World.xyz);
float _rrpW_D25664 = dot(_rrpW_To5663, _rrpW_To5663);
float _rrpW_R25665 = (_rrpW_Radius5661 * _rrpW_Radius5661);
if (((_rrpW_D25664 > 9.9999999e-09) && (_rrpW_D25664 < _rrpW_R25665)))
{
float _rrpW_Att5666 = (1.0 - (_rrpW_D25664 / _rrpW_R25665));
(_rrpW_Att5666 *= _rrpW_Att5666);
float _rrpH_Weight5667 = {0.0};
if (_rrpH_MaskOK5660)
{
(_rrpH_Weight5667 = 1.0);
if ((mod_emu(_rrpH_Mask5659, 2.0) > 0.0))
{
(_rrpH_Weight5667 = 0.0);
float _rrpH_Inner5668 = _rrpH_Cone.x;
float _rrpH_Outer5669 = _rrpH_Spot1.w;
float3 _rrpH_Axis5670 = _rrpH_Spot1.xyz;
float _rrpH_Scale5671 = max(max(abs(_rrpH_Axis5670.x), abs(_rrpH_Axis5670.y)), abs(_rrpH_Axis5670.z));
if ((((((_rrpH_Scale5671 > 1e-12) && (_rrpH_Scale5671 <= 999999995904.0)) && (_rrpH_Outer5669 >= -1.0)) && (_rrpH_Inner5668 <= 1.0)) && ((_rrpH_Inner5668 - _rrpH_Outer5669) >= 9.9999997e-05)))
{
(_rrpH_Axis5670 /= _rrpH_Scale5671);
(_rrpH_Axis5670 /= sqrt(dot(_rrpH_Axis5670, _rrpH_Axis5670)));
float _rrpH_Cos5672 = dot(((-_rrpW_To5663) / sqrt(_rrpW_D25664)), _rrpH_Axis5670);
float _rrpH_T5673 = clamp(((_rrpH_Cos5672 - _rrpH_Outer5669) / (_rrpH_Inner5668 - _rrpH_Outer5669)), 0.0, 1.0);
(_rrpH_Weight5667 = ((_rrpH_T5673 * _rrpH_T5673) * (3.0 - (2.0 * _rrpH_T5673))));
}
}
}
(_rrpW_Att5666 *= _rrpH_Weight5667);
(_rrpW_D5658 += ((max(dot(_rrpR_N5655, (_rrpW_To5663 / sqrt(_rrpW_D25664))), 0.0) * max(_DirLightDiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5666));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5652 * 0.5)), 2.0) > 0.0))
{
if ((_rrpR_NS5656 > 9.9999997e-21))
{
float _rrpW_Radius5674 = _MaterialEmissive.y;
if (((_rrpW_Radius5674 > 9.9999997e-05) && (_rrpW_Radius5674 <= 4096.0)))
{
float3 _rrpR_Light5675 = (_DirLight2Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5676 = (_rrpR_Light5675 - _rrpR_World.xyz);
float _rrpW_D25677 = dot(_rrpW_To5676, _rrpW_To5676);
float _rrpW_R25678 = (_rrpW_Radius5674 * _rrpW_Radius5674);
if (((_rrpW_D25677 > 9.9999999e-09) && (_rrpW_D25677 < _rrpW_R25678)))
{
float _rrpW_Att5679 = (1.0 - (_rrpW_D25677 / _rrpW_R25678));
(_rrpW_Att5679 *= _rrpW_Att5679);
float _rrpH_Weight5680 = {0.0};
if (_rrpH_MaskOK5660)
{
(_rrpH_Weight5680 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5659 * 0.5)), 2.0) > 0.0))
{
(_rrpH_Weight5680 = 0.0);
float _rrpH_Inner5681 = _rrpH_Cone.y;
float _rrpH_Outer5682 = _rrpH_Spot2.w;
float3 _rrpH_Axis5683 = _rrpH_Spot2.xyz;
float _rrpH_Scale5684 = max(max(abs(_rrpH_Axis5683.x), abs(_rrpH_Axis5683.y)), abs(_rrpH_Axis5683.z));
if ((((((_rrpH_Scale5684 > 1e-12) && (_rrpH_Scale5684 <= 999999995904.0)) && (_rrpH_Outer5682 >= -1.0)) && (_rrpH_Inner5681 <= 1.0)) && ((_rrpH_Inner5681 - _rrpH_Outer5682) >= 9.9999997e-05)))
{
(_rrpH_Axis5683 /= _rrpH_Scale5684);
(_rrpH_Axis5683 /= sqrt(dot(_rrpH_Axis5683, _rrpH_Axis5683)));
float _rrpH_Cos5685 = dot(((-_rrpW_To5676) / sqrt(_rrpW_D25677)), _rrpH_Axis5683);
float _rrpH_T5686 = clamp(((_rrpH_Cos5685 - _rrpH_Outer5682) / (_rrpH_Inner5681 - _rrpH_Outer5682)), 0.0, 1.0);
(_rrpH_Weight5680 = ((_rrpH_T5686 * _rrpH_T5686) * (3.0 - (2.0 * _rrpH_T5686))));
}
}
}
(_rrpW_Att5679 *= _rrpH_Weight5680);
(_rrpW_D5658 += ((max(dot(_rrpR_N5655, (_rrpW_To5676 / sqrt(_rrpW_D25677))), 0.0) * max(_DirLight2DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5679));
}
}
}
}
if ((mod_emu(floor((_rrpW_Mask5652 * 0.25)), 2.0) > 0.0))
{
if ((_rrpR_NS5656 > 9.9999997e-21))
{
float _rrpW_Radius5687 = _MaterialEmissive.z;
if (((_rrpW_Radius5687 > 9.9999997e-05) && (_rrpW_Radius5687 <= 4096.0)))
{
float3 _rrpR_Light5688 = (_DirLight3Direction - _rrpR_CameraOrigin);
float3 _rrpW_To5689 = (_rrpR_Light5688 - _rrpR_World.xyz);
float _rrpW_D25690 = dot(_rrpW_To5689, _rrpW_To5689);
float _rrpW_R25691 = (_rrpW_Radius5687 * _rrpW_Radius5687);
if (((_rrpW_D25690 > 9.9999999e-09) && (_rrpW_D25690 < _rrpW_R25691)))
{
float _rrpW_Att5692 = (1.0 - (_rrpW_D25690 / _rrpW_R25691));
(_rrpW_Att5692 *= _rrpW_Att5692);
float _rrpH_Weight5693 = {0.0};
if (_rrpH_MaskOK5660)
{
(_rrpH_Weight5693 = 1.0);
if ((mod_emu(floor((_rrpH_Mask5659 * 0.25)), 2.0) > 0.0))
{
(_rrpH_Weight5693 = 0.0);
float _rrpH_Inner5694 = _rrpH_Cone.z;
float _rrpH_Outer5695 = _rrpH_Spot3.w;
float3 _rrpH_Axis5696 = _rrpH_Spot3.xyz;
float _rrpH_Scale5697 = max(max(abs(_rrpH_Axis5696.x), abs(_rrpH_Axis5696.y)), abs(_rrpH_Axis5696.z));
if ((((((_rrpH_Scale5697 > 1e-12) && (_rrpH_Scale5697 <= 999999995904.0)) && (_rrpH_Outer5695 >= -1.0)) && (_rrpH_Inner5694 <= 1.0)) && ((_rrpH_Inner5694 - _rrpH_Outer5695) >= 9.9999997e-05)))
{
(_rrpH_Axis5696 /= _rrpH_Scale5697);
(_rrpH_Axis5696 /= sqrt(dot(_rrpH_Axis5696, _rrpH_Axis5696)));
float _rrpH_Cos5698 = dot(((-_rrpW_To5689) / sqrt(_rrpW_D25690)), _rrpH_Axis5696);
float _rrpH_T5699 = clamp(((_rrpH_Cos5698 - _rrpH_Outer5695) / (_rrpH_Inner5694 - _rrpH_Outer5695)), 0.0, 1.0);
(_rrpH_Weight5693 = ((_rrpH_T5699 * _rrpH_T5699) * (3.0 - (2.0 * _rrpH_T5699))));
}
}
}
(_rrpW_Att5692 *= _rrpH_Weight5693);
(_rrpW_D5658 += ((max(dot(_rrpR_N5655, (_rrpW_To5689 / sqrt(_rrpW_D25690))), 0.0) * max(_DirLight3DiffuseColor, float3(0.0, 0.0, 0.0))) * _rrpW_Att5692));
}
}
}
}
(_rrpW_D5658 *= max(_MaterialDiffuse.xyz, float3(0.0, 0.0, 0.0)));
if (any((_rrpW_D5658 > float3(0.0, 0.0, 0.0))))
{
(_rrpW_Color5648.xyz = clamp((_Out_Color.xyz + ((f_rrpW_Curve((_rrpW_Base + _rrpW_D5658)) - f_rrpW_Curve(_rrpW_Base)) * _rrpW_Coverage5657)), 0.0, 1.0));
}
}
}
(_fcolor5646 *= _rrpW_Color5648);
(gl_Color[0] = _fcolor5646);
return generateOutput();
}

// GLSL
//
// #version 100
// #extension GL_OES_standard_derivatives : require
// precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying lowp vec4 Out_Color;varying highp vec3 rrpW_Base;
// varying highp vec4 rrpR_World;
// uniform highp vec3 rrpR_CameraOrigin;
// uniform highp vec4 MaterialEmissive;uniform lowp vec4 MaterialDiffuse;
// uniform highp vec3 DirLightDirection;uniform lowp vec3 DirLightDiffuseColor;
// uniform highp vec3 DirLight2Direction;uniform lowp vec3 DirLight2DiffuseColor;
// uniform highp vec3 DirLight3Direction;uniform lowp vec3 DirLight3DiffuseColor;
// uniform highp vec4 rrpH_Spot1;uniform highp vec4 rrpH_Spot2;uniform highp vec4 rrpH_Spot3;uniform highp vec4 rrpH_Cone;
// highp vec3 rrpW_Curve(highp vec3 c){return clamp(c,0.,1.);}
// void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;lowp vec4 rrpW_Color=Out_Color;highp float rrpW_Code=-128.*MaterialEmissive.w;highp float rrpW_Round=floor(rrpW_Code+.5);if(rrpW_Round>=1.&&rrpW_Round<=64.&&abs(rrpW_Code-rrpW_Round)<.001){highp float rrpW_Packed=rrpW_Round-1.;highp float rrpW_Mask=mod(rrpW_Packed,8.);highp float rrpW_Valid=floor(rrpW_Packed*.125);bool rrpW_Subset=mod(rrpW_Mask,2.)<=mod(rrpW_Valid,2.)&&mod(floor(rrpW_Mask*.5),2.)<=mod(floor(rrpW_Valid*.5),2.)&&mod(floor(rrpW_Mask*.25),2.)<=mod(floor(rrpW_Valid*.25),2.);highp vec3 rrpR_N=cross(dFdx(rrpR_World.xyz),dFdy(rrpR_World.xyz));highp float rrpR_NS=max(max(abs(rrpR_N.x),abs(rrpR_N.y)),abs(rrpR_N.z));highp float rrpW_Coverage=clamp(fcolor.a*Out_Color.a,0.,1.);if(rrpW_Subset&&rrpW_Mask>0.&&rrpR_World.w>1.e-12&&rrpR_NS>1.e-20&&rrpW_Coverage>0.){if(rrpR_NS>1.e-20){rrpR_N/=rrpR_NS;rrpR_N/=sqrt(dot(rrpR_N,rrpR_N));if(!gl_FrontFacing)rrpR_N=-rrpR_N;}highp vec3 rrpW_D=vec3(0.);highp float rrpH_Mask=floor(rrpH_Cone.w+.5);bool rrpH_MaskOK=rrpH_Mask>=0.&&rrpH_Mask<=7.&&abs(rrpH_Cone.w-rrpH_Mask)<.001;if(mod(rrpW_Mask,2.)>0.){if(rrpR_NS>1.e-20){highp float rrpW_Radius=MaterialEmissive.x;if(rrpW_Radius>1.e-4&&rrpW_Radius<=4096.){highp vec3 rrpR_Light=DirLightDirection-rrpR_CameraOrigin;highp vec3 rrpW_To=rrpR_Light-rrpR_World.xyz;highp float rrpW_D2=dot(rrpW_To,rrpW_To);highp float rrpW_R2=rrpW_Radius*rrpW_Radius;if(rrpW_D2>1.e-8&&rrpW_D2<rrpW_R2){highp float rrpW_Att=1.-rrpW_D2/rrpW_R2;rrpW_Att*=rrpW_Att;highp float rrpH_Weight=0.;if(rrpH_MaskOK){rrpH_Weight=1.;if(mod(rrpH_Mask,2.)>0.){rrpH_Weight=0.;highp float rrpH_Inner=rrpH_Cone.x;highp float rrpH_Outer=rrpH_Spot1.w;highp vec3 rrpH_Axis=rrpH_Spot1.xyz;highp float rrpH_Scale=max(max(abs(rrpH_Axis.x),abs(rrpH_Axis.y)),abs(rrpH_Axis.z));if(rrpH_Scale>1.e-12&&rrpH_Scale<=1.e12&&rrpH_Outer>=-1.&&rrpH_Inner<=1.&&rrpH_Inner-rrpH_Outer>=1.e-4){rrpH_Axis/=rrpH_Scale;rrpH_Axis/=sqrt(dot(rrpH_Axis,rrpH_Axis));highp float rrpH_Cos=dot(-rrpW_To/sqrt(rrpW_D2),rrpH_Axis);highp float rrpH_T=clamp((rrpH_Cos-rrpH_Outer)/(rrpH_Inner-rrpH_Outer),0.,1.);rrpH_Weight=rrpH_T*rrpH_T*(3.-2.*rrpH_T);}}}rrpW_Att*=rrpH_Weight;rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLightDiffuseColor,vec3(0.))*rrpW_Att;}}}}if(mod(floor(rrpW_Mask*.5),2.)>0.){if(rrpR_NS>1.e-20){highp float rrpW_Radius=MaterialEmissive.y;if(rrpW_Radius>1.e-4&&rrpW_Radius<=4096.){highp vec3 rrpR_Light=DirLight2Direction-rrpR_CameraOrigin;highp vec3 rrpW_To=rrpR_Light-rrpR_World.xyz;highp float rrpW_D2=dot(rrpW_To,rrpW_To);highp float rrpW_R2=rrpW_Radius*rrpW_Radius;if(rrpW_D2>1.e-8&&rrpW_D2<rrpW_R2){highp float rrpW_Att=1.-rrpW_D2/rrpW_R2;rrpW_Att*=rrpW_Att;highp float rrpH_Weight=0.;if(rrpH_MaskOK){rrpH_Weight=1.;if(mod(floor(rrpH_Mask*.5),2.)>0.){rrpH_Weight=0.;highp float rrpH_Inner=rrpH_Cone.y;highp float rrpH_Outer=rrpH_Spot2.w;highp vec3 rrpH_Axis=rrpH_Spot2.xyz;highp float rrpH_Scale=max(max(abs(rrpH_Axis.x),abs(rrpH_Axis.y)),abs(rrpH_Axis.z));if(rrpH_Scale>1.e-12&&rrpH_Scale<=1.e12&&rrpH_Outer>=-1.&&rrpH_Inner<=1.&&rrpH_Inner-rrpH_Outer>=1.e-4){rrpH_Axis/=rrpH_Scale;rrpH_Axis/=sqrt(dot(rrpH_Axis,rrpH_Axis));highp float rrpH_Cos=dot(-rrpW_To/sqrt(rrpW_D2),rrpH_Axis);highp float rrpH_T=clamp((rrpH_Cos-rrpH_Outer)/(rrpH_Inner-rrpH_Outer),0.,1.);rrpH_Weight=rrpH_T*rrpH_T*(3.-2.*rrpH_T);}}}rrpW_Att*=rrpH_Weight;rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight2DiffuseColor,vec3(0.))*rrpW_Att;}}}}if(mod(floor(rrpW_Mask*.25),2.)>0.){if(rrpR_NS>1.e-20){highp float rrpW_Radius=MaterialEmissive.z;if(rrpW_Radius>1.e-4&&rrpW_Radius<=4096.){highp vec3 rrpR_Light=DirLight3Direction-rrpR_CameraOrigin;highp vec3 rrpW_To=rrpR_Light-rrpR_World.xyz;highp float rrpW_D2=dot(rrpW_To,rrpW_To);highp float rrpW_R2=rrpW_Radius*rrpW_Radius;if(rrpW_D2>1.e-8&&rrpW_D2<rrpW_R2){highp float rrpW_Att=1.-rrpW_D2/rrpW_R2;rrpW_Att*=rrpW_Att;highp float rrpH_Weight=0.;if(rrpH_MaskOK){rrpH_Weight=1.;if(mod(floor(rrpH_Mask*.25),2.)>0.){rrpH_Weight=0.;highp float rrpH_Inner=rrpH_Cone.z;highp float rrpH_Outer=rrpH_Spot3.w;highp vec3 rrpH_Axis=rrpH_Spot3.xyz;highp float rrpH_Scale=max(max(abs(rrpH_Axis.x),abs(rrpH_Axis.y)),abs(rrpH_Axis.z));if(rrpH_Scale>1.e-12&&rrpH_Scale<=1.e12&&rrpH_Outer>=-1.&&rrpH_Inner<=1.&&rrpH_Inner-rrpH_Outer>=1.e-4){rrpH_Axis/=rrpH_Scale;rrpH_Axis/=sqrt(dot(rrpH_Axis,rrpH_Axis));highp float rrpH_Cos=dot(-rrpW_To/sqrt(rrpW_D2),rrpH_Axis);highp float rrpH_T=clamp((rrpH_Cos-rrpH_Outer)/(rrpH_Inner-rrpH_Outer),0.,1.);rrpH_Weight=rrpH_T*rrpH_T*(3.-2.*rrpH_T);}}}rrpW_Att*=rrpH_Weight;rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight3DiffuseColor,vec3(0.))*rrpW_Att;}}}}rrpW_D*=max(MaterialDiffuse.rgb,vec3(0.));if(any(greaterThan(rrpW_D,vec3(0.))))rrpW_Color.rgb=clamp(Out_Color.rgb+(rrpW_Curve(rrpW_Base+rrpW_D)-rrpW_Curve(rrpW_Base))*rrpW_Coverage,0.,1.);}}fcolor *= rrpW_Color;gl_FragColor = fcolor;}

// INITIAL HLSL END



// FRAGMENT SHADER END
