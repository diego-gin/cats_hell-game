
#version 330

uniform sampler2D decal_texture;

uniform vec3 decal_position;
uniform float radius;
uniform float step_height;

uniform float luminosity;
uniform vec3 light_color;

uniform bool fog_enabled;
uniform vec3 fog_color;
uniform float fog_start;
uniform float fog_end;
uniform float fog_intensity;
uniform vec3 camera_position;

in vec3 world_position;

out vec4 frag_color;

void main() {
    float height_difference = decal_position.z - world_position.z;

    if (height_difference < -0.0001 ||
        height_difference > step_height + 0.0001) {
        discard;
    }

    vec2 offset = world_position.xy - decal_position.xy;
    vec2 uv = offset / (radius * 2.0) + 0.5;

    if (uv.x < 0.0 || uv.x > 1.0 ||
        uv.y < 0.0 || uv.y > 1.0) {
        discard;
    }

    vec4 color = texture(decal_texture, uv);

    if (color.a < 0.01) {
        discard;
    }

    vec3 final_color = color.rgb * luminosity * light_color;

    if (fog_enabled) {
        float distance_to_camera = distance(
            camera_position, world_position
        );

        float fog_factor = clamp(
            (distance_to_camera - fog_start) /
            (fog_end - fog_start),
            0.0,
            1.0
        );

        fog_factor *= fog_intensity;

        final_color = mix(final_color, fog_color, fog_factor);
    }

    frag_color = vec4(final_color, color.a);
}