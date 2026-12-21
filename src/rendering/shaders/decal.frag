#version 330
#include lighting

uniform sampler2D decal_texture;
uniform sampler2DArray particle_texture;

uniform float step_height;

flat in vec3 decal_position;
flat in float radius;
flat in float opacity;
flat in float projection_depth;
flat in int texture_layer;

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
    float height_difference = decal_position.y - world_position.y;

    if (height_difference < -projection_depth ||
        height_difference > step_height + 0.0001) {
        discard;
    }   

    vec2 offset = world_position.xz - decal_position.xz;
    vec2 uv = offset / (radius * 2.0) + 0.5;

    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
        discard;
    }

        vec4 color;

    if (texture_layer >= 0) {
        color = texture(
            particle_texture,
            vec3(uv, float(texture_layer))
        );
    } else {
        color = texture(decal_texture, uv);
    }

    if (color.a < 0.01) {
        discard;
    }

    vec3 normal = normalize(
        cross(dFdx(world_position), dFdy(world_position))
    );

    if (normal.y < 0.0) {
        normal = -normal;
    }

    vec3 ambient_light = light_color * luminosity;

    vec3 map_light = calculate_lighting(
        world_position,
        normal,
        true
    );

    vec3 final_color = color.rgb * (
        ambient_light + map_light
    );

    if (fog_enabled) {
        float distance_to_camera = distance(camera_position, world_position);

        float fog_factor = clamp(
            (distance_to_camera - fog_start) /
            (fog_end - fog_start),
            0.0,
            1.0
        );

        fog_factor *= fog_intensity;

        final_color = mix(final_color, fog_color, fog_factor);
    }

    frag_color = vec4(final_color, color.a * opacity);
}