"""Tam sayı ölçekli GL sunumu. SDL ve çevrimdışı test aynı geçişleri kullanır."""
from __future__ import annotations

from contextlib import ExitStack
from typing import TYPE_CHECKING

import pygame

from src.config import (
    GPU_BLOOM_RADIUS, GPU_BLOOM_SIGMA, GPU_BLOOM_THRESHOLD, GPU_CRT_DIM,
    GPU_PULSE_FRAMES, INTERNAL_HEIGHT, INTERNAL_WIDTH,
)

if TYPE_CHECKING:
    import moderngl as gl


# Dört köşe için ayrı bir köşe tamponu gerekmiyor.
_VERTEX = """
#version 330 core
void main() {
    vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
"""

_BRIGHT = """
#version 330 core
uniform sampler2D source;
uniform float threshold;
out vec4 result;
void main() {
    // Tek parlak piksel ortalamada kaybolmasın diye önce eşiği uygula.
    ivec2 origin = ivec2(gl_FragCoord.xy) * 2;
    vec3 sum = vec3(0.0);
    for (int y = 0; y < 2; ++y)
        for (int x = 0; x < 2; ++x) {
            vec3 rgb = texelFetch(source, origin + ivec2(x, y), 0).rgb;
            sum += max(rgb - threshold, 0.0);
        }
    result = vec4(sum / 4.0, 1.0);
}
"""

_BLUR = """
#version 330 core
uniform sampler2D source;
uniform ivec2 axis;
uniform int radius;
uniform float sigma;
out vec4 result;
void main() {
    ivec2 pos = ivec2(gl_FragCoord.xy);
    ivec2 last = textureSize(source, 0) - 1;
    vec3 sum = vec3(0.0);
    float total = 0.0;
    for (int i = -radius; i <= radius; ++i) {
        float weight = exp(-float(i * i) / (2.0 * sigma * sigma));
        ivec2 tap = clamp(pos + i * axis, ivec2(0), last);
        sum += texelFetch(source, tap, 0).rgb * weight;
        total += weight;
    }
    result = vec4(sum / total, 1.0);
}
"""

_COMPOSE = """
#version 330 core
uniform sampler2D source;
uniform sampler2D halo;
uniform ivec2 origin;
uniform int scale;
uniform float bloom;
uniform float pulse;
uniform float scanline;
out vec4 result;
void main() {
    // Doku satırları Pygame sırasındadır. Yalnız son geçişte Y ters çevrilir.
    ivec2 size = textureSize(source, 0);
    ivec2 pixel = ivec2(gl_FragCoord.xy) - origin;
    pixel.y = size.y * scale - 1 - pixel.y;
    ivec2 pos = pixel / scale;
    vec3 rgb = texelFetch(source, pos, 0).rgb;
    if (pulse > 0.0) {
        ivec2 left = ivec2(max(pos.x - 1, 0), pos.y);
        ivec2 right = ivec2(min(pos.x + 1, size.x - 1), pos.y);
        vec2 shifted = vec2(texelFetch(source, left, 0).r,
                            texelFetch(source, right, 0).b);
        rgb.rb = mix(rgb.rb, shifted, pulse);
    }
    if (bloom > 0.0)
        rgb += bloom * texture(halo, (vec2(pos) + 0.5) / vec2(size)).rgb;
    if (scale > 1 && pixel.y % scale == scale - 1)
        rgb *= 1.0 - scanline;
    result = vec4(rgb, 1.0);
}
"""


class GpuPresenter:
    """Pencere bağlamına sahip olur. Dışarıdan verilen test bağlamı ödünçtür."""

    def __init__(self, context: gl.Context | None = None) -> None:
        import moderngl

        self._resources = ExitStack()
        self._strength = 0.0
        self._remaining = 0
        try:
            self._ctx = context or moderngl.create_context()
            if context is None:
                self._resources.callback(self._ctx.release)
            size = (INTERNAL_WIDTH, INTERNAL_HEIGHT)
            self._canvas = self._ctx.texture(size, 4)
            self._resources.callback(self._canvas.release)
            self._canvas.filter = (moderngl.NEAREST, moderngl.NEAREST)
            # Isima kaynagi: sahnenin arayuzden ONCEKI hali (`bloom_source`).
            self._world = self._ctx.texture(size, 4)
            self._resources.callback(self._world.release)
            self._world.filter = (moderngl.NEAREST, moderngl.NEAREST)
            self._halo, self._scratch = self._buffer(), self._buffer()
            self._bright = self._quad(_BRIGHT)
            self._blur = self._quad(_BLUR)
            self._compose = self._quad(_COMPOSE)
            self._bright.program["threshold"].value = GPU_BLOOM_THRESHOLD
            self._blur.program["radius"].value = GPU_BLOOM_RADIUS
            self._blur.program["sigma"].value = GPU_BLOOM_SIGMA
            self._compose.program["halo"].value = 1
        except Exception:
            self.release()
            raise

    def _buffer(self) -> gl.Framebuffer:
        size = (INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2)
        # Yalnız ışık dokusu doğrusal süzülür. Kenarlar karşı tarafa taşmaz.
        light = self._ctx.texture(size, 4, dtype="f2")
        self._resources.callback(light.release)
        light.repeat_x = light.repeat_y = False
        buffer = self._ctx.framebuffer([light])
        self._resources.callback(buffer.release)
        return buffer

    def _quad(self, fragment: str) -> gl.VertexArray:
        program = self._ctx.program(vertex_shader=_VERTEX, fragment_shader=fragment)
        self._resources.callback(program.release)
        program["source"].value = 0
        quad = self._ctx.vertex_array(program, [], mode=self._ctx.TRIANGLE_STRIP)
        self._resources.callback(quad.release)
        return quad

    def _draw_bloom(self, source: gl.Texture) -> None:
        self._halo.use()
        source.use(0)
        self._bright.render(vertices=4)
        for source, target, axis in ((self._halo, self._scratch, (1, 0)),
                                     (self._scratch, self._halo, (0, 1))):
            target.use()
            source.color_attachments[0].use(0)
            self._blur.program["axis"].value = axis
            self._blur.render(vertices=4)

    def pulse(self, strength: float) -> None:
        """Kayma her zaman tek pikseldir. Yalnız kanal katkısı söner."""
        self._strength = min(1.0, max(0.0, strength))
        self._remaining = GPU_PULSE_FRAMES if self._strength else 0

    def draw(self, canvas: pygame.Surface, viewport: pygame.Rect, *,
             bloom: float = 0.0, crt: str = "off",
             target: gl.Framebuffer | None = None,
             bloom_source: bytes | None = None) -> None:
        """Hedefin tamamını siyaha temizle, Pygame görünümünü GL'ye taşı.

        `bloom_source`: halenin hesaplandığı kare (RGBA bayt, tuval boyu).
        Verilirse ışıma yalnız ondan doğar - sahne onu arayüzü çizmeden
        önce bırakır, yazılar ve HUD parlamaz. Verilmezse tuvalin kendisi.
        """
        if target is None:
            target = self._ctx.screen
            # SDL boyut değişince GL yüzeyi eski boyutu bildirebilir.
            height = pygame.display.get_window_size()[1]
        else:
            height = target.height
        self._canvas.write(pygame.image.tobytes(canvas, "RGBA"))
        if bloom > 0.0:
            if bloom_source is not None:
                self._world.write(bloom_source)
            self._draw_bloom(self._canvas if bloom_source is None else self._world)
        target.use()
        target.clear()
        origin = (viewport.x, height - viewport.bottom)
        self._ctx.viewport = (*origin, *viewport.size)
        self._canvas.use(0)
        self._halo.color_attachments[0].use(1)
        program = self._compose.program
        program["origin"].value = origin
        program["scale"].value = viewport.width // INTERNAL_WIDTH
        program["bloom"].value = bloom
        program["scanline"].value = GPU_CRT_DIM if crt == "soft" else 0.0
        program["pulse"].value = self._strength * self._remaining / GPU_PULSE_FRAMES
        self._compose.render(vertices=4)
        self._remaining = max(0, self._remaining - 1)

    def release(self) -> None:
        """SDL pencereyi değiştirmeden önce bağlama ait kaynakları bırak."""
        self._resources.close()
