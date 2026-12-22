#define MAX_LOCAL_LIGHTS __MAX_LOCAL_LIGHTS__

uniform vec3 directional_direction;
uniform vec3 directional_color;

uniform int local_light_count;

uniform vec4 local_positions[MAX_LOCAL_LIGHTS];
uniform vec4 local_colors[MAX_LOCAL_LIGHTS];
uniform vec4 local_directions[MAX_LOCAL_LIGHTS];
uniform vec4 local_parameters[MAX_LOCAL_LIGHTS];

vec3 calculate_specular(
    vec3 normal,
    vec3 light_direction,
    vec3 view_direction,
    vec3 specular_color,
    float roughness
)
{
    float incidence = max(dot(normal, light_direction), 0.0);

    if (incidence <= 0.0)
        return vec3(0.0);

    vec3 half_direction = normalize(
        light_direction + view_direction
    );

    float shininess = mix(
        128.0,
        2.0,
        roughness
    );

    float highlight = pow(
        max(dot(normal, half_direction), 0.0),
        shininess
    );

    float strength = 1.0 - roughness;

    return specular_color * highlight * strength * incidence;
}

vec3 calculate_lighting(
    vec3 position,
    vec3 normal,
    bool directional_surface,
    vec3 diffuse_color,
    vec3 view_direction,
    vec3 specular_color,
    float roughness
)
{
    float incidence = directional_surface
        ? max(dot(normal, -directional_direction), 0.0)
        : 1.0;

    vec3 directional = diffuse_color * incidence;

    if (roughness < 1.0)
    {
        directional += calculate_specular(
            normal,
            -directional_direction,
            view_direction,
            specular_color,
            roughness
        );
    }

    vec3 result = directional_color * directional;

    for (int i = 0; i < local_light_count; i++)
    {
        vec3 offset = local_positions[i].xyz - position;
        float light_distance = length(offset);
        float radius = local_positions[i].w;

        if (light_distance >= radius)
            continue;

        vec3 direction = offset / max(light_distance, 0.0001);

        float attenuation = pow(
            1.0 - light_distance / radius,
            max(local_parameters[i].y, 0.001)
        );

        if (local_parameters[i].x > 0.5)
        {
            float angle = dot(
                -direction,
                local_directions[i].xyz
            );

            float cone = smoothstep(
                local_directions[i].w,
                1.0,
                angle
            );

            attenuation *= pow(
                cone,
                max(local_parameters[i].z, 0.001)
            );
        }

        float diffuse = directional_surface
            ? max(dot(normal, direction), 0.0)
            : 1.0;

        vec3 surface_light = diffuse_color * diffuse;

        if (roughness < 1.0)
        {
            surface_light += calculate_specular(
                normal,
                direction,
                view_direction,
                specular_color,
                roughness
            );
        }

        result += local_colors[i].rgb
                * local_colors[i].w
                * attenuation
                * surface_light;
    }

    return result;
}

vec3 calculate_lighting(
    vec3 position,
    vec3 normal,
    bool directional_surface
)
{
    return calculate_lighting(
        position,
        normal,
        directional_surface,
        vec3(1.0),
        vec3(0.0),
        vec3(0.0),
        1.0
    );
}