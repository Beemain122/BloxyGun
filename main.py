from kivy.core.audio import SoundLoader
from kivymd.app import MDApp
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.selectioncontrol import MDSwitch
from kivymd.uix.slider import MDSlider
from kivymd.uix.widget import MDWidget
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.screen import MDScreen
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy import platform
from kivy.uix.image import Image
from random import randint
from kivymd.uix.button import MDFlatButton
from kivymd.uix.dialog import MDDialog
from kivy.core.window import Keyboard
from kivy.properties import NumericProperty
from kivymd.uix.floatlayout import MDFloatLayout
from kivymd.uix.fitimage import FitImage
from particles import Particle
from kivymd.uix.screen import MDScreen
from kivy.uix.boxlayout import BoxLayout
from kivymd.uix.button import MDRectangleFlatButton
from kivy.config import Config
from kivy.uix.floatlayout import FloatLayout

FPS = 100
BULLET_SPEED = dp(600)
SHIP_SPEED = dp(300)
SHIP_SPEED_FORWARD = dp(180)
DIR_UP = 1
DIR_DOWN = -1

SPAWN_ENEMY_TIME = 2

HP_DEF = 3

FIRE_RATE_MIN = 0.1
FIRE_RATE_MEDIUM = 2
FIRE_RATE_DEF = FIRE_RATE_MIN
CONTROL_KEYBOARD = 0
CONTROL_KEYBOARD_MOUSE = 1
CONTROL_MOUSE = 2


class Shot(MDWidget):
    def __init__(self, direction, owner, **kwargs):
        super().__init__(**kwargs)
        self.direction = direction
        self.owner = owner  # хто стріляв (гравець або ворог)



class Ship(Image):
    rotation = NumericProperty(0)  # ← добавили эту строку
    hp = NumericProperty()
    max_hp = NumericProperty()

    def __init__(self, direction=DIR_UP, hp=HP_DEF, fire_rate=FIRE_RATE_MEDIUM, **kwargs):
        super().__init__(**kwargs)
        self.direction = direction
        self.hp = self.max_hp = hp
        self.fire_rate = fire_rate
        self._last_shot = self.fire_rate
        self.anim_delay = 1 / 30
        self._lastAnim = self.anim_delay
        self._currentAnim = 0

    def moveLeft(self, dt):
        self.pos[0] -= SHIP_SPEED * dt

    def moveRight(self, dt):
        self.pos[0] += SHIP_SPEED * dt

    def shot(self):
        shot = Shot(self.direction, owner=self)
        shot.center_x = self.center_x
        shot.y = self.top if self.direction == DIR_UP else self.y - shot.height
        self.parent.parent.parent.parent.bullets.append(shot)
        self.parent.add_widget(shot)

        self._last_shot = 0

        # 🔊 звук выстрела
        app = MDApp.get_running_app()
        game = app.sm.get_screen('game')

        if game.sounds_on and game.shot_sound:
            game.shot_sound.volume = game.sound_volume
            game.shot_sound.play()

    def update(self, dt):
        self._last_shot += dt
        self.animation(dt)

    def animation(self, dt):
        pass


class PlayerShip(Ship):
    def __init__(self, **kwargs):
        super().__init__(direction=DIR_UP, fire_rate=FIRE_RATE_MIN, **kwargs)
        self.size_hint = (None, None)
        self.width = dp(100)
        self.height = dp(100)

    def update(self, dt, keys):
        super().update(dt)
        for key in keys:
            if keys[key]:
                if key == 'left' and self.center_x > 0:
                    self.moveLeft(dt)
                if key == 'right' and self.center_x < Window.width:
                    self.moveRight(dt)
                if key == 'shot':
                    if self._last_shot >= self.fire_rate:
                        self.shot()
                    keys[key] = False

    # 🔥 Убираем или закомментируем animation
    # def animation(self, dt):
    #     pass



class EnemyShip(Ship):
    def update(self, dt):
        super().update(dt)
        self.y -= SHIP_SPEED_FORWARD * dt
        if self._last_shot >= self.fire_rate:
            self.shot()

    def animation(self, dt):
        if self._lastAnim >= self.anim_delay:
            p = Particle(
                source="assets/images/particle_real.png",
                width=dp(50 + randint(0, 50)),
                center_x=dp(self.center_x + randint(-15, 15)),
                y=dp(self.center_y + randint(-5, 0)),
                life=0.3,
                speed=0,
                direction=self.direction * -1,
                opacity=1
            )
            if self.parent:
                self.parent.add_widget(p)
            self._lastAnim = 0
        self._lastAnim += dt


# Фон з прокруткою для створення паралакс-ефекту
class MoveBackground(MDFloatLayout):
    def __init__(self, source, speed=dp(1), scale=1, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.speed = speed
        self.add_widget(FitImage(source=source, size_hint_y=scale))
        self.add_widget(FitImage(source=source, size_hint_y=scale, pos=(0, Window.size[1] * scale)))

    def move(self):
        for img in self.children:
            img.pos[1] -= self.speed
            if img.top <= 0:
                img.pos[1] = img.size[1]


class GameScreen(MDScreen):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.eventkeys = {}
        self.ship = None
        self.enemyShips = []

        self.control_mode = "arrows"
        self.button_scale = 1.0

        self.bullets = []
        self.sound_volume = 1.0

        self.pauseMenu = None
        self.shot_sound = SoundLoader.load('assets/sounds/shot.mp3')
        self.enemy_dead_sound = SoundLoader.load('assets/sounds/death-sound.mp3')
        self.player_dead_sound = SoundLoader.load('assets/sounds/player_death.mp3')
        self.win_sound = SoundLoader.load('assets/sounds/win.mp3')

        self.game_music = SoundLoader.load('assets/sounds/game_music.mp3')

        self.kill_count = 0


        # Для спавну ворожих кораблів
        self.spawn_delay = SPAWN_ENEMY_TIME
        self.time_last_spawn = 0

        # Додавання на задній план картинок з прокруткою
        self.backBack = MoveBackground(source='assets/images/cosmos.jpg', speed=1)
        self.backFront = MoveBackground(source='assets/images/planets.png', speed=1)

        self.ids.back.add_widget(self.backBack)
        self.ids.back.add_widget(self.backFront)

        # Частинки для ефектів

        # 🎵 Настройки музыки и звуков
        self.music_on = True
        self.sounds_on = True


        # -----------------------
        # 🎮 КНОПКИ УПРАВЛЕНИЯ
        # -----------------------

        self.left_btn = MDRectangleFlatButton(
            text="◀",
            size_hint=(None, None),
            size=(100, 100),
            pos_hint={"x": 0.05, "y": 0.05},
            on_press=lambda x: self.pressKey("left"),
            on_release=lambda x: self.releaseKey("left")
        )

        self.right_btn = MDRectangleFlatButton(
            text="▶",
            size_hint=(None, None),
            size=(100, 100),
            pos_hint={"x": 0.25, "y": 0.05},
            on_press=lambda x: self.pressKey("right"),
            on_release=lambda x: self.releaseKey("right")
        )

        self.shoot_btn = MDRectangleFlatButton(
            text="🔥",
            size_hint=(None, None),
            size=(100, 100),
            pos_hint={"right": 0.95, "y": 0.05},
            on_press=lambda x: self.pressKey("shot")
        )

        self.add_widget(self.left_btn)
        self.add_widget(self.right_btn)
        self.add_widget(self.shoot_btn)

        self.update_button_size()

    def pressKey(self, action):
        if action == 'shot' and self.ship:
            if self.ship._last_shot >= self.ship.fire_rate:
                self.ship.shot()
        else:
            self.eventkeys[action] = True


    def win_game(self):
        if self.game_music:
            self.game_music.stop()

        self.updateEvent.cancel()

        # звук победы
        if self.sounds_on and self.win_sound:
            self.win_sound.volume = self.sound_volume
            self.win_sound.play()

        # анимация корабля
        self.play_win_animation()

        Clock.schedule_once(self.show_win_screen, 2)

    def toggle_music(self, value: bool):
        app = MDApp.get_running_app()

        if app.bg_music:
            if value:
                app.bg_music.play()
            else:
                app.bg_music.stop()

    def toggle_sounds(self, value: bool):
        self.sounds_on = value

    def play_win_animation(self):
        from kivy.animation import Animation
        from kivy.graphics import PushMatrix, PopMatrix, Rotate

        with self.ship.canvas.before:
            PushMatrix()
            self.ship.rot = Rotate(origin=self.ship.center)

        with self.ship.canvas.after:
            PopMatrix()

        anim_move = Animation(y=Window.height, duration=2)
        anim_rotate = Animation(angle=360, duration=2)

        anim_rotate.start(self.ship.rot)
        anim_move.start(self.ship)


    def on_enter(self, *args):

        app = MDApp.get_running_app()

        # ⛔ выключаем музыку меню
        if app.bg_music:
            app.bg_music.stop()

        # ▶ включаем музыку игры
        if self.game_music:
            self.game_music.loop = True
            self.game_music.play()

        self.updateEvent = Clock.schedule_interval(self.update, 1 / FPS)
        self.update_control_mode()

        Window.bind(on_key_down=self._on_key_down)
        Window.bind(on_key_up=self._on_key_up)

        self.ship = self.ids.ship
        self.ship.hp = self.ship.max_hp


    def on_leave(self, *args):
        if self.game_music:
            self.game_music.stop()
        return super().on_leave(*args)


    def spawn_enemy(self):
        enemy = EnemyShip()
        enemy.size_hint = (None, None)
        enemy.width = dp(100)
        enemy.height = dp(100)
        enemy.pos = (randint(0, int(Window.width - enemy.width)), Window.height)
        self.enemyShips.append(enemy)
        self.ids.front.add_widget(enemy)

    def update(self, dt):
        # головний корабель
        self.ship.update(dt, self.eventkeys)

        # вороги - спавн кожні [self.spawn_delay] секунд
        self.time_last_spawn += dt
        if self.time_last_spawn >= self.spawn_delay:
            self.spawn_enemy()
            self.time_last_spawn = 0

        # вороги - рух
        for ship in self.enemyShips[:]:
            ship.update(dt)
            if ship.top < 0:
                self.enemyShips.remove(ship)
                self.ids.front.remove_widget(ship)

            # колізія з гравцем
            if ship.collide_widget(self.ship):
                self.game_over()

        # кулі
        self.manage_bullets(dt)

        # Прокрутка фону
        self.backBack.move()
        self.backFront.move()

    def update_button_size(self):
        size = 100 * self.button_scale

        if hasattr(self, "left_btn"):
            self.left_btn.size = (size, size)

        if hasattr(self, "right_btn"):
            self.right_btn.size = (size, size)

        if hasattr(self, "shoot_btn"):
            self.shoot_btn.size = (size, size)


    def manage_bullets(self, dt):
        for bullet in self.bullets[:]:
            bullet.y += BULLET_SPEED * dt * bullet.direction

            # Перевірка колізії
            self.check_collisions(bullet)

            # Перевірка виходу за рамки вікна
            if bullet.top < 0 or bullet.y > Window.height:
                self.remove_bullet(bullet)

    def update_control_mode(self):
        if "control_buttons" in self.ids:
            if self.control_mode == "mouse":
                self.ids.control_buttons.opacity = 0
                self.ids.control_buttons.disabled = True
            else:
                self.ids.control_buttons.opacity = 1
                self.ids.control_buttons.disabled = False

    def check_collisions(self, bullet):
        if bullet.owner == self.ship:
            # проверяем попадание во врагов
            for enemy in self.enemyShips[:]:
                if bullet.collide_widget(enemy):
                    enemy.hp -= 1
                    if enemy.hp <= 0:
                        self.enemyShips.remove(enemy)
                        self.ids.front.remove_widget(enemy)

                        self.kill_count += 1

                        if self.sounds_on and self.enemy_dead_sound:
                            self.enemy_dead_sound.volume = self.sound_volume
                            self.enemy_dead_sound.play()

                        if self.kill_count >= 10:
                            self.win_game()

                        # 🔊 звук смерти врага
                        if self.sounds_on:
                            enemy_dead_sound = SoundLoader.load('assets/sounds/death-sound.mp3')
                            if enemy_dead_sound:
                                enemy_dead_sound.volume = self.sound_volume
                                enemy_dead_sound.play()
                    self.remove_bullet(bullet)
                    break  # ✅ break тут уже в цикле, всё ок
        else:
            # проверяем попадание в игрока
            if bullet.collide_widget(self.ship):
                self.ship.hp -= 1
                if self.ship.hp <= 0:
                    self.game_over()
                self.remove_bullet(bullet)

    def remove_bullet(self, bullet):
        if bullet in self.bullets:
            self.bullets.remove(bullet)
            self.ids.front.remove_widget(bullet)

    def game_over(self):
        if self.sounds_on and self.player_dead_sound:
            self.player_dead_sound.volume = self.sound_volume
            self.player_dead_sound.play()
            app = MDApp.get_running_app()

            if self.game_music:
                self.game_music.stop()

        self.updateEvent.cancel()

        # Видалення ворогів
        for enemy in self.enemyShips[:]:
            self.enemyShips.remove(enemy)
            self.ids.front.remove_widget(enemy)
        # Видалення куль
        for bullet in self.bullets[:]:
            self.ids.front.remove_widget(bullet)
            self.bullets.remove(bullet)

        self.manager.current = 'game_over'

    def show_win_screen(self, dt=None):
        # Переключаемся на экран победы
        self.manager.current = "win"

        # Останавливаем музыку игры
        if self.game_music:
            self.game_music.stop()

        # Удаляем всех врагов
        for enemy in self.enemyShips[:]:
            if enemy.parent:
                enemy.parent.remove_widget(enemy)
            self.enemyShips.remove(enemy)

        # Удаляем все пули
        for bullet in self.bullets[:]:
            if bullet.parent:
                bullet.parent.remove_widget(bullet)
            self.bullets.remove(bullet)

        # Проигрываем звук победы
        if self.sounds_on and self.win_sound:
            self.win_sound.volume = self.sound_volume
            self.win_sound.play()

    def releaseKey(self, key):
        self.eventkeys[key] = False

    def show_menu(self):
        self.updateEvent.cancel()

        if not self.pauseMenu:
            self.pauseMenu = MDDialog(
                title="Game Paused",
                text="Resume the game?",
                on_dismiss=self.resumeGame,
                buttons=[
                    MDFlatButton(
                        text="RESUME",
                        theme_text_color="Custom",
                        text_color=app.theme_cls.primary_color,
                        on_press=self.pauseStop
                    )
                ],
            )
        self.pauseMenu.open()



    def pauseStop(self, *args):
        self.pauseMenu.dismiss()

    def resumeGame(self, *args):
        self.updateEvent = Clock.schedule_interval(self.update, 1 / FPS)

    # Керування з клавіатури під час тестування з комп'ютера
    def _on_key_down(self, window, keycode, *args, **kwargs):
        key = key if (key := Keyboard.keycode_to_string(window, keycode)) != 'spacebar' else 'shot'
        self.eventkeys[key] = True

    def _on_key_up(self, window, keycode, *args, **kwargs):
        key = key if (key := Keyboard.keycode_to_string(window, keycode)) != 'spacebar' else 'shot'
        self.eventkeys[key] = False

    def on_touch_move(self, touch):
        if self.control_mode == "mouse":
            self.ship.center_x = touch.x
        return super().on_touch_move(touch)

    def on_touch_down(self, touch):
        if self.control_mode == "mouse":
            if touch.is_double_tap:
                if self.ship._last_shot >= self.ship.fire_rate:
                    self.ship.shot()  # теперь правильно

        return super().on_touch_down(touch)


class GameOverScreen(MDScreen):
    pass


class MainScreen(MDScreen):
    pass


class WinScreen(MDScreen):
    pass


class ShooterApp(MDApp):
    pass

    def build(self):

        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Purple"

        self.bg_music = SoundLoader.load('assets/sounds/background_music.mp3')
        if self.bg_music:
            self.bg_music.loop = True
            self.bg_music.play()

        self.sm = MDScreenManager()

        self.sm.add_widget(MainScreen(name='main'))
        self.sm.add_widget(GameScreen(name='game'))
        self.sm.add_widget(GameOverScreen(name='game_over'))
        self.sm.add_widget(SettingsScreen(name='settings'))
        self.sm.add_widget(WinScreen(name='win'))

        return self.sm

    def set_music_volume(self, value):
        if self.bg_music:
            self.bg_music.volume = value

    def toggle_music(self):
        if self.bg_music:
            if self.bg_music.state == "play":
                self.bg_music.stop()
            else:
                self.bg_music.play()


    # ⬇️ ВОТ СЮДА нужно вставить
    def build_settings(self, settings):
        pass


class SettingsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        app = MDApp.get_running_app()
        game = app.sm.get_screen('game')

        root = FloatLayout()

        # ФОН (если не нужен — можешь удалить этот блок)
        bg = Image(
            source="assets/images/settings_bg.jpg",
            allow_stretch=True,
            size_hint=(1, 1)
        )
        root.add_widget(bg)

        layout = BoxLayout(
            orientation="vertical",
            spacing=25,
            padding=50,
            size_hint=(0.85, 0.9),
            pos_hint={"center_x": 0.5, "center_y": 0.5}
        )

        # -----------------------------
        # 🔊 СЛАЙДЕР ГРОМКОСТИ ЗВУКОВ
        # -----------------------------
        self.sound_slider = MDSlider(
            min=0,
            max=1,
            value=game.sound_volume
        )
        self.sound_slider.bind(value=self.change_sound_volume)
        layout.add_widget(self.sound_slider)

        # -----------------------------
        # 📏 РАЗМЕР КНОПОК
        # -----------------------------
        self.size_slider = MDSlider(
            min=0.5,
            max=2,
            value=game.button_scale
        )
        self.size_slider.bind(value=self.change_button_size)
        layout.add_widget(self.size_slider)

        # -----------------------------
        # 🎮 ВЫБОР УПРАВЛЕНИЯ
        # -----------------------------

        btn_arrows = MDRectangleFlatButton(
            text="СТРЕЛКИ",
            size_hint=(1, None),
            height=60,
            on_release=lambda x: self.set_control("arrows")
        )
        layout.add_widget(btn_arrows)

        btn_keyboard_mouse = MDRectangleFlatButton(
            text="КЛАВИАТУРА + МЫШЬ",
            size_hint=(1, None),
            height=60,
            on_release=lambda x: self.set_control("keyboard_mouse")
        )
        layout.add_widget(btn_keyboard_mouse)

        btn_mouse = MDRectangleFlatButton(
            text="ТОЛЬКО МЫШЬ",
            size_hint=(1, None),
            height=60,
            on_release=lambda x: self.set_control("mouse")
        )
        layout.add_widget(btn_mouse)

        # -----------------------------
        # 🔙 НАЗАД
        # -----------------------------
        back_btn = MDRectangleFlatButton(
            text="НАЗАД",
            size_hint=(1, None),
            height=60,
            on_release=lambda x: setattr(self.manager, "current", "main")
        )
        layout.add_widget(back_btn)

        root.add_widget(layout)
        self.add_widget(root)

    # ===============================
    # 🔊 ГРОМКОСТЬ
    # ===============================
    def change_sound_volume(self, instance, value):
        app = MDApp.get_running_app()
        game = app.sm.get_screen('game')
        game.sound_volume = value

    # ===============================
    # 📏 РАЗМЕР КНОПОК
    # ===============================
    def change_button_size(self, instance, value):
        app = MDApp.get_running_app()
        game = app.sm.get_screen('game')
        game.button_scale = value
        game.update_button_size()

    # ===============================
    # 🎮 ВЫБОР УПРАВЛЕНИЯ
    # ===============================
    def set_control(self, mode):
        app = MDApp.get_running_app()
        game = app.sm.get_screen('game')
        game.control_mode = mode
        game.update_control_mode()


if platform != 'android':
    Window.size = (450, 900)
    Window.top = 100
    Window.left = 600


app = ShooterApp()
app.run()
