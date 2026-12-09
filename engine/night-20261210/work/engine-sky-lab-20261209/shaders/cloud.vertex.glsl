#version 100
precision highp float;
attribute vec2 Position;
attribute vec2 TexCoord0;
varying highp vec2 CloudUV;
void main(){CloudUV=TexCoord0;gl_Position=vec4(Position,0.,1.);}
