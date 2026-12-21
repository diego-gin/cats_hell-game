#version 330 core

in vec3 in_position;
in float in_progress;

uniform mat4 projection;
uniform mat4 view;

out vec3 world_position;
out float progress;

void main()
{
    world_position = in_position;
    progress = in_progress;

    gl_Position = projection * view
                * vec4(in_position, 1.0);
}