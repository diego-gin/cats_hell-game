
#version 330 core

uniform sampler2D surface_texture;
uniform float texture_scale;

uniform vec3 camera_position;

uniform bool fog_enabled;
uniform vec3 fog_color;
uniform float fog_start;
uniform float fog_end;
uniform float fog_intensity;

uniform float luminosity;
uniform vec3 light_color;

in vec3 world_position;
in vec2 uv;

out vec4 frag_color;


void main()
{
    vec3 dx = dFdx(world_position);
    vec3 dy = dFdy(world_position);

    vec3 normal = normalize(cross(dx, dy));
    vec3 light = normalize(vec3(0.4, 0.6, 1.0));

    float brightness = abs(dot(normal, light));
    brightness = 0.35 + brightness * 0.65;

    vec2 scaled_uv = uv / texture_scale;

    vec3 color = texture(surface_texture, scaled_uv).rgb;

    color = color * brightness;
    color = color * luminosity;
    color = color * light_color;

    if (fog_enabled)
    {
        float distance_to_camera = distance(
            camera_position, world_position
        );

        float fog_range = fog_end - fog_start;

        float fog_factor =
            (distance_to_camera - fog_start) / fog_range;

        fog_factor = clamp(fog_factor, 0.0, 1.0);

        fog_factor = fog_factor * fog_intensity;

        color = mix(color, fog_color, fog_factor);
    }

    frag_color = vec4(color, 1.0);
}