#version 330 core

uniform sampler2D source_texture;
uniform float threshold;
uniform float peak_preservation;
uniform vec2 target_size;
in vec2 uv;
out vec4 frag_color;

void main()
{
    ivec2 size = textureSize(source_texture, 0);
    vec2 pixel = floor(uv * target_size);
    vec2 ratio = vec2(size) / target_size;
    ivec2 first = ivec2(floor(pixel * ratio));
    ivec2 last = min(size, ivec2(floor((pixel + 1.0) * ratio)));
    last = min(size, max(last, first + ivec2(1)));
    vec3 sum = vec3(0.0);
    vec3 brightest = vec3(0.0);
    float brightest_peak = 0.0;
    float count = 0.0;
    
    for (int y = first.y; y < last.y; ++y)
    {
        for (int x = first.x; x < last.x; ++x)
        {
            vec3 color = texelFetch(source_texture, ivec2(x, y), 0).rgb;
            float peak = max(color.r, max(color.g, color.b));
            vec3 extracted = color * (max(peak - threshold, 0.0) / max(peak, 0.0001));
            sum += extracted;
            if (peak > brightest_peak) {
                brightest_peak = peak;
                brightest = extracted;
            }
            count += 1.0;
        }
    }
    frag_color = vec4(mix(sum / max(count, 1.0), brightest, peak_preservation), 1.0);
}
