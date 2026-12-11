
import pygame

from settings import AudioSettings
from .resources import AudioResources
from .emitter import SoundEmitter, get_available_channel


class AudioManager:
    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None
        self.resources = AudioResources()

        self.current_music = None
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
            start = AudioSettings.MENU_CHANNELS + slot_index * AudioSettings.CHANNELS_PER_ENEMY
            end = start + AudioSettings.CHANNELS_PER_ENEMY

            self.enemy_slots.append({"channels": range(start, end),"emitter_id": None,})

        if self.enabled:
            pygame.mixer.set_num_channels(AudioSettings.MIXER_CHANNELS)
            pygame.mixer.set_reserved(AudioSettings.MIXER_CHANNELS)

            self.resources.preload_effects("menu.effects")


# SOUND EFFECTS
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

        volume = (AudioSettings.MASTER_VOLUME * AudioSettings.SFX_VOLUME * settings.get("volume", 1.0))

        if category == "menu":
            channels = self.menu_channels
        else:
            channels = self.gameplay_channels

        channel_id = get_available_channel(channels, self.occupied_channels,)

        if channel_id is None:
            return

        channel = pygame.mixer.Channel(channel_id)

        channel.play(sound)
        channel.set_volume(volume)


    def stop_sound(self, category, effect_name, source=None):
        if not self.enabled:
            return

        name = self.resources.get_sound_name(category, effect_name, source)

        if name is None:
            return

        sounds = self.resources.get_sounds(name)

        for sound in sounds:
            sound.stop()  


# MUSIC
    def play_music(self, name):
        if not self.enabled:
            return

        path = self.resources.get_music_path(name)

        if path is None or not path.is_file():
            return

        settings = self.resources.get_resource_settings(name)

        music_volume = settings.get("volume", 1.0)

        volume = (AudioSettings.MASTER_VOLUME * AudioSettings.MUSIC_VOLUME * music_volume)

        if self.current_music == name:
            if pygame.mixer.music.get_busy():
                if self.fading_out:
                    self.fading_out = False
                    self.fade_elapsed = 0.0
                    pygame.mixer.music.set_volume(volume)
                return

        self.fading_out = False
        self.fade_elapsed = 0.0

        loops = -1 if settings.get("loop", True) else 0

        pygame.mixer.music.load(str(path))
        pygame.mixer.music.set_volume(volume)

        pygame.mixer.music.play(loops=loops, fade_ms=AudioSettings.MUSIC_FADE_IN,)

        self.current_music = name


    def stop_music(self, fade=False):
        if not self.enabled:
            return

        if fade:
            if self.current_music is None or self.fading_out:
                return

            self.fade_start_volume = pygame.mixer.music.get_volume()
            self.fade_elapsed = 0.0
            self.fading_out = True
            return

        pygame.mixer.music.stop()

        self.current_music = None
        self.fading_out = False
        self.fade_elapsed = 0.0


# GAMEPLAY CONTROL
    def preload_gameplay(self):
        if not self.enabled:
            return

        self.resources.preload_effects("characters.cat.effects")

        weapons = self.resources.get_resource_settings("gameplay.weapons")

        if weapons is not None:
            for weapon_name in weapons:
                name = f"gameplay.weapons.{weapon_name}"
                self.resources.preload_effects(name)


    def pause_gameplay(self, paused=True):
        if not self.enabled:
            return

        for channel_id in range(AudioSettings.MENU_CHANNELS, AudioSettings.MIXER_CHANNELS,):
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

        for channel_id in range(AudioSettings.MENU_CHANNELS, AudioSettings.MIXER_CHANNELS,):
            channel = pygame.mixer.Channel(channel_id)

            if channel.get_busy():
                channel.stop()

        self.occupied_channels.clear()   


# EMITTERS MANAGER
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

            emitter.update(self.listener_position, self.listener_angle, self.resources,)

        self.remove_retired_emitters()


    def update(self, dt):
        if not self.enabled:
            return

        if not self.fading_out:
            return

        duration = AudioSettings.MUSIC_FADE_OUT / 1000.0

        if duration <= 0:
            self.stop_music()
            return

        self.fade_elapsed += dt

        progress = min(self.fade_elapsed / duration, 1.0)
        volume = self.fade_start_volume * (1.0 - progress)

        pygame.mixer.music.set_volume(volume)

        if progress >= 1.0:
            self.stop_music()







