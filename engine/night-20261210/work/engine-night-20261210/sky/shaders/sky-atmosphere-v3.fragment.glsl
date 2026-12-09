#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform lowp vec4 SkyTop;
uniform lowp vec4 SkyBottom;
uniform highp vec4 SunCore;
uniform lowp vec4 SunCorona;
uniform highp vec4 SunDirection;
// x=owned effect strength, y=overcast, z=underwater, w=reserved0.
uniform highp vec4 Atmosphere;
void main(){
 highp float scale=max(max(abs(SkyRay.x),abs(SkyRay.y)),abs(SkyRay.z));highp vec3 ray=vec3(0.,1.,0.);if(scale>1.e-12){ray=SkyRay/scale;ray*=inversesqrt(dot(ray,ray));}
 highp float elevation=clamp(ray.z,0.,1.);lowp vec3 baseline=mix(SkyBottom.rgb,SkyTop.rgb,elevation);
 if(!(Atmosphere.x>0.)||Atmosphere.z>0.){gl_FragColor=vec4(baseline,1.);return;}
 if(scale>1.e-12){ray=SkyRay/scale;ray/=sqrt(dot(ray,ray));}elevation=clamp(ray.z,0.,1.);
 highp float strength=clamp(Atmosphere.x,0.,1.);highp float overcast=clamp(Atmosphere.y,0.,1.);
 highp float eased=elevation*(2.-elevation);highp vec3 color=mix(baseline,mix(SkyBottom.rgb,SkyTop.rgb,eased),strength*.65);
 highp float sunScale=max(max(abs(SunDirection.x),abs(SunDirection.y)),abs(SunDirection.z));
 if(sunScale>1.e-12&&sunScale<=1.e12){
  highp vec3 sun=SunDirection.xyz/sunScale;sun/=sqrt(dot(sun,sun));
  highp float daylight=smoothstep(-.025,.08,sun.z);highp float transmission=1.-overcast*.92;
  highp float cosine=clamp(dot(ray,sun),-1.,1.);highp float forward=pow(max(cosine,0.),16.);
  highp float broad=.25*(1.+cosine*cosine)*(1.-elevation)*(1.-elevation);
  highp float glow=(.12*forward+.025*broad)*daylight*transmission*strength;
  color+=SunCorona.rgb*glow;
  // Controlled LAB angular cosines only: direction.w=inner, core.w=outer.
  if(SunCore.w>=-1.&&SunDirection.w<=1.&&SunDirection.w-SunCore.w>=1.e-5){highp float disk=smoothstep(SunCore.w,SunDirection.w,cosine);color=mix(color,SunCore.rgb,clamp(disk*daylight*transmission*strength,0.,1.));}
 }
 gl_FragColor=vec4(clamp(color,0.,1.),1.);
}
