#pragma once

namespace rrprender {
// Linear-light postprocessing of a captured LDR image. Half-float intermediate
// targets improve precision where supported; they do not recover scene HDR.
static constexpr const char* kVertexBody = R"GLSL(
void main() {
    v_uv = a_position * 0.5 + 0.5;
    gl_Position = vec4(a_position, 0.0, 1.0);
}
)GLSL";

static constexpr const char* kVertexBodyES3 = R"GLSL(
void main() {
    vec2 p = gl_VertexID == 0 ? vec2(-1.0,-1.0) :
             gl_VertexID == 1 ? vec2(3.0,-1.0) : vec2(-1.0,3.0);
    v_uv = p * 0.5 + 0.5;
    gl_Position = vec4(p,0.0,1.0);
}
)GLSL";

static constexpr const char* kDownsampleBody = R"GLSL(
uniform sampler2D u_source;
uniform vec2 u_texel;
uniform vec2 u_footprint;
uniform float u_bright;
vec3 decodeDisplay(vec3 c) {
    return mix(c/12.92,pow((c+0.055)/1.055,vec3(2.4)),step(vec3(0.04045),c));
}
vec3 sourceColor(vec2 uv) {
    vec3 c=SAMPLE(u_source,uv).rgb;
    if(u_bright>0.5) {
        c=decodeDisplay(c);
        // Extract before reduction: a small bright lamp must not disappear
        // because its average with neighbouring dark pixels falls below knee.
        float l=dot(c,vec3(0.2126,0.7152,0.0722));
        float knee=clamp(l-0.42,0.0,0.24);
        float soft=knee*knee/(0.48+0.0001);
        c*=max(l-0.54,soft)/max(l,0.0001);
    }
    return c;
}
void main() {
    if(u_bright>0.5) {
        // Exact pixel-area reduction. The first target uses ceil(source/4),
        // so each footprint spans at most five texels on either axis.
        // Sampling texel centres avoids bilinear averaging BEFORE extraction.
        vec2 lo=max(v_uv/u_texel-u_footprint*0.5,vec2(0.0));
        vec2 hi=min(v_uv/u_texel+u_footprint*0.5,vec2(1.0)/u_texel);
        vec2 base=floor(lo);
        vec3 sum=vec3(0.0);
        for(int y=0;y<5;y++) {
            float py=base.y+float(y);
            float wy=max(0.0,min(py+1.0,hi.y)-max(py,lo.y));
            for(int x=0;x<5;x++) {
                float px=base.x+float(x);
                float wx=max(0.0,min(px+1.0,hi.x)-max(px,lo.x));
                if(wx>0.0&&wy>0.0)sum+=sourceColor((vec2(px,py)+0.5)*u_texel)*(wx*wy);
            }
        }
        vec2 area=max(hi-lo,vec2(0.0001));
        OUTPUT=vec4(sum/(area.x*area.y),1.0);
        return;
    }
    // Normalized 13-tap footprint. It covers the first 4x reduction instead
    // of sampling four tiny islands, reducing phase-dependent light shimmer.
    vec3 c=sourceColor(v_uv)*0.125;
    c+=(sourceColor(v_uv+u_texel*vec2(-2.0,-2.0))+
        sourceColor(v_uv+u_texel*vec2( 2.0,-2.0))+
        sourceColor(v_uv+u_texel*vec2(-2.0, 2.0))+
        sourceColor(v_uv+u_texel*vec2( 2.0, 2.0)))*0.03125;
    c+=(sourceColor(v_uv+u_texel*vec2(-2.0,0.0))+
        sourceColor(v_uv+u_texel*vec2( 2.0,0.0))+
        sourceColor(v_uv+u_texel*vec2(0.0,-2.0))+
        sourceColor(v_uv+u_texel*vec2(0.0, 2.0)))*0.0625;
    c+=(sourceColor(v_uv+u_texel*vec2(-1.0,-1.0))+
        sourceColor(v_uv+u_texel*vec2( 1.0,-1.0))+
        sourceColor(v_uv+u_texel*vec2(-1.0, 1.0))+
        sourceColor(v_uv+u_texel*vec2( 1.0, 1.0)))*0.125;
    OUTPUT = vec4(c,1.0);
}
)GLSL";

static constexpr const char* kBlurBody = R"GLSL(
uniform sampler2D u_source;
uniform vec2 u_direction;
void main() {
    // Bilinear sampling evaluates a normalized nine-tap Gaussian in five fetches.
    vec3 c = SAMPLE(u_source,v_uv).rgb * 0.2270270270;
    c += (SAMPLE(u_source,v_uv+u_direction*1.3846153846).rgb + SAMPLE(u_source,v_uv-u_direction*1.3846153846).rgb)*0.3162162162;
    c += (SAMPLE(u_source,v_uv+u_direction*3.2307692308).rgb + SAMPLE(u_source,v_uv-u_direction*3.2307692308).rgb)*0.0702702703;
    OUTPUT = vec4(c,1.0);
}
)GLSL";

static constexpr const char* kCombineBody = R"GLSL(
uniform sampler2D u_fine;
uniform sampler2D u_coarse;
void main() {
    vec3 c = SAMPLE(u_fine,v_uv).rgb * 0.55 + SAMPLE(u_coarse,v_uv).rgb * 0.45;
    OUTPUT = vec4(c,1.0);
}
)GLSL";

static constexpr const char* kCompositeBody = R"GLSL(
uniform sampler2D u_source;
uniform sampler2D u_bloom;
uniform vec2 u_texel;
uniform float u_bloomStrength;
uniform float u_aa;
uniform float u_detail;
uniform float u_outputLinear;
float lightness(vec3 c) { return dot(c,vec3(0.2126,0.7152,0.0722)); }
vec3 filmic(vec3 c) {
    // White-normalized shoulder in linear light. Full white and black are anchors.
    vec3 f=c*(2.51*c+0.03)/(c*(2.43*c+0.59)+0.14);
    return f*(3.16/2.54);
}
vec3 displayToLinear(vec3 c) {
    vec3 low=c/12.92;
    vec3 high=pow((c+0.055)/1.055,vec3(2.4));
    return mix(low,high,step(vec3(0.04045),c));
}
vec3 linearToDisplay(vec3 c) {
    c=max(c,vec3(0.0));
    return mix(c*12.92,1.055*pow(c,vec3(1.0/2.4))-0.055,step(vec3(0.0031308),c));
}
// Sharpen-only CAS weight, adapted for this existing AA/composite pass.
// Copyright (c) 2017-2019 Advanced Micro Devices, Inc. MIT license supplied
// with the source and APK. This bounded delta is not a scaling/FSR pass.
vec3 contrastDetail(vec3 center,vec3 n,vec3 s,vec3 e,vec3 w) {
    vec3 lo=min(center,min(min(n,s),min(e,w)));
    vec3 hi=max(center,max(max(n,s),max(e,w)));
    vec3 amplitude=sqrt(clamp(min(lo,vec3(1.0)-hi)/max(hi,vec3(0.0001)),0.0,1.0));
    vec3 weight=amplitude*(-1.0/7.25);
    vec3 filtered=(center+(n+s+e+w)*weight)/max(vec3(1.0)+4.0*weight,vec3(0.10));
    return clamp(clamp(filtered,0.0,1.0)-center,vec3(-0.045),vec3(0.045));
}
vec3 antialias(vec3 center) {
    vec3 nw=SAMPLE(u_source,v_uv+u_texel*vec2(-1.0,1.0)).rgb;
    vec3 ne=SAMPLE(u_source,v_uv+u_texel*vec2(1.0,1.0)).rgb;
    vec3 sw=SAMPLE(u_source,v_uv+u_texel*vec2(-1.0,-1.0)).rgb;
    vec3 se=SAMPLE(u_source,v_uv+u_texel*vec2(1.0,-1.0)).rgb;
    float m=lightness(center),a=lightness(nw),b=lightness(ne),c=lightness(sw),d=lightness(se);
    float lo=min(m,min(min(a,b),min(c,d))),hi=max(m,max(max(a,b),max(c,d)));
    float range=hi-lo;
    if(range<max(0.035,hi*0.10)) return center;
    vec2 dir=vec2(-((a+b)-(c+d)),(a+c)-(b+d));
    float reduce=max((a+b+c+d)*(0.25*0.125),0.0078125);
    dir=clamp(dir/(min(abs(dir.x),abs(dir.y))+reduce),vec2(-8.0),vec2(8.0))*u_texel;
    vec3 rgbA=0.5*(SAMPLE(u_source,v_uv+dir*(-1.0/6.0)).rgb+SAMPLE(u_source,v_uv+dir*(1.0/6.0)).rgb);
    vec3 rgbB=rgbA*0.5+0.25*(SAMPLE(u_source,v_uv+dir*(-0.5)).rgb+SAMPLE(u_source,v_uv+dir*0.5).rgb);
    float lb=lightness(rgbB);
    vec3 filtered=(lb<lo||lb>hi)?rgbA:rgbB;
    // Keep high-contrast glyphs sharper. Native game HUD is still in this image;
    // this suppression is not a claim that world and HUD have been separated.
    float strength=0.68*(1.0-0.65*smoothstep(0.55,0.95,range));
    return mix(center,filtered,strength);
}
void main() {
    vec4 center=SAMPLE(u_source,v_uv);
    vec3 c=displayToLinear(u_aa>0.5?antialias(center.rgb):center.rgb);
    if(u_detail>0.001) {
        vec3 n=SAMPLE(u_source,v_uv+vec2(0.0,u_texel.y)).rgb;
        vec3 s=SAMPLE(u_source,v_uv-vec2(0.0,u_texel.y)).rgb;
        vec3 e=SAMPLE(u_source,v_uv+vec2(u_texel.x,0.0)).rgb;
        vec3 w=SAMPLE(u_source,v_uv-vec2(u_texel.x,0.0)).rgb;
        c+=contrastDetail(displayToLinear(center.rgb),displayToLinear(n),
                          displayToLinear(s),displayToLinear(e),displayToLinear(w))*u_detail;
    }
    c=max(c,vec3(0.0));
    c += SAMPLE(u_bloom,v_uv).rgb*u_bloomStrength;
    c=mix(c,filmic(max(c,vec3(0.0))),0.08);
    float l=lightness(c);
    c=linearToDisplay(max(mix(vec3(l),c,1.02),vec3(0.0)));
    float noise=fract(dot(gl_FragCoord.xy,vec2(0.75487766,0.56984029)))-0.5;
    float fade=smoothstep(0.0,0.03,lightness(c))*(1.0-smoothstep(0.90,1.0,lightness(c)));
    c=clamp(c+noise*(0.60/255.0)*fade,0.0,1.0);
    if(u_outputLinear>0.5) c=displayToLinear(c);
    OUTPUT=vec4(c,center.a);
}
)GLSL";
}
