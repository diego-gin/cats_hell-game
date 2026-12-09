
#version 330 core

uniform float opacity;
uniform float softness;

uniform bool fog_enabled;
uniform float fog_start;
uniform float fog_end;
uniform float fog_intensity;

uniform vec3 camera_position;

in vec2 local_position;
in vec3 shadow_position;

out vec4 frag_color;

void main() {
    float distance_from_center = length(local_position);

    float alpha = 1.0 - smoothstep(
        1.0 - softness,
        1.0,
        distance_from_center
    );

    alpha *= opacity;

    if (fog_enabled) {
        float distance_to_camera = distance(
            camera_position,
            shadow_position
        );

        float fog_factor = clamp(
            (distance_to_camera - fog_start) /
            (fog_end - fog_start),
            0.0,
            1.0
        );

        fog_factor *= fog_intensity;

        alpha *= 1.0 - fog_factor;
    }

    frag_color = vec4(0.0, 0.0, 0.0, alpha);
}