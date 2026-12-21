#version 330 core
#include lighting

uniform sampler2D viewmodel_texture;

uniform float luminosity;
uniform vec3 light_color;

uniform vec3 flash_color;
uniform float flash_intensity;

uniform vec3 viewmodel_position;

in vec2 uv;

out vec4 frag_color;

void main()
{
    vec4 sprite = texture(viewmodel_texture, uv);

    vec3 ambient_light = light_color * luminosity;

    vec3 map_light = calculate_lighting(
        viewmodel_position,
        vec3(0.0),
        false
    );

    vec3 dynamic_light = flash_color * flash_intensity;

    vec3 color = sprite.rgb * (
        ambient_light + map_light + dynamic_light
    );

    frag_color = vec4(color, sprite.a);
}