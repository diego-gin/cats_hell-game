
#version 330 core

uniform float opacity;
uniform float softness;

in vec2 local_position;

out vec4 frag_color;

void main() {
    float distance_from_center = length(local_position);

    float alpha = 1.0 - smoothstep(
        1.0 - softness,
        1.0,
        distance_from_center
    );

    frag_color = vec4(0.0, 0.0, 0.0, alpha * opacity);
}