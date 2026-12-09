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
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;
varying highp vec3 rrpD_Normal;varying highp vec3 rrpD_Base;varying highp vec3 rrpD_Gouraud;
float rrWrap(float d){return max((d+.12)/1.12,0.);}
vec3 rrShoulder(vec3 c){vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}

// Inverse-transpose normal direction without inverse()/transpose() (ESSL100).
// Common matrix scaling bounds the cofactors; determinant sign handles mirrors.
vec3 rrpN_Transform(mat3 m,vec3 n) {
    vec3 magnitude=max(max(abs(m[0]),abs(m[1])),abs(m[2]));
    float scale=max(max(magnitude.x,magnitude.y),magnitude.z);
    if(!(scale>0.0))return vec3(0.0);
    mat3 a=m/max(scale,1.0e-20);
    vec3 c0=cross(a[1],a[2]);
    vec3 c1=cross(a[2],a[0]);
    vec3 c2=cross(a[0],a[1]);
    float determinant=dot(a[0],c0);
    if(abs(determinant)>0.0) {
        return (mat3(c0,c1,c2)*n)*(determinant<0.0?-1.0:1.0);
    }
    // Numerically singular/underflowing transforms lack a reliable inverse.
    // Keep the finite legacy
    // direction rather than inventing a surface normal or dividing by zero.
    return a*n;
}
void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal);float rrpD_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpD_NS>0.){WorldNormal/=rrpD_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}rrpD_Normal=WorldNormal;   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;vec3 ambEmissLight = vec3(0.0, 0.0, 0.0);vec3 diffColor = vec3(0.0, 0.0, 0.0);ambEmissLight = AmbientLightColor * MaterialAmbient.xyz + GlobalColor.xyz * MaterialDiffuse.xyz;rrpD_Base=ambEmissLight;diffColor += rrWrap(dot(DirLightDirection,WorldNormal)) * DirLightDiffuseColor;diffColor += max(dot(DirLight2Direction, WorldNormal), 0.0) * DirLight2DiffuseColor;diffColor += max(dot(DirLight3Direction, WorldNormal), 0.0) * DirLight3DiffuseColor;diffColor *= MaterialDiffuse.xyz;rrpD_Gouraud=diffColor;Out_Color = vec4(ambEmissLight + diffColor, MaterialAmbient.w * GlobalColor.w);Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));}