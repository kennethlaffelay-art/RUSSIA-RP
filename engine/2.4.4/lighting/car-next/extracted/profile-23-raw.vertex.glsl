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
varying highp vec3 rrpL_View;
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpL_Normal;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=mat3(ObjMatrix)*Normal;float rrpL_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpL_NS>0.){WorldNormal/=rrpL_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpL_Normal=WorldNormal;rrpL_View=WorldPos.xyz-CameraPosition.xyz;   Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  }