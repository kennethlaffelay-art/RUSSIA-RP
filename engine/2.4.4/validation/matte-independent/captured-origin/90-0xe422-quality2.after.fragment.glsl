#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying mediump float Out_FogAmt;uniform lowp vec3 FogColor;varying lowp vec4 Out_Color;
varying highp vec3 rrpD_Normal;
uniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;
uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;
uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;
highp float rrpD_Wrap(highp float d){return max((d+.12)/1.12,0.);}
highp vec3 rrpD_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}
vec4 rrDiffuse(sampler2D s,vec2 uv,float b){vec4 c=texture2D(s,uv,b);vec4 l=texture2D(s,uv,b+1.);float a=1.-smoothstep(.025,.18,abs(l.a-c.a));c.rgb=clamp(c.rgb+clamp(c.rgb-l.rgb,-.10,.10)*a*.26,0.,1.);return c;}
void main() {highp vec3 rrpD_N=rrpD_Normal;highp float rrpD_Scale=max(max(abs(rrpD_N.x),abs(rrpD_N.y)),abs(rrpD_N.z));if(rrpD_Scale>0.){rrpD_N/=rrpD_Scale;rrpD_N*=inversesqrt(dot(rrpD_N,rrpD_N));}highp vec3 rrpD_D=rrpD_Wrap(dot(DirLightDirection,rrpD_N))*DirLightDiffuseColor;rrpD_D+=max(dot(DirLight2Direction,rrpD_N),0.)*DirLight2DiffuseColor;rrpD_D+=max(dot(DirLight3Direction,rrpD_N),0.)*DirLight3DiffuseColor;rrpD_D*=MaterialDiffuse.xyz;highp vec3 rrpD_RGB=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpD_D;rrpD_RGB=rrpD_Shoulder(rrpD_RGB);lowp vec4 rrpD_Color=vec4(rrpD_RGB,Out_Color.a);lowp vec4 fcolor;lowp vec4 diffuseColor=rrDiffuse(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor*=rrpD_Color;fcolor.rgb=mix(fcolor.rgb,FogColor,Out_FogAmt*.92);gl_FragColor = fcolor;}