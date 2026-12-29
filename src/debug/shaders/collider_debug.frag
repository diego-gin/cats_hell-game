#version 330 core

in vec3 color;

layout(location = 0) out vec4 frag_color;
layout(location = 1) out vec4 emissive_color;

void main() {
    frag_color = vec4(color, 1.0);
    emissive_color = vec4(0.0);
}