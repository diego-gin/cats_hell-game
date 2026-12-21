import random

import pygame

from settings import AudioSettings

from .resources import AudioResources
from .emitter import SoundEmitter, get_available_channel


class AudioManager:
    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None

        self.resources = AudioResources()

        self.current_music = None
        self.music_base_volume = 1.0

        self.playlist = self.resources.get_music_playlist()
        random.shuffle(self.playlist)

        self.track_index = 0
        self.track_duration = 0.0

        self.playlist_active = False

        self.music_gain = 1.0
        self.pause_gain = 1.0
        self.pause_target = 1.0

        self.sound_playbacks = {}

        self.fading_out = False
        self.fade_elapsed = 0.0
        self.fade_start_volume = 0.0

        self.listener_position = (0.0, 0.0, 0.0)
        self.listener_angle = 0.0

        self.emitters = {}
        self.occupied_channels = {}

        self.waiting_enemies = []
        self.detected_enemies = []

        enemy_channels = AudioSettings.ENEMY_SLOTS * AudioSettings.CHANNELS_PER_ENEMY
        gameplay_start = AudioSettings.MENU_CHANNELS + enemy_channels

        self.menu_channels = range(AudioSettings.MENU_CHANNELS)
        self.gameplay_channels = range(gameplay_start, AudioSettings.MIXER_CHANNELS)

        self.enemy_slots = []

        for slot_index in range(AudioSettings.ENEMY_SLOTS):
            start = (
                AudioSettings.MENU_CHANNELS
                + slot_index * AudioSettings.CHANNELS_PER_ENEMY
            )
            end = start + AudioSettings.CHANNELS_PER_ENEMY

            self.enemy_slots.append(
                {
                    "channels": range(start, end),
                    "emitter_id": None,
                }
            )

        if self.enabled:
            pygame.mixer.set_num_channels(AudioSettings.MIXER_CHANNELS)
            pygame.mixer.set_reserved(AudioSettings.MIXER_CHANNELS)

            self.resources.preload_effects("menu.effects")

    def get_sound_duration(self, category, effect_name, source=None):
        if not self.enabled:
            return None

        name = self.resources.get_sound_name(category, effect_name, source)

        if name is None:
            return None

        sound = self.resources.get_sound(name)

        if sound is None:
            return None

        return sound.get_length()

    def play_sound(self, category, effect_name, source=None):
        if not self.enabled:
            return

        if category == "emitter":
            emitter = self.emitters.get(source)

            if emitter is not None:
                emitter.play(effect_name, self.resources)
            return

        name = self.resources.get_sound_name(category, effect_name, source)

        if name is None:
            return

        settings = self.resources.get_resource_settings(name)

        if settings is None:
            return

        sound = self.resources.get_sound(name)

        if sound is None:
            return

        base_volume = settings.get("volume", 1.0)

        if category == "weapons":
            base_volume *= AudioSettings.WEAPON_VOLUME

        volume = base_volume * AudioSettings.MASTER_VOLUME * AudioSettings.SFX_VOLUME

        if category == "menu" and effect_name == "hover":
            channel_id = 0

        elif category == "menu" and effect_name == "confirm":
            channel_id = 1

        else:
            if category == "menu":
                channels = self.menu_channels
            else:
                channels = self.gameplay_channels

            channel_id = get_available_channel(
                channels,
                self.occupied_channels,
            )

        if channel_id is None:
            return

        channel = pygame.mixer.Channel(channel_id)

        channel.play(sound)
        channel.set_volume(volume)

        self.sound_playbacks[channel_id] = base_volume

    def stop_sound(self, category, effect_name, source=None):
        if not self.enabled:
            return

        name = self.resources.get_sound_name(category, effect_name, source)

        if name is None:
            return

        sounds = self.resources.get_sounds(name)

        for sound in sounds:
            sound.stop()

    def get_music_volume(self):
        return (
            self.music_base_volume
            * AudioSettings.MASTER_VOLUME
            * AudioSettings.MUSIC_VOLUME
            * self.music_gain
            * self.pause_gain
        )

    def set_music_paused(self, paused):
        if paused:
            self.pause_target = AudioSettings.MUSIC_PAUSE_VOLUME
        else:
            self.pause_target = 1.0

    def update_pause_volume(self, dt):
        duration = AudioSettings.MUSIC_PAUSE_TRANSITION
        difference = 1.0 - AudioSettings.MUSIC_PAUSE_VOLUME
        step = difference * dt / duration

        if self.pause_gain < self.pause_target:
            self.pause_gain = min(
                self.pause_gain + step,
                self.pause_target,
            )

        elif self.pause_gain > self.pause_target:
            self.pause_gain = max(
                self.pause_gain - step,
                self.pause_target,
            )

    def update_sound_volumes(self):
        for channel_id, base_volume in list(self.sound_playbacks.items()):
            channel = pygame.mixer.Channel(channel_id)

            if channel_id in self.occupied_channels or not channel.get_busy():
                del self.sound_playbacks[channel_id]
                continue

            volume = (
                base_volume * AudioSettings.MASTER_VOLUME * AudioSettings.SFX_VOLUME
            )

            channel.set_volume(volume)

    def set_volumes(self, master, music):
        AudioSettings.MASTER_VOLUME = master
        AudioSettings.MUSIC_VOLUME = music

        if not self.enabled:
            return

        self.update_sound_volumes()

        for emitter in self.emitters.values():
            emitter.update_playbacks()

        pygame.mixer.music.set_volume(self.get_music_volume())

    # Music
    def play_playlist(self):
        if not self.enabled or not self.playlist:
            return

        if self.playlist_active:
            return

        self.playlist_active = True
        self.play_current_track()

    def play_credits_music(self):
        if not self.enabled:
            return

        settings = self.resources.get_resource_settings("music.credits")

        if settings is None:
            return

        path = self.resources.directory / settings["path"]

        if not path.is_file():
            return

        self.stop_music()

        self.music_base_volume = settings.get("volume", 1.0)
        self.music_gain = 1.0

        pygame.mixer.music.load(str(path))
        pygame.mixer.music.set_volume(self.get_music_volume())
        start = settings.get("start", 0.0)
        pygame.mixer.music.play(start=start, fade_ms=800)

        self.current_music = path

    def play_current_track(self):
        track = self.playlist[self.track_index]
        path = track["path"]

        self.music_base_volume = track["volume"]
        self.music_gain = 0.0

        self.fading_out = False
        self.fade_elapsed = 0.0

        self.track_duration = pygame.mixer.Sound(str(path)).get_length()

        pygame.mixer.music.load(str(path))
        pygame.mixer.music.set_volume(0.0)
        pygame.mixer.music.play()

        self.current_music = path

    def stop_music(self, fade=False):
        if not self.enabled:
            return

        self.playlist_active = False

        if fade:
            if self.current_music is None or self.fading_out:
                return

            self.fade_start_volume = self.music_gain
            self.fade_elapsed = 0.0
            self.fading_out = True
            return

        pygame.mixer.music.stop()

        self.current_music = None
        self.fading_out = False
        self.fade_elapsed = 0.0
        self.music_gain = 1.0
        self.pause_gain = 1.0
        self.pause_target = 1.0

    # Gameplay audio
    def preload_gameplay(self):
        if not self.enabled:
            return

        self.resources.preload_effects("characters.cat.effects")
        self.resources.preload_effects("gameplay.items")

        weapons = self.resources.get_resource_settings("gameplay.weapons")

        if weapons is not None:
            for weapon_name in weapons:
                name = f"gameplay.weapons.{weapon_name}"
                self.resources.preload_effects(name)

    def pause_gameplay(self, paused=True):
        if not self.enabled:
            return

        for channel_id in range(
            AudioSettings.MENU_CHANNELS,
            AudioSettings.MIXER_CHANNELS,
        ):
            channel = pygame.mixer.Channel(channel_id)

            if paused:
                channel.pause()
            else:
                channel.unpause()

    def stop_gameplay(self):
        if not self.enabled:
            return

        for emitter in self.emitters.values():
            emitter.stop_playbacks()

        for channel_id in range(
            AudioSettings.MENU_CHANNELS,
            AudioSettings.MIXER_CHANNELS,
        ):
            channel = pygame.mixer.Channel(channel_id)

            if channel.get_busy():
                channel.stop()

        self.occupied_channels.clear()

        for channel_id in self.gameplay_channels:
            self.sound_playbacks.pop(channel_id, None)

    # Emitters manager
    def register_emitter(self, emitter_id, category, name, get_position):
        if not self.enabled:
            return

        if emitter_id in self.emitters:
            return

        if category == "enemy":
            resource_name = self.resources.get_character_name(name)
        else:
            resource_name = name

        settings = self.resources.get_resource_settings(resource_name)

        if settings is None or not settings.get("effects"):
            return

        self.resources.preload_effects(f"{resource_name}.effects")

        occupied_channels = None

        if category == "environment":
            occupied_channels = self.occupied_channels

        emitter = SoundEmitter(
            resource_name,
            get_position,
            settings,
            category,
            occupied_channels,
        )

        if category == "environment":
            emitter.channels = self.gameplay_channels

        self.emitters[emitter_id] = emitter

    def remove_emitter(self, emitter_id):
        if emitter_id not in self.emitters:
            return

        self.emitters[emitter_id].deactivate()

        del self.emitters[emitter_id]

        for slot in self.enemy_slots:
            if slot["emitter_id"] == emitter_id:
                slot["emitter_id"] = None
                break

        if emitter_id in self.waiting_enemies:
            self.waiting_enemies.remove(emitter_id)

        if emitter_id in self.detected_enemies:
            self.detected_enemies.remove(emitter_id)

    def clear_emitters(self):
        emitter_ids = list(self.emitters)

        for emitter_id in emitter_ids:
            self.remove_emitter(emitter_id)

    # ENEMY EVENTS
    def notify_detection(self, emitter_id):
        emitter = self.emitters.get(emitter_id)

        if emitter is None or emitter.category != "enemy":
            return

        if emitter.retiring:
            return

        if emitter_id not in self.detected_enemies:
            self.detected_enemies.append(emitter_id)

    def notify_death(self, emitter_id):
        emitter = self.emitters.get(emitter_id)

        if emitter is None or emitter.retiring:
            return

        if not self.enabled or not emitter.channels:
            self.remove_emitter(emitter_id)
            return

        emitter.retire(
            self.resources,
            self.listener_position,
            self.listener_angle,
        )

    # MIXER SLOT MANAGER
    def update_enemy_slots(self):
        for slot in self.enemy_slots:
            emitter_id = slot["emitter_id"]

            if emitter_id is None:
                continue

            emitter = self.emitters[emitter_id]

            if emitter.retiring:
                continue

            if not emitter.is_in_range(self.listener_position):
                emitter.deactivate()
                slot["emitter_id"] = None

        active_enemies = {
            slot["emitter_id"]
            for slot in self.enemy_slots
            if slot["emitter_id"] is not None
        }

        for emitter_id, emitter in self.emitters.items():
            if emitter.category != "enemy":
                continue

            if emitter_id in active_enemies:
                continue

            if not emitter.is_in_range(self.listener_position):
                if emitter_id in self.waiting_enemies:
                    self.waiting_enemies.remove(emitter_id)
                continue

            if emitter_id not in self.waiting_enemies:
                self.waiting_enemies.append(emitter_id)

        priority_queue = [
            emitter_id
            for emitter_id in self.detected_enemies
            if emitter_id in self.waiting_enemies
        ]

        for emitter_id in self.waiting_enemies:
            if emitter_id not in priority_queue:
                priority_queue.append(emitter_id)

        for slot in self.enemy_slots:
            if slot["emitter_id"] is not None:
                continue

            if not priority_queue:
                break

            emitter_id = priority_queue.pop(0)
            emitter = self.emitters[emitter_id]

            slot["emitter_id"] = emitter_id
            emitter.channels = slot["channels"]

            self.waiting_enemies.remove(emitter_id)

    def remove_retired_emitters(self):
        for emitter_id, emitter in list(self.emitters.items()):
            if emitter.retiring and not emitter.playbacks:
                self.remove_emitter(emitter_id)

    # UPDATE
    def update_listener(self, position, angle):
        self.listener_position = position
        self.listener_angle = angle

    def update_emitters(self):
        if not self.enabled:
            return

        self.update_enemy_slots()

        for emitter in self.emitters.values():
            if not emitter.channels:
                continue

            emitter.update(
                self.listener_position,
                self.listener_angle,
                self.resources,
            )

        self.remove_retired_emitters()

    def update(self, dt):
        if not self.enabled:
            return

        self.update_sound_volumes()
        self.update_pause_volume(dt)

        if self.fading_out:
            duration = AudioSettings.MUSIC_FADE_OUT / 1000.0

            if duration <= 0:
                self.stop_music()
                return

            self.fade_elapsed += dt

            progress = min(self.fade_elapsed / duration, 1.0)
            self.music_gain = self.fade_start_volume * (1.0 - progress)

            pygame.mixer.music.set_volume(self.get_music_volume())

            if progress >= 1.0:
                self.stop_music()

            return

        if self.playlist_active:
            self.update_playlist()

    def update_playlist(self):
        if not pygame.mixer.music.get_busy():
            self.track_index += 1
            self.track_index %= len(self.playlist)

            self.play_current_track()
            return

        elapsed = pygame.mixer.music.get_pos() / 1000.0
        remaining = self.track_duration - elapsed

        fade_duration = AudioSettings.MUSIC_TRANSITION_DURATION / 2.0

        fade_in = elapsed / fade_duration
        fade_out = remaining / fade_duration

        self.music_gain = max(
            0.0,
            min(1.0, fade_in, fade_out),
        )

        pygame.mixer.music.set_volume(self.get_music_volume())
