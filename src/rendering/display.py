
import moderngl
import numpy as np
import pygame

from settings import DisplaySettings


class Display:
    def __init__(self, context, program):
        self.context = context
        self.program = program

        self.create_screen_quad()
        self.create_ui_texture()


    def create_framebuffer(self):
        self.scene_texture = self.context.texture(
            DisplaySettings.INTERNAL_SIZE, 4
        )

        self.scene_texture.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )

        self.depth_buffer = self.context.depth_renderbuffer(
            DisplaySettings.INTERNAL_SIZE
        )

        self.framebuffer = self.context.framebuffer(
            color_attachments=[self.scene_texture],
            depth_attachment=self.depth_buffer,
        )


    def create_screen_quad(self):
        vertices = np.array([
            [-1, -1, 0, 0],
            [ 1, -1, 1, 0],
            [ 1,  1, 1, 1],
            [-1, -1, 0, 0],
            [ 1,  1, 1, 1],
            [-1,  1, 0, 1],
        ], dtype="f4")

        self.screen_buffer = self.context.buffer(
            vertices.tobytes()
        )

        self.screen_quad = self.context.vertex_array(
            self.program,
            [
                (
                    self.screen_buffer,
                    "2f 2f",
                    "in_position",
                    "in_uv",
                ),
            ],
        )


    def create_ui_texture(self):
        self.ui_texture = self.context.texture(
            DisplaySettings.INTERNAL_SIZE, 4
        )

        self.ui_texture.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )


    def begin_scene(self):
        self.framebuffer.use()

        self.context.viewport = (0, 0, *DisplaySettings.INTERNAL_SIZE)

        self.context.enable(moderngl.DEPTH_TEST)
        self.context.disable(moderngl.BLEND)


    def calculate_viewport(self, screen_size):
        screen_width, screen_height = screen_size
        width, height = DisplaySettings.INTERNAL_SIZE

        scale = min(
            screen_width / width,
            screen_height / height,
        )

        viewport_width = int(width * scale)
        viewport_height = int(height * scale)

        offset_x = (screen_width - viewport_width) // 2
        offset_y = (screen_height - viewport_height) // 2

        return (
            offset_x,
            offset_y,
            viewport_width,
            viewport_height,
        )


    def get_canvas_position(self, position, screen_size):
        viewport = self.calculate_viewport(screen_size)

        offset_x, offset_y, viewport_width, viewport_height = viewport

        width, height = DisplaySettings.INTERNAL_SIZE
        mouse_x, mouse_y = position

        scale_x = width / viewport_width
        scale_y = height / viewport_height

        canvas_x = (mouse_x - offset_x) * scale_x
        canvas_y = (mouse_y - offset_y) * scale_y

        return canvas_x, canvas_y    


    def present(self, canvas, screen_size, gameplay):
        self.context.screen.use()

        self.context.viewport = (0, 0, *screen_size)

        self.context.disable(moderngl.DEPTH_TEST)
        self.context.disable(moderngl.BLEND)

        self.context.clear(0.0, 0.0, 0.0)

        viewport = self.calculate_viewport(screen_size)

        self.context.viewport = viewport

        if gameplay:
            self.scene_texture.use(location=0)
            self.screen_quad.render(moderngl.TRIANGLES)

        ui_data = pygame.image.tobytes(canvas, "RGBA", True)

        self.ui_texture.write(ui_data)

        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        self.ui_texture.use(location=0)
        self.screen_quad.render(moderngl.TRIANGLES)

        self.context.disable(moderngl.BLEND)