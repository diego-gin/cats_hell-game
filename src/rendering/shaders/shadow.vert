
#version 330 core

uniform mat4 projection;
uniform mat4 view;

uniform vec3 position;
uniform float radius;

in vec2 in_position;

out vec2 local_position;
out vec3 shadow_position;

void main() {
    local_position = in_position;

    vec3 world_position = position + vec3(
        in_position * radius,
        0.0
    );

    shadow_position = world_position;

    gl_Position = projection * view * vec4(
        world_position, 1.0
    );
}