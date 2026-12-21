#version 330

uniform mat4 projection;
uniform mat4 view;

in vec3 in_position;

in vec3 instance_position;
in float instance_radius;
in float instance_opacity;
in float instance_depth;
in float instance_layer;

out vec3 world_position;

flat out vec3 decal_position;
flat out float radius;
flat out float opacity;
flat out float projection_depth;
flat out int texture_layer;

void main() {
    world_position = in_position;

    decal_position = instance_position;
    radius = instance_radius;
    opacity = instance_opacity;
    projection_depth = instance_depth;
    texture_layer = int(instance_layer);

    gl_Position = projection * view * vec4(in_position, 1.0);
}