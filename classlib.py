import random
import arcade

from misc import (
    ATTACK_IMAGE, ATTACK_SCALE, ATTACK_SPEED, SPEED_RANGE,
    get_attack_start, ATTACK_DIRECTION,
    ATTACK_TO_ANGLE, ATTACK_TO_ROTATION,
    SHIELD_IMAGE, SHIELD_SCALE,
    PLAYER_IMAGE, PLAYER_IDLE_ANIMATION, PLAYER_SCALE,
    PLAYER_HP, ROTATION_SPEED, ANGLE_TOLERANCE,
    SPAWN_INTERVAL_START, SPAWN_INTERVAL_MIN,
    SPAWN_INTERVAL_DECREASE, SPEED_INCREASE,
    angle_difference, is_valid_number,
    ATTACK_ANIMATION,
    HEARTS_ANIMATION,
    HP_FIRE_DEATH_ANIMATION,
    HP_FIRE_SPAWN_ANIMATION,
    ATTACK_ANIMATION_SPEED,
    HEART_DEATH_ANIMATION_SPEED, HP_FIRE_SCALE,
)


# ==================================================
# КЛАСС АТАКИ
# ==================================================

class Attack(arcade.Sprite):
    def __init__(self, attack_type, screen_w, screen_h, speed=ATTACK_SPEED, scale=ATTACK_SCALE):
        starts = get_attack_start(screen_w, screen_h)
        if attack_type not in starts:
            raise ValueError(f"Неизвестный тип атаки: {attack_type}")

        if not is_valid_number(speed) or speed <= 0:
            raise ValueError("Скорость атаки должна быть положительной.")

        super().__init__(ATTACK_IMAGE, scale)

        self.screen_w = screen_w
        self.screen_h = screen_h
        self.attack_type = attack_type
        self.speed = speed
        self.center_x, self.center_y = starts[attack_type]
        self.dir_x, self.dir_y = ATTACK_DIRECTION[attack_type]
        self.angle = ATTACK_TO_ROTATION[attack_type]

        # --- Настройки анимации ---
        self.anim_textures = ATTACK_ANIMATION
        self.cur_texture_index = 0
        self.anim_timer = 0.0
        self.anim_speed = ATTACK_ANIMATION_SPEED

    def update(self, delta_time):
        self.center_x += self.dir_x * self.speed * delta_time
        self.center_y += self.dir_y * self.speed * delta_time

        self.anim_timer += delta_time
        if self.anim_timer >= self.anim_speed:
            self.anim_timer %= self.anim_speed
            self.cur_texture_index = (self.cur_texture_index + 1) % len(self.anim_textures)
            self.texture = self.anim_textures[self.cur_texture_index]

    def is_outside_screen(self):
        return (
                self.right < 0
                or self.left > self.screen_w
                or self.top < 0
                or self.bottom > self.screen_h
        )


# ==================================================
# КЛАСС ИГРОКА (ЩИТ)
# ==================================================

class Player(arcade.Sprite):
    def __init__(self, x, y, ui_scale=1.0):
        super().__init__(SHIELD_IMAGE, SHIELD_SCALE * ui_scale)
        self.center_x = x
        self.center_y = y
        self.angle = 0
        self.target_angle = 0
        self.rotation_speed = ROTATION_SPEED

    def update(self, delta_time):
        factor = min(1.0, self.rotation_speed * delta_time)
        self.angle = arcade.math.lerp_angle(self.angle, self.target_angle, factor)

    def set_direction(self, direction):
        if direction in ATTACK_TO_ANGLE:
            self.target_angle = ATTACK_TO_ANGLE[direction]

    def can_block(self, attack):
        required_angle = ATTACK_TO_ANGLE[attack.attack_type]
        return angle_difference(self.angle, required_angle) <= ANGLE_TOLERANCE


# ==================================================
# ТЕЛО ИГРОКА
# ==================================================

class PlayerBody(arcade.Sprite):
    def __init__(self, x, y, ui_scale=1.0):
        super().__init__(PLAYER_IMAGE, PLAYER_SCALE * ui_scale)
        self.center_x = x
        self.center_y = y
        self.hp = PLAYER_HP

        # --- Настройки анимации ---
        self.anim_textures = PLAYER_IDLE_ANIMATION
        self.cur_texture_index = 0
        self.anim_timer = 0.0
        self.anim_speed = ATTACK_ANIMATION_SPEED

        # --- Настройки мерцания (неуязвимости) ---
        self.is_invincible = False
        self.invincible_timer = 0.0
        self.blink_timer = 0.0

    def take_damage(self, damage=1):
        if self.is_invincible:
            return False

        self.hp = max(0, self.hp - damage)

        self.is_invincible = True
        self.invincible_timer = 1.5

        return self.hp <= 0

    def update_animation(self, delta_time):
        if self.is_invincible:
            self.invincible_timer -= delta_time
            self.blink_timer += delta_time

            if self.blink_timer >= 0.1:
                self.visible = not self.visible
                self.blink_timer = 0.0

            if self.invincible_timer <= 0:
                self.is_invincible = False
                self.visible = True
        else:
            self.visible = True

        self.anim_timer += delta_time
        if self.anim_timer >= self.anim_speed:
            self.anim_timer %= self.anim_speed
            self.cur_texture_index = (self.cur_texture_index + 1) % len(self.anim_textures)
            self.texture = self.anim_textures[self.cur_texture_index]


# ==================================================
# ОГОНЁК ЗДОРОВЬЯ (HP)
# ==================================================

class HpFire(arcade.Sprite):
    def __init__(self, x, y, ui_scale=1.0, spawn_animate=True):
        super().__init__(HEARTS_ANIMATION[0], scale=HP_FIRE_SCALE * ui_scale)
        self.center_x = x
        self.center_y = y

        # --- Idle-анимация ---
        self.anim_textures = HEARTS_ANIMATION
        self.cur_texture_index = random.randint(0, len(self.anim_textures) - 1)
        self.anim_timer = 0.0
        self.anim_speed = ATTACK_ANIMATION_SPEED
        self.texture = self.anim_textures[self.cur_texture_index]

        # --- Анимация сгорания ---
        self.death_textures = HP_FIRE_DEATH_ANIMATION
        self.death_index = 0
        self.death_timer = 0.0
        self.death_speed = HEART_DEATH_ANIMATION_SPEED
        self.dying = False

        # --- Анимация появления ---
        self.spawn_textures = HP_FIRE_SPAWN_ANIMATION
        self.spawn_index = 0
        self.spawn_timer = 0.0
        self.spawn_speed = HEART_DEATH_ANIMATION_SPEED
        self.spawning = spawn_animate

        if self.spawning:
            self.spawn_index = 0
            self.spawn_timer = 0.0
            self.texture = self.spawn_textures[0]

    def update_animation(self, delta_time):
        # 1. Появление
        if self.spawning:
            self.spawn_timer += delta_time
            if self.spawn_timer >= self.spawn_speed:
                self.spawn_timer %= self.spawn_speed
                self.spawn_index += 1
                if self.spawn_index >= len(self.spawn_textures):
                    self.spawning = False
                    self.cur_texture_index = 0
                    self.texture = self.anim_textures[self.cur_texture_index]
                    return
                self.texture = self.spawn_textures[self.spawn_index]
            return

        # 2. Сгорание
        if self.dying:
            self.death_timer += delta_time
            if self.death_timer >= self.death_speed:
                self.death_timer %= self.death_speed
                self.death_index += 1
                if self.death_index >= len(self.death_textures):
                    self.remove_from_sprite_lists()
                    return
                self.texture = self.death_textures[self.death_index]
            return

        # 3. Idle
        self.anim_timer += delta_time
        if self.anim_timer >= self.anim_speed:
            self.anim_timer %= self.anim_speed
            self.cur_texture_index = (self.cur_texture_index + 1) % len(self.anim_textures)
            self.texture = self.anim_textures[self.cur_texture_index]

    def start_dying(self):
        if self.dying:
            return
        self.spawning = False
        self.dying = True
        self.death_index = 0
        self.death_timer = 0.0
        self.texture = self.death_textures[0]


# ==================================================
# МЕНЕДЖЕР АТАК
# ==================================================

class AttackManager:
    def __init__(self, screen_w, screen_h):
        self.attack_list = arcade.SpriteList()
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.ui_scale = 1.0

        self.base_speed = ATTACK_SPEED
        self.base_spawn_interval = SPAWN_INTERVAL_START

        self.spawn_timer = 0.0
        self.spawn_interval = self.base_spawn_interval
        self.current_speed = self.base_speed
        self.difficulty = 0
        self.frozen = False

    def reset(self):
        self.attack_list.clear()

        self.spawn_timer = 0.0
        self.spawn_interval = self.base_spawn_interval
        self.current_speed = self.base_speed
        self.difficulty = 0
        self.frozen = False

    def update(self, delta_time):
        self.update_spawn(delta_time)

        for attack in list(self.attack_list):
            attack.update(delta_time)
            if attack.is_outside_screen():
                attack.remove_from_sprite_lists()

    def update_spawn(self, delta_time):
        self.spawn_timer -= delta_time

        if self.spawn_timer <= 0:
            self.spawn_random_attack()

            if not self.frozen:
                self.spawn_interval = max(
                    SPAWN_INTERVAL_MIN,
                    self.spawn_interval - SPAWN_INTERVAL_DECREASE
                )
                self.current_speed += SPEED_INCREASE

            self.spawn_timer = self.spawn_interval
            self.difficulty += 1

    def spawn_random_attack(self):
        attack_type = random.choice(["left", "right", "up", "down"])

        raw_speed = random.uniform(
            self.current_speed - SPEED_RANGE,
            self.current_speed + SPEED_RANGE
        )
        speed = max(10, raw_speed) * self.ui_scale

        attack = Attack(
            attack_type,
            self.screen_w,
            self.screen_h,
            speed=speed,
            scale=ATTACK_SCALE * self.ui_scale,
        )

        self.attack_list.append(attack)
