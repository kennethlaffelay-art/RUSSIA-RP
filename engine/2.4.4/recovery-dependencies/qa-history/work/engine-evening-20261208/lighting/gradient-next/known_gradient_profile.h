#pragma once
namespace rrp::materials::gradient_detail {
static const char* originalVertex=R"RRP_G(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;Out_Color = GlobalColor;})RRP_G";
static const char* originalFragment=R"RRP_G(#version 100
precision mediump float;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;gl_FragColor = fcolor;})RRP_G";
static const char* candidateVertex=R"RRP_G(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec4 GlobalColor;
varying lowp vec4 Out_Color;varying highp vec3 rrpG_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;Out_Color = GlobalColor;rrpG_Color=GlobalColor.rgb;})RRP_G";
}
