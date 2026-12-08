#version 100
#extension GL_OES_standard_derivatives : require
precision mediump float;
varying lowp vec4 Out_Color;
varying highp vec3 rrpG_Color;
highp float rrpG_Bayer() {
    highp vec2 p=mod(floor(gl_FragCoord.xy),4.);
    highp vec2 lo=mod(p,2.);highp vec2 hi=floor(p*.5);
    highp float b0=2.*lo.x+3.*lo.y-4.*lo.x*lo.y;
    highp float b1=2.*hi.x+3.*hi.y-4.*hi.x*hi.y;
    return ((4.*b0+b1+.5)/16.-.5)/255.;
}
void main() {
    // Keep the original alpha and all non-gradient channels on their exact path.
    lowp vec4 fcolor;fcolor=Out_Color;
    highp vec3 rgb=rrpG_Color;
    highp vec3 active=step(vec3(1.e-6),fwidth(rgb));
    highp vec3 interior=step(vec3(1.e-8),rgb)*step(vec3(1.e-8),vec3(1.)-rgb);
    highp vec3 gradient=clamp(rgb+rrpG_Bayer()*interior,0.,1.);
    gl_FragColor=vec4(mix(fcolor.rgb,gradient,active),fcolor.a);
}
