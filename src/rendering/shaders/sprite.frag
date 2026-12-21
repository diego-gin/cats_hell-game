#version 330 core
#include lighting

uniform sampler2D sprite_texture;

#ifdef INSTANCED
uniform sampler2DArray particle_texture;
uniform bool use_texture_array;
flat in int texture_layer;
#endif

uniform sampler2D scene_depth;
uniform vec2 sprite_resolution;

uniform float luminosity;
uniform vec3 light_color;
uniform float min_light;
uniform float opacity;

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
    vec2 screen_uv = gl_FragCoord.xy / sprite_resolution;

    float world_depth = texture(scene_depth, screen_uv).r;
    float sprite_depth = gl_FragCoord.z;

    if (sprite_depth > world_depth) {
        discard;
    }

    vec4 color;

    #ifdef INSTANCED
        if (use_texture_array) {
            color = texture(
                particle_texture,
                vec3(uv, float(texture_layer))
            );
        } else {
            color = texture(sprite_texture, uv);
        }
    #else
        color = texture(sprite_texture, uv);
    #endif

    if (color.a < 0.5) {
        discard;
    }

    vec3 lighting = luminosity * light_color;

    lighting += calculate_lighting(
        world_position,
        vec3(0.0),
        false
    );

    lighting = max(lighting, vec3(min_light));

    vec3 final_color = color.rgb * lighting;

    if (fog_enabled) {
        float distance_to_camera = distance(camera_position, world_position);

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

    frag_color = vec4(final_color, color.a * opacity);
}