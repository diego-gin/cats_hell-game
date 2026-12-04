
#version 330 core

in vec3 in_position;
in vec2 in_uv;

uniform mat4 projection;
uniform mat4 view;

out vec3 world_position;
out vec2 uv;

void main()
{
    world_position = in_position;
    uv = in_uv;

    gl_Position = projection * view
        * vec4(in_position, 1.0);
}