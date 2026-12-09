bool makePrelitMatteCandidate(const std::string& vertex,const std::string& fragment,unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    using namespace prelit_detail;
    reason="unknown-prelit-matte-profile";
    if(vertex.find("rrpD_")!=std::string::npos||fragment.find("rrpD_")!=std::string::npos)return false;
    Tokens v,f;if(!lex(vertex,v)||!lex(fragment,f)||!known(v,f))return false;
    const unsigned required=std::max(varyingCount(v),varyingCount(f))+3;
    if(required>maxVaryingVectors){reason="varying-budget";return false;}
    const bool wrapped=has(v,"rrWrap"),shoulder=has(v,"rrShoulder");
    const bool second=has(v,"DirLight2Direction"),third=has(v,"DirLight3Direction");
    size_t vn0,vn1,vd0,vd1,fd0,fd1,fm0,fm1,fc0,fc1,vb0,vb1,vg0,vg1;
    if(!unique(v,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);",vn0,vn1)||
       !unique(v,"varying lowp vec4 Out_Color;",vd0,vd1)||
       !unique(f,"varying lowp vec4 Out_Color;",fd0,fd1)||
       !unique(f,"void main(){",fm0,fm1)||
       !unique(v,"ambEmissLight=AmbientLightColor*MaterialAmbient.xyz+GlobalColor.xyz*MaterialDiffuse.xyz;",vb0,vb1)||
       !unique(v,"diffColor*=MaterialDiffuse.xyz;",vg0,vg1))return false;
    std::string colorUse;
    if(unique(f,"fcolor=Out_Color;",fc0,fc1))colorUse="fcolor=rrpD_Color;";
    else if(unique(f,"fcolor*=Out_Color;",fc0,fc1))colorUse="fcolor*=rrpD_Color;";
    else return false;
    const std::string normal=
        "vec3 WorldNormal=mat3(ObjMatrix)*Normal;"
        "float rrpD_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));"
        "if(rrpD_NS>0.){WorldNormal/=rrpD_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}"
        "rrpD_Normal=WorldNormal;";
    const std::string varyings="varying highp vec3 rrpD_Normal;varying highp vec3 rrpD_Base;varying highp vec3 rrpD_Gouraud;";
    std::string declarations="\n"+varyings+
        "\nuniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;\n";
    if(second)declarations+="uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;\n";
    if(third)declarations+="uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;\n";
    if(wrapped)declarations+="highp float rrpD_Wrap(highp float d){return max((d+.12)/1.12,0.);}\n";
    declarations+=shoulder?
        "highp vec3 rrpD_Curve(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}\n":
        "highp vec3 rrpD_Curve(highp vec3 c){return clamp(c,0.,1.);}\n";
    std::string anyLight="any(notEqual(DirLightDiffuseColor,vec3(0.)))";
    if(second)anyLight+="||any(notEqual(DirLight2DiffuseColor,vec3(0.)))";
    if(third)anyLight+="||any(notEqual(DirLight3DiffuseColor,vec3(0.)))";
    const std::string primary=wrapped?"rrpD_Wrap(dot(DirLightDirection,rrpD_N))":"max(dot(DirLightDirection,rrpD_N),0.)";
    std::string main="lowp vec4 rrpD_Color=Out_Color;if("+anyLight+"){"
        "highp vec3 rrpD_N=rrpD_Normal;"
        "highp float rrpD_Scale=max(max(abs(rrpD_N.x),abs(rrpD_N.y)),abs(rrpD_N.z));"
        "if(rrpD_Scale>0.){rrpD_N/=rrpD_Scale;rrpD_N*=inversesqrt(dot(rrpD_N,rrpD_N));}"
        "highp vec3 rrpD_D="+primary+"*DirLightDiffuseColor;";
    if(second)main+="rrpD_D+=max(dot(DirLight2Direction,rrpD_N),0.)*DirLight2DiffuseColor;";
    if(third)main+="rrpD_D+=max(dot(DirLight3Direction,rrpD_N),0.)*DirLight3DiffuseColor;";
    main+="rrpD_D*=MaterialDiffuse.xyz;"
        "highp vec3 rrpD_Delta=rrpD_Curve(rrpD_Base+rrpD_D)-rrpD_Curve(rrpD_Base+rrpD_Gouraud);"
        "rrpD_Color.rgb=clamp(Out_Color.rgb+rrpD_Delta,0.,1.);}";
    Candidate candidate;
    candidate.vertex=edited(vertex,{{vn0,vn1,normal},{vd1,vd1,"\n"+varyings+"\n"},
        {vb1,vb1,"rrpD_Base=ambEmissLight;"},{vg1,vg1,"rrpD_Gouraud=diffColor;"}});
    candidate.fragment=edited(fragment,{{fd1,fd1,declarations},{fm1,fm1,main},{fc0,fc1,colorUse}});
    candidate.varyingVectors=required;
    out=std::move(candidate);reason="prelit-lighting-delta-ready";return true;
}
