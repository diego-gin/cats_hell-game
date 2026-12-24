import pygame

from .settings import DebugSettings


class DebugOverlay:
    def __init__(self):
        self.font = pygame.font.Font(None, DebugSettings.FONT_SIZE)

        self.controls = (
            "1 - Woman",
            "2 - Hazmat",
            "3 - Elite",
            "4 - Gman",
            "I - Idle",
            "M - Move",
            "T - Attack",
            "K - Kill enemy",
            "B - Restore enemy",
            "5 / 6 - Damage / Heal",
            "7 - Get Katana",
            "8 - Get Pistol",
            "9 - Get Machine Gun",
            "F5 - Restart",
            "F1 - Hide controls",
        )

        self.panel = self.create_panel()

        self.performance_panel = None
        self.performance_elapsed = 0.0
        self.performance_samples = []

    def create_panel(self):
        padding = DebugSettings.PADDING
        spacing = DebugSettings.LINE_SPACING

        title = self.font.render("DEBUG CONTROLS", True, DebugSettings.TITLE_COLOR)

        lines = [title]

        for control in self.controls:
            text = self.font.render(control, True, DebugSettings.TEXT_COLOR)

            lines.append(text)

        width = max(line.get_width() for line in lines)
        width += padding * 2

        line_height = self.font.get_height() + spacing
        height = line_height * (len(lines) + 1)
        height += padding * 2

        panel = pygame.Surface((width, height), pygame.SRCALPHA)

        panel.fill(DebugSettings.BACKGROUND_COLOR)

        y = padding

        for line in lines:
            panel.blit(line, (padding, y))
            y += line_height

        return panel

    def render(self, canvas, selected_enemy):
        position = DebugSettings.POSITION
        padding = DebugSettings.PADDING

        canvas.blit(self.panel, position)

        enemy_name = selected_enemy or "None"

        text = self.font.render(
            f"Selected: {enemy_name}", True, DebugSettings.TITLE_COLOR
        )

        x = position[0] + padding
        y = position[1] + self.panel.get_height()
        y -= padding + self.font.get_height()

        canvas.blit(text, (x, y))

    def update_performance(
        self,
        frame_time,
        update_time,
        render_time,
        enemies,
        particles,
        timings,
    ):
        self.performance_elapsed += frame_time

        self.performance_samples.append(
            (frame_time, update_time, render_time, timings.copy())
        )

        if self.performance_elapsed < DebugSettings.PERFORMANCE_INTERVAL:
            return

        samples = self.performance_samples
        count = len(samples)

        frame = sum(sample[0] for sample in samples) / count
        update = sum(sample[1] for sample in samples) / count
        render = sum(sample[2] for sample in samples) / count

        lines = [
            "PERFORMANCE",
            f"FPS: {1.0 / max(frame, 0.000001):.1f}",
            f"Frame: {frame * 1000:.2f} ms",
            f"Update: {update * 1000:.2f} ms",
        ]

        measured_time = 0.0

        for name in timings:
            elapsed = sum(sample[3].get(name, 0.0) for sample in samples) / count

            measured_time += elapsed

            lines.append(f"  {name}: {elapsed * 1000:.2f} ms")

        other = max(0.0, update - measured_time)

        lines.extend(
            [
                f"  Other: {other * 1000:.2f} ms",
                f"Render CPU: {render * 1000:.2f} ms",
                f"Enemies: {enemies}",
                f"Particles: {particles}",
            ]
        )

        self.performance_panel = self.create_performance_panel(lines)

        self.performance_elapsed = 0.0
        self.performance_samples.clear()

    def create_performance_panel(self, lines):
        padding = DebugSettings.PADDING
        spacing = DebugSettings.LINE_SPACING

        surfaces = [
            self.font.render(line, True, DebugSettings.TEXT_COLOR) for line in lines
        ]

        line_height = self.font.get_height() + spacing

        width = max(surface.get_width() for surface in surfaces)
        width += padding * 2

        height = line_height * len(surfaces) + padding * 2

        panel = pygame.Surface((width, height), pygame.SRCALPHA)
        panel.fill(DebugSettings.BACKGROUND_COLOR)

        y = padding

        for surface in surfaces:
            panel.blit(surface, (padding, y))
            y += line_height

        return panel

    def render_performance(self, canvas):
        if self.performance_panel is None:
            return

        canvas.blit(
            self.performance_panel,
            DebugSettings.PERFORMANCE_POSITION,
        )
