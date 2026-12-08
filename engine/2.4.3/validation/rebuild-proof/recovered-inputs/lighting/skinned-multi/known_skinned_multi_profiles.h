#pragma once
// Generated exact native MP + Game multi-directional skin pairs; Bones[96] canonical bound.
namespace rrp::materials::skinned_multi_detail {
struct KnownSkinPair {const char* name;const char* vertex;const char* fragment;};
static const KnownSkinPair knownSkinPairs[]={
 {"0x60c2-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe0c2-quality0",R"RRP_SKIN(#version 100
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
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6142-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe142-quality0",R"RRP_SKIN(#version 100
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
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x60e2-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x60e2-quality1",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x60e2-quality2",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x60e2-quality3",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe0e2-quality0",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe0e2-quality1",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe0e2-quality2",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe0e2-quality3",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6162-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6162-quality1",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6162-quality2",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6162-quality3",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe162-quality0",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe162-quality1",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe162-quality2",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe162-quality3",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x64c2-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe4c2-quality0",R"RRP_SKIN(#version 100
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
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6542-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe542-quality0",R"RRP_SKIN(#version 100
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
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;fcolor = Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x64e2-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x64e2-quality1",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x64e2-quality2",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x64e2-quality3",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe4e2-quality0",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe4e2-quality1",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe4e2-quality2",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe4e2-quality3",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6562-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6562-quality1",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6562-quality2",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6562-quality3",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe562-quality0",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe562-quality1",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe562-quality2",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0xe562-quality3",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRP_SKIN"},
 {"0x6166-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6166-quality1",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6166-quality2",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6166-quality3",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe166-quality0",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe166-quality1",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe166-quality2",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe166-quality3",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6566-quality0",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6566-quality1",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6566-quality2",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0x6566-quality3",R"RRP_SKIN(#version 100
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
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe566-quality0",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (max(dot(DirLightDirection, WorldNormal), 0.0) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color = clamp(Out_Color, 0.0, 1.0);float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe566-quality1",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe566-quality2",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
 {"0xe566-quality3",R"RRP_SKIN(#version 100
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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying mediump vec3 vE;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;float rrWrap(float d){return max((d+.30)/1.30,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;     F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);       vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);            vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;  diffColor += (rrWrap(dot(DirLightDirection,WorldNormal)) + max(dot(DirBackLightDirection, WorldNormal), 0.0)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));float s=max(pow(max(dot(r,DirLightDirection),0.),           10.0), 0.0) * EnvMapCoefficient * 2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);  })RRP_SKIN",R"RRP_SKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump vec3 vE;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying lowp vec3 Out_Spec;uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);   fcolor.xyz += Out_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRP_SKIN"},
};
}
