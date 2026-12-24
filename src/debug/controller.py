from time import perf_counter

import pygame

from .overlay import DebugOverlay


class DebugController:
    def __init__(self):
        self.overlay = DebugOverlay()

        self.overlay_visible = False
        self.performance_visible = False

        self.timings = {}

        self.selected_enemy = None

    def handle_key(self, game, key):
        if key == pygame.K_F3:
            self.performance_visible = not self.performance_visible

        elif key == pygame.K_F4:
            collider = game.renderer.collider_debug
            collider.enabled = not collider.enabled

        else:
            self.handle_arena_key(game, key)

    def render_arena(self, game):
        if self.overlay_visible:
            self.overlay.render(game.canvas, self.selected_enemy)

    def render_performance(self, canvas):
        if self.performance_visible:
            self.overlay.render_performance(canvas)

    def handle_arena_key(self, game, key):
        if key == pygame.K_F1:
            self.overlay_visible = not self.overlay_visible
            return

        if key == pygame.K_5:
            game.player.take_damage(10)
            print("Health:", game.player.health)
            return

        if key == pygame.K_6:
            game.player.heal(10)
            print("Health:", game.player.health)
            return

        weapon_keys = {
            pygame.K_7: "katana",
            pygame.K_8: "pistol",
            pygame.K_9: "machine_gun",
        }

        if key in weapon_keys:
            game.player.weapons.collect_weapon(weapon_keys[key])
            return

        enemy_keys = {
            pygame.K_1: "woman",
            pygame.K_2: "hazmat",
            pygame.K_3: "elite",
            pygame.K_4: "gman",
        }

        if key in enemy_keys:
            self.selected_enemy = enemy_keys[key]
            print("Selected enemy:", self.selected_enemy)
            return

        if key == pygame.K_F5:
            game.restart_game()
            return

        enemy = next(
            (enemy for enemy in game.enemies if enemy.name == self.selected_enemy),
            None,
        )

        if enemy is None:
            return

        if key == pygame.K_b:
            self.restore_enemy(game, enemy)
            return

        if enemy.dead:
            return

        if key == pygame.K_i:
            enemy.set_animation("idle")

        elif key == pygame.K_m:
            enemy.set_animation("move")

        elif key == pygame.K_t:
            enemy.set_animation("attack")

        elif key == pygame.K_k:
            enemy.take_damage(enemy.health)

    def restore_enemy(self, game, enemy):
        from entity.enemy import Enemy

        spawn = next(
            (
                obj
                for obj in game.world.objects
                if obj["type"] == "enemy" and obj["enemy_type"] == enemy.name
            ),
            None,
        )
        if spawn is None:
            return

        restored = Enemy(
            enemy.name,
            spawn["position"],
            enemy.resources,
            spawn["angle"],
        )

        game.audio.remove_emitter(id(enemy))
        game.renderer.blood.pools.pop(enemy, None)

        if game.hud.boss_health.boss is enemy:
            game.hud.boss_health.reset()

        index = game.enemies.index(enemy)
        game.enemies[index] = restored

        game.world.set_entities([game.player, *game.enemies])

        game.audio.register_emitter(
            id(restored),
            "enemy",
            restored.name,
            restored.get_position,
        )

    def profile_update(self, name, callback, *args):
        if not self.performance_visible:
            return callback(*args)

        start = perf_counter()

        result = callback(*args)

        self.timings[name] = perf_counter() - start

        return result

    def run_frame(self, game, dt, frame_time):
        if self.performance_visible and game.state == "gameplay":
            self.timings.clear()
            start = perf_counter()

            game.update(dt)

            update_time = perf_counter() - start

            start = perf_counter()

            game.render()

            render_time = perf_counter() - start

            if game.state == "gameplay":
                self.overlay.update_performance(
                    frame_time,
                    update_time,
                    render_time,
                    len(game.enemies),
                    len(game.renderer.blood.particles.particles),
                    self.timings,
                )
        else:
            game.update(dt)
            game.render()
