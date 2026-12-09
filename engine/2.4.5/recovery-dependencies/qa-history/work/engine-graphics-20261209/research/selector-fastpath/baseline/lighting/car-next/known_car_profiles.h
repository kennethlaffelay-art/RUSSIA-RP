#pragma once
#include <cstddef>
namespace rrp::materials::car_detail {
struct KnownPair {unsigned flags,quality;const char* vertex;const char* fragment;};
inline constexpr KnownPair knownPairs[]={
{0x1002022,0,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += max(dot(DirLightDirection, WorldNormal), 0.0) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1002022,1,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1002022,2,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1002022,3,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1002422,0,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += max(dot(DirLightDirection, WorldNormal), 0.0) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1002422,1,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1002422,2,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1002422,3,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1006022,0,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += max(dot(DirLightDirection, WorldNormal), 0.0) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1006022,1,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1006022,2,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1006022,3,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x1006422,0,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += max(dot(DirLightDirection, WorldNormal), 0.0) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1006422,1,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1006422,2,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x1006422,3,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x100e022,0,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += max(dot(DirLightDirection, WorldNormal), 0.0) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x100e022,1,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x100e022,2,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x100e022,3,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRPGLSL"},
{0x100e422,0,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += max(dot(DirLightDirection, WorldNormal), 0.0) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x100e422,1,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4(r,F);   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 q=normalize(Out_Refl.xyz);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-   .6*fcolor.g)*Out_Refl.w,0.,.9);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x100e422,2,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
{0x100e422,3,R"RRPGLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
uniform lowp vec3 DirLightDiffuseColor;
uniform vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRPGLSL",R"RRPGLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec4 Out_Refl;uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
vec3 rrUnit(vec3 v){float d=dot(v,v);return d>.00001?v*inversesqrt(d):vec3(0.,0.,1.);}
vec3 rrCoat(vec3 c,vec3 e,float k,float f){float f2=f*f;float w=clamp(k*(.19+.52*f2+.19*f2*f2*f)*mix(1.18,.92,dot(c,vec3(.213,.715,.072))),0.,.84);return sqrt(max(mix(c*c,e*e,w),0.));}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;lowp vec4 env;        vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);vec2 ReflPos=q.xy*(1.+q.z);       ReflPos=.5+.25*ReflPos/max(length(q.xy),.001);      env=texture2D(EnvMap,ReflPos);           fcolor.rgb=rrCoat(fcolor.rgb,env.rgb,EnvMapCoefficient,face);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPGLSL"},
};
inline constexpr std::size_t knownPairCount=sizeof(knownPairs)/sizeof(knownPairs[0]);
}
