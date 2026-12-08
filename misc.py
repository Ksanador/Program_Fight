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
PLAYER_HP = 100

# Базовые настройки атак
ATTACK_SPEED = 300              # начальная скорость
ATTACK_SCALE = 0.15

# Спавн
SPAWN_INTERVAL_START = 1.5      # сек между атаками в начале
SPAWN_INTERVAL_MIN = 0.5       # минимальный интервал
SPAWN_INTERVAL_DECREASE = 0.02  # насколько уменьшается интервал за спавн
SPEED_INCREASE = 1             # насколько растёт скорость за спавн
SPEED_RANGE = 50

PLAYER_SCALE = 0.07
SHIELD_SCALE = 0.17

ROTATION_SPEED = 10
ANGLE_TOLERANCE = 10

# Пути
BASE_DIR = os.path.dirname(__file__)
IMG_DIR = os.path.join(BASE_DIR, "image")

PLAYER_IMAGE = os.path.join(IMG_DIR, "player.png")
SHIELD_IMAGE = os.path.join(IMG_DIR, "shild.png")
ATTACK_IMAGE = os.path.join(IMG_DIR, "attack_1.png")
HUMAN_IMAGE = os.path.join(IMG_DIR, "human.png")

# ==================================================
# 2. НАПРАВЛЕНИЯ АТАК
# ==================================================

ATTACK_START = {
    "left": (0, PLAYER_Y),
    "right": (SCREEN_WIDTH, PLAYER_Y),
    "up": (PLAYER_X, SCREEN_HEIGHT),
    "down": (PLAYER_X, 0),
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