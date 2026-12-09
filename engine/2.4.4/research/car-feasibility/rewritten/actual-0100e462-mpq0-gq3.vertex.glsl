#version 100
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
varying mediump vec3 vE;      
varying mediump vec4 Out_Refl;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;varying mediump vec3 rrN;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;   vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  }