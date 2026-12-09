#version 100
precision highp float;
varying highp vec2 CloudUV;
uniform sampler2D CloudTexture;
// xy=authored texture dimensions, zw=reserved0. Sampler MUST be NEAREST/clamp.
uniform highp vec4 TextureSize;
uniform lowp vec4 CloudTint;
highp vec4 tap(highp vec2 pixel){highp vec4 c=texture2D(CloudTexture,(pixel+.5)/TextureSize.xy);return vec4(c.rgb*c.a,c.a);}
void main(){
 highp vec2 p=CloudUV*TextureSize.xy-.5;highp vec2 base=floor(p);highp vec2 f=p-base;
 highp vec4 a=mix(tap(base),tap(base+vec2(1.,0.)),f.x);
 highp vec4 b=mix(tap(base+vec2(0.,1.)),tap(base+vec2(1.,1.)),f.x);
 highp vec4 c=mix(a,b,f.y);
 // Premultiplied output: use ONE/ONE_MINUS_SRC_ALPHA in the owned LAB pass.
 gl_FragColor=vec4(c.rgb*CloudTint.rgb*CloudTint.a,c.a*CloudTint.a);
}
