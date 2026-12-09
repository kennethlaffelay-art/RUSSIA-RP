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
uniform highp vec4 Bones[96];
varying mediump vec2 Out_Tex0;
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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

// Skin positions use row-vector Btl, so the local position matrix is its
// explicit ESSL100 transpose. Normalize matrix scales before composition.
// This solves only the constant-weight affine deformation at this vertex.
vec3 rrpN_SkinTransform(mat3 objectMatrix,mat3 boneRows,vec3 normal) {
    vec3 result=vec3(0.0);
    bool corrected=false;
    vec3 om=max(max(abs(objectMatrix[0]),abs(objectMatrix[1])),abs(objectMatrix[2]));
    vec3 bm=max(max(abs(boneRows[0]),abs(boneRows[1])),abs(boneRows[2]));
    float os=max(max(om.x,om.y),om.z),bs=max(max(bm.x,bm.y),bm.z);
    if(os>0.0&&bs>0.0) {
        mat3 b=boneRows/bs;
        mat3 bt=mat3(vec3(b[0].x,b[1].x,b[2].x),vec3(b[0].y,b[1].y,b[2].y),vec3(b[0].z,b[1].z,b[2].z));
        mat3 combined=(objectMatrix/os)*bt;
        vec3 mm=max(max(abs(combined[0]),abs(combined[1])),abs(combined[2]));
        float ms=max(max(mm.x,mm.y),mm.z);
        if(ms>0.0) {
            mat3 a=combined/ms;
            vec3 c0=cross(a[1],a[2]),c1=cross(a[2],a[0]),c2=cross(a[0],a[1]);
            float determinant=dot(a[0],c0);
            // Conservative dimensionless gate for collapsed/unstable blends.
            if(abs(determinant)>1.0e-6) {
                result=(mat3(c0,c1,c2)*normal)*(determinant<0.0?-1.0:1.0);
                corrected=true;
            }
        }
    }
    // Keep the exact old normal route on a failed matrix gate. It executes
    // only on fallback, not as redundant work on every invertible vertex.
    if(!corrected)result=rrpN_Transform(objectMatrix,normal*boneRows);
    return result;
}
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  }