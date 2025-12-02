
import sys
import os
import numpy as np
import soundcard as sc
import time
import platform
import json # For saving/loading preset dictionary robustly
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(module)s:%(lineno)d: %(message)s",
    handlers=[
        logging.FileHandler("visualizer.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Используем PySide6 для Qt
try:
    from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QMessageBox,
                                   QDialog, QVBoxLayout, QHBoxLayout, QCheckBox,
                                   QComboBox, QPushButton, QColorDialog, QLabel,
                                   QDialogButtonBox, QSizePolicy, QSpacerItem,
                                   QFormLayout, QStyle, QSystemTrayIcon, QGroupBox,
                                   QGridLayout, QSlider, QFileDialog, QSpinBox,
                                   QLineEdit, QTabWidget) # Добавлены QSlider, QFileDialog, QSpinBox, QLineEdit, QTabWidget
    from PySide6.QtGui import (QPainter, QColor, QBrush, QPen, QAction,
                               QLinearGradient, QPainterPath, QIcon, QFont,
                               QPalette, QPixmap, QCursor, QRadialGradient)
    from PySide6.QtCore import (Qt, QThread, Signal, Slot, QPoint, QSize, QTimer,
                                QRectF, QSettings, QByteArray, QEvent, QTranslator, QLocale, QPointF)
except ImportError:
    # Эта ошибка должна быть обработана до GUI, если возможно
    print("Ошибка: библиотека PySide6 не найдена.")
    print("Пожалуйста, установите ее: pip install PySide6")
    # В реальном приложении, если оно уже запущено, можно показать QMessageBox
    # но при сборке это сообщение не будет видно, если использовать --windowed
    # Поэтому лучше просто завершить работу.
    sys.exit(1)

# --- Вспомогательная функция для пути к ресурсам ---

def resource_path(relative_path):
    """ Возвращает абсолютный путь к ресурсу, работает и для dev, и для PyInstaller """
    try:
        # PyInstaller создает временную папку и сохраняет путь в sys._MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        # Если запускается не из PyInstaller (режим разработки),
        # base_path - это папка, где находится скрипт
        base_path = os.path.abspath(".")
    except Exception as e:
         # Обработка других возможных ошибок, хотя AttributeError - основная
         print(f"Неожиданная ошибка при определении базового пути: {e}")
         base_path = os.path.abspath(".") # Возврат к поведению по умолчанию

    return os.path.join(base_path, relative_path)
# >>> КОНЕЦ ИЗМЕНЕНИЙ ДЛЯ ШАГА 3 <<<

# --- Переводы ---
TRANSLATIONS = {
    "ru": {
        # VisualizerWindow
        "Audio Visualizer": "Аудио Визуализатор",
        "Initializing...": "Инициализация...",
        "Error": "Ошибка",
        "Device": "Устройство",
        "Right-click/Tray for menu.": "ПКМ/Трей для меню.",
        "Visualizer": "Визуализатор",
        "Critical: Audio thread stopped unexpectedly.": "Критично: Аудио поток неожиданно остановился.",
        "Hide": "Скрыть",
        "Show": "Показать",
        "Settings": "Настройки",
        "Exit": "Выход",
        # SettingsDialog
        "Visualizer Settings": "Настройки Визуализатора",
        "General": "Общие",
        "Always on Top": "Поверх всех окон",
        "Click-through": "Сквозной режим",
        "Visualization Style:": "Стиль визуализации:",
        "Bars": "Столбцы",
        "Circular": "Круговой",
        "Line Spectrum": "Линейный спектр",
        "Bar Opacity:": "Непрозрачность:",
        "Width:": "Ширина:",
        "Height:": "Высота:",
        "Language:": "Язык:",
        " (Requires restart)": " (Нужен перезапуск)",
        "Background": "Фон",
        "Enable Background": "Включить фон",
        "Select Image...": "Выбрать файл...",
        "Clear": "Очистить",
        "No image selected": "Изображение не выбрано",
        "Images": "Изображения",
        "Select Background Image": "Выберите фоновое изображение",
        "Selected file does not exist.": "Выбранный файл не существует.",
        "Color Scheme": "Цветовая схема",
        "Preset:": "Пресет:", # Label for ComboBox, added if missing
        "Preset Name:": "Имя пресета:",
        "Save Preset": "Сохранить",
        "Delete Preset": "Удалить",
        "New Preset": "Новый",
        "Base": "База",
        "Middle": "Середина",
        "Peak": "Пик",
        "Error Color": "Цвет ошибки",
        "Background Color": "Цвет фона",
        "Select...": "Выбрать...",
        "Color": "Цвет",
        "Transparent": "Прозрачный",
        "Select Color": "Выберите цвет",
        "Responsiveness": "Реакция",
        "Sensitivity:": "Чувств-ть:",
        "Compression:": "Компрессия:",
        "Smoothing:": "Сглажив-е:",
        "Confirm Deletion": "Подтвердите удаление",
        "Are you sure you want to delete the preset '{preset_name}'?": "Вы уверены, что хотите удалить пресет '{preset_name}'?",
        "Invalid Preset Name": "Недопустимое имя пресета",
        "Preset name cannot be empty.": "Имя пресета не может быть пустым.",
        "Preset Saved": "Пресет сохранен",
        "Preset '{preset_name}' saved successfully.": "Пресет '{preset_name}' успешно сохранен.",
        "Default": "По умолчанию",
        # Main block errors
        "Audio Initialization Error": "Ошибка инициализации аудио",
        "Failed to initialize 'soundcard' library.\nEnsure audio drivers are installed and devices are available.\n\nError: {e}\n\nApplication will exit.": "Не удалось инициализировать библиотеку 'soundcard'.\nУбедитесь, что аудио драйверы установлены и устройства доступны.\n\nОшибка: {e}\n\nПриложение будет закрыто.",
        "Window Creation Error": "Ошибка создания окна",
        "Failed to create the visualizer window.\n\nError: {e}\n\nApplication will exit.": "Не удалось создать окно визуализатора.\n\nОшибка: {e}\n\nПриложение будет закрыто.",
        "Image Load Error": "Ошибка загрузки изображения",
        "Failed to load or decode the image file:\n{path}\n\nError: {error}": "Не удалось загрузить или декодировать файл изображения:\n{path}\n\nОшибка: {error}",
        "Render Error": "Ошибка отрисовки",
        "Error drawing background image:\n{error}": "Ошибка отрисовки фонового изображения:\n{error}",
        "Settings Error": "Ошибка настроек",
        "Failed to load custom presets: {error}": "Не удалось загрузить пользовательские пресеты: {error}",
        "Failed to save custom presets: {error}": "Не удалось сохранить пользовательские пресеты: {error}",
        # Audio Thread specific (added for completeness, ensure these keys exist in TRANSLATIONS["ru"] if needed)
        "Error: Audio devices not found.": "Ошибка: Аудио устройства не найдены.",
        "Error finding audio devices:": "Ошибка поиска аудио устройств:",
        "Error: Loopback device not found.\nEnable 'Stereo Mix' or equivalent.": "Ошибка: Устройство loopback не найдено.\nВключите 'Стерео микшер' или аналог.",
        "Audio processing error:": "Ошибка обработки аудио:",
        "Recording start error:": "Ошибка начала записи:",
    },
    "en": {} # English remains as keys
}
AVAILABLE_LANGUAGES = {"en": "English", "ru": "Русский"}
DEFAULT_LANGUAGE = "en"

# --- Конфигурация по умолчанию ---
DEFAULT_WINDOW_WIDTH = 320
DEFAULT_WINDOW_HEIGHT = 80
SAMPLE_RATE = 44100
BLOCK_SIZE = 2048 # ~46ms

# --- Визуальный стиль и поведение по умолчанию ---
DEFAULT_NUM_BARS = 25
DEFAULT_BAR_SPACING = 1
DEFAULT_BAR_CORNER_RADIUS = 2
DEFAULT_MIN_BAR_HEIGHT = 0
DEFAULT_MAX_BAR_HEIGHT_FACTOR = 1.0
DEFAULT_ALWAYS_ON_TOP = True
DEFAULT_ENABLE_BACKGROUND = False
DEFAULT_BACKGROUND_IMAGE_PATH = ""
DEFAULT_BAR_OPACITY = 1.0
DEFAULT_CLICK_THROUGH = False
DEFAULT_VISUALIZATION_STYLE = 0 # 0: Bars, 1: Circular, 2: Line Spectrum

# --- Анализ частот и отзывчивость по умолчанию ---
DEFAULT_MIN_FREQUENCY = 40
DEFAULT_MAX_FREQUENCY = 18000
DEFAULT_FREQUENCY_SENSITIVITY = 0.12
DEFAULT_MAGNITUDE_EXPONENT = 0.60
DEFAULT_SMOOTHING_FACTOR = 0.35

# --- Цвета по умолчанию (используются при создании первого пресета или если нет сохраненных) ---
TRANSPARENT_COLOR = QColor(0, 0, 0, 0)
DEFAULT_COLOR_ZERO = QColor(50, 50, 60, 90)
DEFAULT_COLOR_MID = QColor(160, 160, 175, 200)
DEFAULT_COLOR_PEAK = QColor(255, 255, 255, 240)
DEFAULT_COLOR_ERROR = QColor(200, 60, 60, 200)
DEFAULT_COLOR_BG = TRANSPARENT_COLOR

# --- Системные ---
ERROR_CHECK_INTERVAL_MS = 5000
ORGANIZATION_NAME = "MyVisualizerApp"
APPLICATION_NAME = "AudioGlowVisualizer"
SETTINGS_VERSION = "1.3" # Версия настроек (обновлена из-за пресетов)
CUSTOM_PRESETS_KEY = "customColorPresets" # Ключ для сохранения пресетов в QSettings
ACTIVE_PRESET_NAME_KEY = "activePresetName" # Ключ для сохранения имени активного пресета

# --- Стиль Диалога Настроек ---
SETTINGS_DIALOG_STYLE = """
QDialog {
    background-color: #383838; color: #E0E0E0; border-radius: 5px;
}
QGroupBox {
    color: #E0E0E0; font-weight: bold; border: 1px solid #555;
    border-radius: 4px; margin-top: 10px; padding: 15px 5px 5px 5px; /* Увеличено верхнее поле */
}
QGroupBox::title {
    subcontrol-origin: margin; subcontrol-position: top left;
    padding: 0 3px; margin-left: 5px; color: #B0B0B0;
}
QLabel { color: #E0E0E0; }
QLineEdit { /* Стиль для QLineEdit */
    color: #E0E0E0; background-color: #444; border: 1px solid #555;
    border-radius: 3px; padding: 3px 5px;
}
QCheckBox { color: #E0E0E0; }
QCheckBox::indicator {
    width: 13px; height: 13px; border: 1px solid #777;
    border-radius: 3px; background-color: #444;
}
QCheckBox::indicator:checked { background-color: #4CAF50; border-color: #3C8C40; }
QComboBox, QSpinBox {
    color: #E0E0E0; background-color: #444; border: 1px solid #555;
    border-radius: 3px; padding: 3px 5px;
}
QComboBox::drop-down { border: none; subcontrol-origin: padding; subcontrol-position: top right; width: 15px; }
QComboBox::down-arrow { image: url(noexist.png); width: 10px; height: 10px; }
QComboBox QAbstractItemView {
    background-color: #444; color: #E0E0E0;
    selection-background-color: #5A9B5E; border: 1px solid #555; padding: 2px;
}
QSpinBox::up-button, QSpinBox::down-button { width: 16px; border: none; background-color: #555;}
QSpinBox::up-arrow { image: url(noexist_up.png); width: 8px; height: 8px; }
QSpinBox::down-arrow { image: url(noexist_down.png); width: 8px; height: 8px; }
QPushButton {
    background-color: #555; color: #E0E0E0; border: 1px solid #666;
    padding: 5px 10px; border-radius: 3px; min-width: 70px;
}
QPushButton:hover { background-color: #666; border-color: #777; }
QPushButton:pressed { background-color: #4A4A4A; }
QPushButton:disabled { background-color: #484848; color: #777; border-color: #555; }
QPushButton#PresetSaveButton, QPushButton#PresetDeleteButton, QPushButton#PresetNewButton { /* Specific styles if needed */
    min-width: 50px; /* Make preset buttons smaller */
    padding: 4px 8px;
}
QLabel#ColorPreviewLabel {
    border: 1px solid #666; border-radius: 3px;
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #555, stop:1 #333);
}
QSlider::groove:horizontal {
    border: 1px solid #444; background: #555; height: 4px; border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #4CAF50; border: 1px solid #3C8C40; width: 14px; height: 14px;
    margin: -5px 0; border-radius: 7px;
}
QSlider::sub-page:horizontal { background: #6Db070; border-radius: 2px;}
QSlider::add-page:horizontal { background: #555; border-radius: 2px;}
QLabel#ValueLabel { color: #B0B0B0; }
QLabel#RestartLabel { color: #FFAAAA; font-style: italic; }
"""

# --- Глобальные переменные ---
g_translator = None
g_app = None
g_current_lang = DEFAULT_LANGUAGE

# --- Функция перевода ---
def translate(context, source_text):
    """Пользовательская функция перевода, использующая словарь TRANSLATIONS."""
    global g_current_lang
    # Сначала пытаемся перевести ключ в формате "Context.SourceText"
    full_key = f"{context}.{source_text}"
    if g_current_lang != DEFAULT_LANGUAGE and g_current_lang in TRANSLATIONS:
        lang_dict = TRANSLATIONS[g_current_lang]
        translation = lang_dict.get(full_key)
        if translation: return translation
        # Если полный ключ не найден, ищем только source_text (для обратной совместимости)
        translation = lang_dict.get(source_text)
        if translation: return translation
    # Если язык дефолтный или перевод не найден, возвращаем оригинал
    return source_text

# --- Функция загрузки перевода ---
def load_translator(lang_code):
    global g_translator, g_app, g_current_lang
    if g_app is None:
        print("Ошибка: QApplication не инициализировано для load_translator")
        return False

    if g_translator:
        g_app.removeTranslator(g_translator)
        g_translator = None

    g_current_lang = lang_code

    if lang_code != DEFAULT_LANGUAGE and lang_code in TRANSLATIONS:
        print(f"Установка языка: {lang_code}. Используем пользовательскую функцию перевода.")
        # Здесь можно было бы использовать QTranslator, если бы были .qm файлы
        # translator = QTranslator()
        # qm_file = resource_path(f"translations_{lang_code}.qm") # Используем resource_path
        # if translator.load(qm_file):
        #     g_app.installTranslator(translator)
        #     g_translator = translator # Store the translator
        #     print(f"Qt переводчик загружен: {qm_file}")
        # else:
        #     print(f"Файл перевода .qm не найден: {qm_file}, используем только ручной перевод.")
        return True
    else:
        print(f"Используется язык по умолчанию ({DEFAULT_LANGUAGE}) или перевод для '{lang_code}' не найден.")
        g_current_lang = DEFAULT_LANGUAGE
        return False


# --- Генерация иконки ---
def create_default_icon():
    # >>> ИЗМЕНЕНИЕ ДЛЯ ШАГА 3: Используем resource_path <<<
    icon_path_png = resource_path("visualizer_icon.png")
    icon = QIcon(icon_path_png)

    if icon.isNull():
        icon_path_ico = resource_path("visualizer_icon.ico")
        icon = QIcon(icon_path_ico)

    if icon.isNull(): # Если ни png, ни ico не найдены
        print("Предупреждение: Файлы иконки 'visualizer_icon.png' и 'visualizer_icon.ico' не найдены. Создается стандартная иконка.")
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        gradient = QLinearGradient(0, 0, 0, 16)
        gradient.setColorAt(0, QColor(100, 150, 255))
        gradient.setColorAt(1, QColor(200, 220, 255))
        painter.setBrush(gradient)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(2, 2, 12, 12)
        painter.end()
        return QIcon(pixmap)
    # >>> КОНЕЦ ИЗМЕНЕНИЯ ДЛЯ ШАГА 3 <<<
    return icon


# --- Интерполяция цвета ---
def lerp_color(color1: QColor, color2: QColor, factor: float) -> QColor:
    factor = max(0.0, min(factor, 1.0))
    # Добавим проверки на None или невалидные цвета
    if not isinstance(color1, QColor) or not color1.isValid(): color1 = QColor(0,0,0,0)
    if not isinstance(color2, QColor) or not color2.isValid(): color2 = QColor(0,0,0,0)
    # Убедимся, что работаем с RGBA
    r1, g1, b1, a1 = color1.getRgbF()
    r2, g2, b2, a2 = color2.getRgbF()
    # Интерполяция
    r = r1 + (r2 - r1) * factor
    g = g1 + (g2 - g1) * factor
    b = b1 + (b2 - b1) * factor
    a = a1 + (a2 - a1) * factor
    # Создаем новый цвет из интерполированных значений float (0.0-1.0)
    result_color = QColor.fromRgbF(r, g, b, a)
    # Опционально: можно вернуть с округлением до int (0-255), если нужно
    # r_int = int(r * 255); g_int = int(g * 255); b_int = int(b * 255); a_int = int(a * 255)
    # return QColor(max(0, min(r_int, 255)), max(0, min(g_int, 255)), max(0, min(b_int, 255)), max(0, min(a_int, 255)))
    return result_color

# --- Поток аудио ---
class AudioThread(QThread):
    volume_updated = Signal(np.ndarray)
    error_occurred = Signal(str)
    device_name_signal = Signal(str)

    def __init__(self, num_bars, min_freq, max_freq, sample_rate, block_size):
        super().__init__()
        self._running = True
        self._loopback_device = None
        self._mic = None
        self._default_speaker = None
        self._last_error = None

        self._sensitivity = DEFAULT_FREQUENCY_SENSITIVITY
        self._exponent = DEFAULT_MAGNITUDE_EXPONENT

        self.num_bars = num_bars
        self.min_freq = max(1, min_freq)
        self.max_freq = min(max_freq, sample_rate // 2)
        self.sample_rate = sample_rate
        self.block_size = block_size

        self._fft_freqs = np.fft.rfftfreq(block_size, 1.0 / sample_rate)

        # Исправлено: Убедимся, что min_freq < max_freq
        if self.min_freq >= self.max_freq:
            print(f"Предупреждение: min_freq ({self.min_freq}) >= max_freq ({self.max_freq}). Устанавливаем max_freq = min_freq * 2.")
            self.max_freq = self.min_freq * 2
        if self.num_bars <= 0: self.num_bars = 1

        # Логарифмическое распределение бинов
        try:
            log_min = np.log10(self.min_freq)
            log_max = np.log10(self.max_freq)
        except ValueError as e:
            print(f"Ошибка логарифмирования частот: min={self.min_freq}, max={self.max_freq}, {e}")
            # Fallback to linear or simple range if log fails
            log_min = self.min_freq
            log_max = self.max_freq

        num_points = max(2, self.num_bars + 1) # Нужно на 1 точку больше, чем бинов
        if log_max > log_min: # Ensure range is valid for linspace/logspace
            try:
                log_points = np.linspace(log_min, log_max, num_points)
                log_boundaries = 10**log_points
            except OverflowError: # Handle potential overflow with large exponents
                 print("Предупреждение: Переполнение при вычислении логарифмических границ. Используется линейное.")
                 log_boundaries = np.linspace(self.min_freq, self.max_freq, num_points)
        else:
             print("Предупреждение: Неверный диапазон частот для логарифмического распределения. Используется линейное.")
             log_boundaries = np.linspace(self.min_freq, self.max_freq, num_points)

        # Коррекция границ, чтобы точно соответствовать min/max
        log_boundaries[0] = self.min_freq
        log_boundaries[-1] = self.max_freq

        self._bin_indices = []
        fft_indices_used = set()
        all_fft_indices = np.arange(len(self._fft_freqs))

        for i in range(self.num_bars):
            low_freq = log_boundaries[i]
            high_freq = log_boundaries[i+1]

            # Находим индексы FFT, попадающие в этот бин
            indices_in_range = all_fft_indices[(self._fft_freqs >= low_freq) & (self._fft_freqs < high_freq)]

            # Отбираем только те индексы, которые еще не использовались
            valid_indices = [idx for idx in indices_in_range if idx not in fft_indices_used]

            # Если не осталось неиспользованных индексов в этом диапазоне:
            if not valid_indices:
                # 1. Попробуем найти ближайший неиспользованный индекс к центру бина
                available_indices_all = np.setdiff1d(all_fft_indices, list(fft_indices_used))
                if available_indices_all.size > 0:
                    center_freq = (low_freq + high_freq) / 2
                    closest_available_idx = available_indices_all[np.argmin(np.abs(self._fft_freqs[available_indices_all] - center_freq))]
                    valid_indices = [closest_available_idx]
                    #print(f"Бин {i} ({low_freq:.0f}-{high_freq:.0f} Гц): Нет уник. индексов. Выбран ближайший доступный: {closest_available_idx} ({self._fft_freqs[closest_available_idx]:.0f} Гц)")
                # 2. Если вообще нет доступных, но были индексы в диапазоне, берем последний из них (он мог быть использован предыдущим бином)
                elif len(indices_in_range) > 0:
                    valid_indices = [indices_in_range[-1]]
                    #print(f"Бин {i} ({low_freq:.0f}-{high_freq:.0f} Гц): Нет уник. индексов и доступных. Взят последний из диапазона: {indices_in_range[-1]}")
                # 3. Крайний случай: берем самый последний индекс FFT
                else:
                    valid_indices = [all_fft_indices[-1]] if all_fft_indices.size > 0 else []
                    #print(f"Бин {i} ({low_freq:.0f}-{high_freq:.0f} Гц): Нет индексов. Взят последний FFT индекс: {valid_indices}")

            self._bin_indices.append(np.array(valid_indices, dtype=int))
            fft_indices_used.update(valid_indices) # Добавляем использованные индексы в набор

        # Проверка на пустые бины (хотя логика выше должна это предотвращать)
        for i, indices in enumerate(self._bin_indices):
            if len(indices) == 0:
                print(f"Критическое предупреждение: Бин {i} остался пустым!")
                # Попытка добавить хотя бы один индекс, например, ближайший к центру
                center_freq = (log_boundaries[i] + log_boundaries[i+1]) / 2
                fallback_idx = np.argmin(np.abs(self._fft_freqs - center_freq))
                self._bin_indices[i] = np.array([fallback_idx], dtype=int)
                print(f" -> Бин {i} получил индекс {fallback_idx} ({self._fft_freqs[fallback_idx]:.0f} Гц).")


        print(f"Аудио: Подготовлено {len(self._bin_indices)} бинов ({self.min_freq:.0f}-{self.max_freq:.0f} Гц). Задействовано уник. FFT индексов: {len(fft_indices_used)} из {len(self._fft_freqs)}")

    def _emit_error(self, message):
        # Отправляем ошибку только если она новая
        if message != self._last_error:
            logger.error(f"AudioThread Error: {message}")
            self.error_occurred.emit(message)
            self._last_error = message
            # Отправляем нулевые значения, чтобы визуализатор "погас"
            self.volume_updated.emit(np.zeros(self.num_bars))

    def _find_loopback_device(self):
        self._last_error = None # Сбрасываем последнюю ошибку перед поиском
        try:
            self._default_speaker = sc.default_speaker()
            if not self._default_speaker:
                 self._emit_error(translate("AudioThread", "Error: Default speaker not found."))
                 return False
            logger.info(f"Аудио: Устройство вывода по умолчанию: {self._default_speaker.name} (ID: {self._default_speaker.id})")

            # 1. Попытка найти loopback по ID устройства вывода
            try:
                # Ищем микрофон (с опцией loopback), чей ID совпадает с ID спикера
                self._loopback_device = sc.get_microphone(self._default_speaker.id, include_loopback=True)
                logger.info(f"Аудио: Устройство loopback найдено по ID спикера: {self._loopback_device.name}")
                self.device_name_signal.emit(self._loopback_device.name)
                return True
            except (sc.SoundcardNotFoundError, TypeError, ValueError, OSError) as e: # Ловим разные ошибки soundcard
                logger.warning(f"Аудио: Loopback по ID спикера не найден ({e}), ищем по имени среди всех микрофонов...")

            # 2. Попытка найти loopback по имени среди всех микрофонов
            mics = sc.all_microphones(include_loopback=True)
            loopback_mics = [m for m in mics if m.isloopback]

            if loopback_mics:
                logger.info(f"Аудио: Найдены loopback микрофоны: {[m.name for m in loopback_mics]}")
                preferred_mic = None
                spk_name_lower = self._default_speaker.name.lower()
                # Ключевые слова для поиска "правильного" loopback
                keywords = ["loopback", "mix", "monitor", "what u hear", "what you hear",
                            "rec. playback", "stereo mix", "стерео микшер", "запись воспроизводимого"]

                # Ищем микрофон, имя которого содержит имя спикера или ключевые слова
                for mic in loopback_mics:
                    mic_name_lower = mic.name.lower()
                    # Простое вхождение имени спикера (может быть неточным)
                    # Более надежно - совпадение по API/компонентам, но sc этого не дает
                    speaker_name_part = spk_name_lower.split('(')[0].strip() # Попробуем взять часть имени до скобок

                    if speaker_name_part in mic_name_lower or any(keyword in mic_name_lower for keyword in keywords):
                        preferred_mic = mic
                        logger.info(f"Аудио: Найден предпочтительный loopback по имени/ключевому слову: {mic.name}")
                        break # Нашли лучший - выходим

                # Если не нашли предпочтительный, берем первый попавшийся loopback
                self._loopback_device = preferred_mic if preferred_mic else loopback_mics[0]
                logger.info(f"Аудио: Выбрано устройство loopback: {self._loopback_device.name}")
                self.device_name_signal.emit(self._loopback_device.name)
                return True
            else:
                logger.warning("Аудио: Явных устройств loopback не найдено среди всех микрофонов.")

        except sc.SoundcardNotFoundError:
            self._emit_error(translate("AudioThread", "Error: Audio devices not found."))
            return False
        except Exception as e:
            # Ловим любые другие неожиданные ошибки при инициализации/поиске
            self._emit_error(f"{translate('AudioThread', 'Error finding audio devices:')} {e}")
            return False

        # Если дошли сюда, значит, loopback не найден ни одним способом
        self._emit_error(translate("AudioThread", "Error: Loopback device not found.\nEnable 'Stereo Mix' or equivalent."))
        return False


    def run(self):
        if not self._find_loopback_device():
            self._running = False # Останавливаем поток, если устройство не найдено
            return # Выходим из run

        bar_heights = np.zeros(self.num_bars, dtype=np.float32)
        window = np.hanning(self.block_size) # Окно Хеннинга для сглаживания краев блока

        logger.info(f"Аудио: Попытка запуска захвата с устройства: '{self._loopback_device.name}'")
        logger.info(f"Аудио: Параметры: SR={self.sample_rate} Гц, Блок={self.block_size}, Каналы=1")

        try:
            # Используем найденное устройство для записи
            with self._loopback_device.recorder(samplerate=self.sample_rate, channels=1, blocksize=self.block_size) as self._mic:
                logger.info("Аудио: Захват успешно начат.")
                self._last_error = None # Сбрасываем ошибку после успешного старта

                while self._running:
                    try:
                        # Читаем данные из аудиопотока
                        data = self._mic.record(numframes=self.block_size)

                        # Проверка на недостаточные данные или None
                        if data is None or data.shape[0] < self.block_size:
                            #logger.warning("Предупреждение: получено недостаточно данных", data.shape if data is not None else "None")
                            # Отправляем нули, если данных нет, чтобы визуализатор затухал
                            self.volume_updated.emit(np.zeros(self.num_bars))
                            time.sleep(0.01) # Небольшая пауза
                            continue

                        # Убедимся, что данные одномерные (если вдруг пришел стерео)
                        if data.ndim > 1: data = np.mean(data, axis=1)
                        # Преобразуем в float32 и применяем оконную функцию
                        processed_data = data.flatten().astype(np.float32) * window

                        # Вычисляем БПФ (Быстрое Преобразование Фурье)
                        fft_mags = np.abs(np.fft.rfft(processed_data))

                        # Обрабатываем каждый бин
                        for i in range(self.num_bars):
                            indices = self._bin_indices[i]
                            if len(indices) > 0:
                                # Используем RMS (Root Mean Square) магнитуд в бине
                                mag = np.sqrt(np.mean(np.square(fft_mags[indices])))
                            else:
                                mag = 1e-9 # Избегаем деления на ноль или логарифма от нуля

                            # Применяем чувствительность и компрессию (экспоненту)
                            # Убедимся, что mag не отрицательный перед возведением в степень
                            scaled_mag = max(0.0, mag * self._sensitivity)
                            height_value = scaled_mag ** self._exponent

                            # Ограничиваем высоту значением 1.0
                            bar_heights[i] = max(0.0, min(height_value, 1.0))

                        # Отправляем вычисленные высоты столбцов
                        self.volume_updated.emit(bar_heights)

                        # Сбрасываем флаг ошибки, если обработка прошла успешно
                        if self._last_error: self._last_error = None

                    except sc.SoundcardRuntimeWarning as w:
                        # Ловим предупреждения времени выполнения (например, переполнение буфера)
                        logger.warning(f"Предупреждение во время записи: {w}")
                        # Продолжаем работу
                    except Exception as loop_error:
                        # Ловим другие ошибки внутри цикла записи
                        current_error_str = str(loop_error)
                        # Отправляем ошибку только если она новая
                        if current_error_str != self._last_error:
                            self._emit_error(f"{translate('AudioThread','Audio processing error:')} {current_error_str}")
                        # Отправляем нули при ошибке
                        self.volume_updated.emit(np.zeros(self.num_bars))
                        time.sleep(0.5) # Пауза перед следующей попыткой

        except Exception as e_rec:
            # Ловим ошибки при СТАРТЕ записи (например, устройство занято)
            self._emit_error(f"{translate('AudioThread','Recording start error:')} {e_rec}")
            self._running = False # Останавливаем поток
        finally:
            # Этот блок выполнится при любом выходе из try (нормальном или по исключению)
            logger.info("Аудио: Поток завершает работу.")
            self._mic = None # Освобождаем ресурс

    # Слоты для изменения параметров "на лету"
    @Slot(float)
    def set_sensitivity(self, value):
        self._sensitivity = max(0.01, value) # Ограничим минимальное значение

    @Slot(float)
    def set_exponent(self, value):
        self._exponent = max(0.1, min(value, 1.0)) # Ограничим диапазон

    def stop(self):
        """Метод для остановки потока извне."""
        logger.info("Аудио: Получен запрос на остановку потока...")
        self._running = False

    def is_running(self):
        """Проверка, должен ли поток еще работать."""
        # Эта функция может быть полезна для внешних проверок
        return self._running

class SettingsTab(QWidget):
    def __init__(self, viz_type, settings_proxy, parent=None):
        super().__init__(parent)
        self.viz_type = viz_type
        self.settings_proxy = settings_proxy

        self.layout = QVBoxLayout(self)
        self.setLayout(self.layout)

        # --- Группа "Фон" ---
        self.background_group = QGroupBox("Background")
        bg_layout = QHBoxLayout()
        self.enable_background_checkbox = QCheckBox("Enable Background")
        self.bg_image_label = QLabel("No image selected")
        self.bg_image_label.setWordWrap(True)
        self.select_bg_image_button = QPushButton("Select Image...")
        self.clear_bg_image_button = QPushButton("Clear")
        
        bg_layout.addWidget(self.enable_background_checkbox)
        bg_layout.addWidget(self.bg_image_label, 1)
        bg_layout.addWidget(self.select_bg_image_button)
        bg_layout.addWidget(self.clear_bg_image_button)
        self.background_group.setLayout(bg_layout)
        self.layout.addWidget(self.background_group)

        # --- Группа "Цветовая схема" ---
        self.color_group = QGroupBox("Color Scheme")
        color_layout = QVBoxLayout()
        self.color_group.setLayout(color_layout)
        self.layout.addWidget(self.color_group)

        # Управление пресетами
        preset_manage_layout = QGridLayout()
        self.preset_select_label = QLabel("Preset:")
        self.preset_combobox = QComboBox()
        self.preset_name_label = QLabel("Preset Name:")
        self.preset_name_edit = QLineEdit()
        self.save_preset_button = QPushButton("Save Preset"); self.save_preset_button.setObjectName("PresetSaveButton")
        self.delete_preset_button = QPushButton("Delete Preset"); self.delete_preset_button.setObjectName("PresetDeleteButton")
        self.new_preset_button = QPushButton("New Preset"); self.new_preset_button.setObjectName("PresetNewButton")

        preset_manage_layout.addWidget(self.preset_select_label, 0, 0)
        preset_manage_layout.addWidget(self.preset_combobox, 0, 1, 1, 4)
        preset_manage_layout.addWidget(self.preset_name_label, 1, 0)
        preset_manage_layout.addWidget(self.preset_name_edit, 1, 1)
        preset_manage_layout.addWidget(self.new_preset_button, 1, 2)
        preset_manage_layout.addWidget(self.save_preset_button, 1, 3)
        preset_manage_layout.addWidget(self.delete_preset_button, 1, 4)
        preset_manage_layout.setColumnStretch(1, 1)

        color_layout.addLayout(preset_manage_layout)
        color_layout.addSpacing(10)

        # Сетка для редактирования цветов
        self.custom_color_grid = QGridLayout()
        self.custom_color_grid.setColumnStretch(2, 1)
        self.color_buttons = {}
        self.color_previews = {}
        self.color_labels = {}
        
        COLOR_KEYS = ["zero", "mid", "peak", "error", "bg"]

        row = 0
        for key in COLOR_KEYS:
             self.color_labels[key] = QLabel(f"{key.capitalize()}:")
             self.color_labels[key].key = key
             self.color_buttons[key] = QPushButton("Select...")
             self.color_previews[key] = QLabel()
             self.color_previews[key].setObjectName("ColorPreviewLabel")
             self.color_previews[key].setFixedSize(60, 22)
             self.color_previews[key].setAutoFillBackground(True)

             self.custom_color_grid.addWidget(self.color_labels[key], row, 0, Qt.AlignmentFlag.AlignRight)
             self.custom_color_grid.addWidget(self.color_buttons[key], row, 1)
             self.custom_color_grid.addWidget(self.color_previews[key], row, 2)
             row += 1
        color_layout.addLayout(self.custom_color_grid)
        
        # --- Группа "Реакция" (Tuning) ---
        self.tuning_group = QGroupBox("Responsiveness")
        tuning_layout = QVBoxLayout()
        
        # Sensitivity
        sens_layout = QHBoxLayout()
        self.sens_label = QLabel("Sensitivity:")
        self.sens_slider = QSlider(Qt.Orientation.Horizontal)
        self.sens_slider.setRange(1, 50) # 0.01 - 0.50
        self.sens_value = QLabel("0.12")
        self.sens_value.setMinimumWidth(40)
        self.sens_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        # Init value
        init_sens = settings_proxy.get(f"visualization_{viz_type}/frequency_sensitivity", DEFAULT_FREQUENCY_SENSITIVITY)
        self.sens_slider.setValue(int(init_sens * 100))
        self.sens_value.setText(f"{init_sens:.2f}")
        
        self.sens_slider.valueChanged.connect(lambda v: self.sens_value.setText(f"{v/100:.2f}"))

        sens_layout.addWidget(self.sens_label)
        sens_layout.addWidget(self.sens_slider, 1)
        sens_layout.addWidget(self.sens_value)
        tuning_layout.addLayout(sens_layout)

        # Exponent
        expo_layout = QHBoxLayout()
        self.expo_label = QLabel("Compression:")
        self.expo_slider = QSlider(Qt.Orientation.Horizontal)
        self.expo_slider.setRange(10, 100) # 0.1 - 1.0
        self.expo_value = QLabel("0.60")
        self.expo_value.setMinimumWidth(40)
        self.expo_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        init_expo = settings_proxy.get(f"visualization_{viz_type}/magnitude_exponent", DEFAULT_MAGNITUDE_EXPONENT)
        self.expo_slider.setValue(int(init_expo * 100))
        self.expo_value.setText(f"{init_expo:.2f}")
        
        self.expo_slider.valueChanged.connect(lambda v: self.expo_value.setText(f"{v/100:.2f}"))

        expo_layout.addWidget(self.expo_label)
        expo_layout.addWidget(self.expo_slider, 1)
        expo_layout.addWidget(self.expo_value)
        tuning_layout.addLayout(expo_layout)

        # Smoothing
        smooth_layout = QHBoxLayout()
        self.smooth_label = QLabel("Smoothing:")
        self.smooth_slider = QSlider(Qt.Orientation.Horizontal)
        self.smooth_slider.setRange(0, 95) # 0.0 - 0.95
        self.smooth_value = QLabel("0.35")
        self.smooth_value.setMinimumWidth(40)
        self.smooth_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        init_smooth = settings_proxy.get(f"visualization_{viz_type}/smoothing_factor", DEFAULT_SMOOTHING_FACTOR)
        self.smooth_slider.setValue(int(init_smooth * 100))
        self.smooth_value.setText(f"{init_smooth:.2f}")
        
        self.smooth_slider.valueChanged.connect(lambda v: self.smooth_value.setText(f"{v/100:.2f}"))
        
        smooth_layout.addWidget(self.smooth_label)
        smooth_layout.addWidget(self.smooth_slider, 1)
        smooth_layout.addWidget(self.smooth_value)
        tuning_layout.addLayout(smooth_layout)
        
        self.tuning_group.setLayout(tuning_layout)
        self.layout.addWidget(self.tuning_group)

        # --- Группа "Настройки визуализации" ---
        self.viz_settings_group = QGroupBox("Visualization Settings")
        self.viz_settings_layout = QVBoxLayout()
        
        # Общие настройки: Bloom (Peak Hold removed)
        common_layout = QHBoxLayout()
        self.bloom_checkbox = QCheckBox("Bloom Effect")
        
        # Инициализация состояния чекбокса Bloom из настроек
        settings = settings_proxy["visualization_settings"].get(viz_type, {})
        self.bloom_checkbox.setChecked(settings.get("enable_bloom", False))
        
        common_layout.addWidget(self.bloom_checkbox)
        self.viz_settings_layout.addLayout(common_layout)
        
        self.viz_sliders = {} 
        self.viz_labels = {}

        if viz_type == 0: # Bars
            # Bar Spacing
            bs_layout = QHBoxLayout()
            bs_label = QLabel("Bar Spacing:")
            bs_slider = QSlider(Qt.Orientation.Horizontal); bs_slider.setRange(0, 20)
            bs_val = QLabel("1px"); bs_val.setMinimumWidth(40); bs_val.setAlignment(Qt.AlignmentFlag.AlignRight)
            bs_slider.valueChanged.connect(lambda v: bs_val.setText(f"{v}px"))
            
            bs_layout.addWidget(bs_label); bs_layout.addWidget(bs_slider, 1); bs_layout.addWidget(bs_val)
            self.viz_settings_layout.addLayout(bs_layout)
            self.viz_sliders["bar_spacing"] = bs_slider
            self.viz_labels["bar_spacing"] = bs_label
            
            # Corner Radius
            cr_layout = QHBoxLayout()
            cr_label = QLabel("Corner Radius:")
            cr_slider = QSlider(Qt.Orientation.Horizontal); cr_slider.setRange(0, 20)
            cr_val = QLabel("2px"); cr_val.setMinimumWidth(40); cr_val.setAlignment(Qt.AlignmentFlag.AlignRight)
            cr_slider.valueChanged.connect(lambda v: cr_val.setText(f"{v}px"))
            
            cr_layout.addWidget(cr_label); cr_layout.addWidget(cr_slider, 1); cr_layout.addWidget(cr_val)
            self.viz_settings_layout.addLayout(cr_layout)
            self.viz_sliders["bar_corner_radius"] = cr_slider
            self.viz_labels["bar_corner_radius"] = cr_label

        elif viz_type == 1: # Circular
            # Inner Radius
            ir_layout = QHBoxLayout()
            ir_label = QLabel("Inner Radius:")
            ir_slider = QSlider(Qt.Orientation.Horizontal); ir_slider.setRange(0, 50)
            ir_val = QLabel("10%"); ir_val.setMinimumWidth(40); ir_val.setAlignment(Qt.AlignmentFlag.AlignRight)
            ir_slider.valueChanged.connect(lambda v: ir_val.setText(f"{v}%"))
            
            ir_layout.addWidget(ir_label); ir_layout.addWidget(ir_slider, 1); ir_layout.addWidget(ir_val)
            self.viz_settings_layout.addLayout(ir_layout)
            self.viz_sliders["inner_radius_factor"] = ir_slider
            self.viz_labels["inner_radius_factor"] = ir_label

            # Spacing Angle
            sa_layout = QHBoxLayout()
            sa_label = QLabel("Spacing Angle:")
            sa_slider = QSlider(Qt.Orientation.Horizontal); sa_slider.setRange(0, 100)
            sa_val = QLabel("1.0°"); sa_val.setMinimumWidth(40); sa_val.setAlignment(Qt.AlignmentFlag.AlignRight)
            sa_slider.valueChanged.connect(lambda v: sa_val.setText(f"{v/10:.1f}°"))
            
            sa_layout.addWidget(sa_label); sa_layout.addWidget(sa_slider, 1); sa_layout.addWidget(sa_val)
            self.viz_settings_layout.addLayout(sa_layout)
            self.viz_sliders["bar_spacing_angle"] = sa_slider
            self.viz_labels["bar_spacing_angle"] = sa_label

        elif viz_type == 2: # Line
            # Thickness
            th_layout = QHBoxLayout()
            th_label = QLabel("Line Thickness:")
            th_slider = QSlider(Qt.Orientation.Horizontal); th_slider.setRange(1, 10)
            th_val = QLabel("2px"); th_val.setMinimumWidth(40); th_val.setAlignment(Qt.AlignmentFlag.AlignRight)
            th_slider.valueChanged.connect(lambda v: th_val.setText(f"{v}px"))
            
            th_layout.addWidget(th_label); th_layout.addWidget(th_slider, 1); th_layout.addWidget(th_val)
            self.viz_settings_layout.addLayout(th_layout)
            self.viz_sliders["line_thickness"] = th_slider
            self.viz_labels["line_thickness"] = th_label
            
        self.viz_settings_group.setLayout(self.viz_settings_layout)
        self.layout.addWidget(self.viz_settings_group)
        
        self.layout.addStretch(1)





# --- Окно Настроек ---
class SettingsDialog(QDialog):
    # Сигналы для real-time обновления основного окна
    always_on_top_changed = Signal(bool)
    enable_background_changed = Signal(bool)
    background_image_changed = Signal(str)
    click_through_changed = Signal(bool)
    visualization_style_changed = Signal(int)
    dimensions_changed = Signal(int, int)
    language_changed = Signal(str)
    
    # Сигналы для тюнинга
    sensitivity_changed = Signal(float)
    exponent_changed = Signal(float)
    smoothing_changed = Signal(float)
    
    # Сигнал для изменения цвета
    color_changed = Signal(str, QColor)
    # Сигнал об изменении пресетов
    presets_updated = Signal(dict)
    # Сигнал о смене активного пресета
    active_preset_changed = Signal(str)
    # Сигнал об изменении настроек визуализации
    visualization_settings_changed = Signal(dict)
    viz_setting_changed = Signal(str, float)

    COLOR_KEYS = ["zero", "mid", "peak", "error", "bg"]

    def __init__(self, initial_settings, custom_presets, active_preset_name, parent=None):
        super().__init__(parent)
        self._settings_proxy = initial_settings
        try:
             self._custom_presets = json.loads(json.dumps(custom_presets))
        except Exception as e:
             print(f"Ошибка копирования пресетов: {e}. Используется пустой словарь.")
             self._custom_presets = {}
             default_name = translate("SettingsDialog", "Default")
             if default_name in custom_presets:
                 try:
                      self._custom_presets[default_name] = json.loads(json.dumps(custom_presets[default_name]))
                 except Exception: pass

        self._active_preset_name = active_preset_name
        self._last_image_dir = initial_settings.get("last_image_dir", os.path.expanduser("~"))
        self._ui_colors = {}
        self.color_names_map = {}

        self.setWindowTitle(translate("SettingsDialog", "Visualizer Settings"))
        self.setMinimumWidth(520)
        self.setStyleSheet(SETTINGS_DIALOG_STYLE)

        self._init_ui()
        self._connect_signals()
        self._load_initial_state()
        self.retranslate_ui()

    def tr(self, text, disambiguation=None, n=-1):
        return translate("SettingsDialog", text)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # --- General ---
        self.general_group = QGroupBox(self.tr("General"))
        general_layout = QFormLayout()
        self.general_group.setLayout(general_layout)

        self.always_on_top_checkbox = QCheckBox(self.tr("Always on Top"))
        self.click_through_checkbox = QCheckBox(self.tr("Click-through"))
        general_layout.addRow(self.always_on_top_checkbox)
        general_layout.addRow(self.click_through_checkbox)

        self.language_combobox = QComboBox()
        for code, name in AVAILABLE_LANGUAGES.items():
            self.language_combobox.addItem(name, code)
        self.language_label = QLabel(self.tr("Language:"))
        lang_layout = QHBoxLayout()
        lang_layout.addWidget(self.language_combobox, 1)
        self.restart_label = QLabel(self.tr(" (Requires restart)"))
        self.restart_label.setObjectName("RestartLabel")
        self.restart_label.setVisible(False)
        lang_layout.addWidget(self.restart_label)
        general_layout.addRow(self.language_label, lang_layout)
        
        main_layout.addWidget(self.general_group)

        # --- Tabs ---
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        self.tabs = {}
        for i, name in enumerate(["Bars", "Circular", "Line Spectrum"]):
            viz_type = i
            tab = SettingsTab(viz_type, self._settings_proxy)
            self.tabs[viz_type] = tab
            self.tab_widget.addTab(tab, self.tr(name))

        # --- Buttons ---
        main_layout.addStretch(1)
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        main_layout.addWidget(self.button_box)

    def _connect_signals(self):
        self.always_on_top_checkbox.stateChanged.connect(
            lambda state: self.always_on_top_changed.emit(state == Qt.CheckState.Checked.value)
        )
        self.click_through_checkbox.stateChanged.connect(
            lambda state: self.click_through_changed.emit(state == Qt.CheckState.Checked.value)
        )
        self.language_combobox.currentIndexChanged.connect(self.on_language_index_changed)
        
        self.tab_widget.currentChanged.connect(self.on_tab_changed)

        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

        for viz_type, tab in self.tabs.items():
            tab.enable_background_checkbox.stateChanged.connect(self.on_enable_background_changed)
            tab.select_bg_image_button.clicked.connect(self.select_background_image)
            tab.clear_bg_image_button.clicked.connect(self.clear_background_image)
            
            tab.preset_combobox.currentIndexChanged.connect(self.on_preset_selected)
            tab.save_preset_button.clicked.connect(self.save_current_preset)
            tab.delete_preset_button.clicked.connect(self.delete_selected_preset)
            tab.new_preset_button.clicked.connect(self.prepare_new_preset)
            tab.preset_name_edit.textChanged.connect(lambda text, t=tab: self._update_preset_button_states(t))
            for key, button in tab.color_buttons.items():
                button.clicked.connect(lambda checked=False, k=key: self.select_color(k))
            
            # Tuning
            tab.sens_slider.valueChanged.connect(lambda v, t=viz_type: self.on_tuning_changed(t, "sensitivity", v/100.0))
            tab.expo_slider.valueChanged.connect(lambda v, t=viz_type: self.on_tuning_changed(t, "exponent", v/100.0))
            tab.smooth_slider.valueChanged.connect(lambda v, t=viz_type: self.on_tuning_changed(t, "smoothing", v/100.0))
            
            # Viz Settings (Bloom)
            tab.bloom_checkbox.stateChanged.connect(lambda s, t=viz_type: self.on_bool_setting_changed(t, "enable_bloom", s))
            
            # Sliders
            for key, slider in tab.viz_sliders.items():
                 multiplier = 1.0
                 if key == "inner_radius_factor": multiplier = 0.01
                 elif key == "bar_spacing_angle": multiplier = 0.1
                 
                 slider.valueChanged.connect(lambda v, k=key, m=multiplier, t=viz_type: self.on_viz_val_changed(t, k, v * m))

    def on_tab_changed(self, index):
        self.visualization_style_changed.emit(index)

    def on_tuning_changed(self, viz_type, key, value):
        if viz_type == self.tab_widget.currentIndex():
             if key == "sensitivity": self.sensitivity_changed.emit(value)
             elif key == "exponent": self.exponent_changed.emit(value)
             elif key == "smoothing": self.smoothing_changed.emit(value)
        
        if key == "sensitivity": self._settings_proxy[f"visualization_{viz_type}/frequency_sensitivity"] = value
        elif key == "exponent": self._settings_proxy[f"visualization_{viz_type}/magnitude_exponent"] = value
        elif key == "smoothing": self._settings_proxy[f"visualization_{viz_type}/smoothing_factor"] = value

    def on_bool_setting_changed(self, viz_type, key, state):
        value = (state == Qt.CheckState.Checked.value)
        self._settings_proxy["visualization_settings"][viz_type][key] = value
        
        if viz_type == self.tab_widget.currentIndex():
             self.visualization_settings_changed.emit(self._settings_proxy["visualization_settings"][viz_type])

    def on_viz_val_changed(self, viz_type, key, value):
         self._settings_proxy["visualization_settings"][viz_type][key] = value
         if viz_type == self.tab_widget.currentIndex():
             self.viz_setting_changed.emit(key, value)

    def update_background_image_label(self, path, tab):
        if path:
            tab.bg_image_label.setText(os.path.basename(path))
            tab.bg_image_label.setToolTip(path)
        else:
            tab.bg_image_label.setText(self.tr("No image selected"))
            tab.bg_image_label.setToolTip("")

    def update_background_controls_state(self, enabled, path, tab):
        tab.select_bg_image_button.setEnabled(enabled)
        tab.clear_bg_image_button.setEnabled(enabled and bool(path))

    def update_color_preview(self, key, color, tab):
        if key in tab.color_previews:
            # Check for valid color
            if not color.isValid(): color = QColor(0,0,0,0)

            # Update label style
            r, g, b, a = color.red(), color.green(), color.blue(), color.alpha()
            # For background, use a checkered pattern if transparent, or just color
            # But simpler: just set background-color
            tab.color_previews[key].setStyleSheet(
                f"QLabel {{ background-color: rgba({r}, {g}, {b}, {a}); border: 1px solid #777; border-radius: 3px; }}"
            )
            # Maybe show hex code in text?
            # tab.color_previews[key].setText(color.name(QColor.NameFormat.HexArgb))

    def _load_initial_state(self):
        # General
        self.always_on_top_checkbox.setChecked(self._settings_proxy.get("always_on_top", DEFAULT_ALWAYS_ON_TOP))
        self.click_through_checkbox.setChecked(self._settings_proxy.get("click_through_enabled", DEFAULT_CLICK_THROUGH))
        current_lang_code = self._settings_proxy.get("language", DEFAULT_LANGUAGE)
        lang_index = self.language_combobox.findData(current_lang_code)
        if lang_index != -1:
             self.language_combobox.blockSignals(True)
             self.language_combobox.setCurrentIndex(lang_index)
             self.language_combobox.blockSignals(False)
        self.restart_label.setVisible(False)

        # Tabs are self-initialized in __init__ for most parts, but we need to trigger specific updates
        for viz_type, tab in self.tabs.items():
            # Background controls state
            enable_bg = self._settings_proxy.get(f"visualization_{viz_type}/enable_background", DEFAULT_ENABLE_BACKGROUND)
            bg_path = self._settings_proxy.get(f"visualization_{viz_type}/background_image_path", DEFAULT_BACKGROUND_IMAGE_PATH)
            tab.enable_background_checkbox.setChecked(enable_bg)
            self.update_background_image_label(bg_path, tab)
            self.update_background_controls_state(enable_bg, bg_path, tab)

            # Load Presets
            self._populate_preset_combobox(tab)
            active_preset = self._settings_proxy.get(f"visualization_{viz_type}/active_preset_name", self.tr("Default"))
            preset_index = tab.preset_combobox.findData(active_preset)
            if preset_index != -1:
                tab.preset_combobox.blockSignals(True)
                tab.preset_combobox.setCurrentIndex(preset_index)
                tab.preset_combobox.blockSignals(False)
                tab.preset_name_edit.setText(active_preset)
                self._load_colors_for_preset(active_preset, tab)
            else:
                if tab.preset_combobox.count() > 0:
                    tab.preset_combobox.blockSignals(True)
                    tab.preset_combobox.setCurrentIndex(0)
                    tab.preset_combobox.blockSignals(False)
                    first_preset_name = tab.preset_combobox.currentData()
                    tab.preset_name_edit.setText(first_preset_name)
                    self._load_colors_for_preset(first_preset_name, tab)
                else:
                    self.prepare_new_preset(tab)
            self._update_preset_button_states(tab)
            
            # Viz Style tab selection
            current_style = self._settings_proxy.get("visualization_style", DEFAULT_VISUALIZATION_STYLE)
            self.tab_widget.setCurrentIndex(current_style)

    def retranslate_ui(self):
        self.setWindowTitle(self.tr("Visualizer Settings"))
        self.general_group.setTitle(self.tr("General"))
        self.always_on_top_checkbox.setText(self.tr("Always on Top"))
        self.click_through_checkbox.setText(self.tr("Click-through"))
        self.language_label.setText(self.tr("Language:"))
        self.restart_label.setText(self.tr(" (Requires restart)"))

        for i, name in enumerate(["Bars", "Circular", "Line Spectrum"]):
            self.tab_widget.setTabText(i, self.tr(name))

        for tab in self.tabs.values():
            tab.background_group.setTitle(self.tr("Background"))
            tab.color_group.setTitle(self.tr("Color Scheme"))
            tab.tuning_group.setTitle(self.tr("Responsiveness"))
            tab.viz_settings_group.setTitle(self.tr("Visualization Settings"))
            tab.bloom_checkbox.setText(self.tr("Bloom Effect"))

            tab.enable_background_checkbox.setText(self.tr("Enable Background"))
            tab.select_bg_image_button.setText(self.tr("Select Image..."))
            tab.clear_bg_image_button.setText(self.tr("Clear"))
            self.update_background_image_label(self._settings_proxy.get(f"visualization_{tab.viz_type}/background_image_path", ""), tab)

            tab.preset_select_label.setText(self.tr("Preset:"))
            tab.preset_name_label.setText(self.tr("Preset Name:"))
            tab.save_preset_button.setText(self.tr("Save Preset"))
            tab.delete_preset_button.setText(self.tr("Delete Preset"))
            tab.new_preset_button.setText(self.tr("New Preset"))

            self.color_names_map = {
                "zero": self.tr("Base"), "mid": self.tr("Middle"), "peak": self.tr("Peak"),
                "error": self.tr("Error Color"), "bg": self.tr("Background Color")
            }
            for key, label_widget in tab.color_labels.items():
                label_widget.setText(f"{self.color_names_map.get(key, key.capitalize())}:")
            for button in tab.color_buttons.values():
                button.setText(self.tr("Select..."))
            for key in self.COLOR_KEYS:
                color = self._ui_colors.get(key, QColor())
                self.update_color_preview(key, color, tab)

            tab.sens_label.setText(self.tr("Sensitivity:"))
            tab.expo_label.setText(self.tr("Compression:"))
            tab.smooth_label.setText(self.tr("Smoothing:"))
            
            if "bar_spacing" in tab.viz_labels: tab.viz_labels["bar_spacing"].setText(self.tr("Bar Spacing:"))
            if "bar_corner_radius" in tab.viz_labels: tab.viz_labels["bar_corner_radius"].setText(self.tr("Corner Radius:"))
            if "inner_radius_factor" in tab.viz_labels: tab.viz_labels["inner_radius_factor"].setText(self.tr("Inner Radius:"))
            if "bar_spacing_angle" in tab.viz_labels: tab.viz_labels["bar_spacing_angle"].setText(self.tr("Spacing Angle:"))
            if "line_thickness" in tab.viz_labels: tab.viz_labels["line_thickness"].setText(self.tr("Line Thickness:"))

    def _populate_preset_combobox(self, tab):
        tab.preset_combobox.blockSignals(True)
        current_selection = tab.preset_combobox.currentData()
        tab.preset_combobox.clear()
        for name in sorted(self._custom_presets.keys()):
            tab.preset_combobox.addItem(name, name)
        idx = tab.preset_combobox.findData(current_selection)
        if idx != -1: tab.preset_combobox.setCurrentIndex(idx)
        elif tab.preset_combobox.count() > 0: tab.preset_combobox.setCurrentIndex(0)
        tab.preset_combobox.blockSignals(False)

    def _load_colors_for_preset(self, preset_name, tab):
        preset_data = self._custom_presets.get(preset_name)
        if preset_data:
            for key in self.COLOR_KEYS:
                color_str = preset_data.get(key, TRANSPARENT_COLOR.name(QColor.NameFormat.HexArgb))
                color = QColor(color_str)
                if not color.isValid(): color = TRANSPARENT_COLOR
                self._ui_colors[key] = color
                self.update_color_preview(key, color, tab)
                # Emit only if this tab is active? Or simpler: allow updating colors in background tabs too.
                if self.tab_widget.currentIndex() == tab.viz_type:
                     self.color_changed.emit(key, color)
            
            # Update BG controls state
            if self.tab_widget.currentIndex() == tab.viz_type:
                 bg_path = self._settings_proxy.get(f"visualization_{tab.viz_type}/background_image_path", "")
                 self.update_background_controls_state(tab.enable_background_checkbox.isChecked(), bg_path, tab)
        else:
            self._load_default_colors(tab)

    def _load_default_colors(self, tab):
        defaults = { "zero": DEFAULT_COLOR_ZERO, "mid": DEFAULT_COLOR_MID, "peak": DEFAULT_COLOR_PEAK,
                     "error": DEFAULT_COLOR_ERROR, "bg": DEFAULT_COLOR_BG }
        for key in self.COLOR_KEYS:
            color = defaults.get(key, TRANSPARENT_COLOR)
            self._ui_colors[key] = color
            self.update_color_preview(key, color, tab)
            if self.tab_widget.currentIndex() == tab.viz_type:
                 self.color_changed.emit(key, color)

    def _update_preset_button_states(self, tab):
        has_selection = tab.preset_combobox.currentIndex() != -1
        selected_name = tab.preset_combobox.currentData() if has_selection else None
        editing_name = tab.preset_name_edit.text().strip()
        tab.save_preset_button.setEnabled(bool(editing_name))
        tab.delete_preset_button.setEnabled(has_selection and (selected_name == editing_name) and (selected_name in self._custom_presets))

    @Slot()
    def prepare_new_preset(self):
        # Determine which tab called this? 
        # Since we connected with direct method refs, 'self.sender()' might work but is brittle.
        # Better: pass the tab to the slot. But I used standard signatures in _connect_signals.
        # Let's assume sender() works or refactor slots.
        
        # Refactoring slots to use 'sender()' to find the tab.
        sender = self.sender()
        # Find which tab owns this sender
        target_tab = None
        for tab in self.tabs.values():
            if sender in [tab.new_preset_button, tab.save_preset_button, tab.delete_preset_button, tab.preset_combobox]:
                target_tab = tab
                break
        
        if not target_tab: return

        target_tab.preset_combobox.setCurrentIndex(-1)
        target_tab.preset_name_edit.setText("")
        target_tab.preset_name_edit.setFocus()
        self._load_default_colors(target_tab)
        self._update_preset_button_states(target_tab)

    @Slot(int)
    def on_preset_selected(self, index):
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
            if sender == tab.preset_combobox: target_tab = tab; break
        if not target_tab or index < 0: return

        preset_name = target_tab.preset_combobox.itemData(index)
        if preset_name and preset_name in self._custom_presets:
            if self.tab_widget.currentIndex() == target_tab.viz_type:
                 self._active_preset_name = preset_name
                 self.active_preset_changed.emit(preset_name)
            
            target_tab.preset_name_edit.setText(preset_name)
            self._load_colors_for_preset(preset_name, target_tab)
        else:
             self.prepare_new_preset() # reset

        self._update_preset_button_states(target_tab)

    @Slot()
    def save_current_preset(self):
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
            if sender == tab.save_preset_button: target_tab = tab; break
        if not target_tab: return

        preset_name = target_tab.preset_name_edit.text().strip()
        if not preset_name: return

        current_colors_dict = {}
        for key in self.COLOR_KEYS:
            color = self._ui_colors.get(key, TRANSPARENT_COLOR)
            current_colors_dict[key] = color.name(QColor.NameFormat.HexArgb)

        is_new = preset_name not in self._custom_presets
        self._custom_presets[preset_name] = current_colors_dict

        if is_new:
            target_tab.preset_combobox.blockSignals(True)
            target_tab.preset_combobox.addItem(preset_name, preset_name)
            target_tab.preset_combobox.blockSignals(False)

        idx = target_tab.preset_combobox.findData(preset_name)
        if idx != -1 and target_tab.preset_combobox.currentIndex() != idx:
             target_tab.preset_combobox.blockSignals(True)
             target_tab.preset_combobox.setCurrentIndex(idx)
             target_tab.preset_combobox.blockSignals(False)

        self._update_preset_button_states(target_tab)
        self.presets_updated.emit(self._custom_presets)
        if self.tab_widget.currentIndex() == target_tab.viz_type:
             self.active_preset_changed.emit(preset_name)

    @Slot()
    def delete_selected_preset(self):
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
             if sender == tab.delete_preset_button: target_tab = tab; break
        if not target_tab: return
        
        preset_name = target_tab.preset_name_edit.text().strip()
        if preset_name not in self._custom_presets: return

        reply = QMessageBox.question(self, self.tr("Confirm Deletion"),
                                     self.tr("Are you sure you want to delete the preset '{preset_name}'?").format(preset_name=preset_name),
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            del self._custom_presets[preset_name]
            
            idx = target_tab.preset_combobox.findData(preset_name)
            target_tab.preset_combobox.removeItem(idx)
            
            new_active = None
            if target_tab.preset_combobox.count() > 0:
                target_tab.preset_combobox.setCurrentIndex(0)
                new_active = target_tab.preset_combobox.currentData()
            else:
                # self.prepare_new_preset() # Call manually
                target_tab.preset_combobox.setCurrentIndex(-1)
                target_tab.preset_name_edit.setText("")
                self._load_default_colors(target_tab)

            self.presets_updated.emit(self._custom_presets)
            if self.tab_widget.currentIndex() == target_tab.viz_type:
                 self.active_preset_changed.emit(new_active if new_active else translate("SettingsDialog", "Default"))
            
            self._update_preset_button_states(target_tab)

    @Slot(int)
    def on_language_index_changed(self, index):
        if index < 0: return
        lang_code = self.language_combobox.itemData(index)
        # Сравниваем с кодом языка из proxy
        if lang_code and lang_code != self._settings_proxy.get("language", DEFAULT_LANGUAGE):
            self.language_changed.emit(lang_code) # Отправляем сигнал главному окну
            self.restart_label.setVisible(True)  # Показываем метку о перезапуске
        else:
            # Если выбран тот же язык, что и был, или язык по умолчанию
            self.restart_label.setVisible(False) # Скрываем метку

    @Slot(int)
    def on_enable_background_changed(self, state):
        is_enabled = (state == Qt.CheckState.Checked.value)
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
             if sender == tab.enable_background_checkbox: target_tab = tab; break
        if not target_tab: return
        
        bg_path = self._settings_proxy.get(f"visualization_{target_tab.viz_type}/background_image_path", "")
        self.update_background_controls_state(is_enabled, bg_path, target_tab)
        if self.tab_widget.currentIndex() == target_tab.viz_type:
             self.enable_background_changed.emit(is_enabled)

    @Slot()
    def select_color(self, key):
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
             if sender == tab.color_buttons[key]: target_tab = tab; break
        if not target_tab: return

        current_color = self._ui_colors.get(key, TRANSPARENT_COLOR)
        new_color = QColorDialog.getColor(current_color, self, f"{self.tr('Select Color')}", QColorDialog.ColorDialogOption.ShowAlphaChannel)
        
        if new_color.isValid() and new_color != current_color:
            self._ui_colors[key] = new_color
            self.update_color_preview(key, new_color, target_tab)
            if self.tab_widget.currentIndex() == target_tab.viz_type:
                 self.color_changed.emit(key, new_color)
            
            if key == 'bg' and self.tab_widget.currentIndex() == target_tab.viz_type:
                bg_path = self._settings_proxy.get(f"visualization_{target_tab.viz_type}/background_image_path", "")
                self.update_background_controls_state(target_tab.enable_background_checkbox.isChecked(), bg_path, target_tab)

            self._update_preset_button_states(target_tab)

    @Slot()
    def clear_background_image(self):
        # Find which tab initiated the action
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
             if sender == tab.clear_bg_image_button: target_tab = tab; break
        if not target_tab: return

        if self._settings_proxy.get(f"visualization_{target_tab.viz_type}/background_image_path", ""):
            self.update_background_image_label("", target_tab) # Очищаем метку
            self.update_background_controls_state(target_tab.enable_background_checkbox.isChecked(), "", target_tab)
            
            if self.tab_widget.currentIndex() == target_tab.viz_type:
                 self.background_image_changed.emit("") # Отправляем сигнал с пустым путем

    @Slot()
    def select_background_image(self):
        sender = self.sender()
        target_tab = None
        for tab in self.tabs.values():
             if sender == tab.select_bg_image_button: target_tab = tab; break
        if not target_tab: return

        file_path, _ = QFileDialog.getOpenFileName(self, self.tr("Select Background Image"), self._last_image_dir, "Images (*.png *.jpg *.jpeg *.bmp *.webp);;All Files (*)")
        if file_path and os.path.exists(file_path):
            self._last_image_dir = os.path.dirname(file_path)
            self.update_background_image_label(file_path, target_tab)
            self.update_background_controls_state(target_tab.enable_background_checkbox.isChecked(), file_path, target_tab)
            if self.tab_widget.currentIndex() == target_tab.viz_type:
                 self.background_image_changed.emit(file_path)



# --- Основное окно визуализатора ---
class VisualizerWindow(QWidget):
    quit_requested = Signal()
    # Сигналы для передачи изменений в AudioThread
    sensitivity_changed = Signal(float)
    exponent_changed = Signal(float)
    click_through_changed = Signal(bool)

    # Внутренние ключи для цветов (совпадают с SettingsDialog.COLOR_KEYS)
    COLOR_KEYS = ["zero", "mid", "peak", "error", "bg"]

    def __init__(self):
        super().__init__()
        # Инициализация QSettings ДО загрузки языка
        self._settings = QSettings(ORGANIZATION_NAME, APPLICATION_NAME)
        self._bg_pixmap = QPixmap()

        self._language_code = self._settings.value("language", DEFAULT_LANGUAGE)
        load_translator(self._language_code)

        self._initialize_defaults() # Устанавливаем значения по умолчанию
        self._load_settings()       # Загружаем сохраненные настройки (перезаписывают дефолты)

        # --- Внутренние состояния ---
        self._current_volumes = np.zeros(self._num_bars, dtype=np.float32)
        self._smoothed_volumes = np.zeros(self._num_bars, dtype=np.float32)

        self._drag_pos = None       # Для перетаскивания окна
        self._audio_thread = None   # Поток захвата аудио
        self._error_state = False   # Флаг ошибки аудио
        self._error_message = ""    # Сообщение об ошибке
        self._device_name = self.tr("Initializing...") # Имя аудиоустройства
        self._error_check_timer = QTimer(self) # Таймер для проверки здоровья потока
        self._settings_dialog = None # Экземпляр диалога настроек
        self._tray_icon = None      # Иконка в системном трее
        self._bg_pixmap = QPixmap() # Pixmap для фонового изображения

        # --- Инициализация UI и аудио ---
        self._init_ui() # Инициализация виджета (флаги окна и т.д.)
        profile = self._visualization_profiles[self._visualization_style]
        self._load_background_pixmap(profile.get("background_image_path", "") if profile.get("enable_background", False) else "")
        self._update_background_style() # Устанавливаем стиль фона (цвет/картинка/прозрачность)
        self._init_audio() # Запускаем аудиопоток
        self._create_tray_icon() # Создаем иконку в трее (или контекстное меню)
        self.retranslate_ui() # Применяем переводы к уже созданным элементам

        # Показываем окно
        self.show()

    def tr(self, text, disambiguation=None, n=-1):
        # Используем нашу глобальную функцию перевода с контекстом "VisualizerWindow"
        return translate("VisualizerWindow", text)

    def _initialize_defaults(self):
        print("Инициализация значений по умолчанию...")
        self._always_on_top = DEFAULT_ALWAYS_ON_TOP
        self._click_through_enabled = DEFAULT_CLICK_THROUGH
        self._language_code = DEFAULT_LANGUAGE

        self._visualization_profiles = {}
        for i in range(3):
            self._visualization_profiles[i] = {
                "enable_background": DEFAULT_ENABLE_BACKGROUND,
                "background_image_path": DEFAULT_BACKGROUND_IMAGE_PATH,
                "bar_opacity": DEFAULT_BAR_OPACITY,
                "frequency_sensitivity": DEFAULT_FREQUENCY_SENSITIVITY,
                "magnitude_exponent": DEFAULT_MAGNITUDE_EXPONENT,
                "smoothing_factor": DEFAULT_SMOOTHING_FACTOR,
                "window_width": DEFAULT_WINDOW_WIDTH,
                "window_height": DEFAULT_WINDOW_HEIGHT,
                "custom_presets": {self.tr("Default"): self._get_default_preset_colors_dict()},
                "active_preset_name": self.tr("Default"),
                "visualization_settings": {},
            }

        # Default visualization specific settings
        self._visualization_profiles[0]["visualization_settings"] = {
            "bar_spacing": DEFAULT_BAR_SPACING,
            "bar_corner_radius": DEFAULT_BAR_CORNER_RADIUS,
            "enable_bloom": True
        }
        self._visualization_profiles[1]["visualization_settings"] = {
            "inner_radius_factor": 0.1,
            "bar_spacing_angle": 1.0,
            "enable_bloom": True
        }
        self._visualization_profiles[2]["visualization_settings"] = {
            "line_thickness": 2,
            "enable_bloom": True
        }

        self._visualization_style = DEFAULT_VISUALIZATION_STYLE
        self._num_bars = DEFAULT_NUM_BARS
        self._min_bar_height = DEFAULT_MIN_BAR_HEIGHT
        self._max_bar_height_factor = DEFAULT_MAX_BAR_HEIGHT_FACTOR
        self._min_frequency = DEFAULT_MIN_FREQUENCY
        self._max_frequency = DEFAULT_MAX_FREQUENCY

        self._apply_preset_colors(self._visualization_profiles[self._visualization_style]["active_preset_name"])

    def _load_settings(self):
        print("Загрузка настроек из QSettings...")
        settings = self._settings
        saved_version = settings.value("settings_version", "0.0")
        if saved_version != SETTINGS_VERSION:
            print(f"Информация: Версия настроек изменилась ({saved_version} -> {SETTINGS_VERSION}). Возможна потеря некоторых настроек.")

        self._always_on_top = settings.value("always_on_top", self._always_on_top, type=bool)
        self._click_through_enabled = settings.value("click_through_enabled", self._click_through_enabled, type=bool)
        self._language_code = settings.value("language", self._language_code, type=str)
        if self._language_code not in AVAILABLE_LANGUAGES: self._language_code = DEFAULT_LANGUAGE

        self._visualization_style = settings.value("visualization_style", self._visualization_style, type=int)

        for i in range(3):
            settings.beginGroup(f"visualization_{i}")
            profile = self._visualization_profiles[i]
            for key, default_value in profile.items():
                if key == "custom_presets":
                    presets_json = settings.value(CUSTOM_PRESETS_KEY, None)
                    if presets_json:
                        try:
                            loaded_presets = json.loads(presets_json)
                            if isinstance(loaded_presets, dict) and loaded_presets:
                                profile[key] = loaded_presets
                        except json.JSONDecodeError as e:
                            QMessageBox.warning(None, self.tr("Settings Error"), self.tr("Failed to load custom presets: {error}").format(error=e))
                elif key == "visualization_settings":
                    for viz_key, viz_default_value in default_value.items():
                        value = settings.value(viz_key, viz_default_value, type=type(viz_default_value))
                        profile[key][viz_key] = value
                else:
                    value = settings.value(key, default_value, type=type(default_value))
                    profile[key] = value
            settings.endGroup()

        geom = settings.value("geometry")
        if isinstance(geom, QByteArray) and not geom.isNull():
            self.restoreGeometry(geom)

        self._apply_preset_colors(self._visualization_profiles[self._visualization_style]["active_preset_name"])

    def _get_default_preset_colors_dict(self):
        """Возвращает дефолтный набор цветов как словарь строк."""
        return {
            "zero": DEFAULT_COLOR_ZERO.name(QColor.NameFormat.HexArgb),
            "mid": DEFAULT_COLOR_MID.name(QColor.NameFormat.HexArgb),
            "peak": DEFAULT_COLOR_PEAK.name(QColor.NameFormat.HexArgb),
            "error": DEFAULT_COLOR_ERROR.name(QColor.NameFormat.HexArgb),
            "bg": DEFAULT_COLOR_BG.name(QColor.NameFormat.HexArgb),
        }

    def _apply_preset_colors(self, preset_name):
        profile = self._visualization_profiles[self._visualization_style]
        custom_presets = profile["custom_presets"]
        preset_data = custom_presets.get(preset_name)

        if not preset_data:
            print(f"Ошибка: Пресет '{preset_name}' не найден при применении цветов. Попытка использовать дефолтный.")
            default_preset_name = self.tr("Default")
            preset_data = custom_presets.get(default_preset_name)
            if not preset_data:
                 print("Критическая ошибка: Дефолтный пресет также отсутствует. Используются жестко заданные цвета.")
                 preset_data = self._get_default_preset_colors_dict()
                 custom_presets[default_preset_name] = preset_data
            preset_name = default_preset_name
            profile["active_preset_name"] = preset_name

        print(f"Применение цветов из пресета: '{preset_name}'")

        def get_qcolor(key, default_qcolor):
            color_str = preset_data.get(key)
            if isinstance(color_str, str):
                color = QColor(color_str)
                if color.isValid(): return color
                else: print(f"Предупреждение: Невалидная строка цвета '{color_str}' для ключа '{key}' в пресете '{preset_name}'.")
            else: print(f"Предупреждение: Отсутствует или не строка значение для ключа '{key}' в пресете '{preset_name}'.")
            return default_qcolor

        self._color_zero = get_qcolor("zero", DEFAULT_COLOR_ZERO)
        self._color_mid = get_qcolor("mid", DEFAULT_COLOR_MID)
        self._color_peak = get_qcolor("peak", DEFAULT_COLOR_PEAK)
        self._color_error = get_qcolor("error", DEFAULT_COLOR_ERROR)
        self._color_bg = get_qcolor("bg", DEFAULT_COLOR_BG)

        self._update_background_style()
        self.update()


    def _load_background_pixmap(self, path):
        self._bg_pixmap = QPixmap()
        profile = self._visualization_profiles[self._visualization_style]
        if not path or not isinstance(path, str):
             if profile.get("background_image_path"): profile["background_image_path"] = ""
             return False

        if os.path.exists(path):
            try:
                temp_pixmap = QPixmap(path)
                if temp_pixmap.isNull():
                    raise ValueError("QPixmap loading returned a null pixmap (invalid format or file?).")

                self._bg_pixmap = temp_pixmap
                if profile.get("background_image_path") != path: profile["background_image_path"] = path
                print(f"Фон: Изображение загружено '{os.path.basename(path)}' ({self._bg_pixmap.width()}x{self._bg_pixmap.height()})")
                return True

            except Exception as e:
                error_msg = self.tr("Failed to load or decode the image file:\n{path}\n\nError: {error}").format(path=path, error=e)
                QMessageBox.warning(self, self.tr("Image Load Error"), error_msg)
                print(f"Ошибка загрузки QPixmap: {e}")
                profile["background_image_path"] = ""
                return False
        else:
            print(f"Предупреждение: Файл фона не найден по пути: '{path}'")
            profile["background_image_path"] = ""
            return False

    def _save_settings(self):
        print("Сохранение настроек в QSettings...")
        settings = self._settings

        settings.setValue("settings_version", SETTINGS_VERSION)
        if not self.isHidden() or settings.contains("geometry"):
             settings.setValue("geometry", self.saveGeometry())
        else:
             if settings.contains("geometry"): settings.remove("geometry")

        settings.setValue("always_on_top", self._always_on_top)
        settings.setValue("click_through_enabled", self._click_through_enabled)
        settings.setValue("language", self._language_code)
        settings.setValue("visualization_style", self._visualization_style)

        for i in range(3):
            settings.beginGroup(f"visualization_{i}")
            profile = self._visualization_profiles[i]
            for key, value in profile.items():
                if key == "custom_presets":
                    presets_json = json.dumps(value, indent=4, ensure_ascii=False)
                    settings.setValue(CUSTOM_PRESETS_KEY, presets_json)
                else:
                    settings.setValue(key, value)
            settings.endGroup()

        settings.sync()
        print("Настройки сохранены.")

    def _init_ui(self):
        self.setWindowTitle(self.tr("Audio Visualizer"))
        self._update_window_flags()

        profile = self._visualization_profiles[self._visualization_style]
        self.resize(profile.get("window_width", DEFAULT_WINDOW_WIDTH), profile.get("window_height", DEFAULT_WINDOW_HEIGHT))

        self._error_check_timer.timeout.connect(self._check_audio_thread_health)
        self._error_check_timer.start(ERROR_CHECK_INTERVAL_MS)

        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

        self._update_tooltip()

    @Slot(bool)
    def _on_click_through_changed(self, enabled):
        self._click_through_enabled = enabled
        self._update_window_flags()

    def _update_window_flags(self):
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self._always_on_top: flags |= Qt.WindowType.WindowStaysOnTopHint
        if self._click_through_enabled: flags |= Qt.WindowType.WindowTransparentForInput
        self.setWindowFlags(flags)
        self.show()

    def retranslate_ui(self):
        """Обновляет переводимые строки в главном окне и трее."""
        print("Обновление переводов UI главного окна...")
        self.setWindowTitle(self.tr("Audio Visualizer"))
        self._update_tooltip() # Обновляем текст всплывающей подсказки

        # Обновляем тексты действий в меню (трея или контекстном)
        if hasattr(self, 'toggle_action'):
             self.toggle_action.setText(self.tr("Show") if self.isHidden() else self.tr("Hide"))
        if hasattr(self, 'settings_action'):
             self.settings_action.setText(self.tr("Settings"))
        if hasattr(self, 'quit_action'):
             self.quit_action.setText(self.tr("Exit"))

        # Если диалог настроек открыт, просим его тоже обновить переводы
        if self._settings_dialog and self._settings_dialog.isVisible():
            self._settings_dialog.retranslate_ui()

        # Переименование дефолтного пресета при смене языка - СЛОЖНО и НЕ РЕКОМЕНДУЕТСЯ
        # Т.к. пресеты пользовательские, их имена лучше не трогать автоматически.
        # Пользователь может сам переименовать, если хочет.
        # Мы можем обновить имя дефолтного пресета только если он ЕДИНСТВЕННЫЙ
        # и его имя совпадает со старым дефолтным именем.
        # Но проще оставить как есть.

        print("Переводы UI обновлены.")

    def _update_background_style(self):
        profile = self._visualization_profiles[self._visualization_style]
        enable_background = profile.get("enable_background", DEFAULT_ENABLE_BACKGROUND)
        has_active_image = (enable_background and
                            isinstance(self._bg_pixmap, QPixmap) and
                            not self._bg_pixmap.isNull())

        bg_color_valid = isinstance(self._color_bg, QColor) and self._color_bg.isValid()
        has_active_color = (enable_background and
                            bg_color_valid and
                            self._color_bg.alpha() > 0 and
                            not has_active_image)

        if has_active_image or has_active_color:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
            self.setAutoFillBackground(False)

            style = "QWidget { border: none; "
            if has_active_color:
                style += f"background-color: {self._color_bg.name(QColor.NameFormat.HexArgb)};"
            else:
                 style += "background-color: transparent;"
            style += " }"

            if self.styleSheet() != style:
                self.setStyleSheet(style)
        else:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setAutoFillBackground(False)
            style = "QWidget { background-color: transparent; border: none; }"
            if self.styleSheet() != style:
                self.setStyleSheet(style)

        self.update()

    def _init_audio(self):
        print("Инициализация аудио потока...")
        if self._audio_thread and self._audio_thread.isRunning():
             print("Остановка предыдущего аудио потока...")
             self._audio_thread.stop()
             if not self._audio_thread.wait(500):
                 print("Предупреждение: Аудио поток не завершился штатно, терминируем.")
                 self._audio_thread.terminate()
                 self._audio_thread.wait()
             self._audio_thread = None
             print("Предыдущий аудио поток остановлен.")

        profile = self._visualization_profiles[self._visualization_style]

        self._audio_thread = AudioThread(
            num_bars=self._num_bars,
            min_freq=self._min_frequency,
            max_freq=self._max_frequency,
            sample_rate=SAMPLE_RATE,
            block_size=BLOCK_SIZE
        )
        self._audio_thread.set_sensitivity(profile.get("frequency_sensitivity", DEFAULT_FREQUENCY_SENSITIVITY))
        self._audio_thread.set_exponent(profile.get("magnitude_exponent", DEFAULT_MAGNITUDE_EXPONENT))

        self._audio_thread.volume_updated.connect(self._update_volumes, Qt.ConnectionType.QueuedConnection)
        self._audio_thread.error_occurred.connect(self._handle_audio_error, Qt.ConnectionType.QueuedConnection)
        self._audio_thread.device_name_signal.connect(self._update_device_name, Qt.ConnectionType.QueuedConnection)
        self._audio_thread.finished.connect(self._on_audio_thread_finished)

        self.sensitivity_changed.connect(self._audio_thread.set_sensitivity)
        self.exponent_changed.connect(self._audio_thread.set_exponent)

        self._audio_thread.start()
        print("Аудио поток запущен.")

    def _create_tray_icon(self):
        """Создает иконку в системном трее и ее меню."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            print("Системный трей недоступен. Используется контекстное меню окна.")
            self._setup_context_menu_fallback() # Создаем обычное контекстное меню
            return

        self._tray_icon = QSystemTrayIcon(self)
        # >>> ИЗМЕНЕНИЕ ДЛЯ ШАГА 3: Используем resource_path для иконки трея <<<
        icon_path_ico = resource_path("visualizer_icon.ico")
        icon = QIcon(icon_path_ico)
        if icon.isNull():
            icon_path_png = resource_path("visualizer_icon.png")
            icon = QIcon(icon_path_png)
            if icon.isNull():
                 print("Предупреждение: Файлы иконки для трея не найдены, используется стандартная.")
                 icon = create_default_icon() # Используем стандартную, если файлы не найдены
        # >>> КОНЕЦ ИЗМЕНЕНИЯ ДЛЯ ШАГА 3 <<<

        self._tray_icon.setIcon(icon)
        self._update_tooltip() # Устанавливаем всплывающую подсказку для трея

        # Создаем меню для трея
        tray_menu = QMenu(self)
        # Действие Показать/Скрыть
        self.toggle_action = QAction(self.tr("Hide"), self, checkable=True, checked=self.isVisible())
        self.toggle_action.triggered.connect(self.toggle_visibility)
        tray_menu.addAction(self.toggle_action)
        tray_menu.addSeparator()
        # Действие Настройки
        self.settings_action = QAction(self.tr("Settings"), self)
        self.settings_action.triggered.connect(self.show_settings_dialog)
        tray_menu.addAction(self.settings_action)
        tray_menu.addSeparator()
        # Действие Выход
        self.quit_action = QAction(self.tr("Exit"), self)
        self.quit_action.triggered.connect(self.quit_app) # Подключаем к слоту выхода
        tray_menu.addAction(self.quit_action)

        # Устанавливаем меню и показываем иконку
        self._tray_icon.setContextMenu(tray_menu)
        self._tray_icon.show()

        # Подключаем сигнал активации иконки (клик левой/правой кнопкой)
        self._tray_icon.activated.connect(self.handle_tray_activation)
        print("Иконка в трее создана.")

    def _setup_context_menu_fallback(self):
        """Создает контекстное меню окна, если трей недоступен."""
        # Создаем те же действия, что и для трея
        self.settings_action = QAction(self.tr("Settings"), self)
        self.settings_action.triggered.connect(self.show_settings_dialog)
        self.quit_action = QAction(self.tr("Exit"), self)
        self.quit_action.triggered.connect(self.quit_app)

        # Добавляем действия прямо к виджету окна
        self.addAction(self.settings_action)
        self.addAction(self.quit_action)
        print("Контекстное меню окна (fallback) настроено.")

    @Slot(QSystemTrayIcon.ActivationReason)
    def handle_tray_activation(self, reason):
        """Обрабатывает клики по иконке в трее."""
        # Если клик левой кнопкой (Trigger) или двойной клик (DoubleClick)
        if reason == QSystemTrayIcon.ActivationReason.Trigger or \
           reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.toggle_visibility() # Переключаем видимость окна
        elif reason == QSystemTrayIcon.ActivationReason.Context: # Правый клик
            if self._tray_icon and self._tray_icon.contextMenu():
                self._tray_icon.contextMenu().popup(QCursor.pos())

    @Slot()
    def toggle_visibility(self):
        """Переключает видимость окна и обновляет текст действия в меню."""
        if self.isVisible():
            self.hide()
            if hasattr(self, 'toggle_action'):
                 self.toggle_action.setText(self.tr("Show"))
                 self.toggle_action.setChecked(False)
            print("Окно скрыто.")
        else:
            self.show()
            self.raise_() # Поднимаем поверх других окон
            self.activateWindow() # Делаем активным
            if hasattr(self, 'toggle_action'):
                 self.toggle_action.setText(self.tr("Hide"))
                 self.toggle_action.setChecked(True)
            print("Окно показано.")

    # --- Слоты для сигналов от аудио потока ---
    @Slot(np.ndarray)
    def _update_volumes(self, volumes):
        if not hasattr(self, '_num_bars') or volumes.shape[0] != self._num_bars:
             print(f"Предупреждение: Получено неверное количество объемов ({volumes.shape[0]} вместо {self._num_bars})")
             return

        profile = self._visualization_profiles[self._visualization_style]
        smoothing_factor = profile.get("smoothing_factor", DEFAULT_SMOOTHING_FACTOR)

        self._current_volumes = volumes
        self._smoothed_volumes = np.add(
            np.multiply(self._current_volumes, (1.0 - smoothing_factor)),
            np.multiply(self._smoothed_volumes, smoothing_factor)
        )
        np.clip(self._smoothed_volumes, 0.0, 1.0, out=self._smoothed_volumes)

        if self._error_state:
            self._error_state = False
            self._error_message = ""
            self._update_tooltip()
            print("Состояние ошибки аудио сброшено.")

        self.update()

    @Slot(str)
    def _handle_audio_error(self, message):
        """Обрабатывает сигнал об ошибке от аудио потока."""
        # Показываем ошибку только если она новая
        short_message = message.split('\n')[0] # Берем первую строку для краткости
        if not self._error_state or self._error_message != short_message:
            logger.error(f"--- ОШИБКА АУДИО ПОТОКА ---\n{message}\n---")
            self._error_state = True
            self._error_message = short_message
            self._smoothed_volumes.fill(0.0) # Сбрасываем столбцы в ноль
            self._update_tooltip() # Обновляем тултип с сообщением об ошибке
            self.update() # Перерисовываем (чтобы показать столбец ошибки или нули)

    @Slot(str)
    def _update_device_name(self, name):
        """Обновляет имя устройства в тултипе."""
        if self._device_name != name:
            self._device_name = name
            print(f"Аудио: Используемое устройство: {name}")
            self._update_tooltip() # Обновляем тултип

    def _update_tooltip(self):
        tooltip_text = ""
        tray_tooltip = ""

        profile = self._visualization_profiles[self._visualization_style]

        if self._error_state:
            tooltip_text = (f"{self.tr('Error')}: {self._error_message}\n"
                            f"{self.tr('Device')}: {self._device_name}\n"
                            f"{self.tr('Right-click/Tray for menu.')}")
            tray_tooltip = f"{self.tr('Audio Visualizer')} - {self.tr('Error')}"
        else:
            tooltip_text = (f"{self.tr('Audio Visualizer')}\n"
                            f"{self.tr('Device')}: {self._device_name}\n"
                            f"{self.tr('Right-click/Tray for menu.')}")
            tray_tooltip = f"{self.tr('Audio Visualizer')} ({self._device_name})"

        self.setToolTip(tooltip_text)
        if self._tray_icon:
            self._tray_icon.setToolTip(tray_tooltip)

    @Slot()
    def _check_audio_thread_health(self):
        # Case 1: Thread object exists but not running (stopped unexpectedly)
        if self._audio_thread and not self._audio_thread.isRunning():
             if self._audio_thread.is_running() and not self._error_state:
                 self._handle_audio_error(self.tr("Critical: Audio thread stopped unexpectedly."))

        # Case 2: Thread is missing or stopped due to error -> Retry logic
        if (self._audio_thread is None or not self._audio_thread.isRunning()) and self._error_state:
             logger.info("Таймер: Попытка перезапуска аудио потока после ошибки...")
             self._init_audio()

    @Slot()
    def _on_audio_thread_finished(self):
        # Prevent race condition: ensure this signal is from the current thread
        if self.sender() != self._audio_thread:
            return

        print("Сигнал: Аудио поток QThread завершен.")
        self._audio_thread = None

        # Only restart immediately if NOT in error state (e.g. clean stop/restart)
        # If in error state, let the timer handle retry to avoid busy loop
        if not self._error_state:
            self._init_audio()


    # --- Отрисовка окна ---
    def paintEvent(self, event):
        try:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            profile = self._visualization_profiles[self._visualization_style]
            enable_background = profile.get("enable_background", DEFAULT_ENABLE_BACKGROUND)

            if enable_background:
                if not self._bg_pixmap.isNull():
                    target_rect = self.rect()
                    img_size = self._bg_pixmap.size()
                    scaled_size = img_size.scaled(target_rect.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
                    source_rect = QRectF(0, 0, img_size.width(), img_size.height())
                    temp_target_rect = QRectF(0, 0, scaled_size.width(), scaled_size.height())
                    temp_target_rect.moveCenter(target_rect.center())
                    try:
                        painter.drawPixmap(temp_target_rect, self._bg_pixmap, source_rect)
                    except Exception as draw_err:
                         error_msg = self.tr("Error drawing background image:\n{error}").format(error=draw_err)
                         if not hasattr(self, "_bg_draw_error_shown") or not self._bg_draw_error_shown:
                              QMessageBox.warning(self, self.tr("Render Error"), error_msg)
                              self._bg_draw_error_shown = True
                         print(f"Ошибка отрисовки Pixmap: {draw_err}")
                elif isinstance(self._color_bg, QColor) and self._color_bg.isValid() and self._color_bg.alpha() > 0:
                     painter.fillRect(self.rect(), self._color_bg)

            if self._visualization_style == 0:
                self._draw_bars(painter)
            elif self._visualization_style == 1:
                self._draw_circular(painter)
            elif self._visualization_style == 2:
                self._draw_line_spectrum(painter)

            painter.end()

        except Exception as paint_err:
            logger.critical(f"Критическая ошибка в paintEvent: {paint_err}", exc_info=True)
            import traceback
            traceback.print_exc()

    def _draw_bars(self, painter):
        win_width = self.width()
        win_height = self.height()
        if self._num_bars <= 0: return

        profile = self._visualization_profiles[self._visualization_style]
        settings = profile["visualization_settings"]
        bar_spacing = settings.get("bar_spacing", DEFAULT_BAR_SPACING)
        bar_corner_radius = settings.get("bar_corner_radius", DEFAULT_BAR_CORNER_RADIUS)
        enable_bloom = settings.get("enable_bloom", False)

        total_spacing = max(0, (self._num_bars - 1) * bar_spacing)
        bar_width = max(0.1, (win_width - total_spacing) / self._num_bars)
        max_render_height = win_height * self._max_bar_height_factor

        painter.setPen(Qt.PenStyle.NoPen)
        base_opacity = profile.get("bar_opacity", DEFAULT_BAR_OPACITY)
        painter.setOpacity(base_opacity)

        for i in range(self._num_bars):
            volume = float(self._smoothed_volumes[i])

            current_height = self._min_bar_height + (max_render_height - self._min_bar_height) * volume
            current_height = max(self._min_bar_height if volume > 0.001 else 0, current_height)

            bar_x = i * (bar_width + bar_spacing)
            bar_y = win_height - current_height
            bar_rect = QRectF(bar_x, bar_y, bar_width, current_height)
            
            # Colors
            start_factor = min(1.0, volume / 0.7) if 0.7 > 1e-6 else (1.0 if volume > 1e-6 else 0.0)
            start_color = lerp_color(self._color_zero, self._color_mid, start_factor)
            end_factor = max(0.0, (volume - 0.6) / 0.4) if 0.4 > 1e-6 else (1.0 if volume > 0.6 else 0.0)
            end_color = lerp_color(self._color_mid, self._color_peak, end_factor)

            # Bloom
            if enable_bloom and volume > 0.01 and not self._error_state:
                painter.setOpacity(base_opacity * 0.3)
                glow_rect = bar_rect.adjusted(-3, -3, 3, 0) # Expand outwards
                path_glow = QPainterPath()
                if bar_corner_radius > 0.1: path_glow.addRoundedRect(glow_rect, bar_corner_radius+2, bar_corner_radius+2)
                else: path_glow.addRect(glow_rect)
                painter.fillPath(path_glow, start_color) # Use start color for glow
                painter.setOpacity(base_opacity)

            if current_height < 0.1: continue

            brush = QBrush()
            path = QPainterPath()

            if self._error_state:
                error_h = max(2.0, win_height * 0.1)
                bar_rect = QRectF(bar_x, win_height - error_h, bar_width, error_h)
                brush.setColor(self._color_error)
                brush.setStyle(Qt.BrushStyle.SolidPattern)
                path.addRect(bar_rect)
            else:
                gradient = QLinearGradient(bar_rect.bottomLeft(), bar_rect.topLeft())
                gradient.setColorAt(0, start_color)
                gradient.setColorAt(1, end_color)
                brush = QBrush(gradient)

                if bar_corner_radius > 0.1:
                    path.addRoundedRect(bar_rect, bar_corner_radius, bar_corner_radius)
                else:
                    path.addRect(bar_rect)

            painter.fillPath(path, brush)

        painter.setOpacity(1.0)

    def _draw_circular(self, painter):
        win_width = self.width()
        win_height = self.height()
        center_x, center_y = win_width / 2, win_height / 2

        profile = self._visualization_profiles[self._visualization_style]
        settings = profile["visualization_settings"]
        inner_radius_factor = settings.get("inner_radius_factor", 0.1)
        bar_spacing_angle = settings.get("bar_spacing_angle", 1.0)
        enable_bloom = settings.get("enable_bloom", False)
        
        inner_radius = min(win_width, win_height) * inner_radius_factor
        outer_radius_max = min(win_width, win_height) * 0.45
        
        if self._num_bars <= 0: return

        angle_per_bar = 360.0 / self._num_bars
        actual_bar_angle = angle_per_bar - bar_spacing_angle

        painter.setPen(Qt.PenStyle.NoPen)
        base_opacity = profile.get("bar_opacity", DEFAULT_BAR_OPACITY)
        painter.setOpacity(base_opacity)

        for i in range(self._num_bars):
            volume = float(self._smoothed_volumes[i])
            
            current_bar_height = (outer_radius_max - inner_radius) * volume
            current_outer_radius = inner_radius + current_bar_height
            
            start_angle = (i * angle_per_bar) - 90
            end_angle = start_angle + actual_bar_angle
            
            # Colors
            start_factor = min(1.0, volume / 0.7) if 0.7 > 1e-6 else (1.0 if volume > 1e-6 else 0.0)
            start_color = lerp_color(self._color_zero, self._color_mid, start_factor)
            end_factor = max(0.0, (volume - 0.6) / 0.4) if 0.4 > 1e-6 else (1.0 if volume > 0.6 else 0.0)
            end_color = lerp_color(self._color_mid, self._color_peak, end_factor)

            # Bloom
            if enable_bloom and volume > 0.01 and not self._error_state:
                 painter.setOpacity(base_opacity * 0.3)
                 glow_outer = current_outer_radius + 4
                 path_glow = QPainterPath()
                 path_glow.arcMoveTo(center_x - glow_outer, center_y - glow_outer, glow_outer*2, glow_outer*2, start_angle)
                 path_glow.arcTo(center_x - glow_outer, center_y - glow_outer, glow_outer*2, glow_outer*2, start_angle, actual_bar_angle)
                 glow_inner = inner_radius - 2
                 path_glow.arcTo(center_x - glow_inner, center_y - glow_inner, glow_inner*2, glow_inner*2, end_angle, -actual_bar_angle)
                 path_glow.closeSubpath()
                 painter.fillPath(path_glow, start_color)
                 painter.setOpacity(base_opacity)

            gradient = QRadialGradient(center_x, center_y, current_outer_radius)
            gradient.setColorAt(0, start_color)
            gradient.setColorAt(1, end_color)
            brush = QBrush(gradient)

            path = QPainterPath()
            path.arcMoveTo(center_x - current_outer_radius, center_y - current_outer_radius, 
                           current_outer_radius * 2, current_outer_radius * 2, start_angle)
            path.arcTo(center_x - current_outer_radius, center_y - current_outer_radius, 
                       current_outer_radius * 2, current_outer_radius * 2, start_angle, actual_bar_angle)
            
            path.arcTo(center_x - inner_radius, center_y - inner_radius, 
                       inner_radius * 2, inner_radius * 2, end_angle, -actual_bar_angle)
            path.closeSubpath()

            painter.fillPath(path, brush)

        painter.setOpacity(1.0)

    def _draw_line_spectrum(self, painter):
        win_width = self.width()
        win_height = self.height()
        if self._num_bars <= 0: return

        profile = self._visualization_profiles[self._visualization_style]
        settings = profile["visualization_settings"]
        line_thickness = settings.get("line_thickness", 2)
        enable_bloom = settings.get("enable_bloom", False)

        max_render_height = win_height * self._max_bar_height_factor

        path = QPainterPath()
        points = []

        for i in range(self._num_bars):
            volume = float(self._smoothed_volumes[i])
            current_height = self._min_bar_height + (max_render_height - self._min_bar_height) * volume
            current_height = max(self._min_bar_height if volume > 0.001 else 0, current_height)

            x = i * (win_width / self._num_bars) + (win_width / self._num_bars / 2)
            y = win_height - current_height
            points.append(QPointF(x, y))

        if not points: return

        path.moveTo(points[0])
        for i in range(1, len(points)):
            path.lineTo(points[i])
        
        base_opacity = profile.get("bar_opacity", DEFAULT_BAR_OPACITY)
        
        # Bloom
        if enable_bloom:
             painter.setOpacity(base_opacity * 0.3)
             painter.setPen(QPen(self._color_peak, line_thickness * 4)) # Wide glow
             painter.drawPath(path)

        painter.setPen(QPen(self._color_peak, line_thickness))
        painter.setOpacity(base_opacity)
        painter.drawPath(path)

        painter.setOpacity(1.0)

    def mousePressEvent(self, event):
        if self._click_through_enabled: return
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        else:
            event.ignore()

    def mouseMoveEvent(self, event):
        if self._click_through_enabled: return # Игнорируем, если включен сквозной режим
        # Если зажата левая кнопка и есть сохраненная позиция для перетаскивания
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos is not None:
            # Перемещаем окно
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
        else:
            event.ignore()

    def mouseReleaseEvent(self, event):
        if self._click_through_enabled: return # Игнорируем, если включен сквозной режим
        # Если отпущена левая кнопка и было перетаскивание
        if event.button() == Qt.MouseButton.LeftButton and self._drag_pos is not None:
            self._drag_pos = None # Сбрасываем позицию перетаскивания
            event.accept()
        else:
            event.ignore()

    # --- Управление диалогом настроек ---
    def show_settings_dialog(self):
        try:
            if self._settings_dialog and self._settings_dialog.isVisible():
                self._settings_dialog.activateWindow()
                self._settings_dialog.raise_()
                return

            if self._settings_dialog:
                 self._settings_dialog.deleteLater()

            settings_proxy = {
                "always_on_top": self._always_on_top,
                "click_through_enabled": self._click_through_enabled,
                "language": self._language_code,
                "visualization_style": self._visualization_style,
                "visualization_settings": {}
            }
            
            # Populate proxy with slashed keys for SettingsDialog/Tab to read
            for i in range(3):
                profile = self._visualization_profiles[i]
                settings_proxy[f"visualization_{i}/enable_background"] = profile.get("enable_background")
                settings_proxy[f"visualization_{i}/background_image_path"] = profile.get("background_image_path")
                settings_proxy[f"visualization_{i}/active_preset_name"] = profile.get("active_preset_name")
                settings_proxy[f"visualization_{i}/last_image_dir"] = profile.get("last_image_dir")
                
                settings_proxy[f"visualization_{i}/frequency_sensitivity"] = profile.get("frequency_sensitivity")
                settings_proxy[f"visualization_{i}/magnitude_exponent"] = profile.get("magnitude_exponent")
                settings_proxy[f"visualization_{i}/smoothing_factor"] = profile.get("smoothing_factor")
                
                settings_proxy["visualization_settings"][i] = profile.get("visualization_settings", {})

            self._settings_dialog = SettingsDialog(
                settings_proxy,
                self._visualization_profiles[self._visualization_style]["custom_presets"],
                self._visualization_profiles[self._visualization_style]["active_preset_name"],
                self
            )

            self._settings_dialog.always_on_top_changed.connect(self.set_always_on_top)
            self._settings_dialog.click_through_changed.connect(self._on_click_through_changed)
            self._settings_dialog.language_changed.connect(self._on_language_changed)
            self._settings_dialog.visualization_style_changed.connect(self.set_visualization_style)
            self._settings_dialog.dimensions_changed.connect(self.set_dimensions)
            self._settings_dialog.enable_background_changed.connect(self.set_enable_background)
            self._settings_dialog.background_image_changed.connect(self.set_background_image)
            self._settings_dialog.bar_opacity_changed.connect(self.set_bar_opacity)
            self._settings_dialog.sensitivity_changed.connect(self.set_sensitivity)
            self._settings_dialog.exponent_changed.connect(self.set_exponent)
            self._settings_dialog.smoothing_changed.connect(self.set_smoothing)
            self._settings_dialog.color_changed.connect(self.apply_color_change)
            self._settings_dialog.presets_updated.connect(self.update_custom_presets)
            self._settings_dialog.active_preset_changed.connect(self.set_active_preset)
            self._settings_dialog.visualization_settings_changed.connect(self.update_visualization_settings)
            self._settings_dialog.viz_setting_changed.connect(self.set_viz_setting_value)

            self._settings_dialog.show()
        except Exception as e:
            logger.critical(f"Ошибка при открытии настроек: {e}", exc_info=True)
            QMessageBox.critical(self, self.tr("Error"), f"Failed to open settings:\n{e}")

    # --- Слоты для применения настроек из диалога ---
    # Эти слоты вызываются сигналами из SettingsDialog В РЕАЛЬНОМ ВРЕМЕНИ

    @Slot(str, float)
    def set_viz_setting_value(self, key, value):
        # Updates specific setting for CURRENT style (or we should receive style?)
        # SettingsDialog emits for active tab. 
        # If active tab == current style, update and repaint.
        # If not, just update profile (which is done via proxy in Dialog, but we need to trigger repaint if active)
        
        # Actually, SettingsDialog updates the proxy which refers to OUR profile dicts (via reference in show_settings_dialog proxy construction?)
        # Wait, I passed copies in show_settings_dialog proxy construction?
        # "visualization_0": self._visualization_profiles[0] -> This is a reference to the dict.
        # So SettingsDialog updates `self._visualization_profiles` directly!
        # So we just need to update().
        logger.info(f"Настройка (live): {key} = {value}")
        self.update()

    @Slot(bool)
    def set_always_on_top(self, enabled):
        if self._always_on_top != enabled:
            logger.info(f"Настройка (live): Поверх окон: {enabled}")
            self._always_on_top = enabled
            # Переустановка флагов окна требует скрытия/показа
            flags = self.windowFlags()
            if enabled:
                flags |= Qt.WindowType.WindowStaysOnTopHint
            else:
                flags &= ~Qt.WindowType.WindowStaysOnTopHint
            # Запоминаем видимость, чтобы восстановить
            is_visible = self.isVisible()
            if is_visible: self.hide()
            self.setWindowFlags(flags) # Применяем новые флаги
            if is_visible: self.show() # Показываем снова, если было видимо

    @Slot(bool)
    def set_enable_background(self, enabled):
        profile = self._visualization_profiles[self._visualization_style]
        if profile.get("enable_background") != enabled:
             logger.info(f"Настройка (live): Фон включен: {enabled}")
             profile["enable_background"] = enabled
             self._update_background_style()

    @Slot(int)
    def set_visualization_style(self, style):
        if self._visualization_style != style:
            logger.info(f"Настройка (live): Стиль визуализации: {style}")
            self._visualization_style = style

            # Apply settings for the new style
            profile = self._visualization_profiles[self._visualization_style]

            # 1. Update AudioThread parameters
            if self._audio_thread and self._audio_thread.isRunning():
                sens = profile.get("frequency_sensitivity", DEFAULT_FREQUENCY_SENSITIVITY)
                expo = profile.get("magnitude_exponent", DEFAULT_MAGNITUDE_EXPONENT)
                self._audio_thread.set_sensitivity(sens)
                self._audio_thread.set_exponent(expo)

            # 2. Update Background Image/Style
            bg_path = profile.get("background_image_path", "")
            enable_bg = profile.get("enable_background", DEFAULT_ENABLE_BACKGROUND)

            # Only load if enabled or if path exists (logic from _load_background_pixmap handles empty path)
            # Actually _load_background_pixmap clears it if path is empty.
            # If enable_bg is false, we might still want to load it so it's ready if toggled?
            # Or just update style.

            # Better to just load what is configured.
            self._load_background_pixmap(bg_path)
            self._update_background_style()

            # 3. Update active preset colors (for UI consistency if we used different presets per style)
            active_preset = profile.get("active_preset_name", self.tr("Default"))
            self._apply_preset_colors(active_preset)

            self.update() # Trigger repaint

    @Slot(str)
    def set_background_image(self, path):
        logger.info(f"Настройка (live): Путь к фону изменен на '{path}'")
        profile = self._visualization_profiles[self._visualization_style]
        profile["background_image_path"] = path
        self._load_background_pixmap(path)
        self._update_background_style()

    @Slot(float)
    def set_bar_opacity(self, opacity):
         opacity = max(0.0, min(opacity, 1.0))
         profile = self._visualization_profiles[self._visualization_style]
         if abs(profile.get("bar_opacity", DEFAULT_BAR_OPACITY) - opacity) > 1e-5:
             logger.info(f"Настройка (live): Прозрачность баров: {opacity:.2f}")
             profile["bar_opacity"] = opacity
             self.update()

    @Slot(int, int)
    def set_dimensions(self, width, height):
        profile = self._visualization_profiles[self._visualization_style]
        if profile.get("window_width") != width or profile.get("window_height") != height:
            logger.info(f"Настройка (live): Изменение размера окна: {width}x{height}")
            self.resize(width, height)
            profile["window_width"] = width
            profile["window_height"] = height

    @Slot(str)
    def _on_language_changed(self, lang_code):
        if self._language_code != lang_code:
            logger.info(f"Настройка (live): Выбран язык '{lang_code}', но применится после перезапуска.")

    @Slot(str)
    def set_language(self, lang_code):
        if self._language_code != lang_code:
            logger.info(f"Настройка (live): Выбран язык '{lang_code}', но применится после перезапуска.")

    @Slot(float)
    def set_sensitivity(self, value):
        value = max(0.01, min(value, 0.5))
        profile = self._visualization_profiles[self._visualization_style]
        if abs(profile.get("frequency_sensitivity", DEFAULT_FREQUENCY_SENSITIVITY) - value) > 1e-5:
            logger.info(f"Настройка (live): Чувствительность: {value:.3f}")
            profile["frequency_sensitivity"] = value
            self.sensitivity_changed.emit(value)

    @Slot(float)
    def set_exponent(self, value):
        value = max(0.1, min(value, 1.0))
        profile = self._visualization_profiles[self._visualization_style]
        if abs(profile.get("magnitude_exponent", DEFAULT_MAGNITUDE_EXPONENT) - value) > 1e-5:
            logger.info(f"Настройка (live): Компрессия (Экспонента): {value:.3f}")
            profile["magnitude_exponent"] = value
            self.exponent_changed.emit(value)

    @Slot(float)
    def set_smoothing(self, value):
         value = max(0.0, min(value, 0.95))
         profile = self._visualization_profiles[self._visualization_style]
         if abs(profile.get("smoothing_factor", DEFAULT_SMOOTHING_FACTOR) - value) > 1e-5:
             logger.info(f"Настройка (live): Сглаживание: {value:.3f}")
             profile["smoothing_factor"] = value

    @Slot(str, QColor)
    def apply_color_change(self, color_key, color):
        if color_key not in self.COLOR_KEYS: return

        if not isinstance(color, QColor) or not color.isValid():
            logger.warning(f"Предупреждение: Попытка применить невалидный цвет для ключа '{color_key}'")
            return

        profile = self._visualization_profiles[self._visualization_style]
        active_preset_name = profile.get("active_preset_name", self.tr("Default"))
        custom_presets = profile["custom_presets"]

        if active_preset_name not in custom_presets:
            logger.warning(f"Предупреждение: Активный пресет '{active_preset_name}' не найден при изменении цвета. Создание нового.")
            custom_presets[active_preset_name] = self._get_default_preset_colors_dict()

        preset_data = custom_presets[active_preset_name]
        current_color_str = preset_data.get(color_key)
        new_color_str = color.name(QColor.NameFormat.HexArgb)

        if current_color_str != new_color_str:
            preset_data[color_key] = new_color_str
            self._apply_preset_colors(active_preset_name) # Переприменяем пресет, чтобы обновить цвета

    @Slot(dict)
    def update_custom_presets(self, presets_dict):
        if isinstance(presets_dict, dict):
             logger.info(f"Окно (live): Обновление словаря пользовательских пресетов ({len(presets_dict)} шт.)")
             profile = self._visualization_profiles[self._visualization_style]
             profile["custom_presets"] = presets_dict
        else:
             logger.error("Ошибка: Получен неверный формат данных для обновления пресетов.")

    @Slot(str)
    def set_active_preset(self, preset_name):
        profile = self._visualization_profiles[self._visualization_style]
        if preset_name in profile["custom_presets"]:
             if profile.get("active_preset_name") != preset_name:
                 logger.info(f"Окно (live): Установка активного пресета: '{preset_name}'")
                 profile["active_preset_name"] = preset_name
                 self._apply_preset_colors(preset_name)
        elif preset_name == "" and not profile["custom_presets"]:
            logger.info("Окно (live): Нет активного пресета (все удалены).")
            profile["active_preset_name"] = ""
            self._apply_preset_colors(self.tr("Default"))
        else:
             logger.warning(f"Предупреждение: Попытка установить несуществующий активный пресет '{preset_name}'")


    @Slot(dict)
    def update_visualization_settings(self, settings):
        self._visualization_profiles[self._visualization_style]["visualization_settings"] = settings
        self.update()

    # --- Завершение работы ---
    def closeEvent(self, event):
        """Перехватываем событие закрытия окна (нажатие на крестик)."""
        print("Событие closeEvent перехвачено.")
        # Вместо закрытия приложения, скрываем окно
        self.toggle_visibility()
        event.ignore() # Игнорируем стандартное событие закрытия

    @Slot()
    def quit_app(self):
        """Слот для корректного завершения работы приложения."""
        print("Запрос на выход из приложения...")
        # Останавливаем таймер проверки
        self._error_check_timer.stop()

        # Останавливаем аудио поток
        if self._audio_thread and self._audio_thread.isRunning():
            print("Остановка аудио потока...")
            self._audio_thread.stop()
            print("Ожидание завершения аудио потока...")
            if not self._audio_thread.wait(1000): # Ждем до 1 секунды
                print("Предупреждение: Аудио поток не завершился штатно за 1 сек, терминируем.")
                self._audio_thread.terminate()
                self._audio_thread.wait() # Дожидаемся завершения после terminate
            self._audio_thread = None # Prevent restart logic
            print("Аудио поток остановлен.")
        else:
            print("Аудио поток не был запущен или уже остановлен.")

        # Скрываем иконку в трее
        if self._tray_icon:
            self._tray_icon.hide()
            self._tray_icon = None # Помогает сборщику мусора?

        # Закрываем диалог настроек, если он открыт (ВАЖНО: до сохранения настроек)
        if self._settings_dialog:
            print("Закрытие диалога настроек...")
            self._settings_dialog.close() # Закрываем окно
            self._settings_dialog = None

        # Сохраняем настройки ПЕРЕД выходом
        self._save_settings()

        print("Отправка сигнала quit_requested для завершения QApplication...")
        self.quit_requested.emit() # Сигнал для основного цикла приложения


# --- Точка входа ---
if __name__ == "__main__":
    logger.info("Запуск приложения...")
    # Настройка QApplication
    QApplication.setQuitOnLastWindowClosed(False) # Не выходить при закрытии последнего окна
    # Используем существующий экземпляр, если есть (например, в интерактивной среде)
    # или создаем новый
    app = QApplication.instance() or QApplication(sys.argv)
    g_app = app # Делаем экземпляр приложения глобальным для переводчика

    # Устанавливаем метаданные приложения (для QSettings)
    app.setApplicationName(APPLICATION_NAME)
    app.setOrganizationName(ORGANIZATION_NAME)

    # Устанавливаем иконку приложения (для окна и панели задач)
    # >>> ИЗМЕНЕНИЕ ДЛЯ ШАГА 3: Используем create_default_icon, которая использует resource_path <<<
    app.setWindowIcon(create_default_icon())

    # --- Предварительная проверка 'soundcard' ---
    try:
        logger.info("Проверка доступности библиотеки 'soundcard'...")
        # Пробуем получить списки устройств, чтобы вызвать инициализацию
        sc.all_speakers()
        sc.all_microphones(include_loopback=True)
        logger.info("'soundcard' доступен.")
    except Exception as e:
        logger.critical(f"Ошибка инициализации аудио: {e}", exc_info=True)
        # Показываем критическое сообщение ДО создания главного окна
        # Используем translate напрямую, т.к. окно еще не создано
        QMessageBox.critical(None, # Нет родителя
                             translate("main", "Audio Initialization Error"),
                             translate("main", "Failed to initialize 'soundcard' library.\n"
                                        "Ensure audio drivers are installed and devices are available.\n\n"
                                        "Error: {e}\n\nApplication will exit.").format(e=e))
        sys.exit(1) # Выходим, если аудио подсистема не работает

    # --- Создание главного окна ---
    visualizer = None # Инициализируем переменную
    try:
        logger.info("Создание окна визуализатора...")
        visualizer = VisualizerWindow()
        logger.info("Окно визуализатора создано.")
    except Exception as e:
         logger.critical(f"Ошибка создания окна: {e}", exc_info=True)
         # Показываем критическое сообщение, если окно не создалось
         QMessageBox.critical(None, # Нет родителя
                              translate("main", "Window Creation Error"),
                              translate("main", "Failed to create the visualizer window.\n\n"
                                         "Error: {e}\n\nApplication will exit.").format(e=e))
         import traceback
         traceback.print_exc() # Печатаем traceback в консоль
         sys.exit(1) # Выходим

    # --- Подключение сигнала выхода ---
    # Соединяем сигнал quit_requested от окна со слотом quit() приложения
    if visualizer: # Убедимся, что visualizer был создан
        visualizer.quit_requested.connect(app.quit)
    else:
         logger.critical("Критическая ошибка: Экземпляр VisualizerWindow не был создан.")
         sys.exit(1)

    # --- Запуск основного цикла приложения ---
    logger.info("Запуск основного цикла приложения (app.exec())...")
    exit_code = app.exec()
    logger.info(f"Приложение завершено с кодом выхода: {exit_code}")
    sys.exit(exit_code) # Завершаем скрипт с кодом выхода приложения