#pragma once
struct Profile { const char* name; const char* vertex; const char* fragment; bool expectedFragmentCompile{true}; };
static const Profile profiles[]={
{"actual-00000040.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000042.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000046.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP",true},
{"actual-00000062.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000462.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000662.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000840.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000c62.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.35);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00010462.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= vec4(Out_Color.xyz * texture2D(EnvMap, Out_Tex0.xy * DetailTiling, -0.5).xyz * 2.0, Out_Color.w);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",false},
{"actual-00020042.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000040-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000040-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000040-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000040-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000042-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000042-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000042-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000042-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000046-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP",true},
{"actual-00000046-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP",true},
{"actual-00000046-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP",true},
{"actual-00000046-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP",true},
{"actual-00000062-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000062-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000062-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000062-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000462-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000462-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000462-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000462-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000662-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000662-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000662-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000662-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000840-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000840-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000840-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000840-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            })RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;void main() {lowp vec4 fcolor;fcolor = vec4(0.0, 0.0, 0.0, 0.0);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00000c62-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.35);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000c62-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.35);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000c62-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.35);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00000c62-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.35);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",true},
{"actual-00010462-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= vec4(Out_Color.xyz * texture2D(EnvMap, Out_Tex0.xy * DetailTiling, -0.5).xyz * 2.0, Out_Color.w);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",false},
{"actual-00010462-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= vec4(Out_Color.xyz * texture2D(EnvMap, Out_Tex0.xy * DetailTiling, -0.5).xyz * 2.0, Out_Color.w);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",false},
{"actual-00010462-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= vec4(Out_Color.xyz * texture2D(EnvMap, Out_Tex0.xy * DetailTiling, -0.5).xyz * 2.0, Out_Color.w);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",false},
{"actual-00010462-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));})RRP",R"RRP(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= vec4(Out_Color.xyz * texture2D(EnvMap, Out_Tex0.xy * DetailTiling, -0.5).xyz * 2.0, Out_Color.w);fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP",false},
{"actual-00020042-quality0.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00020042-quality1.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00020042-quality2.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
{"actual-00020042-quality3.vertex",R"RRP(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
uniform lowp vec3 AmbientLightColor;
uniform lowp vec4 MaterialEmissive;
uniform lowp vec4 MaterialAmbient;
uniform lowp vec4 MaterialDiffuse;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);})RRP",R"RRP(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   gl_FragColor = fcolor;})RRP",true},
};
