import os
import sys
import re
import json
import string
import ctypes
import threading
import customtkinter as ctk
import webbrowser
import subprocess
import urllib.parse
import keyboard
import pystray
from PIL import Image, ImageDraw
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
from rapidfuzz import process, fuzz

ctk.set_appearance_mode("dark")

CACHE_FILE = "index_cache.json"
APP_NAME = "CoreDesk v1.3.0" # Впиши сюда любое своё название
def resource_path(relative_path):
    """Находит путь к иконкам и при запуске .py, и внутри собранного .exe"""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


# Строгая темная палитра (Windows 11 Dark / Graphite)
THEME = {
    "bg_main": "#18181b",       # Основной глубокий графитовый фон
    "bg_header": "#202024",     # Чуть более светлая шапка
    "border": "#383842",        # Строгая тонкая серая рамка
    "accent": "#ffffff",        # Белый строгий акцент вместо неона
    "text_muted": "#9ca3af",    # Спокойный серый текст
    "item_active": "#27272f",   # Подсветка выбранного пункта
    "item_hover": "#2e2e38"     # Подсветка при наведении мыши
}

HELP_COMMANDS = [
    ("🚀 Программы (сленг)", "телегу, дс, стим, вскод, эпик, майн, обс, фотошоп, блендер"),
    ("🌐 Категории софта", "браузер, музыка, плеер, видео, офис, редактор, архиватор, терминал"),
    ("📁 Папки и файлы", "папка модов, загрузки, документы, рабочий стол, скриншоты, отчет.docx"),
    ("📦 Установка софта", "установи 7zip, скачай telegram, инсталлируй discord"),
    ("🗑️ Удаление софта", "удали 7zip, снеси discord, деинсталлируй telegram"),
    ("🔍 Поиск в Google", "погугли погода, гугл python, что такое..., как сделать..., где скачать..."),
    ("🔎 Поиск в Яндексе", "яндекс курс доллара, найди в яндексе..., в яндексе..."),
    ("▶️ Поиск на YouTube", "ютуб музыка, youtube обзор, найди видео..., видео про..."),
    ("🔊 Громкость Windows", "громкость 35, звук 80, выключи звук, включи звук, мут"),
    ("⏯️ Управление плеером", "пауза, плей, играй, стоп, следующий трек, дальше, предыдущий трек"),
    ("⏻ Питание ПК", "выключи пк, перезагрузи пк, ребут, сон, спящий режим"),
    ("⏱ Таймер выключения", "выключи пк через 30 мин, отмени выключение, отмена выключения"),
    ("⚙️ Утилиты Windows", "диспетчер задач, настройки, параметры, проводник, калькулятор"),
    ("🗑️ Работа с корзиной", "корзина, очисти корзину"),
    ("🧮 Калькулятор", "256 * 16, (150 + 50) / 4 — Enter скопирует ответ в буфер"),
    ("⌨️ Горячие клавиши", "Alt + Space (вызов), ↑ / ↓ (выбор), Enter (запуск), Esc (скрыть)")
]


PROGRAM_DIRS = [
    r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
    os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs")
]

IGNORE_DIRS = {
    "$recycle.bin", "system volume information", "windows", "program files",
    "program files (x86)", "programdata", "node_modules", ".git", "__pycache__",
    "temp", "cache", "appdata", "perflogs", "recovery", "msocache"
}

STOP_WORDS = {
    "папку", "папка", "папки", "директорию", "каталог",
    "файл", "файлы", "документ", "программу", "приложение", "игру", "утилиту",
    "пожалуйста", "мне", "быстро", "срочно", "ну", "ка", "мой", "мою", "мои"
}
# Используем основы слов (без окончаний), чтобы понимал любые падежи: телега/телегу/телеге
STEM_ALIASES = {
    # Категории
    "браузер": ["yandex", "google chrome", "chrome", "microsoft edge", "firefox", "opera", "brave"],
    "интернет": ["yandex", "google chrome", "chrome", "microsoft edge", "firefox"],
    "музык": ["yandex music", "spotify", "aimp", "vlc", "foobar2000"],
    "плеер": ["vlc", "media player", "potplayer", "mpv", "kmplayer"],
    "видео": ["vlc", "media player", "potplayer", "mpv"],
    "офис": ["word", "excel", "powerpoint", "libreoffice", "wps"],
    "текст": ["word", "notepad++", "notepad", "sublime text"],
    "таблиц": ["excel", "libreoffice calc"],
    "редактор": ["visual studio code", "notepad++", "sublime text", "photoshop"],
    "архиватор": ["7-zip", "winrar", "bandizip"],
    "терминал": ["windows terminal", "cmd", "powershell", "git bash"],
    "консол": ["windows terminal", "cmd", "powershell"],

    # Мессенджеры и соцсети
    "телег": ["telegram"], "телеграм": ["telegram"], "тг": ["telegram"],
    "дискорд": ["discord"], "дс": ["discord"], "диск": ["discord"],
    "ватсап": ["whatsapp"], "вайбер": ["viber"], "скайп": ["skype"], "зум": ["zoom"],

    # Браузеры
    "хром": ["google chrome", "chrome"], "гугл": ["google chrome", "chrome"],
    "яндекс": ["yandex"], "яша": ["yandex"],
    "лис": ["firefox"], "фаерфокс": ["firefox"], "мозил": ["firefox"],
    "опер": ["opera"], "эдж": ["microsoft edge"], "брейв": ["brave"],

    # Игры и лаунчеры
    "стим": ["steam"], "эпик": ["epic games launcher"], "егс": ["epic games launcher"],
    "майн": ["minecraft"], "майнкрафт": ["minecraft"], "тLauncher": ["tlauncher"],
    "кс": ["counter-strike"], "контр": ["counter-strike"],
    "дот": ["dota 2"], "бимк": ["beamng"], "мод": ["mods"],
    "роблокс": ["roblox"], "геншин": ["genshin"], "танк": ["world of tanks", "lesta"],

    # Разработка и графика
    "вскод": ["visual studio code"], "код": ["visual studio code"], "вс": ["visual studio code"],
    "питон": ["python"], "пайчарм": ["pycharm"], "гит": ["git"],
    "блендер": ["blender"], "фотошоп": ["photoshop"], "фш": ["photoshop"],
    "премьер": ["premiere"], "вегас": ["vegas"], "давинчи": ["davinci resolve"],
    "обс": ["obs studio"], "запис": ["obs studio"],

    # Система и папки
    "блокнот": ["notepad"], "калькулятор": ["calc"], "калк": ["calc"],
    "проводник": ["explorer"], "мой компьютер": ["explorer"],
    "диспетчер": ["taskmgr"], "торрент": ["qbittorrent", "utorrent", "transmission"],
    "загрузк": ["downloads"], "скачан": ["downloads"],
    "документ": ["documents"], "рабоч стол": ["desktop"],
    "картинк": ["pictures"], "изображен": ["pictures"], "скриншот": ["screenshots"]
}
TRANSLIT_MAP = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya'
}

def to_translit(text):
    return "".join(TRANSLIT_MAP.get(ch, ch) for ch in text.lower())

def clean_ru_word(word):
    """Отрезает русские окончания у слов длиннее 3 букв (телегу -> телег)"""
    if len(word) > 3 and re.search(r"[а-яё]$", word):
        return re.sub(r"(ами|ями|ого|его|ому|ему|ыми|ими|ах|ях|ом|ем|ой|ей|ий|ый|ая|яя|ое|ее|ые|ие|а|я|у|ю|е|и|ы|о)$", "", word)
    return word

def to_translit(text):
    return "".join(TRANSLIT_MAP.get(ch, ch) for ch in text.lower())


def get_all_drives():
    """Автоматически находит все локальные диски в системе (C:\, D:\, E:\...)"""
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for letter in string.ascii_uppercase:
        if bitmask & 1:
            drive_path = f"{letter}:\\"
            if ctypes.windll.kernel32.GetDriveTypeW(drive_path) == 3:
                drives.append(drive_path)
        bitmask >>= 1
    return drives

def set_system_volume(percent):
    """Ставит общую громкость Windows от 0 до 100"""
    devices = AudioUtilities.GetSpeakers()
    if hasattr(devices, "EndpointVolume"):
        volume = devices.EndpointVolume
    else:
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
    level = max(0.0, min(1.0, percent / 100.0))
    volume.SetMasterVolumeLevelScalar(level, None)


def send_media_key(vk_code):
    """Эмулирует нажатие мультимедийных клавиш Windows (Play/Pause, Next, Mute)"""
    ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk_code, 0, 2, 0)


def check_system_command(raw_query):
    """Проверяет, является ли запрос системной командой. Возвращает список (название, действие, 100)"""
    q = raw_query.strip()
    q_low = q.lower()
    commands = []

    # 1. Быстрый калькулятор (если ввели только цифры и знаки +-*/)
    if re.fullmatch(r"[0-9\s\+\-\*\/\(\)\.,]+", q) and any(op in q for op in "+-*/"):
        try:
            ans = eval(q.replace(",", "."))
            if isinstance(ans, float) and ans.is_integer():
                ans = int(ans)
            commands.append((f"= {ans}  (нажми Enter, чтобы скопировать)", f"CMD:COPY:{ans}", 100))
        except Exception:
            pass

    
    # 2. Поиск в Google, Яндекс и YouTube
    s = chr(47)
    google_triggers = (
        "найди в интернете ", "найти в интернете ", "найди в инете ", "ищи в интернете ",
        "поищи в интернете ", "поиск в интернете ", "в интернете ", "в сети ", "найди в сети ",
        "погугли ", "гугл ", "загугли ", "прогугли ", "в гугле ", "вбей в гугл ",
        "поищи ", "поиск ", "что такое ", "кто такой ", "как сделать ", "где скачать "
    )

    yandex_triggers = ("яндекс ", "найди в яндексе ", "в яндексе ")
    yt_triggers = ("ютуб ", "youtube ", "найди видео ", "видео про ", "на ютубе ", "в ютубе ")

    if q_low.startswith(google_triggers):
        if q_low.startswith(("что такое ", "кто такой ", "как сделать ")):
            search_text = q
        else:
            pattern = "^(" + "|".join(re.escape(t.strip()) for t in google_triggers) + r")\s+"
            search_text = re.sub(pattern, "", q, flags=re.IGNORECASE)
        url = f"https:{s}{s}google.com{s}search?q=" + urllib.parse.quote(search_text)
        commands.append((f"🌐 Google: {search_text}", f"CMD:URL:{url}", 100))

    elif q_low.startswith(yandex_triggers):
        pattern = "^(" + "|".join(re.escape(t.strip()) for t in yandex_triggers) + r")\s+"
        search_text = re.sub(pattern, "", q, flags=re.IGNORECASE)
        url = f"https:{s}{s}ya.ru{s}search{s}?text=" + urllib.parse.quote(search_text)
        commands.append((f"🔍 Яндекс: {search_text}", f"CMD:URL:{url}", 100))

    elif q_low.startswith(yt_triggers):
        pattern = "^(" + "|".join(re.escape(t.strip()) for t in yt_triggers) + r")\s+"
        search_text = re.sub(pattern, "", q, flags=re.IGNORECASE)
        url = f"https:{s}{s}youtube.com{s}results?search_query=" + urllib.parse.quote(search_text)
        commands.append((f"▶️ YouTube: {search_text}", f"CMD:URL:{url}", 100))


    # 3. Таймер и управление питанием ПК
    timer_match = re.search(r"выключи\s+(?:пк|комп|компьютер)\s+через\s+(\d+)", q_low)
    if timer_match:
        mins = int(timer_match.group(1))
        commands.append((f"⏱ Выключить ПК через {mins} мин.", f"CMD:SYS:shutdown /s /t {mins * 60}", 100))
    elif q_low in ("выключи пк", "выключи компьютер", "выключение"):
        commands.append(("⏻ Выключить компьютер сейчас", "CMD:SYS:shutdown /s /t 5", 100))
    elif q_low in ("перезагрузи пк", "перезагрузка", "ребут"):
        commands.append(("🔄 Перезагрузить компьютер", "CMD:SYS:shutdown /r /t 5", 100))
    elif q_low in ("отмени выключение", "отмена выключения"):
        commands.append(("❌ Отменить таймер выключения", "CMD:SYS:shutdown /a", 100))
    elif q_low in ("сон", "спящий режим"):
        commands.append(("💤 Перевести ПК в спящий режим", "CMD:SYS:rundll32.exe powrprof.dll,SetSuspendState 0,1,0", 100))

    # 4. Системные инструменты Windows
    elif "диспетчер задач" in q_low:
        commands.append(("📊 Открыть Диспетчер задач", "CMD:SYS:taskmgr", 100))
    elif q_low in ("настройки", "параметры"):
        commands.append(("⚙️ Открыть Параметры Windows", "CMD:URL:ms-settings:", 100))
    elif q_low == "корзина":
        commands.append(("🗑️ Открыть Корзину", "CMD:URL:shell:RecycleBinFolder", 100))
    elif q_low == "очисти корзину":
        commands.append(("🔥 Очистить Корзину", "CMD:PS:Clear-RecycleBin -Force", 100))
            # 5. Управление громкостью и музыкой
    vol_match = re.search(r"^(?:громкость|звук)\s+(\d+)", q_low)
    if vol_match:
        vol = max(0, min(100, int(vol_match.group(1))))
        commands.append((f"🔊 Установить громкость на {vol}%", f"CMD:VOL:{vol}", 100))
    elif q_low in ("выключи звук", "без звука", "мут", "mute", "включи звук"):
        commands.append(("🔇 Включить / выключить звук (Mute)", "CMD:MEDIA:173", 100))
    elif q_low in ("пауза", "плей", "играй", "стоп", "продолжи"):
        commands.append(("⏯️ Пауза / Воспроизведение", "CMD:MEDIA:179", 100))
    elif q_low in ("следующий трек", "дальше", "следующая песня", "скип"):
        commands.append(("⏭️ Следующий трек", "CMD:MEDIA:176", 100))
    elif q_low in ("предыдущий трек", "назад", "предыдущая песня"):
        commands.append(("⏮️ Предыдущий трек", "CMD:MEDIA:177", 100))

    # 6. Установка и удаление программ через winget
    install_triggers = ("установи ", "установить ", "инсталлируй ", "скачай программу ", "скачай ")
    uninstall_triggers = ("удали ", "удалить ", "деинсталлируй ", "снеси ")

    if q_low.startswith(install_triggers):
        pattern = "^(" + "|".join(re.escape(t.strip()) for t in install_triggers) + r")\s+"
        app_raw = re.sub(pattern, "", q, flags=re.IGNORECASE).strip()
        if app_raw:
            # Переводим русский сленг ("телегу" -> "telegram") через наш словарь
            stemmed = clean_ru_word(app_raw.lower())
            val = STEM_ALIASES.get(stemmed, app_raw)
            app_name = val[0] if isinstance(val, list) else val
            commands.append((f"📦 Установить программу: {app_name}", f"CMD:INSTALL:{app_name}", 100))

    elif q_low.startswith(uninstall_triggers):
        pattern = "^(" + "|".join(re.escape(t.strip()) for t in uninstall_triggers) + r")\s+"
        app_raw = re.sub(pattern, "", q, flags=re.IGNORECASE).strip()
        if app_raw:
            stemmed = clean_ru_word(app_raw.lower())
            val = STEM_ALIASES.get(stemmed, app_raw)
            app_name = val[0] if isinstance(val, list) else val
            commands.append((f"🗑️ Удалить программу: {app_name}", f"CMD:UNINSTALL:{app_name}", 100))

    return commands

def create_tray_icon():
    """Рисует строгую минималистичную иконку для системного трея"""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 4, 60, 60), radius=14, fill="#18181b", outline="#d4d4d8", width=4)
    draw.ellipse((25, 25, 39, 39), fill="#ffffff")
    return img


class AssistantGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.programs = []
        self.items = []
        self.current_results = []
        self.selected_index = 0
        self.result_buttons = []
        self._drag_x = 0
        self._drag_y = 0
        self.current_height = 92
        self.target_height = 92
        self.resize_job = None
        self.fade_job = None


        self.title(APP_NAME)
        try:
            self.iconbitmap(resource_path("app_icon.ico"))
        except Exception:
            pass

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.96)
        self.configure(fg_color="#000001")
        self.attributes("-transparentcolor", "#000001")


        width = 650
        height = 92
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w // 2) - (width // 2)
        y = int(screen_h * 0.25)
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.main_frame = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            border_color=THEME["border"],
            fg_color=THEME["bg_main"],
            bg_color="#000001"
        )

        self.main_frame.pack(fill="both", expand=True)

        # Строгая шапка для перетаскивания окна
        self.header_bar = ctk.CTkFrame(self.main_frame, height=28, fg_color=THEME["bg_header"], corner_radius=6)
        self.header_bar.pack(fill="x", padx=6, pady=(6, 0))
        self.header_bar.pack_propagate(False)

        self.title_label = ctk.CTkLabel(
            self.header_bar,
            text=f"  {APP_NAME.upper()}",
            font=("Segoe UI", 11, "bold"),
            text_color=THEME["text_muted"]
        )
        self.title_label.pack(side="left")

        self.close_btn = ctk.CTkButton(
            self.header_bar,
            text="✕",
            width=26,
            height=22,
            corner_radius=6,
            font=("Segoe UI", 12, "bold"),
            fg_color="transparent",
            hover_color="#e11d48",
            text_color=THEME["text_muted"],
            command=self.hide_window
        )
        self.close_btn.pack(side="right", padx=3)

        self.refresh_btn = ctk.CTkButton(
            self.header_bar,
            text="↻",
            width=26,
            height=22,
            corner_radius=6,
            font=("Segoe UI", 13, "bold"),
            fg_color="transparent",
            hover_color=THEME["item_hover"],
            text_color=THEME["text_muted"],
            command=self.force_reindex
        )
        self.refresh_btn.pack(side="right", padx=2)
        self.help_btn = ctk.CTkButton(
         self.header_bar,
         text="?",
         width=26,
         height=22,
         corner_radius=6,
         font=("Segoe UI", 12, "bold"),
         fg_color="transparent",
         hover_color=THEME["item_hover"],
         text_color=THEME["text_muted"],
         command=self.show_help
     )
        self.help_btn.pack(side="right", padx=2)


        # Поле ввода
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self.on_text_change)

        self.entry = ctk.CTkEntry(
            self.main_frame,
            textvariable=self.search_var,
            placeholder_text="Загружаю базу...",
            font=("Segoe UI", 17),
            height=42,
            border_width=0,
            fg_color="transparent",
            text_color="#ffffff"
        )
        self.entry.pack(fill="x", padx=14, pady=(4, 4))
        self.entry.bind("<Return>", self.on_enter)
        self.entry.bind("<Escape>", lambda e: self.hide_window())
        self.entry.bind("<Up>", self.move_selection_up)
        self.entry.bind("<Down>", self.move_selection_down)


        self.results_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.results_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        # Перетаскивание за шапку, заголовок и рамку
        for widget in (self.main_frame, self.header_bar, self.title_label):
            widget.bind("<Button-1>", self.start_drag)
            widget.bind("<B1-Motion>", self.do_drag)

        threading.Thread(target=self.load_or_index, daemon=True).start()
        self.after(100, self.entry.focus_force)
        self.setup_tray_and_hotkey()


    def start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def do_drag(self, event):
        x = self.winfo_x() + (event.x - self._drag_x)
        y = self.winfo_y() + (event.y - self._drag_y)
        self.geometry(f"+{x}+{y}")
    def setup_tray_and_hotkey(self):
        # Регистрируем глобальную горячую клавишу Alt + Space
        keyboard.add_hotkey("alt+space", lambda: self.after(0, self.toggle_window))

        # Создаем меню в системном трее
        menu = pystray.Menu(
            pystray.MenuItem("Открыть (Alt + Space)", lambda: self.after(0, self.show_window), default=True),
            pystray.MenuItem("Обновить базу дисков", lambda: self.after(0, self.force_reindex)),
            pystray.MenuItem("Выход", self.quit_app)
        )
        try:
            tray_img = Image.open(resource_path("tray_icon.png"))
        except Exception:
            tray_img = create_tray_icon()
        self.tray_icon = pystray.Icon(APP_NAME, tray_img, APP_NAME, menu)


        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def toggle_window(self):
        if self.state() == "withdrawn":
            self.show_window()
        else:
            self.hide_window()

    def show_window(self):
        if self.fade_job:
            self.after_cancel(self.fade_job)
            self.fade_job = None
        self.search_var.set("")
        self.current_height = 92
        self.target_height = 92
        self.geometry(f"650x92+{self.winfo_x()}+{self.winfo_y()}")
        self.attributes("-alpha", 0.0)
        self.deiconify()
        self.attributes("-topmost", True)
        self.lift()
        self._animate_fade(0.0, 0.96, on_done=lambda: self.entry.focus_force())

    def hide_window(self):
        if self.fade_job:
            self.after_cancel(self.fade_job)
            self.fade_job = None
        current_alpha = float(self.attributes("-alpha"))
        self._animate_fade(current_alpha, 0.0, on_done=self.withdraw)

    def _animate_fade(self, current, target, on_done=None):
        diff = target - current
        if abs(diff) <= 0.05:
            self.attributes("-alpha", target)
            self.fade_job = None
            if on_done:
                on_done()
            return
        next_alpha = current + (0.14 if diff > 0 else -0.14)
        next_alpha = max(0.0, min(0.96, next_alpha))
        self.attributes("-alpha", next_alpha)
        self.fade_job = self.after(12, lambda: self._animate_fade(next_alpha, target, on_done))


    def quit_app(self, icon=None, item=None):
        keyboard.unhook_all()
        if hasattr(self, "tray_icon"):
            self.tray_icon.stop()
        self.after(0, self.destroy)


    def load_or_index(self):
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.programs = data.get("programs", [])
                    self.items = data.get("items", [])
                self.after(0, self.on_index_done)
                return
            except Exception:
                pass
        self.index_system()

    def force_reindex(self):
        self.entry.configure(placeholder_text="Пересканирую все диски...")
        threading.Thread(target=self.index_system, daemon=True).start()

    def index_system(self):
        self.after(0, lambda: self.entry.configure(placeholder_text="Сканирую все диски..."))
        progs = []
        itms = []

        for directory in PROGRAM_DIRS:
            if not os.path.exists(directory):
                continue
            for root, _, filenames in os.walk(directory):
                for filename in filenames:
                    if filename.endswith(".lnk"):
                        progs.append([filename[:-4].lower(), os.path.join(root, filename)])

        appdata_targets = [
            (os.path.expandvars(r"%APPDATA%"), 3),
            (os.path.expandvars(r"%LOCALAPPDATA%"), 2),
        ]
        for base_dir, max_depth in appdata_targets:
            if os.path.exists(base_dir):
                self._scan_dir(base_dir, max_depth, itms)

        for drive in get_all_drives():
            self._scan_dir(drive, 4, itms)

        self.programs = progs
        self.items = itms

        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump({"programs": progs, "items": itms}, f, ensure_ascii=False)
        except Exception:
            pass

        self.after(0, self.on_index_done)

    def _scan_dir(self, base_dir, max_depth, target_list):
        base_depth = base_dir.rstrip(os.sep).count(os.sep)
        for root, dirs, filenames in os.walk(base_dir, onerror=lambda e: None):
            dirs[:] = [d for d in dirs if d.lower() not in IGNORE_DIRS and not d.startswith(".")]
            
            if root.count(os.sep) - base_depth >= max_depth:
                dirs[:] = []
                continue

            for d in dirs:
                target_list.append([d.lower(), os.path.join(root, d)])
            for f in filenames:
                target_list.append([f.lower(), os.path.join(root, f)])

    def on_index_done(self):
        total = len(self.programs) + len(self.items)
        self.entry.configure(placeholder_text=f"Поиск по всем дискам ({total} объектов)...")
        if self.search_var.get().strip():
            self.on_text_change()

    def search(self, raw_query):
        raw_lower = raw_query.lower().strip()
                # Сначала проверяем системные команды и калькулятор
        sys_cmds = check_system_command(raw_query)
        if sys_cmds:
            return sys_cmds

        clean_cmd = re.sub(r"^(открой|запусти|найди|покажи|включи)\s+", "", raw_lower)
        words = clean_cmd.split()
        
        # Определяем, что именно ищем
        search_type = "all"
        if any(w in words for w in ["папку", "папка", "папки", "файл", "файлы"]):
            search_type = "file"
        elif any(w in words for w in ["программу", "приложение", "игру"]):
            search_type = "program"

        filtered = [w for w in words if w not in STOP_WORDS]
        base_query = " ".join(filtered).strip()
        if not base_query:
            return []

        queries = [base_query]
        stemmed_words = [clean_ru_word(w) for w in filtered]
        stemmed_phrase = " ".join(stemmed_words)
        
        # Если фраза есть в словаре синонимов (например, "браузер")
        if stemmed_phrase in STEM_ALIASES:
            queries.extend(STEM_ALIASES[stemmed_phrase])
            # Если нашли в словаре программ, сужаем поиск до программ (кроме папок вроде "загрузки")
            if stemmed_phrase not in ["мод", "загрузк", "документ", "рабоч стол"] and search_type == "all":
                search_type = "program"
        else:
            replaced_list = []
            for sw, orig in zip(stemmed_words, filtered):
                val = STEM_ALIASES.get(sw, orig)
                replaced_list.append(val[0] if isinstance(val, list) else val)
            replaced = " ".join(replaced_list)
            queries.append(replaced)
            if re.search(r"[а-яё]", replaced):
                queries.append(to_translit(replaced))

        queries = list(dict.fromkeys(queries))

        # Всегда ставим программы в первый приоритет, если не просили найти файл/папку
        if search_type == "program":
            pools = [self.programs]
        elif search_type == "file":
            pools = [self.items]
        else:
            pools = [self.programs, self.items]

        results = []
        seen = set()

        for pool in pools:
            if not pool:
                continue
            for q in queries:
                for name, path in pool:
                    if name == q and path not in seen:
                        results.append((name, path, 100))
                        seen.add(path)

                if len(results) < 6:
                    starts = [(name, path) for name, path in pool if name.startswith(q) and path not in seen]
                    starts.sort(key=lambda x: len(x[0]))
                    for name, path in starts[:6 - len(results)]:
                        results.append((name, path, 95))
                        seen.add(path)

                if len(results) < 6 and len(q) >= 3:
                    names_only = [item[0] for item in pool]
                    matches = process.extract(q, names_only, scorer=fuzz.WRatio, limit=5)
                    for _, score, idx in matches:
                        path = pool[idx][1]
                        if score >= 80 and path not in seen:
                            results.append((pool[idx][0], path, score))
                            seen.add(path)

            # Если в пуле программ уже нашлись результаты — не засоряем выдачу файлами
            if pool == self.programs and results:
                break

        return results[:6]

    def on_text_change(self, *args):
        query = self.search_var.get().strip()
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        self.selected_index = 0
        self.result_buttons = []

        if not query:
            self.current_results = []
            self.resize_window(0)
            return

        self.current_results = self.search(query)
        self.resize_window(len(self.current_results))

        for idx, (name, path, score) in enumerate(self.current_results):
            short_path = path if len(path) < 70 else "..." + path[-67:]
            btn_text = f"  {name}   |   {short_path}"
            
            btn = ctk.CTkButton(
                self.results_frame,
                text=btn_text,
                anchor="w",
                font=("Consolas", 13),
                height=36,
                fg_color=THEME["item_active"] if idx == 0 else "transparent",
                hover_color=THEME["item_hover"],
                text_color=THEME["accent"] if idx == 0 else "#d4d4d8",
                command=lambda p=path: self.open_target(p)
            )
            btn.pack(fill="x", pady=2)
            self.result_buttons.append(btn)

    def move_selection_up(self, event):
        if self.current_results:
            self.selected_index = (self.selected_index - 1) % len(self.current_results)
            self.update_selection_highlight()
        return "break"

    def move_selection_down(self, event):
        if self.current_results:
            self.selected_index = (self.selected_index + 1) % len(self.current_results)
            self.update_selection_highlight()
        return "break"

    def update_selection_highlight(self):
        for idx, btn in enumerate(self.result_buttons):
            if idx == self.selected_index:
                btn.configure(fg_color=THEME["item_active"], text_color=THEME["accent"])
            else:
                btn.configure(fg_color="transparent", text_color="#d4d4d8")

    def show_help(self):
        """Показывает полный прокручиваемый справочник всех доступных команд"""
        self.search_var.set("")
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        self.current_results = []
        self.result_buttons = []
        self.resize_window(8)

        scroll_box = ctk.CTkScrollableFrame(
            self.results_frame,
            fg_color="transparent",
            height=320,
            scrollbar_button_color=THEME["border"],
            scrollbar_button_hover_color=THEME["text_muted"]
        )
        scroll_box.pack(fill="both", expand=True)

        for title, desc in HELP_COMMANDS:
            btn = ctk.CTkButton(
                scroll_box,
                text=f"  {title}  |  {desc}",
                anchor="w",
                font=("Segoe UI", 12),
                height=36,
                fg_color="transparent",
                hover_color=THEME["item_hover"],
                text_color="#d4d4d8",
                command=lambda sample=desc.split(",")[0].strip(): self.search_var.set(sample)
            )
            btn.pack(fill="x", pady=2)

    def resize_window(self, count):
        base_height = 92
        self.target_height = base_height + (count * 42) + (8 if count > 0 else 0)
        if self.resize_job is None:
            self._animate_resize()

    def _animate_resize(self):
        diff = self.target_height - self.current_height
        if abs(diff) <= 1:
            self.current_height = self.target_height
            self.geometry(f"650x{int(self.current_height)}+{self.winfo_x()}+{self.winfo_y()}")
            self.resize_job = None
            return

        # Плавное замедление в конце (Ease-Out)
        step = diff * 0.35
        if abs(step) < 1:
            step = 1 if diff > 0 else -1
        self.current_height += step
        self.geometry(f"650x{int(self.current_height)}+{self.winfo_x()}+{self.winfo_y()}")
        self.resize_job = self.after(12, self._animate_resize)


    def on_enter(self, event):
        if self.current_results and 0 <= self.selected_index < len(self.current_results):
            self.open_target(self.current_results[self.selected_index][1])

    def open_target(self, path):
        if path.startswith("CMD:URL:"):
            webbrowser.open(path[8:])
        elif path.startswith("CMD:SYS:"):
            subprocess.Popen(path[8:], shell=True)
        elif path.startswith("CMD:PS:"):
            subprocess.Popen(["powershell", "-Command", path[7:]], creationflags=subprocess.CREATE_NO_WINDOW)
        elif path.startswith("CMD:COPY:"):
            self.clipboard_clear()
            self.clipboard_append(path[9:])
            self.update()
        elif path.startswith("CMD:VOL:"):
            set_system_volume(int(path[8:]))
        elif path.startswith("CMD:MEDIA:"):
            send_media_key(int(path[10:]))
        elif path.startswith("CMD:INSTALL:"):
            pkg = path[12:]
            subprocess.Popen(
                ["cmd", "/k", "winget", "install", "-q", pkg, "--accept-package-agreements", "--accept-source-agreements"],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            self.after(15000, self.force_reindex)
        elif path.startswith("CMD:UNINSTALL:"):
            pkg = path[14:]
            subprocess.Popen(
                ["cmd", "/k", "winget", "uninstall", "-q", pkg],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            self.after(10000, self.force_reindex)
        else:
            os.startfile(path)
        self.hide_window()

if __name__ == "__main__":
    app = AssistantGUI()
    app.mainloop()
