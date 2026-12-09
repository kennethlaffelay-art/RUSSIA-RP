#version 100
precision highp float;
attribute vec2 Position;
uniform highp mat4 RayMatrix;
varying highp vec3 SkyRay;
void main(){SkyRay=(RayMatrix*vec4(Position,1.,0.)).xyz;gl_Position=vec4(Position,0.,1.);}
