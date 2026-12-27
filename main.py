import arcade
import random
from arcade.gui import UIManager, UIFlatButton, UILabel, UISlider, UIDropdown, UITextureButton
from arcade.gui.widgets.layout import UIAnchorLayout, UIBoxLayout
from misc import (
    SCREEN_WIDTH, SCREEN_HEIGHT, TITLE, TOWER_IMAGE, TOWER_SCALE,
    PLAYER_HP, PLAYER_SCALE, SHIELD_SCALE, HP_FIRE_SCALE,
    NUMBER_IMAGE, HP_FIRE_START_X, HP_FIRE_STEP_X,
    SCORE_SCALE, BACKGROUND_IMAGE, DIFFICULTY_PRESETS, SCREEN_SIZES,
    get_ui_scale, CLOUDS_IMAGE, CLOUD_SPEED, CLOUD_SPAWN, CLOUD_SCALE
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


class SettingView(arcade.View):
    def __init__(self, game_view):
        super().__init__()
        self.game_view = game_view
        self._updating_from_preset = False

        self.manager = UIManager()
        self.anchor_layout = UIAnchorLayout()
        self.box_layout = UIBoxLayout(vertical=True, space_between=12)

        self.setup_widgets()

        self.anchor_layout.add(self.box_layout)
        self.manager.add(self.anchor_layout)

    def on_show_view(self):
        self.window.background_color = (13, 20, 31)
        self.window.set_mouse_visible(True)
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def setup_widgets(self):
        title = UILabel(
            text="НАСТРОЙКИ / ПАУЗА",
            font_size=22,
            text_color=(245, 185, 90),
            width=400,
            align="center",
        )
        self.box_layout.add(title)

        # --- 1. Выбор размера экрана ---
        w = self.game_view.window.width if self.game_view.window else SCREEN_WIDTH
        h = self.game_view.window.height if self.game_view.window else SCREEN_HEIGHT
        current_res = f"{w}x{h}"
        if current_res not in SCREEN_SIZES:
            current_res = "1000x800"

        res_row = UIBoxLayout(vertical=False, space_between=10)
        res_row.add(UILabel(text="Размер экрана:", font_size=15, text_color=(232, 226, 202), width=160))
        self.res_dropdown = UIDropdown(
            default=current_res,
            options=list(SCREEN_SIZES.keys()),
            width=160,
            height=35
        )
        self.res_dropdown.on_change = self._on_resolution_change
        res_row.add(self.res_dropdown)
        self.box_layout.add(res_row)

        # --- 2. Выбор сложности ---
        diff_row = UIBoxLayout(vertical=False, space_between=10)
        diff_row.add(UILabel(text="Сложность:", font_size=15, text_color=(232, 226, 202), width=160))
        self.diff_dropdown = UIDropdown(
            default=self.game_view.difficulty_name,
            options=["Лёгкая", "Нормальная", "Сложная", "Кастомная"],
            width=160,
            height=35
        )
        self.diff_dropdown.on_change = self._on_difficulty_change
        diff_row.add(self.diff_dropdown)
        self.box_layout.add(diff_row)

        # --- 3. Слайдеры параметров ---
        current_hp = self.game_view.max_hp
        self.hp_label = UILabel(
            text=f"Здоровье (HP): {current_hp}",
            font_size=14,
            text_color=(232, 226, 202),
            width=320,
            align="center"
        )
        self.box_layout.add(self.hp_label)
        self.hp_slider = UISlider(value=current_hp, min_value=1, max_value=10, width=320)
        self.hp_slider.on_change = self._on_slider_change
        self.box_layout.add(self.hp_slider)

        current_rot = int(self.game_view.rot_speed)
        self.rot_label = UILabel(
            text=f"Скорость щита: {current_rot}",
            font_size=14,
            text_color=(232, 226, 202),
            width=320,
            align="center"
        )
        self.box_layout.add(self.rot_label)
        self.rot_slider = UISlider(value=current_rot, min_value=5, max_value=30, width=320)
        self.rot_slider.on_change = self._on_slider_change
        self.box_layout.add(self.rot_slider)

        current_spd = int(self.game_view.atk_speed)
        self.spd_label = UILabel(
            text=f"Скорость атак: {current_spd}",
            font_size=14,
            text_color=(232, 226, 202),
            width=320,
            align="center"
        )
        self.box_layout.add(self.spd_label)
        self.spd_slider = UISlider(value=current_spd, min_value=100, max_value=700, width=320)
        self.spd_slider.on_change = self._on_slider_change
        self.box_layout.add(self.spd_slider)

        current_spawn = round(self.game_view.spawn_interval, 2)
        self.spawn_label = UILabel(
            text=f"Интервал спавна: {current_spawn} сек",
            font_size=14,
            text_color=(232, 226, 202),
            width=320,
            align="center"
        )
        self.box_layout.add(self.spawn_label)
        self.spawn_slider = UISlider(value=current_spawn, min_value=0.5, max_value=3.0, width=320)
        self.spawn_slider.on_change = self._on_slider_change
        self.box_layout.add(self.spawn_slider)

        # --- Кнопки ---
        btn_row = UIBoxLayout(vertical=False, space_between=15)
        restart_btn = UIFlatButton(text="Начать заново", width=160)
        restart_btn.on_click = self._on_restart_click
        btn_row.add(restart_btn)

        resume_btn = UIFlatButton(text="Продолжить", width=160)
        resume_btn.on_click = lambda event: self.resume_game()
        btn_row.add(resume_btn)
        self.box_layout.add(btn_row)

    def _on_resolution_change(self, event):
        selected = self.res_dropdown.value
        if selected in SCREEN_SIZES:
            w, h = SCREEN_SIZES[selected]
            self.window.set_size(w, h)
            self.game_view.apply_window_size(w, h)

    def _on_difficulty_change(self, event):
        selected = self.diff_dropdown.value
        self.game_view.difficulty_name = selected
        if selected in DIFFICULTY_PRESETS:
            preset = DIFFICULTY_PRESETS[selected]
            self._updating_from_preset = True
            self.hp_slider.value = preset["hp"]
            self.rot_slider.value = preset["rot_speed"]
            self.spd_slider.value = preset["atk_speed"]
            self.spawn_slider.value = preset["spawn_interval"]
            self._updating_from_preset = False
            self._apply_values_to_game()

    def _on_slider_change(self, event):
        if not self._updating_from_preset:
            if self.diff_dropdown.value != "Кастомная":
                self.diff_dropdown.value = "Кастомная"
                self.game_view.difficulty_name = "Кастомная"
        self._apply_values_to_game()

    def _apply_values_to_game(self):
        hp = int(round(self.hp_slider.value))
        rot = int(round(self.rot_slider.value))
        spd = int(round(self.spd_slider.value))
        spawn = round(self.spawn_slider.value, 2)

        self.hp_label.text = f"Здоровье (HP): {hp}"
        self.rot_label.text = f"Скорость щита: {rot}"
        self.spd_label.text = f"Скорость атак: {spd}"
        self.spawn_label.text = f"Интервал спавна: {spawn} сек"

        self.game_view.apply_settings(hp, rot, spd, spawn)

    def _on_restart_click(self, event):
        self.game_view.setup()
        self.resume_game()

    def resume_game(self):
        self.window.show_view(self.game_view)

    def on_draw(self):
        self.clear()
        # Панель настроек в стиле каменного меню фэнтезийной игры.
        w, h = self.window.width, self.window.height
        panel_w = min(560, w - 36)
        panel_h = min(690, h - 36)
        panel = arcade.rect.XYWH(w / 2, h / 2, panel_w, panel_h)
        arcade.draw_rect_filled(panel, (23, 34, 48, 245))
        arcade.draw_rect_outline(panel, (197, 104, 48), border_width=5)
        inner = arcade.rect.XYWH(w / 2, h / 2, panel_w - 14, panel_h - 14)
        arcade.draw_rect_outline(inner, (238, 211, 143), border_width=2)
        # Небольшие декоративные угловые элементы.
        for x in (w / 2 - panel_w / 2 + 14, w / 2 + panel_w / 2 - 14):
            for y in (h / 2 - panel_h / 2 + 14, h / 2 + panel_h / 2 - 14):
                arcade.draw_circle_filled(x, y, 4, (255, 185, 75))
        self.manager.draw()

    def on_key_press(self, symbol, modifiers):
        if symbol in (arcade.key.SPACE, arcade.key.ESCAPE):
            self.resume_game()


class GameView(arcade.View):
    def __init__(self, db):
        super().__init__()
        self.background = arcade.load_texture(BACKGROUND_IMAGE)
        self.player_list = arcade.SpriteList()
        self.player = None
        self.player_body = None
        self.tower = None
        self.attack_manager = AttackManager(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.hp_fire_list = arcade.SpriteList()
        self.game_over = False
        self.dying = False
        self.score = 0

        # Виджиты
        self.manager = UIManager()
        self.manager.enable()
        self.anchor_layout = UIAnchorLayout(x=SCREEN_WIDTH // 2.15, y=SCREEN_HEIGHT // 3.2)
        self.box_layout = UIBoxLayout(vertical=True, space_between=10)
        self.setup_widgets()
        self.anchor_layout.add(self.box_layout)
        self.manager.add(self.anchor_layout)

        # Текущие настройки игры
        self.difficulty_name = "Нормальная"
        self.max_hp = PLAYER_HP
        self.rot_speed = 10
        self.atk_speed = 300
        self.spawn_interval = 1.5
        self._nea_timer = 0.0
        self.clouds = arcade.SpriteList()
        self.cloud_timer = 0.0
        self.cloud_next = random.uniform(*CLOUD_SPAWN)
        self.fog_timer = 0.0

        self.db = db
        self.last_result = None

        saved = self.db.get_settings()
        if saved:
            self.difficulty_name = saved["difficulty"]
            self.max_hp = saved["hp"]
            self.rot_speed = saved["rot_speed"]
            self.atk_speed = saved["atk_speed"]
            self.spawn_interval = saved["spawn_interval"]

    def on_show_view(self):
        self.manager.enable()
        w, h = self.window.width, self.window.height
        self.window.default_camera.viewport = arcade.LBWH(0, 0, w, h)
        self.window.default_camera.projection = arcade.LRBT(0, w, 0, h)
        self.window.default_camera.use()

    def setup_widgets(self):
        lighter_normal = arcade.load_texture("image/buttons/lighter_normal.png")
        lighter_hovered = arcade.load_texture("image/buttons/lighter_hover.png")
        lighter_pressed = arcade.load_texture("image/buttons/lighter_press.png")
        lighter = UITextureButton(texture=lighter_normal,
                                  texture_hovered=lighter_hovered,
                                  texture_pressed=lighter_pressed,
                                  scale=1.2)
        lighter.on_click = self.hp_up
        self.box_layout.add(lighter)
        fog_normal = arcade.load_texture("image/buttons/fog_normal.png")
        fog_hovered = arcade.load_texture("image/buttons/fog_hover.png")
        fog_pressed = arcade.load_texture("image/buttons/fog_press.png")
        fog = UITextureButton(texture=fog_normal,
                              texture_hovered=fog_hovered,
                              texture_pressed=fog_pressed,
                              scale=1.2)
        fog.on_click = self.speed_down
        self.box_layout.add(fog)

    def hp_up(self, event):
        if self.player_body and not self.game_over and not self.dying:
            if self.player_body.hp < 14:
                self.player_body.hp += 1
                self.max_hp = max(self.max_hp, self.player_body.hp)
                self._update_hp_fires()
                self._nea_timer = 0.0
            else:
                self._nea_timer = 1.0
        else:
            self._nea_timer = 1.0

    def speed_down(self, event):
        if self.game_over or self.dying:
            self._nea_timer = 1.0
            return

        # Повторное нажатие — просто продлеваем туман
        if self.fog_timer <= 0:
            am = self.attack_manager
            am.current_speed = max(10.0, am.current_speed - 70.0)
            am.spawn_interval = min(5.0, am.spawn_interval + 0.50)
            self.atk_speed = int(round(am.current_speed))
            self.spawn_interval = round(am.spawn_interval, 2)
            am.frozen = True

        self.fog_timer = 10.0

    def apply_settings(self, hp, rot_speed, atk_speed, spawn_interval):
        self.max_hp = hp
        self.rot_speed = rot_speed
        self.atk_speed = atk_speed
        self.spawn_interval = spawn_interval

        if self.player_body:
            self.player_body.hp = hp
            self._update_hp_fires()
        if self.player:
            self.player.rotation_speed = rot_speed
        self.attack_manager.base_speed = atk_speed
        self.attack_manager.current_speed = atk_speed
        self.attack_manager.base_spawn_interval = spawn_interval
        self.attack_manager.spawn_interval = spawn_interval

        self.fog_timer = 0.0
        self.attack_manager.frozen = False
        self.db.save_settings(hp, rot_speed, atk_speed, spawn_interval, self.difficulty_name)

    def apply_window_size(self, width, height):
        cx, cy = width / 2, height / 2
        s = get_ui_scale(width, height)

        if self.player_body:
            self.player_body.center_x, self.player_body.center_y = cx, cy
            self.player_body.scale = PLAYER_SCALE * s
        if self.player:
            self.player.center_x, self.player.center_y = cx, cy
            self.player.scale = SHIELD_SCALE * s
        if self.tower:
            self.tower.center_x, self.tower.center_y = cx, cy
            self.tower.scale = TOWER_SCALE * s

        self.attack_manager.screen_w = width
        self.attack_manager.screen_h = height
        self.attack_manager.ui_scale = s
        self.attack_manager.attack_list.clear()

        for i, fire in enumerate(self.hp_fire_list):
            fire.center_x = (HP_FIRE_START_X + i * HP_FIRE_STEP_X) * s
            fire.center_y = height - 50 * s
            fire.scale = HP_FIRE_SCALE * s

    def setup(self):
        self.game_over = False
        self.dying = False
        self.score = 0

        w = self.window.width if self.window else SCREEN_WIDTH
        h = self.window.height if self.window else SCREEN_HEIGHT
        cx, cy = w / 2, h / 2
        s = get_ui_scale(w, h)

        self.player_list.clear()
        self.player_body = PlayerBody(cx, cy, ui_scale=s)
        self.player_body.hp = self.max_hp
        self.player = Player(cx, cy, ui_scale=s)
        self.player.rotation_speed = self.rot_speed
        self.player_list.append(self.player_body)
        self.player_list.append(self.player)

        self.tower = arcade.Sprite(TOWER_IMAGE, scale=TOWER_SCALE * s)
        self.tower.center_x = cx
        self.tower.center_y = cy
        self.player_list.append(self.tower)

        self.attack_manager.screen_w = w
        self.attack_manager.screen_h = h
        self.attack_manager.ui_scale = s
        self.attack_manager.base_speed = self.atk_speed
        self.attack_manager.base_spawn_interval = self.spawn_interval
        self.attack_manager.reset()

        self.fog_timer = 0.0
        self.clouds.clear()
        self.cloud_timer = 0.0
        self.cloud_next = random.uniform(*CLOUD_SPAWN)
        self.attack_manager.frozen = False

        self._build_hp_fires()
        self.last_result = self.db.get_result(self.difficulty_name)

    def _build_hp_fires(self):
        self.hp_fire_list.clear()
        w = self.window.width if self.window else SCREEN_WIDTH
        h = self.window.height if self.window else SCREEN_HEIGHT
        s = get_ui_scale(w, h)
        for i in range(self.max_hp):
            fire = HpFire(
                (HP_FIRE_START_X + i * HP_FIRE_STEP_X) * s,
                h - 50 * s,
                ui_scale=s,
                spawn_animate=True,
            )
            self.hp_fire_list.append(fire)

    def _update_hp_fires(self):
        """Синхронизирует количество живых огоньков с HP, запуская сгорание/появление."""
        w = self.window.width if self.window else SCREEN_WIDTH
        h = self.window.height if self.window else SCREEN_HEIGHT
        s = get_ui_scale(w, h)
        alive = [f for f in self.hp_fire_list if not f.dying]
        while len(alive) > self.player_body.hp:
            fire = alive.pop()
            fire.start_dying()
        while len(alive) < self.player_body.hp:
            index = len(alive)
            fire = HpFire(
                (HP_FIRE_START_X + index * HP_FIRE_STEP_X) * s,
                h - 50 * s,
                ui_scale=s,
                spawn_animate=True,
            )
            self.hp_fire_list.append(fire)
            alive.append(fire)

    def on_draw(self):
        self.clear()
        w, h = self.window.width, self.window.height
        s = get_ui_scale(w, h)

        arcade.draw_texture_rect(
            self.background,
            arcade.rect.XYWH(w // 2, h // 2, w, h)
        )
        self.player_list.draw()
        self.attack_manager.attack_list.draw()
        self.clouds.draw()
        self.hp_fire_list.draw()

        draw_number(self.score, w - 10 * s, h - 40 * s, scale=SCORE_SCALE * s, spacing=5 * s)

        if self.last_result:
            prev_diff, prev_score, prev_hp, prev_date = self.last_result
            arcade.draw_text(
                f"Рекорд ({prev_diff}): {prev_score} ({prev_hp} HP) — {prev_date}",
                10 * s, 10 * s, arcade.color.GRAY, max(10, int(12 * s)),
            )

        if self.game_over:
            arcade.draw_text(
                "GAME OVER",
                w / 2,
                h / 2 + 100 * s,
                arcade.color.RED,
                int(30 * s),
                anchor_x="center",
            )
            arcade.draw_text(
                "Press R to restart",
                w / 2,
                h / 2 + 60 * s,
                arcade.color.WHITE,
                int(16 * s),
                anchor_x="center",
            )

        self.manager.draw()
        if self._nea_timer > 0:
            arcade.draw_text(
                "Неа",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 70 * s,
                arcade.color.RED,
                int(200 * s),
                anchor_x="center",
                font_name="Liberation Sans"
            )

    def cloud(self, delta_time):

        screen_w, screen_h = self.window.width, self.window.height
        s = get_ui_scale(screen_w, screen_h)

        # спавн
        if self.fog_timer > 0:
            self.cloud_timer += delta_time
            if self.cloud_timer >= self.cloud_next:
                self.cloud_timer = 0.0
                self.cloud_next = random.uniform(*CLOUD_SPAWN)
                tex = random.choice(CLOUDS_IMAGE)
                sc = random.uniform(*CLOUD_SCALE) * s
                sp = random.uniform(*CLOUD_SPEED) * s

                cw, ch = tex.width * sc, tex.height * sc
                cloud = arcade.Sprite(tex, scale=sc)
                cloud.center_x = -cw / 2 - random.uniform(0, 100) * s
                cloud.center_y = random.uniform(ch / 2, screen_h - ch / 2)
                cloud.speed = sp
                self.clouds.append(cloud)

        # движение и удаление
        for c in list(self.clouds):
            c.center_x += c.speed * delta_time
            if c.left > screen_w:
                c.remove_from_sprite_lists()

    def on_update(self, delta_time):
        if self.game_over:
            return

        self.cloud(delta_time)

        # Таймер тумана
        if self.fog_timer > 0:
            self.fog_timer -= delta_time
            if self.fog_timer <= 0:
                self.fog_timer = 0.0
                self.attack_manager.frozen = False

        if self.dying:
            for fire in list(self.hp_fire_list):
                fire.update_animation(delta_time)
            if len(self.hp_fire_list) == 0:
                self.game_over = True
                self.dying = False
            return

        self.player.update(delta_time)
        if self.player_body:
            self.player_body.update_animation(delta_time)
        self.attack_manager.update(delta_time)
        self.check_collisions()

        for fire in list(self.hp_fire_list):
            fire.update_animation(delta_time)
        self._update_hp_fires()

        if self._nea_timer > 0:
            self._nea_timer = max(0.0, self._nea_timer - delta_time)

    def check_collisions(self):
        for attack in list(self.attack_manager.attack_list):
            if arcade.check_for_collision(attack, self.player):
                if self.player.can_block(attack):
                    attack.remove_from_sprite_lists()
                    self.score += 10
                    continue

            if arcade.check_for_collision(attack, self.player_body):
                if self.player_body.is_invincible:
                    attack.remove_from_sprite_lists()
                    continue
                attack.remove_from_sprite_lists()
                is_dead = self.player_body.take_damage(1)
                if is_dead:
                    self.dying = True
                    self.db.save_result(self.difficulty_name, self.score, self.player_body.hp)
                    self.last_result = self.db.get_result(self.difficulty_name)
                break

    def on_key_press(self, symbol, modifiers):
        if self.game_over:
            if symbol == arcade.key.R:
                self.setup()
            return

        if symbol in (arcade.key.SPACE, arcade.key.ESCAPE):
            setting_view = SettingView(self)
            self.window.show_view(setting_view)
            return

        if symbol in (arcade.key.LEFT, arcade.key.A):
            self.player.set_direction("left")
        elif symbol in (arcade.key.RIGHT, arcade.key.D):
            self.player.set_direction("right")
        elif symbol in (arcade.key.UP, arcade.key.W):
            self.player.set_direction("up")
        elif symbol in (arcade.key.DOWN, arcade.key.S):
            self.player.set_direction("down")


class MainWindow(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, TITLE)
        self.db = GameResult()

    def on_close(self):
        """Закрывает соединение с базой данных при выходе."""
        self.db.disconnect()
        super().on_close()


def main():
    window = MainWindow()
    game_view = GameView(window.db)
    game_view.setup()
    window.show_view(game_view)
    arcade.run()


if __name__ == "__main__":
    main()
