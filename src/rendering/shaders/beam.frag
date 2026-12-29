#version 330 core
#include fog

uniform vec3 beam_color;
uniform vec3 beam_origin;
uniform vec3 beam_axis;
uniform float beam_slope;
uniform float beam_opacity;
uniform vec3 camera_position;
uniform sampler2D scene_depth;
uniform float near_plane;
uniform float far_plane;
uniform float soft_intersection;
uniform float fog_power;
uniform float scattering_strength;

in vec3 world_position;
in float progress;
out vec4 frag_color;

float linear_depth(float depth)
{
    return near_plane * far_plane /
        (far_plane - depth * (far_plane - near_plane));
}

void main()
{
    float surface_depth = texelFetch(scene_depth, ivec2(gl_FragCoord.xy), 0).r;
    float gap = linear_depth(surface_depth) - get_fog_distance();
    if (gap <= 0.0) discard;

    vec3 offset = world_position - beam_origin;
    vec3 radial = offset - beam_axis * dot(offset, beam_axis);
    float radial_length = length(radial);
    if (radial_length < 0.00001) discard;

    // Continuous normal of the ideal cone, independent of triangle faces.
    vec3 normal = normalize(radial / radial_length - beam_axis * beam_slope);
    vec3 to_camera = camera_position - world_position;
    vec3 direction = to_camera / max(length(to_camera), 0.00001);
    float edge = smoothstep(0.0, 1.0, abs(dot(normal, direction)));
    float fade = smoothstep(0.0, 0.12, progress) *
        (1.0 - smoothstep(0.0, 1.0, progress));
    float intersection = smoothstep(0.0, max(soft_intersection, 0.0001), gap);
    float fog = fog_power <= 0.0 ? 1.0 :
        pow(1.0 - calculate_fog(get_fog_distance()), fog_power);
    float opacity = scattering_strength * beam_opacity * edge * edge * fade * intersection * fog;
    frag_color = vec4(beam_color, opacity);
}
