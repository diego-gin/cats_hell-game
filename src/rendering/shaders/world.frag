
#version 330 core
#include lighting

uniform sampler2D surface_texture;
uniform vec3 albedo_color;
uniform bool has_texture;
uniform bool triplanar;
uniform float triplanar_scale;

uniform vec3 camera_position;

uniform bool fog_enabled;
uniform vec3 fog_color;
uniform float fog_start;
uniform float fog_end;
uniform float fog_intensity;

uniform float luminosity;
uniform vec3 light_color;

uniform vec3 flash_position;
uniform vec3 flash_color;
uniform float flash_radius;
uniform float flash_intensity;

in vec3 world_position;
in vec2 uv;

out vec4 frag_color;

vec3 calculate_flash_light(vec3 normal)
{
    if (flash_intensity <= 0.0)
        return vec3(0.0);

    vec3 direction = flash_position - world_position;

    float light_distance = length(direction);

    if (light_distance >= flash_radius)
        return vec3(0.0);

    float attenuation = 1.0 - light_distance / flash_radius;
    attenuation *= attenuation;

    vec3 light_direction = direction / max(light_distance, 0.0001);

    float incidence = abs(dot(normal, light_direction));

    return flash_color * flash_intensity * attenuation * incidence;
}

vec3 sample_triplanar(vec3 position, vec3 normal)
{
    vec3 weights = pow(abs(normal), vec3(4.0));
    weights /= weights.x + weights.y + weights.z;

    vec3 p = position * triplanar_scale;

    vec3 x = texture(surface_texture, p.zy).rgb;
    vec3 y = texture(surface_texture, p.xz).rgb;
    vec3 z = texture(surface_texture, p.xy).rgb;

    return x * weights.x
         + y * weights.y
         + z * weights.z;
}

void main()
{
    vec3 dx = dFdx(world_position);
    vec3 dy = dFdy(world_position);

    vec3 normal = normalize(cross(dx, dy));
    
    vec3 color = albedo_color;

    if (has_texture)
    {
        if (triplanar)
        {
            color *= sample_triplanar(world_position, normal);
        }
        else
        {
            color *= texture(surface_texture, uv).rgb;
        }
    }

   vec3 ambient_light = light_color * luminosity;

    vec3 map_light = calculate_lighting(
        world_position,
        normal,
        true
    );

    vec3 dynamic_light = calculate_flash_light(normal);

    color *= ambient_light + map_light + dynamic_light;

    if (fog_enabled)
    {
        float distance_to_camera = distance(
            camera_position, world_position
        );

        float fog_range = fog_end - fog_start;

        float fog_factor = (distance_to_camera - fog_start) / fog_range;

        fog_factor = clamp(fog_factor, 0.0, 1.0);

        fog_factor = fog_factor * fog_intensity;

        color = mix(color, fog_color, fog_factor);
    }

    frag_color = vec4(color, 1.0);
}