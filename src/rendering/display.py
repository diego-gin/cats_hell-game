import moderngl
import numpy as np
import pygame

from settings import DisplaySettings, ADSSettings, BloomSettings

from .bloom import Bloom


class Display:
    def __init__(self, context, program, viewmodel_program):
        self.context = context
        self.program = program

        self.viewmodel_program = viewmodel_program

        self.viewmodel_program["viewmodel_texture"].value = 0
        self.viewmodel_program["flash_intensity"].value = 0.0

        self.program["screen_texture"].value = 0
        self.program["sprite_texture"].value = 1

        self.program["bloom_texture"].value = 2
        self.program["bloom_intensity"].value = 0.0
        self.bloom = None

        self.program["compose_world"].value = False
        self.program["blur_strength"].value = 0.0

        self.program["blur_start"].value = ADSSettings.BLUR_START
        self.program["blur_end"].value = ADSSettings.BLUR_END

        self.create_screen_quad()

        self.create_ui_texture()
        self.create_viewmodel_texture()
        self.create_muzzle_flash_texture()
        self.create_hud_texture()

    def create_framebuffer(self):
        self.scene_texture = self.context.texture(
            DisplaySettings.INTERNAL_RESOLUTION,
            4,
            dtype="f2",
        )

        self.scene_texture.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )

        self.emissive_texture = self.context.texture(
            DisplaySettings.INTERNAL_RESOLUTION, 4, dtype="f2"
        )
        self.emissive_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.emissive_texture.repeat_x = False
        self.emissive_texture.repeat_y = False

        self.depth_buffer = self.context.depth_texture(
            DisplaySettings.INTERNAL_RESOLUTION
        )

        self.depth_buffer.compare_func = ""

        self.depth_buffer.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )

        self.depth_buffer.repeat_x = False
        self.depth_buffer.repeat_y = False

        self.framebuffer = self.context.framebuffer(
            color_attachments=[self.scene_texture, self.emissive_texture],
            depth_attachment=self.depth_buffer,
        )

        # Color-only target: the beam shader can safely sample scene depth.
        self.beam_framebuffer = self.context.framebuffer(
            color_attachments=[self.scene_texture],
        )

    def create_sprite_framebuffer(self):
        resolution = DisplaySettings.SPRITE_RESOLUTION

        self.sprite_texture = self.context.texture(
            resolution,
            4,
        )

        self.sprite_texture.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )

        self.sprite_depth_buffer = self.context.depth_renderbuffer(resolution)

        self.sprite_framebuffer = self.context.framebuffer(
            color_attachments=[self.sprite_texture],
            depth_attachment=self.sprite_depth_buffer,
        )

    def create_screen_quad(self):
        vertices = np.array(
            [
                [-1, -1, 0, 0],
                [1, -1, 1, 0],
                [1, 1, 1, 1],
                [-1, -1, 0, 0],
                [1, 1, 1, 1],
                [-1, 1, 0, 1],
            ],
            dtype="f4",
        )

        self.screen_buffer = self.context.buffer(vertices.tobytes())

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

        self.viewmodel_quad = self.context.vertex_array(
            self.viewmodel_program,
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
        self.ui_texture = self.context.texture(DisplaySettings.INTERNAL_RESOLUTION, 4)

        self.ui_texture.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )

    def create_viewmodel_texture(self):
        self.viewmodel_texture = self.context.texture(
            DisplaySettings.VIEWMODEL_RESOLUTION, 4
        )

        self.viewmodel_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)

    def create_muzzle_flash_texture(self):
        self.muzzle_flash_texture = self.context.texture(
            DisplaySettings.VIEWMODEL_RESOLUTION,
            4,
        )

        self.muzzle_flash_texture.filter = (
            moderngl.LINEAR,
            moderngl.LINEAR,
        )

        self.muzzle_flash_texture.repeat_x = False
        self.muzzle_flash_texture.repeat_y = False

    def create_hud_texture(self):
        self.hud_texture = self.context.texture(DisplaySettings.HUD_RESOLUTION, 4)

        self.hud_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)

    def begin_scene(self):
        self.framebuffer.use()

        self.context.viewport = (0, 0, *DisplaySettings.INTERNAL_RESOLUTION)

        self.context.enable(moderngl.DEPTH_TEST)
        self.context.disable(moderngl.BLEND)

    def begin_sprites(self):
        self.sprite_framebuffer.use()

        resolution = DisplaySettings.SPRITE_RESOLUTION

        self.context.viewport = (0, 0, *resolution)

        self.context.enable(moderngl.DEPTH_TEST)
        self.context.disable(moderngl.BLEND)

        self.sprite_framebuffer.clear(
            0.0,
            0.0,
            0.0,
            0.0,
            depth=1.0,
        )

    def calculate_viewport(self, screen_size):
        screen_width, screen_height = screen_size

        width, height = DisplaySettings.INTERNAL_RESOLUTION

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

        width, height = DisplaySettings.INTERNAL_RESOLUTION
        mouse_x, mouse_y = position

        scale_x = width / viewport_width
        scale_y = height / viewport_height

        canvas_x = (mouse_x - offset_x) * scale_x
        canvas_y = (mouse_y - offset_y) * scale_y

        return canvas_x, canvas_y

    def present(
        self,
        canvas,
        screen_size,
        gameplay,
        viewmodel_canvas,
        hud_canvas,
        aim_progress=0.0,
        muzzle_flash_canvas=None,
    ):
        if gameplay and BloomSettings.ENABLED:
            if self.bloom is None:
                self.bloom = Bloom(self.context, self.screen_buffer)

            self.bloom.render(self.emissive_texture)

        self.context.screen.use()

        self.context.viewport = (0, 0, *screen_size)

        self.context.disable(moderngl.DEPTH_TEST)

        self.context.disable(moderngl.BLEND)

        self.context.clear(0.0, 0.0, 0.0)

        viewport = self.calculate_viewport(screen_size)

        self.context.viewport = viewport

        if gameplay:
            self.program["compose_world"].value = True

            blur_strength = ADSSettings.BLUR_STRENGTH * aim_progress

            self.program["blur_strength"].value = blur_strength

            self.scene_texture.use(location=0)
            self.sprite_texture.use(location=1)

            if BloomSettings.ENABLED:
                self.bloom.texture.use(location=2)
                self.program["bloom_intensity"].value = BloomSettings.INTENSITY
            else:
                self.program["bloom_intensity"].value = 0.0

            self.screen_quad.render(moderngl.TRIANGLES)

            self.program["compose_world"].value = False

            self.context.enable(moderngl.BLEND)

            self.context.blend_func = (
                moderngl.SRC_ALPHA,
                moderngl.ONE_MINUS_SRC_ALPHA,
            )

            if muzzle_flash_canvas is not None:
                flash_data = pygame.image.tobytes(
                    muzzle_flash_canvas,
                    "RGBA",
                    True,
                )

                self.muzzle_flash_texture.write(flash_data)
                self.muzzle_flash_texture.use(location=0)

                self.context.blend_func = (
                    moderngl.SRC_ALPHA,
                    moderngl.ONE,
                )

                self.screen_quad.render(moderngl.TRIANGLES)

                self.context.blend_func = (
                    moderngl.SRC_ALPHA,
                    moderngl.ONE_MINUS_SRC_ALPHA,
                )

            viewmodel_data = pygame.image.tobytes(viewmodel_canvas, "RGBA", True)

            self.viewmodel_texture.write(viewmodel_data)
            self.viewmodel_texture.use(location=0)

            self.viewmodel_quad.render(moderngl.TRIANGLES)

            self.context.disable(moderngl.BLEND)

        ui_data = pygame.image.tobytes(canvas, "RGBA", True)

        self.ui_texture.write(ui_data)

        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        self.ui_texture.use(location=0)

        self.screen_quad.render(moderngl.TRIANGLES)

        if gameplay:
            hud_data = pygame.image.tobytes(hud_canvas, "RGBA", True)

            self.hud_texture.write(hud_data)
            self.hud_texture.use(location=0)
            self.screen_quad.render(moderngl.TRIANGLES)

        self.context.disable(moderngl.BLEND)
