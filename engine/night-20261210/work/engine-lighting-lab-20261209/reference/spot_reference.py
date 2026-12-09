"""Independent double-precision LAB point/spot oracle, not native transport.

New cone data is a laboratory input. No Game uniform ID, shader cache or hook is
implemented. Optional float32 rounding models input quantization, not GLSL FMA,
lowp interpolation, derivatives, framebuffer blending or a complete GPU.
"""
from dataclasses import dataclass
import math,struct

AXIS_MIN=1e-12
AXIS_MAX=1e12
WIDTH_MIN=1e-4
RADIUS_MIN=1e-4
RADIUS_MAX=4096.0
DISTANCE2_MIN=1e-8
NORMAL_MIN=1e-20

@dataclass(frozen=True)
class Light:
    position:tuple
    rgb:tuple
    radius:float
    axis:tuple=(0.0,0.0,1.0)
    inner:float=0.95
    outer:float=0.8

def finite(values):
    return all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in values)

def vec3(v):
    if len(v)!=3 or not finite(v):raise ValueError('Three finite components required')
    return tuple(float(x) for x in v)

def normalize(v,minimum=0.0,maximum=math.inf):
    v=vec3(v);scale=max(map(abs,v))
    if not minimum<scale<=maximum:return None
    scaled=tuple(x/scale for x in v);length=math.hypot(*scaled)
    return tuple(x/length for x in scaled)

def host_mask(value):
    """Strict integer upload contract, independent of defensive shader tolerance."""
    if not finite((value,)) or value!=int(value) or not 0<=value<=7:
        raise ValueError('Host must upload integer mask0..7')
    return int(value)

def defensive_mask(value,tolerance=0.001):
    """Pinned V4's finite-input near-integer defensive band; not authentication."""
    if not finite((value,)):raise ValueError('Nonfinite input must not reach GL')
    nearest=math.floor(value+0.5)
    return nearest if 0<=nearest<=7 and abs(value-nearest)<tolerance else None

def encode_tag(dynamic_mask,valid_mask):
    d=host_mask(dynamic_mask);v=host_mask(valid_mask)
    if d & ~v:raise ValueError('dynamic must be subset of valid')
    return -(1+d+8*v)/128.0

def cone(axis,inner,outer,source_to_fragment):
    """Axis points FROM source. Invalid finite spot geometry disables its slot."""
    if not finite((inner,outer)):raise ValueError('Nonfinite cone must be rejected on host')
    axis=normalize(axis,AXIS_MIN,AXIS_MAX)
    if axis is None:return 0.0,'axis-disabled'
    if not (-1.0<=outer<inner<=1.0 and inner-outer>=WIDTH_MIN):return 0.0,'cone-disabled'
    direction=normalize(source_to_fragment)
    if direction is None:return 0.0,'coincident-disabled'
    cosine=math.fsum(a*b for a,b in zip(axis,direction))
    t=max(0.0,min(1.0,(cosine-outer)/(inner-outer)))
    return t*t*(3.0-2.0*t),'spot'

def radiance(lights,point,normal,spot_mask=0,active_mask=7,*,strict_host=True,world_w=1.0):
    """Returns RGB plus slot diagnostics BEFORE diffuse/coverage/texture/fog.

    Strict host input rejects nonfinite uniforms. Finite invalid spot geometry,
    radius or V3 near-distance disables that slot. Mask0 keeps point behavior.
    """
    if not 0<=len(lights)<=3:raise ValueError('At most three CPU-selected LAB lights')
    point=vec3(point);normal=vec3(normal);active=host_mask(active_mask)
    if not finite((world_w,)):raise ValueError('Nonfinite homogeneous input')
    for light in lights:
        vec3(light.position);vec3(light.rgb);vec3(light.axis)
        if not finite((light.radius,light.inner,light.outer)):raise ValueError('Nonfinite light input')
    spot=host_mask(spot_mask) if strict_host else defensive_mask(spot_mask)
    unit_normal=normalize(normal,NORMAL_MIN)
    if spot is None or active==0 or world_w<=1e-12 or unit_normal is None:
        return (0.0,0.0,0.0),[{'reason':'global-disabled','rgb':(0.0,0.0,0.0)} for _ in lights]
    contributions=[];details=[]
    for index,light in enumerate(lights):
        result=(0.0,0.0,0.0);reason='inactive';distance2=0.0;radial=lambert=weight=0.0
        if active & (1<<index):
            delta=tuple(p-l for p,l in zip(point,light.position));distance2=math.fsum(x*x for x in delta)
            reason='radius-or-distance-disabled'
            if RADIUS_MIN<light.radius<=RADIUS_MAX and DISTANCE2_MIN<distance2<light.radius*light.radius:
                distance=math.sqrt(distance2);outward=tuple(x/distance for x in delta)
                lambert=max(0.0,math.fsum(-n*d for n,d in zip(unit_normal,outward)))
                radial=(1.0-distance2/(light.radius*light.radius))**2
                if spot & (1<<index):weight,reason=cone(light.axis,light.inner,light.outer,outward)
                else:weight,reason=1.0,'point'
                result=tuple(max(c,0.0)*lambert*radial*weight for c in light.rgb)
        contributions.append(result);details.append({'reason':reason,'distance2':distance2,'radial':radial,'lambert':lambert,'cone':weight,'rgb':result})
    total=tuple(math.fsum(c[channel] for c in contributions) for channel in range(3))
    if not finite(total):raise ValueError('CPU reference overflow')
    return total,details

def f32(value):
    if not finite((value,)):raise ValueError('Nonfinite upload input')
    try:out=struct.unpack('<f',struct.pack('<f',value))[0]
    except OverflowError as error:raise ValueError('Input outside binary32') from error
    if not math.isfinite(out):raise ValueError('Input outside binary32')
    return out

def rounded_light(light):
    return Light(tuple(map(f32,light.position)),tuple(map(f32,light.rgb)),f32(light.radius),tuple(map(f32,light.axis)),f32(light.inner),f32(light.outer))

def compose_clamped(texture_rgba,out_color,raw_base,dynamic_rgb,material_diffuse=(1.0,1.0,1.0)):
    """Native-clamp curve family only; output BEFORE existing fog/blend stages.

    Zero delta/coverage bypasses all new clamping, preserving original result.
    Other native color curves must be supplied by the independent GPU fixture.
    """
    if len(texture_rgba)!=4 or len(out_color)!=4 or not finite((*texture_rgba,*out_color)):
        raise ValueError('Finite RGBA required')
    raw_base=vec3(raw_base);dynamic_rgb=vec3(dynamic_rgb);material_diffuse=vec3(material_diffuse)
    baseline=tuple(a*b for a,b in zip(texture_rgba,out_color))
    coverage=max(0.0,min(1.0,texture_rgba[3]*out_color[3]));delta=tuple(max(d,0.0)*max(m,0.0) for d,m in zip(dynamic_rgb,material_diffuse))
    if coverage==0.0 or not any(delta):return baseline
    clamp=lambda x:max(0.0,min(1.0,x))
    color=tuple(clamp(out_color[k]+(clamp(raw_base[k]+delta[k])-clamp(raw_base[k]))*coverage) for k in range(3))
    return tuple(texture_rgba[k]*color[k] for k in range(3))+(baseline[3],)
