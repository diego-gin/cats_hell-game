#version 330 core

uniform sampler2D screen_texture;
uniform sampler2D sprite_texture;
uniform sampler2D bloom_texture;
uniform float bloom_intensity;

uniform bool compose_world;

uniform float blur_strength;
uniform float blur_start;
uniform float blur_end;

in vec2 uv;

out vec4 frag_color;

vec3 tone_map(vec3 color)
{
    float peak = max(color.r, max(color.g, color.b));

    return color / max(peak, 1.0);
}

vec4 sample_world(vec2 position)
{
    position = clamp(position, vec2(0.0), vec2(1.0));

    vec4 scene = texture(screen_texture, position);
    vec4 sprite = texture(sprite_texture, position);

    vec3 scene_color = tone_map(scene.rgb);

    if (bloom_intensity > 0.0)
    {
        vec3 glow = max(texture(bloom_texture, position).rgb * bloom_intensity, vec3(0.0));
        scene_color += (1.0 - scene_color) * (1.0 - exp(-glow));
    }

    vec3 color = mix(scene_color, sprite.rgb, sprite.a);

    return vec4(color, 1.0);
}

void main()
{
    if (!compose_world)
    {
        frag_color = texture(screen_texture, uv);
        return;
    }

    vec2 centered = (uv - 0.5) * 2.0;

    float distance_from_center = length(centered);

    float intensity = smoothstep(
        blur_start,
        blur_end,
        distance_from_center
    );

    float radius = intensity * blur_strength;

    if (radius <= 0.001)
    {
        frag_color = sample_world(uv);
        return;
    }

    vec2 texel = 1.0 / vec2(textureSize(screen_texture, 0));
    vec2 offset = texel * radius;

    vec4 color = sample_world(uv) * 4.0;

    color += sample_world(uv + vec2(offset.x, 0.0)) * 2.0;
    color += sample_world(uv - vec2(offset.x, 0.0)) * 2.0;

    color += sample_world(uv + vec2(0.0, offset.y)) * 2.0;
    color += sample_world(uv - vec2(0.0, offset.y)) * 2.0;

    color += sample_world(uv + offset);
    color += sample_world(uv - offset);

    color += sample_world(uv + vec2(offset.x, -offset.y));
    color += sample_world(uv + vec2(-offset.x, offset.y));

    frag_color = color / 16.0;
}