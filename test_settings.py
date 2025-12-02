
import sys
import logging
from PySide6.QtWidgets import QApplication
from visualizer import SettingsDialog, DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT, DEFAULT_FREQUENCY_SENSITIVITY, DEFAULT_MAGNITUDE_EXPONENT, DEFAULT_SMOOTHING_FACTOR, DEFAULT_BAR_OPACITY, DEFAULT_ENABLE_BACKGROUND, DEFAULT_BACKGROUND_IMAGE_PATH, DEFAULT_BAR_SPACING, DEFAULT_BAR_CORNER_RADIUS, DEFAULT_VISUALIZATION_STYLE, DEFAULT_NUM_BARS, DEFAULT_MIN_BAR_HEIGHT, DEFAULT_MAX_BAR_HEIGHT_FACTOR, DEFAULT_MIN_FREQUENCY, DEFAULT_MAX_FREQUENCY, DEFAULT_COLOR_ZERO, DEFAULT_COLOR_MID, DEFAULT_COLOR_PEAK, DEFAULT_COLOR_ERROR, DEFAULT_COLOR_BG
from PySide6.QtGui import QColor

# Mocking translation
def translate(context, text):
    return text

# Setup basic logging
logging.basicConfig(level=logging.DEBUG)

def test():
    app = QApplication(sys.argv)
    
    # Create a dummy settings proxy similar to what VisualizerWindow does
    settings_proxy = {
        "always_on_top": False,
        "click_through_enabled": False,
        "language": "en",
        "visualization_style": 0,
        "visualization_settings": {}
    }
    
    # Mock visualization profiles
    for i in range(3):
        settings_proxy[f"visualization_{i}/enable_background"] = False
        settings_proxy[f"visualization_{i}/background_image_path"] = ""
        settings_proxy[f"visualization_{i}/active_preset_name"] = "Default"
        settings_proxy[f"visualization_{i}/last_image_dir"] = ""
        settings_proxy[f"visualization_{i}/frequency_sensitivity"] = DEFAULT_FREQUENCY_SENSITIVITY
        settings_proxy[f"visualization_{i}/magnitude_exponent"] = DEFAULT_MAGNITUDE_EXPONENT
        settings_proxy[f"visualization_{i}/smoothing_factor"] = DEFAULT_SMOOTHING_FACTOR
        
        # Mock viz settings
        settings_proxy["visualization_settings"][i] = {
            "bar_spacing": DEFAULT_BAR_SPACING,
            "bar_corner_radius": DEFAULT_BAR_CORNER_RADIUS,
            "enable_bloom": True,
            "inner_radius_factor": 0.1,
            "bar_spacing_angle": 1.0,
            "line_thickness": 2
        }

    custom_presets = {
        "Default": {
            "zero": "#32323C",
            "mid": "#A0A0AF",
            "peak": "#FFFFF0",
            "error": "#C83C3C",
            "bg": "#00000000"
        }
    }

    try:
        print("Attempting to create SettingsDialog...")
        dialog = SettingsDialog(settings_proxy, custom_presets, "Default")
        print("SettingsDialog created successfully.")
        # dialog.show() # Don't show, just init is enough to test crash
    except Exception as e:
        print(f"FAILED to create SettingsDialog: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test()
