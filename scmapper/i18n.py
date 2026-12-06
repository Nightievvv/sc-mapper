"""UI strings. English and Russian live here; other languages are in locales/<code>.json
(key -> text) and fall back to English for any missing key."""

import json
import os

LANGS = [("en", "English"), ("ru", "Русский"), ("de", "Deutsch"), ("fr", "Français"),
         ("es", "Español"), ("pt", "Português"), ("zh", "简体中文")]
CODES = [c for c, _ in LANGS]
LOCALE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")

_lang = "en"
_extra = {}

T = {
    # navigation
    "nav_overview": ("Overview", "Обзор"),
    "nav_pads": ("Trackpads", "Трекпады"),
    "nav_stick": ("Stick", "Стик"),
    "nav_gyro": ("Gyro", "Гироскоп"),
    "nav_haptics": ("Haptics", "Вибрация"),
    "nav_combos": ("Combos", "Комбинации"),
    "nav_calib": ("Calibration", "Калибровка"),
    "nav_profiles": ("Profiles", "Профили"),
    "nav_settings": ("Settings", "Настройки"),
    # header / status
    "profile": ("Profile", "Профиль"),
    "pause": ("Pause", "Пауза"),
    "resume": ("Resume", "Продолжить"),
    "power_off": ("Turn off controller", "Выключить контроллер"),
    "st_paused": ("Paused — the controller is not intercepted",
                  "Пауза — контроллер не перехватывается"),
    "st_steam": ("Steam is running — controller handed over to Steam",
                 "Запущен Steam — контроллер отдан Steam"),
    "st_running": ("Working: {} → Xbox 360", "Работает: {} → Xbox 360"),
    "dongle": ("dongle", "донгл"),
    "st_no_dongle": ("Steam Controller dongle or cable not found",
                     "Не найден донгл или кабель Steam Controller"),
    "st_waiting": ("Waiting — turn the controller on with the Steam button",
                   "Ожидание — включи контроллер кнопкой Steam"),
    # tray
    "tray_show": ("Open SC Mapper", "Открыть SC Mapper"),
    "tray_pause": ("Pause", "Пауза"),
    "tray_resume": ("Resume", "Продолжить"),
    "tray_power_off": ("Turn off controller", "Выключить контроллер"),
    "tray_quit": ("Quit", "Выход"),
    # overview
    "schema_hint": ("Click any control to set it up", "Нажми на любой элемент, чтобы настроить его"),
    "zone_dpad": ("D-pad", "Крестовина"),
    "trig_left": ("Left trigger", "Левый курок"),
    "trig_right": ("Right trigger", "Правый курок"),
    "trig_note": ("The trigger hits its click detent before the end of its travel. Past the "
                  "point below the game already gets a full press; the click itself is set up "
                  "in the actions.",
                  "Курок упирается в щелчок раньше конца хода. Начиная с точки ниже игра уже "
                  "получает полное нажатие; сам щелчок настраивается в действиях."),
    "trig_full": ("100% at", "100% при нажатии на"),
    "trig_deadzone": ("Dead zone at the start", "Мёртвая зона в начале"),
    "trig_capture": ("Use current position", "Взять текущее положение"),
    "trig_capture_hint": ("Hold the trigger against the detent (without clicking) and press "
                          "the button again.",
                          "Доведи курок до упора (не нажимая щелчок) и нажми кнопку ещё раз."),
    "trig_now": ("now {}%", "сейчас {}%"),
    "trig_smooth_on": ("Jitter smoothing", "Сглаживание дрожания"),
    "trig_smooth_ms": ("Smoothing, ms", "Сглаживание, мс"),
    "trig_jitter": ("Ignore wobble up to, % of travel", "Игнорировать дрожание до, % хода"),
    "dpad_card": ("D-pad", "Крестовина"),
    "dpad_note": ("Four directions act as buttons. Pick a direction below and give it "
                  "actions, or use a preset.",
                  "Четыре направления работают как кнопки. Выбери направление ниже и назначь "
                  "ему действия или возьми пресет."),
    "presets": ("Presets", "Пресеты"),
    "preset_xbox": ("Xbox D-pad", "Крестовина Xbox"),
    "preset_wasd": ("WASD", "WASD"),
    "preset_arrows": ("Arrow keys", "Стрелки"),
    "preset_clear": ("Clear", "Очистить"),
    "dpad_dir": ("Direction", "Направление"),
    "game_sees": ("What the game sees", "Что видит игра"),
    "gyro_short": ("Gyro", "Гиро"),
    "pick_control": ("Pick a control", "Выбери элемент"),
    "pick_control_note": ("Click any button, trackpad, the stick or the gyro on the schema to "
                          "set what it does. Trackpads and the stick have zones: click, ring "
                          "and four directions.",
                          "Нажми на любую кнопку, трекпад, стик или гироскоп на схеме, чтобы "
                          "настроить, что он делает. У трекпадов и стика есть зоны: клик, "
                          "кольцо и четыре направления."),
    "out_ls": ("Left stick", "Левый стик"),
    "out_rs": ("Right stick", "Правый стик"),
    "out_dpad": ("D-pad", "Крестовина"),
    "grip_l": ("L grip", "Л. грип"),
    "grip_r": ("R grip", "П. грип"),
    # inputs
    "in_A": ("A button", "Кнопка A"), "in_B": ("B button", "Кнопка B"),
    "in_X": ("X button", "Кнопка X"), "in_Y": ("Y button", "Кнопка Y"),
    "in_LB": ("Left bumper", "Левый бампер"), "in_RB": ("Right bumper", "Правый бампер"),
    "in_BACK": ("Back ◄", "Back ◄"), "in_START": ("Start ►", "Start ►"),
    "in_STEAM": ("Steam button", "Кнопка Steam"),
    "in_LGRIP": ("Left grip", "Левый грип"), "in_RGRIP": ("Right grip", "Правый грип"),
    "in_LT_CLICK": ("Left trigger click", "Клик левого курка"),
    "in_RT_CLICK": ("Right trigger click", "Клик правого курка"),
    "in_STICK_CLICK": ("Stick click", "Нажатие стика"),
    "in_LPAD_CLICK": ("Left pad click", "Нажатие левого трекпада"),
    "in_RPAD_CLICK": ("Right pad click", "Нажатие правого трекпада"),
    "in_STICK": ("Stick", "Стик"), "in_LPAD": ("Left trackpad", "Левый трекпад"),
    "in_RPAD": ("Right trackpad", "Правый трекпад"),
    "in_STICK_UP": ("Stick ↑", "Стик ↑"), "in_STICK_DOWN": ("Stick ↓", "Стик ↓"),
    "in_STICK_LEFT": ("Stick ←", "Стик ←"), "in_STICK_RIGHT": ("Stick →", "Стик →"),
    "in_LPAD_UP": ("Left pad ↑", "Левый трекпад ↑"), "in_LPAD_DOWN": ("Left pad ↓", "Левый трекпад ↓"),
    "in_LPAD_LEFT": ("Left pad ←", "Левый трекпад ←"), "in_LPAD_RIGHT": ("Left pad →", "Левый трекпад →"),
    "in_RPAD_UP": ("Right pad ↑", "Правый трекпад ↑"), "in_RPAD_DOWN": ("Right pad ↓", "Правый трекпад ↓"),
    "in_RPAD_LEFT": ("Right pad ←", "Правый трекпад ←"),
    "in_RPAD_RIGHT": ("Right pad →", "Правый трекпад →"),
    # xbox targets
    "x_A": ("A", "A"), "x_B": ("B", "B"), "x_X": ("X", "X"), "x_Y": ("Y", "Y"),
    "x_LB": ("LB", "LB"), "x_RB": ("RB", "RB"), "x_LS": ("LS click", "нажатие LS"),
    "x_RS": ("RS click", "нажатие RS"), "x_BACK": ("Back", "Back"), "x_START": ("Start", "Start"),
    "x_GUIDE": ("Guide", "Guide"), "x_DUP": ("D-pad ↑", "крестовина ↑"),
    "x_DDOWN": ("D-pad ↓", "крестовина ↓"), "x_DLEFT": ("D-pad ←", "крестовина ←"),
    "x_DRIGHT": ("D-pad →", "крестовина →"), "x_LT": ("LT (full)", "LT (полностью)"),
    "x_RT": ("RT (full)", "RT (полностью)"),
    "x_LS_UP": ("LS ↑", "LS ↑"), "x_LS_DOWN": ("LS ↓", "LS ↓"), "x_LS_LEFT": ("LS ←", "LS ←"),
    "x_LS_RIGHT": ("LS →", "LS →"), "x_RS_UP": ("RS ↑", "RS ↑"), "x_RS_DOWN": ("RS ↓", "RS ↓"),
    "x_RS_LEFT": ("RS ←", "RS ←"), "x_RS_RIGHT": ("RS →", "RS →"),
    # mouse / special
    "mouse": ("Mouse", "Мышь"),
    "mouse_LEFT": ("Left button", "Левая кнопка"), "mouse_RIGHT": ("Right button", "Правая кнопка"),
    "mouse_MIDDLE": ("Middle button", "Средняя кнопка"), "mouse_X1": ("Back (X1)", "Назад (X1)"),
    "mouse_X2": ("Forward (X2)", "Вперёд (X2)"), "mouse_WHEEL_UP": ("Wheel up", "Колесо вверх"),
    "mouse_WHEEL_DOWN": ("Wheel down", "Колесо вниз"),
    "kbd": ("Key", "Клавиша"),
    "sp_power_off": ("Turn off controller", "Выключить контроллер"),
    "sp_gyro_toggle": ("Gyro on/off", "Гироскоп вкл/выкл"),
    "sp_profile_next": ("Next profile", "Следующий профиль"),
    "sp_profile_prev": ("Previous profile", "Предыдущий профиль"),
    # remap dialog
    "remap_title": ("Remap — {}", "Назначение — {}"),
    "close": ("Close", "Закрыть"),
    "zone_click": ("Click", "Клик"),
    "zone_ring": ("Ring", "Кольцо"),
    "actions": ("Actions", "Действия"),
    "add_action": ("Add action", "Добавить действие"),
    "no_actions": ("No actions — this input does nothing", "Нет действий — элемент ничего не делает"),
    "actions_hint": ("Select an action, then click a target on the right.",
                     "Выбери действие и кликни цель справа."),
    "choose_target": ("— choose a target —", "— выбери цель —"),
    "mode_press": ("Press", "Нажатие"), "mode_hold": ("Hold", "Зажатие"),
    "mode_release": ("Release", "Отпускание"), "mode_turbo": ("Turbo", "Турбо"),
    "after_ms": ("after, ms", "через, мс"),
    "every_ms": ("every, ms", "каждые, мс"),
    "turbo": ("turbo", "турбо"),
    "turbo_dbl": ("Turbo on double press: tap, then press and hold",
                  "Турбо по двойному нажатию: нажмите, отпустите и зажмите"),
    "dbl_window": ("window, ms", "окно, мс"),
    "turbo_every": ("turbo every, ms", "турбо каждые, мс"),
    "tab_xbox": ("Xbox", "Xbox"),
    "tab_kbm": ("Keyboard and mouse", "Клавиатура и мышь"),
    "tab_special": ("Special", "Особые"),
    "special_hint": ("Special actions can also be put on button combinations — see Combos.",
                     "Особые действия можно повесить и на комбинации кнопок — раздел «Комбинации»."),
    "stick_output": ("Stick works as", "Стик работает как"),
    "pad_mode": ("Trackpad mode", "Режим трекпада"),
    "pad_target": ("Output to", "Вывод в"),
    "ring_pick": ("Click a stick ring to choose where the movement goes",
                  "Кликни кольцо стика, чтобы выбрать, куда идёт движение"),
    "ring_more_hint": ("Trackball, edge zone and mouse settings are on the Trackpads page.",
                       "Настройки трекбола, зоны у края и мыши — в разделе «Трекпады»."),
    "open_trackpads": ("Open trackpad settings", "Открыть настройки трекпада"),
    "xbox_ring_hint": ("Rings: whole stick output", "Кольца — вывод на весь стик"),
    "t_lstick": ("Left stick", "Левый стик"), "t_rstick": ("Right stick", "Правый стик"),
    "t_mouse": ("Mouse", "Мышь"), "t_none": ("Nothing", "Ничего"), "t_off": ("Off", "Выключен"),
    "m_none": ("Off", "Выкл"), "m_stick": ("Joystick", "Джойстик"),
    "m_trackball": ("Trackball", "Трекбол"), "m_hybrid": ("Trackjoy", "Трекджой"),
    "m_mouse": ("Mouse", "Мышь"),
    "m_none_note": ("The pad does not move the stick or the mouse. Its click and directions "
                    "still work.",
                    "Трекпад не двигает ни стик, ни мышь. Клик и направления работают."),
    "m_stick_note": ("The finger position is the stick position: centre is neutral, the edge "
                     "is full tilt. Lift the finger and the stick returns to centre.",
                     "Положение пальца — это положение стика: центр — покой, край — полное "
                     "отклонение. Отпустили палец — стик вернулся в центр."),
    "m_trackball_note": ("Finger motion drives the stick: the faster the swipe, the stronger "
                         "the tilt. A flick keeps rolling for a moment, like a trackball.",
                         "Стик двигается от движения пальца: чем быстрее свайп, тем сильнее "
                         "отклонение. После резкого свайпа движение по инерции продолжается, "
                         "как у трекбола."),
    "m_hybrid_note": ("Joystick and trackball together: the finger position gives a steady "
                      "tilt and its motion adds on top.",
                      "Джойстик и трекбол вместе: положение пальца даёт постоянное отклонение, "
                      "а движение пальца добавляется сверху."),
    "m_mouse_note": ("The pad moves the mouse cursor like a laptop touchpad.",
                     "Трекпад двигает курсор мыши, как тачпад ноутбука."),
    "arrows_on": ("Directions act as buttons", "Направления работают как кнопки"),
    "arrows_act": ("Trigger by", "Срабатывают"),
    "act_click": ("Click", "По нажатию"), "act_touch": ("Touch", "По касанию"),
    "dir_threshold": ("Direction threshold, %", "Порог направления, %"),
    "diagonals": ("Diagonals (8 directions)", "Диагонали (8 направлений)"),
    # trackpads page
    "left_pad": ("Left trackpad", "Левый трекпад"), "right_pad": ("Right trackpad", "Правый трекпад"),
    "pos_card": ("Joystick", "Джойстик"),
    "gain_pct": ("Gain, %", "Усиление, %"),
    "deadzone_pct": ("Dead zone, %", "Мёртвая зона, %"),
    "tb_card": ("Trackball", "Трекбол"),
    "tb_sens": ("Motion sensitivity", "Чувствительность движения"),
    "tb_inertia": ("Inertia (keeps rolling after release)", "Инерция (катится после отпускания)"),
    "tb_friction": ("Inertia duration, ms", "Длительность инерции, мс"),
    "edge_card": ("Edge zone", "Зона у края"),
    "edges_card": ("Pad edge", "Край трекпада"),
    "pos_soft": ("Soft touch start", "Плавный старт касания"),
    "pos_catch": ("Catch up while moving, % of travel", "Догонять при движении, % хода"),
    "pos_settle": ("Catch up after stopping, ms", "Догонять после остановки, мс"),
    "pos_soft_note": ("Where the finger lands counts as centre, so a swipe that starts off-centre "
                      "never jerks the other way. The position then catches up with the real one: "
                      "while moving (the higher the %, the sooner, but the softer the start) and "
                      "after stopping. From then on the tilt is the finger position from the pad "
                      "centre. 0 ms = only while moving.",
                      "Точка касания считается центром, поэтому свайп не из центра не дёргает "
                      "камеру в другую сторону. Потом положение догоняет настоящее: при движении "
                      "(чем больше %, тем быстрее, но мягче старт) и после остановки. Дальше "
                      "поворот — это положение пальца от центра трекпада. 0 мс — только при "
                      "движении."),
    "outer_dz": ("Outer dead zone, % of radius", "Внешняя мёртвая зона, % радиуса"),
    "outer_dz_note": ("The rim gives no extra signal: 100% is reached at the inner edge of the "
                      "zone, and a touch that lands in the zone counts only once it comes inside.",
                      "Край не даёт сигнала: 100% достигается на внутренней границе зоны, а "
                      "касание, начатое в зоне, засчитывается, только когда палец зайдёт внутрь."),
    "graze_on": ("Ignore accidental rim touches", "Игнорировать случайные касания края"),
    "graze_r": ("Rim starts at, % of radius", "Край начинается с, % радиуса"),
    "graze_move": ("Counts after moving, % of radius", "Засчитывать после сдвига на, % радиуса"),
    "stay_card": ("Hold to keep moving", "Удержание пальца"),
    "stay_note": ("Swipe, then stop without lifting: the pad turns into a joystick that keeps "
                  "moving. The farther from the centre, the faster. Moving again returns to "
                  "the trackball.",
                  "Проведите и остановите палец, не отрывая: трекпад станет джойстиком и "
                  "продолжит движение. Чем дальше от центра, тем быстрее. Снова повели пальцем "
                  "— снова трекбол."),
    "stay_on": ("Enabled", "Включено"),
    "stay_delay": ("Stop time before it kicks in, ms", "Остановка до срабатывания, мс"),
    "stay_speed": ("Speed at the edge, %", "Скорость у края, %"),
    "stay_deadzone": ("Dead zone in the centre, % of radius", "Мёртвая зона в центре, % радиуса"),
    "stay_dir": ("Direction", "Направление"),
    "stay_dir_pos": ("From the centre", "От центра"),
    "stay_dir_swipe": ("Last swipe", "Последнего движения"),
    "edge_note": ("Finger in the outer ring keeps the stick moving.",
                  "Палец во внешнем кольце держит стик отклонённым."),
    "edge_on": ("Enabled", "Включена"),
    "edge_zone": ("Ring width, % of radius", "Ширина кольца, % радиуса"),
    "edge_speed": ("Speed in the ring, %", "Скорость в кольце, %"),
    "edge_delay": ("Activation delay, ms", "Задержка срабатывания, мс"),
    "edge_block": ("Ignore the finger sliding back from the ring",
                   "Игнорировать возврат пальца из кольца"),
    "mouse_card": ("Mouse", "Мышь"),
    "mouse_speed": ("Mouse speed", "Скорость мыши"),
    "dirs_card": ("Directions", "Направления"),
    "dirs_note": ("Up/down/left/right as four buttons; assign them on the Overview schema.",
                  "Вверх/вниз/влево/вправо как четыре кнопки; назначаются на схеме в «Обзоре»."),
    # stick page
    "stick_note": ("Dead zone is drawn on the Overview schema.",
                   "Мёртвая зона показана на схеме в «Обзоре»."),
    "stick_dirs_note": ("Stick directions as four buttons (e.g. a d-pad or WASD); assign them "
                        "by clicking the stick arrows on the Overview schema.",
                        "Направления стика как четыре кнопки (например, крестовина или WASD); "
                        "назначаются кликом по стрелкам стика на схеме в «Обзоре»."),
    # gyro
    "gyro_card": ("Gyro", "Гироскоп"),
    "gyro_note": ("Calibrate it once on the Calibration page.",
                  "Один раз откалибруй на странице «Калибровка»."),
    "gyro_out": ("Output", "Вывод"),
    "gyro_activate": ("Active", "Работает"),
    "ga_always": ("Always", "Всегда"),
    "ga_card": ("Activation buttons", "Кнопки активации"),
    "ga_hint": ("Click the controls that switch the gyro on", "Кликните кнопки, которые включают гироскоп"),
    "ga_selected": ("Gyro works while any of these is held:", "Гироскоп работает, пока зажата любая из:"),
    "ga_none": ("Nothing chosen: the gyro always works.", "Ничего не выбрано — гироскоп работает всегда."),
    "ga_clear": ("Clear", "Сбросить"),
    "ga_rpad": ("Right pad touch", "Касание правого трекпада"),
    "ga_lpad": ("Left pad touch", "Касание левого трекпада"),
    "ga_stick": ("Stick tilt", "Отклонение стика"),
    "ga_lt": ("Left trigger pull", "Нажатие левого курка"),
    "ga_rt": ("Right trigger pull", "Нажатие правого курка"),
    "ga_lgrip": ("Left grip held", "Пока зажат левый грип"),
    "ga_rgrip": ("Right grip held", "Пока зажат правый грип"),
    "gyro_sens": ("Sensitivity", "Чувствительность"),
    "gyro_vratio": ("Vertical, % of horizontal", "Вертикаль, % от горизонтали"),
    "gyro_accel": ("Acceleration of fast turns, %", "Ускорение быстрых движений, %"),
    "gyro_filter_card": ("Filtering", "Фильтрация"),
    "gyro_deadzone": ("Dead zone, °/s", "Мёртвая зона, °/с"),
    "gyro_smooth": ("Smoothing, ms", "Сглаживание, мс"),
    "gyro_invert": ("Invert vertical", "Инвертировать вертикаль"),
    "gyro_live": ("Live", "Сейчас"),
    "gyro_live_note": ("The dot shows rotation; it lights up while the gyro is active.",
                       "Точка показывает вращение и горит, когда гироскоп активен."),
    # haptics
    "haptics_card": ("Trackpad haptics", "Вибрация трекпадов"),
    "haptics_note": ("Strength in %, 0 turns that kind of feedback off.",
                     "Сила в %, 0 — выключено."),
    "enabled": ("Enabled", "Включена"),
    "h_touch": ("On touch, %", "При касании, %"),
    "h_move": ("Ticks while sliding, %", "Щелчки при движении пальца, %"),
    "h_step": ("Tick spacing, % of radius", "Шаг щелчков, % радиуса"),
    "h_edge": ("Edge zone kicks in, %", "Срабатывание зоны у края, %"),
    "test": ("Test", "Проверить"),
    # combos
    "combos_card": ("Button combinations", "Комбинации кнопок"),
    "combos_note": ("Hold the first button and press the second. While the first is held, "
                    "the second isn't sent to the game.",
                    "Зажми первую кнопку и нажми вторую. Пока первая зажата, вторая не "
                    "передаётся в игру."),
    "add_combo": ("Add combination", "Добавить комбинацию"),
    "no_combos": ("No combinations", "Комбинаций нет"),
    "hold": ("Hold", "Зажать"),
    # calibration
    "cal_pads": ("Trackpad rotation", "Поворот трекпадов"),
    "cal_pads_note": ("If straight up on the pad reads as slightly sideways, rotate it here "
                      "or press Auto.", "Если «прямо вверх» на трекпаде читается чуть вбок — "
                      "поверни здесь или нажми «Авто»."),
    "rot_lpad": ("Left trackpad, °", "Левый трекпад, °"),
    "rot_rpad": ("Right trackpad, °", "Правый трекпад, °"),
    "rot_stick": ("Stick rotation, °", "Поворот стика, °"),
    "auto": ("Auto", "Авто"),
    "cal_stick": ("Stick", "Стик"),
    "cal_stick_btn": ("Centre and range", "Центр и диапазон"),
    "reset": ("Reset", "Сброс"),
    "stick_info": ("Centre: ({}, {}), range: {}%", "Центр: ({}, {}), диапазон: {}%"),
    "filter_card": ("Finger jitter filter", "Фильтр дрожания пальца"),
    "filter_note": ("Applies to both trackpads.", "Для обоих трекпадов."),
    "smoothing": ("Smoothing, ms", "Сглаживание, мс"),
    "jitter": ("Jitter threshold", "Порог дрожания"),
    "auto_jitter": ("Pick threshold automatically", "Подобрать порог автоматически"),
    "cal_gyro": ("Gyro", "Гироскоп"),
    "cal_gyro_note": ("Finds the axes, their directions and the resting offset.",
                      "Определяет оси, их направления и смещение нуля."),
    "cal_gyro_btn": ("Calibrate gyro", "Калибровать гироскоп"),
    "gyro_info": ("Turn: axis {}, tilt: axis {}\nZero offset: {}, {}, {}",
                  "Поворот: ось {}, наклон: ось {}\nСмещение нуля: {}, {}, {}"),
    "need_controller": ("Turn the controller on first (the app must be working, not paused).",
                        "Сначала включи контроллер (приложение должно работать, не на паузе)."),
    "err_rotation": ("Couldn't detect the rotation: it needs a clear vertical line through the "
                     "centre. Try again.", "Не удалось определить поворот: нужна чёткая "
                     "вертикальная линия через центр. Попробуй ещё раз."),
    "rot_result": ("Rotation: {}°", "Поворот: {}°"),
    "err_stick_moved": ("The stick moved during the first step. Try again.",
                        "На первом шаге стик двигался. Попробуй ещё раз."),
    "err_stick_rim": ("The stick didn't make a full circle along the rim. Try again.",
                      "Стик не прошёл полный круг по краю. Попробуй ещё раз."),
    "err_no_touch": ("No trackpad touch was recorded. Try again.",
                     "Касания трекпада не было. Попробуй ещё раз."),
    "jitter_result": ("Jitter threshold: {}", "Порог дрожания: {}"),
    "err_no_gyro": ("No gyro data. Try again.", "Нет данных гироскопа. Попробуй ещё раз."),
    "err_gyro_moved": ("The controller moved during the first step. Try again.",
                       "На первом шаге контроллер двигался. Попробуй ещё раз."),
    "err_gyro_turn": ("The turn in step two was too small. Try again.",
                      "На втором шаге поворот был слишком маленьким. Попробуй ещё раз."),
    "err_gyro_tilt": ("The tilt in step three was too small. Try again.",
                      "На третьем шаге наклон был слишком маленьким. Попробуй ещё раз."),
    "done": ("Done", "Готово"),
    "step_of": ("Step {} of {}", "Шаг {} из {}"),
    "start": ("Start", "Начать"),
    "cancel": ("Cancel", "Отмена"),
    "step_swipe": ("Press Start and slide your finger on the {} straight up and down through "
                   "the centre, edge to edge, 3–4 times without lifting. Go by the controller "
                   "body, not the picture.",
                   "Нажми «Начать» и води пальцем по трекпаду ({}) строго вверх-вниз через "
                   "центр, от края до края, 3–4 раза, не отрывая. Ориентируйся по корпусу "
                   "контроллера, а не по картинке."),
    "step_stick_rest": ("Press Start, let go of the stick and don't touch the left trackpad.",
                        "Нажми «Начать», отпусти стик и не касайся левого трекпада."),
    "step_stick_roll": ("Press Start and roll the stick around its rim, 2–3 full circles.",
                        "Нажми «Начать» и крути стик по кругу, прижимая к краю, 2–3 оборота."),
    "step_hold_still": ("Press Start, put a finger on either trackpad and hold it still.",
                        "Нажми «Начать», положи палец на любой трекпад и держи неподвижно."),
    "step_gyro_rest": ("Press Start, put the controller on the table and don't touch it.",
                       "Нажми «Начать», положи контроллер на стол и не трогай."),
    "step_gyro_turn": ("Hold the controller normally. Press Start and smoothly turn it RIGHT "
                       "by 45–90° (like turning a camera right), then stop.",
                       "Возьми контроллер как обычно. Нажми «Начать» и плавно поверни его "
                       "ВПРАВО на 45–90° (как камеру вправо), потом остановись."),
    "step_gyro_tilt": ("Press Start and smoothly tilt the top edge (with the triggers) UP by "
                       "30–45° (like raising your aim), then stop.",
                       "Нажми «Начать» и плавно наклони верхний край (с курками) ВВЕРХ на "
                       "30–45° (как поднимаешь прицел), потом остановись."),
    # profiles
    "profiles_card": ("Profiles", "Профили"),
    "profiles_note": ("Each profile keeps its own mapping, trackpad, stick, gyro and haptics "
                      "settings. Calibration is shared.",
                      "У каждого профиля свои назначения и настройки трекпадов, стика, "
                      "гироскопа и вибрации. Калибровка общая."),
    "active_mark": ("● active", "● активный"),
    "activate": ("Activate", "Включить"),
    "new": ("New", "Новый"),
    "duplicate": ("Duplicate", "Копия"),
    "rename": ("Rename", "Переименовать"),
    "delete": ("Delete", "Удалить"),
    "profile_name": ("Profile name:", "Имя профиля:"),
    "last_profile": ("You can't delete the last profile.", "Нельзя удалить последний профиль."),
    "delete_q": ("Delete profile “{}”? This can't be undone.",
                 "Удалить профиль «{}»? Это нельзя отменить."),
    "yes": ("Yes", "Да"),
    "no": ("No", "Нет"),
    # settings
    "language": ("Language", "Язык"),
    "steam_card": ("Steam", "Steam"),
    "steam_note": ("While Steam runs it owns the controller; SC Mapper steps aside and comes "
                   "back when Steam closes.",
                   "Пока запущен Steam, контроллер отдаётся ему; SC Mapper отходит в сторону и "
                   "возвращается, когда Steam закрывается."),
    "steam_auto": ("Yield to Steam", "Уступать Steam"),
    "steam_always": ("Always work", "Работать всегда"),
    "startup_card": ("Startup and window", "Запуск и окно"),
    "autostart": ("Start with Windows", "Запускать вместе с Windows"),
    "start_min": ("Start minimized to tray", "Запускать свёрнутым в трей"),
    "close_tray": ("Close button minimizes to tray", "Крестик сворачивает в трей"),
    "about": ("About", "О программе"),
    "about_note": ("Steam Controller (2015) → Xbox 360 gamepad without Steam. Needs the "
                   "ViGEmBus driver.", "Steam Controller (2015) → геймпад Xbox 360 без Steam. "
                   "Нужен драйвер ViGEmBus."),
    "open_folder": ("Open settings folder", "Открыть папку настроек"),
    "idle_card": ("Controller", "Контроллер"),
    "pair_btn": ("Pair controller", "Сопрячь контроллер"),
    "pair_about": ("Writes the controller into the receiver's memory again. Useful if the "
                   "connection keeps dropping or the controller is new.",
                   "Заново записывает контроллер в память донгла. Пригодится, если связь "
                   "рвётся или контроллер новый."),
    "pair_wait": ("Pairing is open for {} s. Turn the controller off (hold Steam), then hold X "
                  "and press Steam.",
                  "Сопряжение открыто ещё {} с. Выключите контроллер (зажмите Steam), затем "
                  "зажмите X и нажмите Steam."),
    "pair_normal": ("The controller connected the usual way, not in pairing mode. Turn it off "
                    "and power it on with X held.",
                    "Контроллер подключился как обычно, не в режиме сопряжения. Выключите его "
                    "и включите с зажатой X."),
    "pair_ok": ("Controller paired.", "Контроллер сопряжён."),
    "pair_timeout": ("No controller appeared in pairing mode.",
                     "Контроллер в режиме сопряжения не появился."),
    "pair_failed": ("The receiver didn't accept the pairing command.",
                    "Донгл не принял команду сопряжения."),
    "pair_no_dongle": ("Receiver not found.", "Донгл не найден."),
    "pair_paused": ("Resume SC Mapper first.", "Сначала снимите SC Mapper с паузы."),
    "pair_steam": ("Close Steam first: while it runs, SC Mapper doesn't touch the receiver.",
                   "Сначала закройте Steam: пока он запущен, SC Mapper не обращается к донглу."),
    "idle_off": ("Power off when idle, minutes", "Выключать при простое, минут"),
    "idle_note": ("Counts any use: buttons, triggers, pads, stick and gyro motion. 0 = never. "
                  "The controller's own sleep timer is disabled while SC Mapper runs.",
                  "Учитывается любой ввод: кнопки, курки, тачпады, стик и движение гироскопа. "
                  "0 — никогда. Пока работает SC Mapper, встроенный таймер сна контроллера "
                  "отключён."),
    "economy_note": ("In the tray the window is unloaded completely: only the controller "
                     "mapping keeps running (about 1% of one CPU core).",
                     "В трее окно выгружается полностью: работает только маппинг контроллера "
                     "(около 1% одного ядра процессора)."),
    # about / updates / driver
    "upd_auto": ("Check for updates at startup", "Проверять обновления при запуске"),
    "upd_check": ("Check for updates", "Проверить обновления"),
    "upd_checking": ("Checking for updates…", "Проверяю обновления…"),
    "upd_latest": ("You have the latest version.", "У вас последняя версия."),
    "upd_available": ("Version {} is available.", "Доступна версия {}."),
    "upd_install": ("Update and restart", "Обновить и перезапустить"),
    "upd_downloading": ("Downloading the update… {}%", "Загружаю обновление… {}%"),
    "upd_ready": ("Installing the update, SC Mapper will restart…",
                  "Устанавливаю обновление, SC Mapper перезапустится…"),
    "upd_error": ("Couldn't reach GitHub: {}", "Не удалось связаться с GitHub: {}"),
    "upd_source": ("Running from source: get the new version from GitHub.",
                   "Запуск из исходников: возьмите новую версию на GitHub."),
    "upd_page": ("Release page", "Страница релиза"),
    "upd_github": ("SC Mapper on GitHub", "SC Mapper на GitHub"),
    "upd_tray": ("SC Mapper {} is available. Open Settings to update.",
                 "Доступен SC Mapper {}. Обновить можно в настройках."),
    "changelog": ("What's new", "Что нового"),
    "vigem_card": ("ViGEmBus driver", "Драйвер ViGEmBus"),
    "vigem_note": ("SC Mapper creates the virtual Xbox 360 gamepad through the ViGEmBus driver. "
                   "Install it once; games then see a regular Xbox controller.",
                   "SC Mapper создаёт виртуальный геймпад Xbox 360 через драйвер ViGEmBus. "
                   "Его нужно установить один раз, после этого игры видят обычный геймпад Xbox."),
    "vigem_ok": ("Driver installed.", "Драйвер установлен."),
    "vigem_missing": ("Driver not found.", "Драйвер не найден."),
    "vigem_download": ("Download ViGEmBus", "Скачать ViGEmBus"),
    "vigem_github": ("ViGEmBus on GitHub", "ViGEmBus на GitHub"),
    "vigem_required": ("SC Mapper needs the ViGEmBus driver to create a virtual Xbox gamepad.\n\n"
                       "Open the driver download page?",
                       "Для виртуального геймпада Xbox SC Mapper нужен драйвер ViGEmBus.\n\n"
                       "Открыть страницу загрузки драйвера?"),
}


def _locale(lang):
    if lang not in _extra:
        try:
            with open(os.path.join(LOCALE_DIR, lang + ".json"), encoding="utf-8") as f:
                _extra[lang] = json.load(f)
        except (OSError, ValueError):
            _extra[lang] = {}
    return _extra[lang]


def set_language(lang):
    global _lang
    _lang = lang if lang in CODES else "en"


def text(key, lang=None):
    lang = lang or _lang
    v = T.get(key)
    if v is None:
        return key
    if lang == "ru":
        return v[1]
    if lang != "en":
        s = _locale(lang).get(key)
        if s:
            return s
    return v[0]


def tr(key):
    return text(key)
