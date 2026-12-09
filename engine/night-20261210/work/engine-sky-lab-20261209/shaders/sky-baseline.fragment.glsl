#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform lowp vec4 SkyTop;
uniform lowp vec4 SkyBottom;
void main(){highp float scale=max(max(abs(SkyRay.x),abs(SkyRay.y)),abs(SkyRay.z));highp vec3 ray=vec3(0.,1.,0.);if(scale>1.e-12){ray=SkyRay/scale;ray*=inversesqrt(dot(ray,ray));}highp float elevation=clamp(ray.z,0.,1.);gl_FragColor=vec4(mix(SkyBottom.rgb,SkyTop.rgb,elevation),1.);}
