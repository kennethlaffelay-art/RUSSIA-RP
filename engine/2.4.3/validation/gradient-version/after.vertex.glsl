#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
varying lowp vec4 Out_Color;varying highp vec3 rrpG_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;Out_Color = GlobalColor;rrpG_Color=GlobalColor.rgb;}