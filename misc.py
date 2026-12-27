import os
import math
import arcade

# ==================================================
# 1. НАСТРОЙКИ ИГРЫ
# ==================================================

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
TITLE = "Hit or Shield"

PLAYER_X = SCREEN_WIDTH / 2
PLAYER_Y = SCREEN_HEIGHT / 2
PLAYER_HP = 4

# Базовые настройки атак
ATTACK_SPEED = 300
ATTACK_SCALE = 0.3

# Спавн
SPAWN_INTERVAL_START = 1.5
SPAWN_INTERVAL_MIN = 0.5
SPAWN_INTERVAL_DECREASE = 0.02
SPEED_INCREASE = 1
SPEED_RANGE = 50

PLAYER_SCALE = 0.4
SHIELD_SCALE = 0.2

ROTATION_SPEED = 10
ANGLE_TOLERANCE = 10

# Скорость анимаций (секунд между кадрами)
ATTACK_ANIMATION_SPEED = 0.1
PLAYER_ANIMATION_SPEED = 0.15
HEART_ANIMATION_SPEED = 0.12
HEART_DEATH_ANIMATION_SPEED = 0.10
HP_FIRE_SCALE = 0.15
HP_FIRE_START_X = 40
HP_FIRE_START_Y = SCREEN_HEIGHT - 50
HP_FIRE_STEP_X = 60
SCORE_SCALE = 0.1

# Облака
CLOUD_SPEED = (150, 300)
CLOUD_SPAWN = (0.2, 1)
CLOUD_SCALE = (1, 1.5)

# Пресеты сложности
DIFFICULTY_PRESETS = {
    "Лёгкая": {"hp": 6, "rot_speed": 15, "atk_speed": 220, "spawn_interval": 1.8},
    "Нормальная": {"hp": 4, "rot_speed": 10, "atk_speed": 300, "spawn_interval": 1.5},
    "Сложная": {"hp": 2, "rot_speed": 8, "atk_speed": 420, "spawn_interval": 1.0},
}

# Доступные размеры экрана
SCREEN_SIZES = {
    "800x600": (800, 600),
    "1000x800": (1000, 800)

}

# Пути
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE_DIR, "image")

PLAYER_IMAGE = os.path.join(IMG_DIR, "player.png")
TOWER_IMAGE = os.path.join(IMG_DIR, "tower.png")
SHIELD_IMAGE = os.path.join(IMG_DIR, "shild.png")
ATTACK_IMAGE = os.path.join(IMG_DIR, "attack_0.png")
BACKGROUND_IMAGE = os.path.join(IMG_DIR, "background.png")

CLOUDS_IMAGE = []
for i in range(7):
    texture = arcade.load_texture(os.path.join(IMG_DIR, "cloud", f"{i}.png"))
    CLOUDS_IMAGE.append(texture)

TOWER_SCALE = 0.23

NUMBER_IMAGE = []
for i in range(10):
    texture = arcade.load_texture(os.path.join(IMG_DIR, "numbers", f"{i}.png"))
    NUMBER_IMAGE.append(texture)

# --- АНИМАЦИИ ---

HEARTS_ANIMATION = []
for i in range(9):
    texture = arcade.load_texture(os.path.join(BASE_DIR, "anim", "heart", f"{i}.png"))
    HEARTS_ANIMATION.append(texture)

HP_FIRE_DEATH_ANIMATION = []
for i in range(9):
    texture = arcade.load_texture(os.path.join(BASE_DIR, "anim", "heart", f"end_{i}.png"))
    HP_FIRE_DEATH_ANIMATION.append(texture)

HP_FIRE_SPAWN_ANIMATION = list(reversed(HP_FIRE_DEATH_ANIMATION))

PLAYER_IDLE_ANIMATION = []
for i in range(6):
    texture = arcade.load_texture(os.path.join(BASE_DIR, "anim", "player", f"{i}.png"))
    PLAYER_IDLE_ANIMATION.append(texture)

ATTACK_ANIMATION = []
for i in range(5):
    texture = arcade.load_texture(os.path.join(BASE_DIR, "anim", "attack", f"{i}.png"))
    ATTACK_ANIMATION.append(texture)


# ==================================================
# 2. НАПРАВЛЕНИЯ АТАК
# ==================================================

def get_attack_start(width, height):
    return {
        "left": (0, height / 2),
        "right": (width, height / 2),
        "up": (width / 2, height),
        "down": (width / 2, 0),
    }


ATTACK_DIRECTION = {
    "left": (1, 0),
    "right": (-1, 0),
    "up": (0, -1),
    "down": (0, 1),
}

ATTACK_TO_ANGLE = {
    "up": -90,
    "right": 0,
    "down": 90,
    "left": 180,
}

ATTACK_TO_ROTATION = {
    "up": 90,
    "right": 180,
    "down": -90,
    "left": 0,
}


# ==================================================
# 3. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==================================================

def angle_difference(angle1, angle2):
    return abs((angle1 - angle2 + 180) % 360 - 180)


def is_valid_number(value):
    return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
    )


def get_ui_scale(width, height):
    """Возвращает коэффициент масштабирования относительно базового разрешения."""
    return min(width / SCREEN_WIDTH, height / SCREEN_HEIGHT)
