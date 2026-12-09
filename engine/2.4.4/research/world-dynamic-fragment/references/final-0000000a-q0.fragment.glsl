#version 100
precision mediump float;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;fcolor = Out_Color;gl_FragColor = fcolor;}