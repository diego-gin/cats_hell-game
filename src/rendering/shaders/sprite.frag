
#version 330 core

uniform sampler2D sprite_texture;

uniform float luminosity;
uniform vec3 light_color;

uniform bool fog_enabled;
uniform vec3 fog_color;
uniform float fog_start;
uniform float fog_end;
uniform float fog_intensity;

uniform vec3 camera_position;

in vec2 uv;
in vec3 world_position;

out vec4 frag_color;

void main() {
    vec4 color = texture(sprite_texture, uv);

    if (color.a < 0.5) {
        discard;
    }

    vec3 final_color = color.rgb * luminosity * light_color;

    if (fog_enabled) {
        float distance_to_camera = distance(
            camera_position,
            world_position
        );

        float fog_factor = clamp(
            (distance_to_camera - fog_start) /
            (fog_end - fog_start),
            0.0,
            1.0
        );

        fog_factor *= fog_intensity;

        final_color = mix(
            final_color,
            fog_color,
            fog_factor
        );
    }

    frag_color = vec4(final_color, color.a);
}