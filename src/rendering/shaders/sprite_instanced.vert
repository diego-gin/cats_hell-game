#version 330 core

uniform mat4 projection;
uniform mat4 view;

uniform vec3 camera_right;
uniform vec3 camera_up;

in vec2 in_uv;

in vec3 instance_position;
in float instance_size;
in float instance_rotation;
in float instance_layer;
flat out int texture_layer;

out vec2 uv;
out vec3 world_position;

void main() {
    float c = cos(instance_rotation);
    float s = sin(instance_rotation);

    vec3 right = camera_right * c + camera_up * s;
    vec3 up = camera_up * c - camera_right * s;

    vec2 offset = (in_uv - vec2(0.5)) * instance_size;

    world_position = instance_position
        + right * offset.x
        + up * offset.y;

    uv = in_uv;

    texture_layer = int(instance_layer);

    gl_Position = projection * view
        * vec4(world_position, 1.0);
}