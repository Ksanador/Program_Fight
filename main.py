import arcade

from misc import (
    SCREEN_WIDTH, SCREEN_HEIGHT, TITLE, TOWER_IMAGE,
    PLAYER_HP, NUMBER_IMAGE, HP_FIRE_START_X, HP_FIRE_START_Y,
    HP_FIRE_STEP_X, SCORE_SCALE
)
from classlib import Player, PlayerBody, AttackManager, HpFire
from statistic import GameResult

def draw_number(score, right_x, y, scale=SCORE_SCALE, spacing=5):
    """Рисует число score цифрами из NUMBER_IMAGE, выравнивая по правому краю right_x."""
    text = str(score)
    total_width = 0
    for ch in text:
        texture = NUMBER_IMAGE[int(ch)]
        total_width += texture.width * scale
    total_width += spacing * (len(text) - 1)

    # Начинаем рисовать с левого края блока
    x = right_x - total_width

    for ch in text:
        digit = int(ch)
        texture = NUMBER_IMAGE[digit]
        w = texture.width * scale
        h = texture.height * scale

        arcade.draw_texture_rect(
            texture,
            arcade.LBWH(x, y - h / 2, w, h),
            angle=0,
            alpha=255
        )
        x += w + spacing

class MyGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, TITLE)
        self.set_mouse_visible(False)

        self.player_list = arcade.SpriteList()
        self.player = None
        self.player_body = None
        self.attack_manager = AttackManager()
        self.hp_fire_list = arcade.SpriteList()

        self.game_over = False
        self.dying = False
        self.score = 0

        # Статистика
        self.db = GameResult()
        self.last_result = None

    def setup(self):
        self.game_over = False
        self.dying = False

        self.score = 0

        self.player_list.clear()
        self.player_body = PlayerBody()
        self.player = Player()
        self.player_list.append(self.player_body)
        self.player_list.append(self.player)

        self.tower = arcade.Sprite(TOWER_IMAGE, scale=0.23)
        self.tower.center_x = SCREEN_WIDTH / 2
        self.tower.center_y = SCREEN_HEIGHT / 2
        self.player_list.append(self.tower)

        self.attack_manager.reset()

        # Огоньки HP
        self._build_hp_fires()

        # Загружаем прошлый результат для отображения
        self.last_result = self.db.get_result()

    def _build_hp_fires(self):
        self.hp_fire_list.clear()
        start_x = HP_FIRE_START_X
        start_y = HP_FIRE_START_Y
        step_x = HP_FIRE_STEP_X

        for i in range(PLAYER_HP):
            fire = HpFire(start_x + i * step_x, start_y)
            self.hp_fire_list.append(fire)

    def _update_hp_fires(self):
        """Синхронизирует количество живых огоньков с HP, запуская сгорание."""
        alive = [f for f in self.hp_fire_list if not f.dying]

        while len(alive) > self.player_body.hp:
            fire = alive.pop()
            fire.start_dying()

        while len(alive) < self.player_body.hp:
            index = len(alive)
            fire = HpFire(HP_FIRE_START_X + index * HP_FIRE_STEP_X, HP_FIRE_START_Y)
            self.hp_fire_list.append(fire)
            alive.append(fire)

    def on_draw(self):
        self.clear()

        self.player_list.draw()
        self.attack_manager.attack_list.draw()
        self.hp_fire_list.draw()

        draw_number(self.score, SCREEN_WIDTH - 10, SCREEN_HEIGHT - 40, scale=0.1)
        if self.last_result:
            _, prev_score, prev_hp, prev_date = self.last_result
            arcade.draw_text(
                f"Прошлый рекорд: {prev_score} ({prev_hp} HP) — {prev_date}",
                10, 10,
                arcade.color.GRAY, 12,
            )

        if self.game_over:
            arcade.draw_text(
                "GAME OVER",
                SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 100,
                arcade.color.RED, 30,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press R to restart",
                SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 60,
                arcade.color.WHITE, 16,
                anchor_x="center",
            )

    def on_update(self, delta_time):
        if self.game_over:
            return

        # Пока идёт сгорание последних огоньков — обновляем только их
        if self.dying:
            for fire in list(self.hp_fire_list):
                fire.update_animation(delta_time)

            # Все огоньки догорели → настоящий game over
            if len(self.hp_fire_list) == 0:
                self.game_over = True
                self.dying = False
            return

        self.player.update(delta_time)
        if self.player_body:
            self.player_body.update_animation(delta_time)

        self.attack_manager.update(delta_time)
        self.check_collisions()

        # Огоньки HP (idle + сгорание)
        for fire in list(self.hp_fire_list):
            fire.update_animation(delta_time)
        self._update_hp_fires()

    def check_collisions(self):
        for attack in list(self.attack_manager.attack_list):
            # Блок щитом
            if arcade.check_for_collision(attack, self.player):
                if self.player.can_block(attack):
                    attack.remove_from_sprite_lists()
                    self.score += 10
                    continue

            # Попадание в тело
            if arcade.check_for_collision(attack, self.player_body):
                if self.player_body.is_invincible:
                    attack.remove_from_sprite_lists()
                    continue

                attack.remove_from_sprite_lists()
                is_dead = self.player_body.take_damage(1)

                if is_dead:
                    self.dying = True
                    self.db.save_result(self.score, self.player_body.hp)
                    self.last_result = self.db.get_result()
                    break

    def on_key_press(self, symbol, modifiers):
        if self.game_over:
            if symbol == arcade.key.R:
                self.setup()
            return

        if symbol in (arcade.key.LEFT, arcade.key.A):
            self.player.set_direction("left")
        elif symbol in (arcade.key.RIGHT, arcade.key.D):
            self.player.set_direction("right")
        elif symbol in (arcade.key.UP, arcade.key.W):
            self.player.set_direction("up")
        elif symbol in (arcade.key.DOWN, arcade.key.S):
            self.player.set_direction("down")

    def on_close(self):
        """Закрывает соединение с базой данных при выходе."""
        self.db.disconnect()
        super().on_close()


def main():
    game = MyGame()
    game.setup()
    arcade.run()


if __name__ == "__main__":
    main()