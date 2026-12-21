#version 330 core

uniform sampler2D sky_texture;

uniform mat4 inverse_projection;
uniform mat3 inverse_view;

uniform float sky_rotation;

in vec2 screen_position;

out vec4 frag_color;

const float PI = 3.14159265359;
const float TAU = 6.28318530718;

void main() {
    vec4 clip_position = vec4(screen_position, 1.0, 1.0);

    vec4 view_position = inverse_projection * clip_position;

    vec3 view_direction = normalize(view_position.xyz);

    vec3 direction = normalize(inverse_view * view_direction);

    float longitude = atan(-direction.x, -direction.z);
    float latitude = asin(clamp(direction.y, -1.0, 1.0));

    longitude += sky_rotation;

    float u = longitude / TAU + 0.5;
    float v = latitude / PI + 0.5;

    vec2 uv = vec2(u, v);

    frag_color = texture(sky_texture, uv);
}