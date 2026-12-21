#version 330 core

uniform vec3 beam_color;
uniform float beam_opacity;
uniform vec3 camera_position;

in vec3 world_position;
in float progress;

out vec4 frag_color;

void main()
{
    vec3 normal = normalize(
        cross(dFdx(world_position), dFdy(world_position))
    );

    vec3 direction = normalize(
        camera_position - world_position
    );

    float edge = abs(dot(normal, direction));
    edge = smoothstep(0.0, 1.0, edge);

    float fade = 1.0 - smoothstep(0.0, 1.0, progress);

    edge *= edge;

    float opacity = beam_opacity * edge * fade;

    frag_color = vec4(beam_color, opacity);
}