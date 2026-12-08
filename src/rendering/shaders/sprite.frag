
#version 330 core

uniform sampler2D sprite_texture;

in vec2 uv;

out vec4 frag_color;

void main() {
    vec4 color = texture(sprite_texture, uv);

    if (color.a < 0.5) {
        discard;
    }

    frag_color = color;
}