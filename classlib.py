import random
import arcade

from misc import (
    ATTACK_IMAGE, ATTACK_SCALE, ATTACK_SPEED, SPEED_RANGE,
    ATTACK_START, ATTACK_DIRECTION,
    ATTACK_TO_ANGLE, ATTACK_TO_ROTATION,
    SHIELD_IMAGE, SHIELD_SCALE,
    PLAYER_IMAGE, PLAYER_IDLE_ANIMATION, PLAYER_SCALE, PLAYER_X, PLAYER_Y,
    PLAYER_HP, ROTATION_SPEED, ANGLE_TOLERANCE,
    SCREEN_WIDTH, SCREEN_HEIGHT,
    SPAWN_INTERVAL_START, SPAWN_INTERVAL_MIN,
    SPAWN_INTERVAL_DECREASE, SPEED_INCREASE,
    angle_difference, is_valid_number,
    ATTACK_ANIMATION,
    HEARTS_ANIMATION,
    HP_FIRE_DEATH_ANIMATION,
    ATTACK_ANIMATION_SPEED, PLAYER_ANIMATION_SPEED,
    HEART_ANIMATION_SPEED, HEART_DEATH_ANIMATION_SPEED, HP_FIRE_SCALE,
)


# ==================================================
# КЛАСС АТАКИ
# ==================================================

class Attack(arcade.Sprite):
    def __init__(self, attack_type, speed=ATTACK_SPEED, scale=ATTACK_SCALE):
        if attack_type not in ATTACK_START:
            raise ValueError(f"Неизвестный тип атаки: {attack_type}")

        if not is_valid_number(speed) or speed <= 0:
            raise ValueError("Скорость атаки должна быть положительной.")

        super().__init__(ATTACK_IMAGE, scale)

        self.attack_type = attack_type
        self.speed = speed
        self.center_x, self.center_y = ATTACK_START[attack_type]
        self.dir_x, self.dir_y = ATTACK_DIRECTION[attack_type]
        self.angle = ATTACK_TO_ROTATION[attack_type]

        # --- Настройки анимации ---
        self.anim_textures = ATTACK_ANIMATION
        self.cur_texture_index = 0
        self.anim_timer = 0.0
        self.anim_speed = ATTACK_ANIMATION_SPEED

    def update(self, delta_time):
        # Движение
        self.center_x += self.dir_x * self.speed * delta_time
        self.center_y += self.dir_y * self.speed * delta_time

        # Анимация
        self.anim_timer += delta_time
        if self.anim_timer >= self.anim_speed:
            self.anim_timer %= self.anim_speed
            self.cur_texture_index = (self.cur_texture_index + 1) % len(self.anim_textures)
            self.texture = self.anim_textures[self.cur_texture_index]

    def is_outside_screen(self):
        return (
            self.right < 0
            or self.left > SCREEN_WIDTH
            or self.top < 0
            or self.bottom > SCREEN_HEIGHT
        )


# ==================================================
# КЛАСС ИГРОКА (ЩИТ)
# ==================================================

class Player(arcade.Sprite):
    def __init__(self):
        super().__init__(SHIELD_IMAGE, SHIELD_SCALE)
        self.center_x = PLAYER_X
        self.center_y = PLAYER_Y
        self.angle = 0
        self.target_angle = 0

    def update(self, delta_time):
        factor = min(1.0, ROTATION_SPEED * delta_time)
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
    def __init__(self):
        super().__init__(PLAYER_IMAGE, PLAYER_SCALE)
        self.center_x = PLAYER_X
        self.center_y = PLAYER_Y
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
    """Один огонёк здоровья: idle-анимация + анимация сгорания."""

    def __init__(self, x, y):
        super().__init__(HEARTS_ANIMATION[0], scale=HP_FIRE_SCALE)
        self.center_x = x
        self.center_y = y

        # --- Idle (живой огонь) ---
        self.anim_textures = HEARTS_ANIMATION
        self.cur_texture_index = random.randint(0, len(self.anim_textures) - 1)
        self.anim_timer = 0.0
        self.anim_speed = ATTACK_ANIMATION_SPEED
        self.texture = self.anim_textures[self.cur_texture_index]

        # --- Смерть (сгорание) ---
        self.death_textures = HP_FIRE_DEATH_ANIMATION
        self.death_index = 0
        self.death_timer = 0.0
        self.death_speed = HEART_DEATH_ANIMATION_SPEED
        self.dying = False

    def update_animation(self, delta_time):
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

        # idle
        self.anim_timer += delta_time
        if self.anim_timer >= self.anim_speed:
            self.anim_timer %= self.anim_speed
            self.cur_texture_index = (self.cur_texture_index + 1) % len(self.anim_textures)
            self.texture = self.anim_textures[self.cur_texture_index]

    def start_dying(self):
        if self.dying:
            return
        self.dying = True
        self.death_index = 0
        self.death_timer = 0.0
        self.texture = self.death_textures[0]


# ==================================================
# МЕНЕДЖЕР АТАК
# ==================================================

class AttackManager:
    def __init__(self):
        self.attack_list = arcade.SpriteList()

        self.spawn_timer = 0.0
        self.spawn_interval = SPAWN_INTERVAL_START
        self.current_speed = ATTACK_SPEED
        self.difficulty = 0

    def reset(self):
        self.attack_list.clear()

        self.spawn_timer = 0.0
        self.spawn_interval = SPAWN_INTERVAL_START
        self.current_speed = ATTACK_SPEED
        self.difficulty = 0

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

            self.spawn_interval = max(
                SPAWN_INTERVAL_MIN,
                self.spawn_interval - SPAWN_INTERVAL_DECREASE
            )

            self.current_speed += SPEED_INCREASE

            self.spawn_timer = self.spawn_interval
            self.difficulty += 1

    def spawn_random_attack(self):
        attack_type = random.choice(list(ATTACK_START.keys()))

        speed = random.uniform(
            self.current_speed - SPEED_RANGE,
            self.current_speed + SPEED_RANGE
        )

        speed = max(speed, 10)

        attack = Attack(
            attack_type,
            speed=speed,
            scale=ATTACK_SCALE,
        )

        self.attack_list.append(attack)