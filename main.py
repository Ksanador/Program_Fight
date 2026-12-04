import arcade
import json
import math
import os

# ==================================================
# 1. НАСТРОЙКИ ИГРЫ
# ==================================================

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TITLE = "Game"

# Позиция игрока
PLAYER_X = SCREEN_WIDTH / 2
PLAYER_Y = SCREEN_HEIGHT / 2

# Здоровье игрока
PLAYER_HP = 100

# Настройки атак
ATTACK_SPEED = 300
ATTACK_SCALE = 0.15

# Настройки игрока
PLAYER_SCALE = 0.03
SHIELD_SCALE = 0.17

# Настройки щита
ROTATION_SPEED = 10
ANGLE_TOLERANCE = 10

# Изображения
PLAYER_IMAGE = "image/player.png"
SHIELD_IMAGE = "image/shild.png"
ATTACK_IMAGE = "image/attack_1.png"

# Файл цепочек атак
ATTACKS_FILE = os.path.join("direct", "attacks.json")

# ==================================================
# 2. НАПРАВЛЕНИЯ АТАК
# ==================================================

# Начальные позиции атак
ATTACK_START = {
    "left": (0, PLAYER_Y),
    "right": (SCREEN_WIDTH, PLAYER_Y),
    "up": (PLAYER_X, SCREEN_HEIGHT),
    "down": (PLAYER_X, 0),
}

# Направления движения атак
ATTACK_DIRECTION = {
    "left": (1, 0),
    "right": (-1, 0),
    "up": (0, -1),
    "down": (0, 1),
}

# Углы щита
ATTACK_TO_ANGLE = {
    "up": -90,
    "right": 0,
    "down": 90,
    "left": 180,
}

# Поворот изображения атаки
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
    """Находит минимальную разницу между двумя углами."""

    return abs(
        (angle1 - angle2 + 180) % 360 - 180
    )


def is_valid_number(value):
    """Проверяет, является ли значение конечным числом."""

    return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
    )


# ==================================================
# 4. КЛАСС АТАКИ
# ==================================================

class Attack(arcade.Sprite):
    """Атака, движущаяся к игроку."""

    def __init__(
            self,
            attack_type,
            speed=ATTACK_SPEED,
            scale=ATTACK_SCALE,
    ):
        if attack_type not in ATTACK_START:
            raise ValueError(
                f"Неизвестный тип атаки: {attack_type}"
            )

        if not is_valid_number(speed) or speed <= 0:
            raise ValueError(
                "Скорость атаки должна быть положительной."
            )

        super().__init__(ATTACK_IMAGE, scale)

        self.attack_type = attack_type
        self.speed = speed

        # Начальная позиция
        self.center_x, self.center_y = (
            ATTACK_START[attack_type]
        )

        # Направление движения
        self.dir_x, self.dir_y = (
            ATTACK_DIRECTION[attack_type]
        )

        # Поворот изображения
        self.angle = ATTACK_TO_ROTATION[attack_type]

    def update(self, delta_time):
        """Перемещает атаку."""

        self.center_x += (
                self.dir_x * self.speed * delta_time
        )

        self.center_y += (
                self.dir_y * self.speed * delta_time
        )

    def is_outside_screen(self):
        """Проверяет выход атаки за экран."""

        return (
                self.right < 0
                or self.left > SCREEN_WIDTH
                or self.top < 0
                or self.bottom > SCREEN_HEIGHT
        )


# ==================================================
# 5. КЛАСС ИГРОКА
# ==================================================

class Player(arcade.Sprite):
    """Щит игрока."""

    def __init__(self):
        super().__init__(
            SHIELD_IMAGE,
            SHIELD_SCALE,
        )

        self.center_x = PLAYER_X
        self.center_y = PLAYER_Y

        self.angle = 0
        self.target_angle = 0

    def update(self, delta_time):
        """Плавно поворачивает щит."""

        factor = min(
            1.0,
            ROTATION_SPEED * delta_time,
        )
        self.angle = arcade.math.lerp_angle(
            self.angle,
            self.target_angle,
            factor,
        )

    def set_direction(self, direction):
        """Устанавливает направление щита."""

        if direction in ATTACK_TO_ANGLE:
            self.target_angle = (
                ATTACK_TO_ANGLE[direction]
            )

    def can_block(self, attack):
        """Проверяет, направлен ли щит на атаку."""

        required_angle = (
            ATTACK_TO_ANGLE[attack.attack_type]
        )

        return (
                angle_difference(
                    self.angle,
                    required_angle,
                )
                <= ANGLE_TOLERANCE
        )


class PlayerBody(arcade.Sprite):
    """Тело игрока и его здоровье."""

    def __init__(self):
        super().__init__(
            PLAYER_IMAGE,
            PLAYER_SCALE,
        )

        self.center_x = PLAYER_X
        self.center_y = PLAYER_Y

        self.hp = PLAYER_HP

    def take_damage(self, damage=1):
        """Уменьшает здоровье игрока."""

        self.hp = max(
            0,
            self.hp - damage,
        )

        return self.hp <= 0


# ==================================================
# 6. МЕНЕДЖЕР АТАК
# ==================================================

class AttackManager:
    """Управляет атаками и цепочками."""

    def __init__(self):
        self.attack_list = arcade.SpriteList()

        self.attack_chains = {}
        self.chain_ids = []
        self.chain_index = 0

        self.current_chain = None
        self.chain_step = 0
        self.chain_timer = 0.0
        self.chain_active = False

    def reset(self):
        """Сбрасывает состояние менеджера."""

        self.attack_list.clear()

        self.attack_chains = {}
        self.chain_ids = []
        self.chain_index = 0

        self.current_chain = None
        self.chain_step = 0
        self.chain_timer = 0.0
        self.chain_active = False

        self.load_attack_chains()

    # --------------------------------------------------
    # ЗАГРУЗКА ЦЕПОЧЕК
    # --------------------------------------------------

    def load_attack_chains(self):
        """Загружает цепочки атак из JSON."""

        if not os.path.exists(ATTACKS_FILE):
            print(f"Файл не найден: {ATTACKS_FILE}")
            return

        try:
            with open(
                    ATTACKS_FILE,
                    "r",
                    encoding="utf-8",
            ) as file:
                data = json.load(file)

        except (OSError, json.JSONDecodeError) as error:
            print(f"Ошибка загрузки атак: {error}")
            return

        if not isinstance(data, dict):
            print("Ошибка: JSON должен содержать объект.")
            return

        for chain_id, steps in data.items():

            if not isinstance(steps, list):
                print(
                    f"Цепочка {chain_id}: "
                    "ожидается список."
                )
                continue

            parsed_steps = []

            for entry in steps:
                parsed = self.parse_entry(entry)

                if parsed is not None:
                    parsed_steps.append(parsed)
                else:
                    print(
                        f"Цепочка {chain_id}: "
                        f"некорректный шаг {entry}"
                    )

            if parsed_steps:
                self.attack_chains[chain_id] = (
                    parsed_steps
                )

                self.chain_ids.append(chain_id)

        # Сортировка ID
        if all(
                isinstance(chain_id, str)
                and chain_id.isdigit()
                for chain_id in self.chain_ids
        ):
            self.chain_ids.sort(key=int)
        else:
            self.chain_ids.sort()

    @staticmethod
    def parse_entry(entry):
        """Проверяет шаг и возвращает (тип, задержка)."""

        if isinstance(entry, dict):
            attack_type = (
                    entry.get("type")
                    or entry.get("attack")
            )

            delay = entry.get("delay", 0.0)

        elif isinstance(entry, (list, tuple)):
            if not entry:
                return None

            attack_type = entry[0]

            delay = (
                entry[1]
                if len(entry) > 1
                else 0.0
            )

        else:
            return None

        if attack_type not in ATTACK_START:
            return None

        if not is_valid_number(delay) or delay < 0:
            return None

        return attack_type, float(delay)

    # --------------------------------------------------
    # ЗАПУСК ЦЕПОЧЕК
    # --------------------------------------------------

    def start_next_chain(self):
        """Запускает следующую цепочку по кругу."""

        if not self.chain_ids:
            print("Нет загруженных цепочек.")
            return

        chain_id = self.chain_ids[
            self.chain_index % len(self.chain_ids)
            ]

        self.chain_index += 1

        self.current_chain = (
            self.attack_chains[chain_id]
        )

        self.chain_step = 0
        self.chain_timer = 0.0
        self.chain_active = True

    def update(self, delta_time):
        """Обновляет атаки и цепочки."""

        self.update_attack_chain(delta_time)

        for attack in list(self.attack_list):

            attack.update(delta_time)

            if attack.is_outside_screen():
                attack.remove_from_sprite_lists()

    def update_attack_chain(self, delta_time):
        """Создаёт атаки согласно задержкам."""

        if (
                not self.chain_active
                or not self.current_chain
        ):
            return

        self.chain_timer -= delta_time

        while self.chain_timer <= 0:

            if self.chain_step >= len(
                    self.current_chain
            ):
                self.chain_active = False
                self.current_chain = None
                self.chain_step = 0
                self.chain_timer = 0.0
                return

            attack_type, delay = (
                self.current_chain[self.chain_step]
            )

            self.chain_step += 1

            self.spawn_attack(attack_type)

            # Задержка до следующей атаки
            self.chain_timer += delay

    # --------------------------------------------------
    # СОЗДАНИЕ АТАК
    # --------------------------------------------------

    def spawn_attack(self, attack_type):
        """Создаёт новую атаку."""

        attack = Attack(
            attack_type,
            speed=ATTACK_SPEED,
            scale=ATTACK_SCALE,
        )

        self.attack_list.append(attack)


# ==================================================
# 7. ГЛАВНЫЙ КЛАСС ИГРЫ
# ==================================================

class MyGame(arcade.Window):
    """Главный класс игры."""

    def __init__(self):
        super().__init__(
            SCREEN_WIDTH,
            SCREEN_HEIGHT,
            TITLE,
        )

        self.set_mouse_visible(False)

        self.player_list = arcade.SpriteList()

        self.player = None
        self.player_body = None

        self.attack_manager = AttackManager()

        self.game_over = False

    # --------------------------------------------------
    # НАСТРОЙКА ИГРЫ
    # --------------------------------------------------

    def setup(self):
        """Создаёт игрока и сбрасывает игру."""

        self.game_over = False

        self.player_list.clear()

        self.player_body = PlayerBody()
        self.player = Player()

        self.player_list.append(self.player_body)
        self.player_list.append(self.player)

        self.attack_manager.reset()

    # --------------------------------------------------
    # ОТРИСОВКА
    # --------------------------------------------------

    def on_draw(self):
        self.clear()

        # Центральная область
        arcade.draw_lbwh_rectangle_outline(
            SCREEN_WIDTH / 2 - 30,
            SCREEN_HEIGHT / 2 - 30,
            60,
            60,
            arcade.color.WHITE,
            4,
        )

        self.player_list.draw()

        self.attack_manager.attack_list.draw()

        # Здоровье игрока
        arcade.draw_text(
            f"HP: {self.player_body.hp}",
            10,
            SCREEN_HEIGHT - 25,
            arcade.color.WHITE,
            14,
        )

        # Экран поражения
        if self.game_over:
            arcade.draw_text(
                "GAME OVER",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 100,
                arcade.color.RED,
                30,
                anchor_x="center",
            )

            arcade.draw_text(
                "Press R to restart",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 60,
                arcade.color.WHITE,
                16,
                anchor_x="center",
            )

    # --------------------------------------------------
    # ОБНОВЛЕНИЕ ИГРЫ
    # --------------------------------------------------

    def on_update(self, delta_time):
        if self.game_over:
            return

        # Обновляем щит
        self.player.update(delta_time)

        # Обновляем атаки
        self.attack_manager.update(delta_time)

        # Проверяем столкновения
        self.check_collisions()

    def check_collisions(self):
        """Проверяет блокирование и попадания."""

        for attack in list(
                self.attack_manager.attack_list
        ):

            # Проверка столкновения со щитом
            if arcade.check_for_collision(
                    attack,
                    self.player,
            ):

                if self.player.can_block(attack):
                    attack.remove_from_sprite_lists()
                    continue

            # Проверка попадания в тело
            if arcade.check_for_collision(
                    attack,
                    self.player_body,
            ):

                attack.remove_from_sprite_lists()

                game_over = (
                    self.player_body.take_damage(1)
                )

                if game_over:
                    self.game_over = True
                    break

    # --------------------------------------------------
    # УПРАВЛЕНИЕ
    # --------------------------------------------------

    def on_key_press(self, symbol, modifiers):

        # После поражения доступен только перезапуск
        if self.game_over:

            if symbol == arcade.key.R:
                self.setup()

            return

        # Поворот щита
        if symbol == arcade.key.LEFT or symbol == arcade.key.A:
            self.player.set_direction("left")

        elif symbol == arcade.key.RIGHT or symbol == arcade.key.D:
            self.player.set_direction("right")

        elif symbol == arcade.key.UP or symbol == arcade.key.W:
            self.player.set_direction("up")

        elif symbol == arcade.key.DOWN or symbol == arcade.key.S:
            self.player.set_direction("down")

        # Запуск следующей цепочки
        elif symbol == arcade.key.SPACE:

            if not self.attack_manager.chain_active:
                self.attack_manager.start_next_chain()


# ==================================================
# 8. ЗАПУСК ИГРЫ
# ==================================================

def main():
    game = MyGame()
    game.setup()

    arcade.run()


if __name__ == "__main__":
    main()
