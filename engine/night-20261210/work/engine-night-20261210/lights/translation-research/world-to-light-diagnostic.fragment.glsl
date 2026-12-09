#version 100
precision highp float;
varying highp vec4 rrpW_World;
varying highp vec3 rrpW_Base;
varying lowp vec4 Out_Color;
varying mediump vec2 Out_Tex0;
uniform sampler2D Diffuse;
uniform highp vec3 DirLight2Direction;
void main(){
 highp vec3 toLight=DirLight2Direction-rrpW_World.xyz;
 highp float retain=dot(rrpW_Base,vec3(1.))+rrpW_World.w;
 lowp vec4 texel=texture2D(Diffuse,Out_Tex0);
 gl_FragColor=vec4(clamp(toLight.xy*64.+.5,0.,1.),clamp(toLight.z,0.,1.),texel.a*Out_Color.a);
 // Retain original varyings in the linked measurement interface. This finite
 // controlled fixture never takes this branch; it is not a runtime policy.
 if(retain< -1.e10)gl_FragColor=texel*Out_Color;
}
