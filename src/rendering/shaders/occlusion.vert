#version 330 core

in vec3 in_position;

uniform mat4 projection;
uniform mat4 view;

uniform vec3 bounds_min;
uniform vec3 bounds_max;

void main()
{
    vec3 position = mix(
        bounds_min,
        bounds_max,
        in_position
    );

    gl_Position = projection * view * vec4(position, 1.0);
}