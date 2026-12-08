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
uniform vec3 DirBackLightDirection;uniform lowp vec3 DirLight2DiffuseColor;
uniform vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;
uniform vec3 DirLight3Direction;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[192];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  }