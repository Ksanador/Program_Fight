import arcade
import json
import os

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TITLE = "Game"

CENTER_X = SCREEN_WIDTH / 2
CENTER_Y = SCREEN_HEIGHT / 2

PLAYER_HP = 100
ATTACK_SPEED = 300
ATTACK_SCALE = 0.15

ATTACKS_FILE = os.path.join("direct", "attacks.json")

# Углы щита
ATTACK_TO_ANGLE = {
    "up": -90,
    "right": 0,
    "down": 90,
    "left": 180,
}

# Поворот спрайта атаки
ATTACK_TO_ROTATION = {
    "up": 90,
    "right": 180,
    "down": -90,
    "left": 0,
}

# Начальные позиции атак
ATTACK_START = {
    "left": (0, CENTER_Y),
    "right": (SCREEN_WIDTH, CENTER_Y),
    "up": (CENTER_X, SCREEN_HEIGHT),
    "down": (CENTER_X, 0),
}

# Направления движения атак
ATTACK_DIRECTION = {
    "left": (1, 0),
    "right": (-1, 0),
    "up": (0, -1),
    "down": (0, 1),
}

# Допустимое отклонение угла щита
ANGLE_TOLERANCE = 10

# Скорость поворота щита
ROTATION_SPEED = 10


def angle_difference(angle1, angle2):
    """Минимальная разница между двумя углами."""
    return abs((angle1 - angle2 + 180) % 360 - 180)


class Attack(arcade.Sprite):
    def __init__(
            self,
            attack_type,
            scale=ATTACK_SCALE,
            speed=ATTACK_SPEED,
    ):
        if attack_type not in ATTACK_START:
            raise ValueError(
                f"Неизвестный тип атаки: {attack_type}"
            )

        super().__init__("image/attack_1.png", scale)

        self.attack_type = attack_type
        self.speed = speed

        self.center_x, self.center_y = ATTACK_START[attack_type]

        self.dir_x, self.dir_y = ATTACK_DIRECTION[attack_type]

        self.angle = ATTACK_TO_ROTATION[attack_type]

    def update(self, delta_time):
        self.center_x += self.dir_x * self.speed * delta_time
        self.center_y += self.dir_y * self.speed * delta_time

    def is_outside_screen(self):
        """Проверяет, вышла ли атака за экран."""
        return (
                self.right < 0
                or self.left > SCREEN_WIDTH
                or self.top < 0
                or self.bottom > SCREEN_HEIGHT
        )


class Player(arcade.Sprite):
    def __init__(self, filename, x, y, scale=1.0):
        super().__init__(filename, scale)

        self.center_x = x
        self.center_y = y

        self.angle = 0
        self.target_angle = 0

    def update(self, delta_time):
        """Плавно поворачивает щит."""
        self.angle = arcade.math.lerp_angle(
            self.angle,
            self.target_angle,
            min(1.0, ROTATION_SPEED * delta_time),
        )

    def set_direction(self, direction):
        """Устанавливает направление щита."""
        if direction in ATTACK_TO_ANGLE:
            self.target_angle = ATTACK_TO_ANGLE[direction]

    def can_block(self, attack):
        """Проверяет, направлен ли щит на атаку."""
        required_angle = ATTACK_TO_ANGLE[attack.attack_type]

        return (
                angle_difference(self.angle, required_angle)
                <= ANGLE_TOLERANCE
        )


class MyGame(arcade.Window):
    def __init__(self, width, height, title):
        super().__init__(width, height, title)

        self.set_mouse_visible(False)

        self.player_list = arcade.SpriteList()
        self.attack_list = arcade.SpriteList()

        self.player = None
        self.player_body = None

        self.game_over = False

        # --- цепочки атак ---
        self.attack_chains = {}  # id -> список шагов
        self.chain_ids = []  # упорядоченные id
        self.chain_index = 0  # какой id сейчас играем

        self.current_chain = None  # список шагов текущей цепочки
        self.chain_step = 0  # индекс следующего шага
        self.chain_timer = 0.0  # сколько ждать до следующей атаки
        self.chain_active = False  # идёт ли сейчас проигрывание

    def setup(self):
        self.game_over = False

        self.player_list.clear()
        self.attack_list.clear()

        # Тело игрока
        self.player_body = arcade.Sprite(
            "image/player.png",
            0.03,
        )

        self.player_body.center_x = CENTER_X
        self.player_body.center_y = CENTER_Y
        self.player_body.hp = PLAYER_HP

        self.player_list.append(self.player_body)

        # Щит
        self.player = Player(
            "image/shild.png",
            CENTER_X,
            CENTER_Y,
            0.17,
        )

        self.player_list.append(self.player)

        # Загружаем цепочки атак
        self.load_attack_chains()

    # ------------------------------------------------------------------
    # Загрузка цепочек атак
    # ------------------------------------------------------------------

    def load_attack_chains(self):
        """Загружает цепочки атак из direct/attacks.json."""
        self.attack_chains = {}
        self.chain_ids = []
        self.chain_index = 0
        self.current_chain = None
        self.chain_step = 0
        self.chain_timer = 0.0
        self.chain_active = False

        if not os.path.exists(ATTACKS_FILE):
            print(f"Файл не найден: {ATTACKS_FILE}")
            return

        with open(ATTACKS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        for chain_id, steps in data.items():
            parsed = [self._parse_entry(s) for s in steps]
            parsed = [p for p in parsed if p is not None]
            if parsed:
                self.attack_chains[chain_id] = parsed
                self.chain_ids.append(chain_id)

        # стабильный порядок id (по возрастанию, если числовые)
        try:
            self.chain_ids.sort(key=lambda x: int(x))
        except (ValueError, TypeError):
            self.chain_ids.sort()

    @staticmethod
    def _parse_entry(entry):
        """Приводит шаг к виду (attack_type, delay)."""
        # вариант {"type": "up", "delay": 0.5}
        if isinstance(entry, dict):
            attack_type = entry.get("type") or entry.get("attack")
            delay = entry.get("delay", 0.0)
            if attack_type in ATTACK_START:
                return (attack_type, float(delay))
            return None

        # вариант ["up", 0.5]
        if isinstance(entry, (list, tuple)) and len(entry) >= 1:
            attack_type = entry[0]
            delay = entry[1] if len(entry) > 1 else 0.0
            if attack_type in ATTACK_START:
                return (attack_type, float(delay))
            return None

        return None

    # ------------------------------------------------------------------
    # Проигрывание цепочки
    # ------------------------------------------------------------------

    def start_next_chain(self):
        """Запускает следующую цепочку по кругу."""
        if not self.chain_ids:
            print("Нет загруженных цепочек атак.")
            return

        chain_id = self.chain_ids[self.chain_index % len(self.chain_ids)]
        self.chain_index += 1

        self.current_chain = self.attack_chains[chain_id]
        self.chain_step = 0
        self.chain_timer = 0.0
        self.chain_active = True

    def update_attack_chain(self, delta_time):
        """Продвигает текущую цепочку атак."""
        if not self.chain_active or not self.current_chain:
            return

        self.chain_timer -= delta_time

        while self.chain_active and self.chain_timer <= 0.0:
            if self.chain_step >= len(self.current_chain):
                # цепочка закончилась — ждём следующего пробела
                self.chain_active = False
                self.current_chain = None
                self.chain_step = 0
                self.chain_timer = 0.0
                return

            attack_type, delay = self.current_chain[self.chain_step]
            self.chain_step += 1
            self.spawn_attack(attack_type)
            self.chain_timer += delay

    # ------------------------------------------------------------------
    # Отрисовка / обновление
    # ------------------------------------------------------------------

    def on_draw(self):
        self.clear()

        # Центральная область
        arcade.draw_lbwh_rectangle_outline(
            CENTER_X - 30,
            CENTER_Y - 30,
            60,
            60,
            arcade.color.WHITE,
            4,
        )

        self.player_list.draw()
        self.attack_list.draw()

        arcade.draw_text(
            f"HP: {self.player_body.hp}",
            10,
            SCREEN_HEIGHT - 25,
            arcade.color.WHITE,
            14,
        )

        if self.game_over:
            arcade.draw_text(
                "GAME OVER",
                CENTER_X,
                CENTER_Y + 100,
                arcade.color.RED,
                30,
                anchor_x="center",
            )

            arcade.draw_text(
                "Press R to restart",
                CENTER_X,
                CENTER_Y + 60,
                arcade.color.WHITE,
                16,
                anchor_x="center",
            )

    def on_update(self, delta_time):
        if self.game_over:
            return

        # Продвигаем цепочку атак
        self.update_attack_chain(delta_time)

        # Обновляем щит
        self.player.update(delta_time)

        # Обновляем атаки
        for attack in list(self.attack_list):
            attack.update(delta_time)

            # Удаляем атаки за пределами экрана
            if attack.is_outside_screen():
                attack.remove_from_sprite_lists()
                continue

            # Проверяем столкновение со щитом
            if arcade.check_for_collision(attack, self.player):

                # Правильно направленный щит блокирует атаку
                if self.player.can_block(attack):
                    attack.remove_from_sprite_lists()
                    continue

            # Если атака не заблокирована, проверяем тело
            if arcade.check_for_collision(
                    attack,
                    self.player_body,
            ):
                self.player_body.hp -= 1
                attack.remove_from_sprite_lists()

                # Проверяем окончание игры
                if self.player_body.hp <= 0:
                    self.player_body.hp = 0
                    self.game_over = True
                    break

    def on_key_press(self, symbol, modifiers):
        if self.game_over:
            if symbol == arcade.key.R:
                self.setup()
            return

        # Поворот щита
        if symbol == arcade.key.LEFT:
            self.player.set_direction("left")

        elif symbol == arcade.key.RIGHT:
            self.player.set_direction("right")

        elif symbol == arcade.key.UP:
            self.player.set_direction("up")

        elif symbol == arcade.key.DOWN:
            self.player.set_direction("down")

        # Запуск цепочки атак
        elif symbol == arcade.key.SPACE:
            # не запускаем вторую цепочку поверх текущей
            if not self.chain_active:
                self.start_next_chain()

    def spawn_attack(self, attack_type):
        attack = Attack(
            attack_type,
            scale=ATTACK_SCALE,
            speed=ATTACK_SPEED,
        )

        self.attack_list.append(attack)


def setup_game(
        width=SCREEN_WIDTH,
        height=SCREEN_HEIGHT,
        title=TITLE,
):
    game = MyGame(width, height, title)
    game.setup()
    return game


def main():
    setup_game()
    arcade.run()


if __name__ == "__main__":
    main()
