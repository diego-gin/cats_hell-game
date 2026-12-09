
#version 330

uniform mat4 projection;
uniform mat4 view;

in vec3 in_position;

out vec3 world_position;

void main() {
    world_position = in_position;

    gl_Position = projection * view * vec4(in_position, 1.0);
}