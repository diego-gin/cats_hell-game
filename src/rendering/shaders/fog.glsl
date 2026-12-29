uniform bool fog_enabled;
uniform float fog_start;
uniform float fog_end;
uniform float fog_intensity;
uniform float fog_curve;
uniform int fog_mode;

float get_fog_distance()
{
    return 1.0 / gl_FragCoord.w;
}

float calculate_fog(float distance_to_camera)
{
    if (!fog_enabled)
        return 0.0;

    if (fog_mode == 0)
    {
        return 1.0 - exp(
            -max(fog_intensity, 0.0) * distance_to_camera
        );
    }

    float depth = smoothstep(
        fog_start,
        max(fog_end, fog_start + 0.0001),
        distance_to_camera
    );

    float factor = pow(depth, max(fog_curve, 0.0001));

    return clamp(factor * fog_intensity, 0.0, 1.0);
}