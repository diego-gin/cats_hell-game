
#version 330 core

uniform mat4 projection;
uniform mat4 view;

in vec3 in_position;
in vec2 in_uv;

out vec2 uv;
out vec3 world_position;

void main() {
    uv = in_uv;
    world_position = in_position;

    gl_Position = projection * view * vec4(in_position, 1.0);
}