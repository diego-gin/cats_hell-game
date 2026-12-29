import moderngl
from pathlib import Path

from settings import BloomSettings, DisplaySettings


class Bloom:
    def __init__(self, context, screen_buffer):
        self.context = context
        
        width, height = DisplaySettings.INTERNAL_RESOLUTION
        scale = BloomSettings.RESOLUTION_SCALE
        
        self.resolution = (max(1, int(width * scale)), max(1, int(height * scale)))

        directory = Path(__file__).parent / "shaders"
        vertex = (directory / "screen.vert").read_text()
        
        self.extract_program = context.program(
            vertex_shader=vertex,
            fragment_shader=(directory / "bloom_extract.frag").read_text(),
        )
        
        self.blur_program = context.program(
            vertex_shader=vertex,
            fragment_shader=(directory / "bloom_blur.frag").read_text(),
        )
        
        self.extract_program["source_texture"].value = 0
        self.blur_program["source_texture"].value = 0
        
        self.extract_quad = context.vertex_array(
            self.extract_program, [(screen_buffer, "2f 2f", "in_position", "in_uv")]
        )
        
        self.blur_quad = context.vertex_array(
            self.blur_program, [(screen_buffer, "2f 2f", "in_position", "in_uv")]
        )
        
        self.texture = self.create_texture()
        self.temp_texture = self.create_texture()
        self.framebuffer = context.framebuffer(color_attachments=[self.texture])
        self.temp_framebuffer = context.framebuffer(color_attachments=[self.temp_texture])

    def create_texture(self):
        texture = self.context.texture(self.resolution, 4, dtype="f2")
        texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
        texture.repeat_x = False
        texture.repeat_y = False
        
        return texture

    def render(self, emissive_texture):
        self.context.disable(moderngl.DEPTH_TEST | moderngl.BLEND | moderngl.CULL_FACE)
        
        self.framebuffer.use()
        
        self.context.viewport = (0, 0, *self.resolution)
        
        self.extract_program["threshold"].value = BloomSettings.THRESHOLD
        self.extract_program["peak_preservation"].value = BloomSettings.PEAK_PRESERVATION
        self.extract_program["target_size"].value = self.resolution
        
        emissive_texture.use(location=0)
        
        self.extract_quad.render(moderngl.TRIANGLES)

        width, height = self.resolution
        
        self.blur_program["radius"].value = BloomSettings.RADIUS
        
        self.temp_framebuffer.use()
        
        self.blur_program["direction"].value = (1.0 / width, 0.0)
        
        self.texture.use(location=0)
        
        self.blur_quad.render(moderngl.TRIANGLES)

        self.framebuffer.use()
        
        self.blur_program["direction"].value = (0.0, 1.0 / height)
        
        self.temp_texture.use(location=0)
        
        self.blur_quad.render(moderngl.TRIANGLES)

    def release(self):
        for resource in (self.extract_quad, self.blur_quad, self.framebuffer,
                         self.temp_framebuffer, self.texture, self.temp_texture,
                         self.extract_program, self.blur_program):
            
            resource.release()
