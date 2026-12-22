#version 330 core
#include lighting

uniform sampler2D surface_texture;
uniform vec3 albedo_color;
uniform bool has_texture;

uniform float albedo_alpha;
uniform float object_opacity;
uniform int transparency;
uniform float alpha_scissor_threshold;

uniform sampler2D emission_texture;
uniform vec3 emission_color;
uniform float emission_strength;
uniform bool has_emission_texture;

uniform sampler2D normal_texture;
uniform bool has_normal_texture;
uniform float normal_scale;

uniform float metallic;
uniform float roughness;

uniform sampler2D metallic_roughness_texture;
uniform bool has_metallic_roughness_texture;

uniform sampler2D occlusion_texture;
uniform bool has_occlusion_texture;
uniform float occlusion_strength;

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

vec3 calculate_surface_normal()
{
    vec3 dx = dFdx(world_position);
    vec3 dy = dFdy(world_position);

    vec3 normal = normalize(cross(dx, dy));

    if (!has_normal_texture)
        return normal;

    vec2 uv_dx = dFdx(uv);
    vec2 uv_dy = dFdy(uv);

    float determinant =
        uv_dx.x * uv_dy.y -
        uv_dx.y * uv_dy.x;

    if (abs(determinant) < 0.00000001)
        return normal;

    vec3 tangent =
        (dx * uv_dy.y - dy * uv_dx.y) / determinant;

    vec3 bitangent =
        (dy * uv_dx.x - dx * uv_dy.x) / determinant;

    tangent = normalize(
        tangent - normal * dot(normal, tangent)
    );

    vec3 perpendicular = cross(normal, tangent);

    float handedness =
        dot(perpendicular, bitangent) < 0.0 ? -1.0 : 1.0;

    bitangent = perpendicular * handedness;

    vec3 mapped_normal =
        texture(normal_texture, uv).rgb * 2.0 - 1.0;

    mapped_normal.xy *= normal_scale;
    mapped_normal.y *= -1.0;

    mat3 tbn = mat3(tangent, bitangent, normal);

    return normalize(tbn * mapped_normal);
}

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

vec3 calculate_material_properties()
{
    float surface_metallic = metallic;
    float surface_roughness = roughness;
    float occlusion = 1.0;

    if (has_metallic_roughness_texture)
    {
        vec3 properties = texture(
            metallic_roughness_texture,
            uv
        ).rgb;

        surface_metallic *= properties.b;
        surface_roughness *= properties.g;
    }

    if (has_occlusion_texture)
    {
        float sampled_occlusion = texture(
            occlusion_texture,
            uv
        ).r;

        occlusion = mix(
            1.0,
            sampled_occlusion,
            occlusion_strength
        );
    }

    return vec3(
        clamp(surface_metallic, 0.0, 1.0),
        clamp(surface_roughness, 0.0, 1.0),
        occlusion
    );
}

void main()
{
    vec3 normal = calculate_surface_normal();
    
    vec3 color = albedo_color;
    float alpha = albedo_alpha;

    if (has_texture)
    {
        vec4 surface = texture(surface_texture, uv);

        color *= surface.rgb;
        alpha *= surface.a;
    }

    if (transparency == 2)
    {
        if (alpha < alpha_scissor_threshold)
            discard;

        alpha = 1.0;
    }
    else if (transparency == 0)
    {
        alpha = 1.0;
    }

    alpha *= object_opacity;

    vec3 properties = calculate_material_properties();

    float surface_metallic = properties.x;
    float surface_roughness = properties.y;
    float occlusion = properties.z;

    vec3 view_direction = normalize(
        camera_position - world_position
    );

    vec3 diffuse_color = color * (
        1.0 - surface_metallic * 0.65
    );

    vec3 specular_color = mix(
        vec3(0.04),
        color,
        surface_metallic
    );

    vec3 ambient_light = light_color * luminosity * occlusion;

    vec3 map_light = calculate_lighting(
        world_position,
        normal,
        true,
        diffuse_color,
        view_direction,
        specular_color,
        surface_roughness
    );

    vec3 dynamic_light = calculate_flash_light(normal);

    color = diffuse_color * (ambient_light + dynamic_light)
        + map_light;

    vec3 emission = emission_color * emission_strength;

    if (has_emission_texture)
    {
        emission *= texture(emission_texture, uv).rgb;
    }

    color += emission;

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

    frag_color = vec4(color, alpha);
}