#version 330 core
#include fog

uniform float opacity;
uniform float softness;



in vec2 local_position;

layout(location = 0) out vec4 frag_color;
layout(location = 1) out vec4 emissive_color;

void main() {
    float distance_from_center = length(local_position);

    float alpha = 1.0 - smoothstep(1.0 - softness, 1.0, distance_from_center);

    alpha *= opacity;

    alpha *= 1.0 - calculate_fog(get_fog_distance());

    frag_color = vec4(0.0, 0.0, 0.0, alpha);
    emissive_color = vec4(0.0, 0.0, 0.0, alpha);
}