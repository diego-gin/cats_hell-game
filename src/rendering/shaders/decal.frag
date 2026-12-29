#version 330
#include fog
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

uniform vec3 fog_color;

in vec3 world_position;

layout(location = 0) out vec4 frag_color;
layout(location = 1) out vec4 emissive_color;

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

    final_color = mix(final_color, fog_color, calculate_fog(get_fog_distance()));

    frag_color = vec4(final_color, color.a * opacity);
    emissive_color = vec4(0.0, 0.0, 0.0, color.a * opacity);
}