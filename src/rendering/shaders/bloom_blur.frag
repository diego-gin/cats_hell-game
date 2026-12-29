#version 330 core

uniform sampler2D source_texture;
uniform vec2 direction;
uniform float radius;

in vec2 uv;
out vec4 frag_color;

void main()
{
    vec3 color = vec3(0.0);
    float total_weight = 0.0;

    float sigma = clamp(radius * 1.5, 0.5, 8.0);
    int extent = int(ceil(sigma * 3.0));

    for (int i = -extent; i <= extent; i++)
    {
        float offset = float(i);
        float weight = exp(-(offset * offset) / (2.0 * sigma * sigma));

        color += texture(
            source_texture,
            uv + direction * offset
        ).rgb * weight;

        total_weight += weight;
    }

    frag_color = vec4(color / total_weight, 1.0);
}