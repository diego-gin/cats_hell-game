import math

import pygame

from settings import AudioSettings


# Spatial audio
def calculate_attenuation(distance, sound_range):
    if sound_range <= 0.0:
        return 0.0

    attenuation = 1.0 - distance / sound_range

    return max(0.0, attenuation)


def calculate_pan(listener_position, listener_angle, source_position):
    listener_x, _, listener_z = listener_position
    source_x, _, source_z = source_position

    dx = source_x - listener_x
    dz = source_z - listener_z

    if dx == 0.0 and dz == 0.0:
        return 0.0

    source_angle = math.atan2(-dx, -dz)
    relative_angle = listener_angle - source_angle

    return math.sin(relative_angle)


def calculate_spatial_volume(
    listener_position,
    listener_angle,
    source_position,
    distance,
):
    attenuation = calculate_attenuation(
        distance,
        AudioSettings.SOUND_RANGE,
    )

    pan = calculate_pan(
        listener_position,
        listener_angle,
        source_position,
    )

    left = attenuation * (1.0 - max(0.0, pan))
    right = attenuation * (1.0 + min(0.0, pan))

    return left, right


def get_available_channel(channels, occupied_channels):
    for channel_id in channels:
        if channel_id in occupied_channels:
            continue

        channel = pygame.mixer.Channel(channel_id)

        if not channel.get_busy():
            return channel_id

    return None


class SoundEmitter:
    def __init__(self, name, get_position, settings, category, occupied_channels=None):
        self.name = name
        self.category = category
        self.get_position = get_position

        self.effects = settings.get("effects", {})

        self.channels = ()
        self.occupied_channels = occupied_channels

        self.active = False
        self.retiring = False

        self.left_volume = 0.0
        self.right_volume = 0.0

        self.playbacks = []

        self.next_hit_sound = 0

    def play(self, effect_name, resources):
        if not self.active:
            return

        if self.retiring:
            return

        effect = self.effects.get(effect_name)

        if effect is None:
            return

        loop = effect.get("loop", False)

        if effect_name == "death":
            loop = False

        if not loop and effect_name != "death":
            if self.left_volume <= 0 and self.right_volume <= 0:
                return

        name = resources.get_sound_name("emitter", effect_name, self.name)
        sound = resources.get_sound(name)

        if sound is None:
            return

        if self.category == "enemy":
            if effect_name == "idle":
                for playback in self.playbacks:
                    if playback["effect_name"] in ("idle", "hit"):
                        return

            elif effect_name == "hit":
                current_time = pygame.time.get_ticks()

                if current_time < self.next_hit_sound:
                    return

                self.stop_effect("idle")

        base_volume = effect.get("volume", 1.0)

        volume = base_volume * AudioSettings.MASTER_VOLUME * AudioSettings.SFX_VOLUME

        if self.occupied_channels is None:
            occupied_channels = {playback["channel_id"] for playback in self.playbacks}
        else:
            occupied_channels = self.occupied_channels

        channel_id = get_available_channel(
            self.channels,
            occupied_channels,
        )

        if channel_id is None:
            return

        channel = pygame.mixer.Channel(channel_id)

        loops = -1 if loop else 0
        channel.play(sound, loops=loops)

        if self.category == "enemy" and effect_name == "hit":
            duration = sound.get_length()
            cooldown = AudioSettings.HIT_SOUND_COOLDOWN

            self.next_hit_sound = pygame.time.get_ticks() + (duration + cooldown) * 1000

        if self.occupied_channels is not None:
            self.occupied_channels[channel_id] = self

        left = self.left_volume * volume
        right = self.right_volume * volume

        channel.set_volume(left, right)

        self.playbacks.append(
            {
                "channel_id": channel_id,
                "effect_name": effect_name,
                "volume": base_volume,
            }
        )

    def stop_effect(self, effect_name):
        for playback in self.playbacks.copy():
            if playback["effect_name"] != effect_name:
                continue

            channel_id = playback["channel_id"]
            channel = pygame.mixer.Channel(channel_id)

            channel.stop()

            if self.occupied_channels is not None:
                self.occupied_channels.pop(channel_id, None)

            self.playbacks.remove(playback)

    def stop_playbacks(self):
        for playback in self.playbacks:
            channel_id = playback["channel_id"]
            channel = pygame.mixer.Channel(channel_id)

            channel.stop()

            if self.occupied_channels is not None:
                self.occupied_channels.pop(channel_id, None)

        self.playbacks.clear()

    def is_in_range(self, listener_position):
        distance = math.dist(
            listener_position,
            self.get_position(),
        )

        return distance <= AudioSettings.SOUND_ACTIVATION_RANGE

    def deactivate(self):
        self.stop_playbacks()

        if self.category == "enemy":
            self.channels = ()

        self.active = False
        self.left_volume = 0.0
        self.right_volume = 0.0

    def retire(self, resources, listener_position, listener_angle):
        self.stop_playbacks()

        position = self.get_position()
        distance = math.dist(listener_position, position)

        self.left_volume, self.right_volume = calculate_spatial_volume(
            listener_position,
            listener_angle,
            position,
            distance,
        )

        self.play("death", resources)

        self.retiring = True

    def update_playbacks(self):
        for playback in self.playbacks.copy():
            channel_id = playback["channel_id"]
            channel = pygame.mixer.Channel(channel_id)

            if not channel.get_busy():
                if self.occupied_channels is not None:
                    self.occupied_channels.pop(channel_id, None)

                self.playbacks.remove(playback)
                continue

            volume = (
                playback["volume"]
                * AudioSettings.MASTER_VOLUME
                * AudioSettings.SFX_VOLUME
            )

            left = self.left_volume * volume
            right = self.right_volume * volume

            channel.set_volume(left, right)

    def update_loops(self, resources):
        for effect_name, effect in self.effects.items():
            if effect_name == "death" or not effect.get("loop", False):
                continue

            playing = any(
                playback["effect_name"] == effect_name for playback in self.playbacks
            )

            if not playing:
                self.play(effect_name, resources)

    def update(self, listener_position, listener_angle, resources):
        position = self.get_position()
        distance = math.dist(listener_position, position)

        if not self.retiring and distance > AudioSettings.SOUND_ACTIVATION_RANGE:
            if self.active:
                self.deactivate()

            return

        self.left_volume, self.right_volume = calculate_spatial_volume(
            listener_position,
            listener_angle,
            position,
            distance,
        )

        self.active = True

        self.update_playbacks()

        if not self.retiring:
            self.update_loops(resources)
