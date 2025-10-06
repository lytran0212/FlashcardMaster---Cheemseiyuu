import importlib

libs = [
    "PIL", "numpy", "cv2", "pygame", "cutlet", "pyautogui", "sounddevice", "pyaudio", "vlc",
    "tqdm", "pykakasi", "fugashi", "ipadic", "jaconv", "jamdict", "sudachipy", "sudachidict_core"
]

for lib in libs:
    try:
        importlib.import_module(lib)
        print(f"✅ {lib} đã được cài")
    except ImportError:
        print(f"❌ {lib} CHƯA được cài")