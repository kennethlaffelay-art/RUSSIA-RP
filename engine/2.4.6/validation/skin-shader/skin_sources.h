struct Source{int index;bool wrapped,alphaModulate;const char* oldVertex;const char* oldFragment;const char* newVertex;const char* newFragment;};static const Source sources[]={
{0,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{1,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{2,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{3,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{4,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{5,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{6,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{7,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{8,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{9,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;})RRPSKIN"},
{10,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{11,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
attribute vec4 BoneWeight;
attribute vec4 BoneIndices;
uniform highp vec4 Bones[96];
uniform lowp float EnvMapCoefficient;
varying highp vec3 rrpS_Normal;      
uniform vec3 CameraPosition;
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;fcolor=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{12,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{13,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{14,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{15,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{16,false,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{17,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{18,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{19,true,false,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;})RRPSKIN"},
{20,false,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
uniform lowp float AlphaModulate;void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
uniform lowp float AlphaModulate;void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{21,true,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{22,true,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{23,true,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;float rrWrap(float d){return max((d+.30)/1.30,0.);}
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{24,false,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
uniform lowp float AlphaModulate;void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
varying mediump float Out_FogAmt;uniform vec3 FogDistances;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
uniform lowp float AlphaModulate;void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(max(dot(DirLightDirection,rrpS_N),0.)+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{25,true,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{26,true,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
{27,true,true,R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN",R"RRPSKIN(#version 100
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
uniform vec3 DirBackLightDirection;attribute vec3 Position;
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
void main() {	ivec4 BlendIndexArray = ivec4(BoneIndices);	mat4 Btl        ;	Btl        [0] = Bones[BlendIndexArray.x*3] * BoneWeight.x;	Btl        [1] = Bones[BlendIndexArray.x*3+1] * BoneWeight.x;	Btl        [2] = Bones[BlendIndexArray.x*3+2] * BoneWeight.x;	Btl        [3] = vec4(0.0,0.0,0.0,1.0);	Btl        [0] += Bones[BlendIndexArray.y*3] * BoneWeight.y;	Btl        [1] += Bones[BlendIndexArray.y*3+1] * BoneWeight.y;	Btl        [2] += Bones[BlendIndexArray.y*3+2] * BoneWeight.y;	Btl        [0] += Bones[BlendIndexArray.z*3] * BoneWeight.z;	Btl        [1] += Bones[BlendIndexArray.z*3+1] * BoneWeight.z;	Btl        [2] += Bones[BlendIndexArray.z*3+2] * BoneWeight.z;	Btl        [0] += Bones[BlendIndexArray.w*3] * BoneWeight.w;	Btl        [1] += Bones[BlendIndexArray.w*3+1] * BoneWeight.w;	Btl        [2] += Bones[BlendIndexArray.w*3+2] * BoneWeight.w;	vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl        );	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}   float fogDist = clamp((length(WorldPos.xyz - CameraPosition.xyz) - FogDistances.x) * FogDistances.z, 0.0, 1.0);float fogHeight = clamp((160.0000 - WorldPos.z) / 155.0000, 0.0, 1.0);fogHeight = pow(fogHeight, 1.6000);Out_FogAmt = fogDist * fogHeight;Out_Tex0 = TexCoord0;rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;            Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));  })RRPSKIN",R"RRPSKIN(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying highp vec3 rrpS_Normal;      uniform sampler2D EnvMap;uniform lowp float EnvMapCoefficient;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;varying highp vec3 rrpS_View;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;
highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}
highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
uniform lowp float AlphaModulate;vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.40,0.,1.);return c;}
void main() {highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;highp vec3 rrpS_D=(rrpS_Wrap(dot(DirLightDirection,rrpS_N))+max(dot(DirBackLightDirection,rrpS_N),0.))*DirLightDiffuseColor*MaterialDiffuse.xyz;lowp vec4 rrpS_Color=vec4(rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D),Out_Color.a);highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpS_Color;highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);   fcolor.xyz+=rrpS_Spec;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;gl_FragColor.a *= AlphaModulate;})RRPSKIN"},
};
static const float vertices[]={-0.2290481776f,0.08207879961f,0.146969378f,0.5773502588f,0.5773502588f,0.5773502588f,0.08207879961f,-0.2290481776f,0.146969378f,0.5773502588f,0.5773502588f,0.5773502588f,0.1020620763f,0.1020620763f,-0.2041241527f,0.5773502588f,0.5773502588f,0.5773502588f};
struct SkinCase{const char* name;float object[16],view[16],projection[16],bones[48],weights[4],direction[3],expectedOld[3],expectedNew[3];bool fallback,equivalent;};static const SkinCase cases[]={
{"identity",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.7071067812f,0.4082482905f,0.5773502692f,0.f,-0.7071067812f,0.4082482905f,0.5773502692f,0.f,0.f,-0.8164965809f,0.5773502692f,0.f,-0.f,-0.03500000857f,3.501184218e-18f,1.f},{3.636363713f,0.f,0.f,0.f,0.f,3.720930223f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{0.5773502588f,0.5773502588f,0.5773502588f},{122.3999978f,116.0249979f,107.0999981f},{122.3999978f,116.0249979f,107.0999981f},false,true},
{"rigid90",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.7071067812f,-0.4082482905f,-0.5773502692f,0.f,0.7071067812f,0.4082482905f,0.5773502692f,0.f,0.f,-0.8164965809f,0.5773502692f,0.f,-0.f,-0.03500000857f,-1.092646032e-18f,1.f},{3.636363713f,0.f,0.f,0.f,0.f,3.720930223f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{6.123234263e-17f,-1.f,0.f,0.f,1.f,6.123234263e-17f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{-0.5773502588f,0.5773502588f,0.5773502588f},{122.3999978f,116.0249979f,107.0999981f},{122.3999978f,116.0249979f,107.0999981f},false,true},
{"two-rigid-60-weight0.25",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.8562480259f,0.2776453025f,0.4356057898f,0.f,-0.5165649214f,0.4602194851f,0.7220517346f,0.f,0.f,-0.843274043f,0.5374838495f,0.f,1.387778781e-17f,-0.03388861257f,-4.297104021e-19f,1.f},{4.034183334f,0.f,0.f,0.f,0.f,3.842960211f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.5f,-0.8660253882f,0.f,0.f,0.8660253882f,0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.75f,0.25f,0.f,0.f},{0.4356057942f,0.7220517397f,0.537483871f},{121.8157507f,115.4711804f,106.5887819f},{122.4000021f,116.025002f,107.1000018f},false,false},
{"two-rigid-60-weight0.5",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.9659258243f,0.1351638415f,0.22072163f,0.f,-0.2588190526f,0.5044383083f,0.8237443117f,0.f,0.f,-0.8528028665f,0.5222329662f,0.f,-0.f,-0.03350995694f,-3.078322871e-18f,1.f},{4.198911155f,0.f,0.f,0.f,0.f,3.886384872f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.5f,-0.8660253882f,0.f,0.f,0.8660253882f,0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.5f,0.5f,0.f,0.f},{0.2207216322f,0.823744297f,0.5222329497f},{121.2821657f,114.9653863f,106.121895f},{122.3999975f,116.0249977f,107.0999978f},false,false},
{"two-rigid-60-weight0.75",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.9998150034f,-0.01033813552f,-0.01621980161f,0.f,0.01923431855f,0.5373844136f,0.8431180421f,0.f,0.f,-0.843274045f,0.5374838463f,0.f,-0.f,-0.03388861249f,-1.140463689e-18f,1.f},{4.034183367f,0.f,0.f,0.f,0.f,3.84296022f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.5f,-0.8660253882f,0.f,0.f,0.8660253882f,0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.25f,0.75f,0.f,0.f},{-0.0162198022f,0.8431180716f,0.537483871f},{121.815753f,115.4711826f,106.5887839f},{122.4000047f,116.0250044f,107.1000041f},false,false},
{"two-rigid-90-weight0.25",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.894427191f,0.2182178902f,0.3903600292f,0.f,-0.4472135955f,0.4364357805f,0.7807200584f,0.f,0.f,-0.8728715609f,0.4879500365f,0.f,-0.f,-0.03273951015f,-1.506908009e-18f,1.f},{4.599676693f,0.f,0.f,0.f,0.f,3.97784173f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,6.123234263e-17f,-1.f,0.f,0.f,1.f,6.123234263e-17f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.75f,0.25f,0.f,0.f},{0.3903600276f,0.7807200551f,0.487950027f},{119.4501678f,113.2288049f,104.5188968f},{122.399999f,116.0249991f,107.0999992f},false,false},
{"two-rigid-90-weight0.5",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,-0.f,0.f,0.f,0.4472135955f,0.894427191f,0.f,0.f,-0.894427191f,0.4472135955f,0.f,-0.f,-0.03195049035f,-1.140285018e-18f,1.f},{5.14259488f,0.f,0.f,0.f,0.f,4.076074837f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,6.123234263e-17f,-1.f,0.f,0.f,1.f,6.123234263e-17f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.5f,0.5f,0.f,0.f},{0.f,0.8944271803f,0.4472135901f},{116.1188343f,110.0709783f,101.60398f},{122.3999985f,116.0249986f,107.0999987f},false,false},
{"two-rigid-90-weight0.75",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.894427191f,-0.2182178902f,-0.3903600292f,0.f,0.4472135955f,0.4364357805f,0.7807200584f,0.f,0.f,-0.8728715609f,0.4879500365f,0.f,1.387778781e-17f,-0.03273951015f,2.188610713e-18f,1.f},{4.599676693f,0.f,0.f,0.f,0.f,3.97784173f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,6.123234263e-17f,-1.f,0.f,0.f,1.f,6.123234263e-17f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.25f,0.75f,0.f,0.f},{-0.3903600276f,0.7807200551f,0.487950027f},{119.4501678f,113.2288049f,104.5188968f},{122.399999f,116.0249991f,107.0999992f},false,false},
{"two-rigid-120-weight0.25",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.8996081273f,0.1850111928f,0.39557057f,0.f,-0.4366980848f,0.3811273245f,0.8148844981f,0.f,0.f,-0.9058216276f,0.4236592722f,0.f,-0.f,-0.03154858138f,-3.937115018e-18f,1.f},{5.497665188f,0.f,0.f,0.f,0.f,4.128001452f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,-0.5f,-0.8660253882f,0.f,0.f,0.8660253882f,-0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.75f,0.25f,0.f,0.f},{0.3955705762f,0.8148844838f,0.423659265f},{113.6105722f,107.6933549f,99.40925064f},{122.3999985f,116.0249986f,107.0999987f},false,false},
{"two-rigid-120-weight0.5",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.9659258283f,-0.0862730115f,-0.2440169291f,0.f,0.2588190376f,0.3219752722f,0.9106836058f,0.f,0.f,-0.942809043f,0.3333333293f,0.f,-0.f,-0.03031089651f,-2.435841763e-18f,1.f},{7.272727523f,0.f,0.f,0.f,0.f,4.296560139f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,-0.5f,-0.8660253882f,0.f,0.f,0.8660253882f,-0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.5f,0.5f,0.f,0.f},{-0.2440169305f,0.9106836319f,0.3333333433f},{99.93918396f,94.73401813f,87.44678596f},{122.4000035f,116.0250033f,107.1000031f},false,false},
{"two-rigid-120-weight0.75",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.5607344511f,-0.3507880502f,-0.7500164126f,0.f,0.8279956977f,0.2375603465f,0.5079253946f,0.f,0.f,-0.9058216301f,0.4236592669f,0.f,-0.f,-0.03154858129f,1.393154131e-18f,1.f},{5.497665272f,0.f,0.f,0.f,0.f,4.128001463f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,-0.5f,-0.8660253882f,0.f,0.f,0.8660253882f,-0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{0.25f,0.75f,0.f,0.f},{-0.7500163913f,0.5079253912f,0.423659265f},{113.6105712f,107.693354f,99.40924983f},{122.3999977f,116.0249979f,107.099998f},false,false},
{"bone-nonuniform",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.9701425001f,0.1058512248f,0.2182178902f,0.f,-0.242535625f,0.4234048992f,0.8728715609f,0.f,0.f,-0.8997354108f,0.4364357805f,0.f,0.1336699123f,-0.03176199023f,3.372177129e-18f,1.f},{2.494524927f,0.f,0.f,0.f,0.f,4.100265404f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{2.f,0.f,0.f,0.f,0.f,0.5f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{0.2182178944f,0.8728715777f,0.4364357889f},{69.94285849f,66.30000128f,61.20000118f},{122.4000024f,116.0250022f,107.1000021f},false,false},
{"bone-shear",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.3713906573f,0.5874630317f,0.7189966384f,0.f,-0.9284766985f,0.2349851987f,0.2875986382f,0.f,0.f,-0.7743830724f,0.6327170435f,0.f,0.01637491682f,-0.03690342461f,-5.378718772e-18f,1.f},{4.774779516f,0.f,0.f,0.f,0.f,3.529010955f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.f,0.6000000238f,0.f,0.f,0.f,1.f,0.3000000119f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{0.718996644f,0.2875986397f,0.632717073f},{115.2258404f,109.2244946f,100.8226104f},{122.4000028f,116.0250027f,107.1000025f},false,false},
{"object-and-bone",{1.100000024f,0.f,0.f,0.f,0.200000003f,0.8000000119f,0.f,0.f,0.f,0.1000000015f,1.299999952f,0.f,0.f,0.f,0.f,1.f},{0.8637788994f,0.1729501661f,0.4732591817f,0.f,-0.5038710281f,0.296485997f,0.8113014487f,0.f,0.f,-0.9392466628f,0.3432429261f,0.f,0.06141203919f,-0.04350897894f,1.18690044e-17f,1.f},{3.330169421f,0.f,0.f,0.f,0.f,2.993234797f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{1.399999976f,0.400000006f,0.f,0.f,0.f,0.6999999881f,0.200000003f,0.f,0.f,0.f,1.100000024f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{0.4732591808f,0.8113014698f,0.3432429135f},{101.9303656f,96.62149239f,89.1890699f},{122.4000015f,116.0250014f,107.1000013f},false,false},
{"mirrored-bone",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{-0.7071067812f,-0.4082482905f,0.5773502692f,0.f,-0.7071067812f,0.4082482905f,-0.5773502692f,0.f,0.f,-0.8164965809f,-0.5773502692f,0.f,-0.f,-0.03500000857f,-3.501184218e-18f,1.f},{3.636363713f,0.f,0.f,0.f,0.f,3.720930223f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{-1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{-0.5773502588f,0.5773502588f,0.5773502588f},{122.3999978f,116.0249979f,107.0999981f},{122.3999978f,116.0249979f,107.0999981f},false,false},
{"singular-rank2",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{0.f,0.f,1.f,0.f,-1.f,0.f,0.f,0.f,0.f,-1.f,0.f,0.f,-0.06349305063f,-0.02857738733f,-0.f,1.f},{4.832227275f,0.f,0.f,0.f,0.f,4.557190208f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{0.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{0.f,0.7071067691f,0.7071067691f},{122.3999979f,116.024998f,107.0999982f},{122.3999979f,116.024998f,107.0999982f},true,false},
{"near-singular-rank2",{1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f},{9.999999939e-09f,9.999999939e-09f,1.f,0.f,-1.f,9.999999878e-17f,9.999999939e-09f,0.f,0.f,-1.f,9.999999939e-09f,0.f,-0.06349305063f,-0.02857738733f,-2.067951531e-25f,1.f},{4.832227275f,0.f,0.f,0.f,0.f,4.557190208f,0.f,0.f,0.f,0.f,0.1f,0.f,0.f,0.f,0.f,1.f},{9.999999939e-09f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f,0.f,0.f,0.f,1.f,0.f},{1.f,0.f,0.f,0.f},{7.071067731e-09f,0.7071067691f,0.7071067691f},{122.3999979f,116.024998f,107.0999982f},{122.3999979f,116.024998f,107.0999982f},true,false},
};
