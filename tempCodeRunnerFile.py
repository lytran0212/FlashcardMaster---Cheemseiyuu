import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import threading
import time
from PIL import Image, ImageTk
import numpy as np
from typing import List, Dict, Any, Tuple
# Import advanced search engine
from advanced_search_engine import AdvancedJMdictSearch
# Import enhanced parser
from enhanced_jmdict_parser import EnhancedJMdictParser
# Import cutlet for kana to romaji conversion
try:
    import cutlet
    katsu = cutlet.Cutlet()
    katsu.use_foreign_spelling = False  # Use Japanese spelling for foreign words
    CUTLET_AVAILABLE = True
    print("✅ Cutlet initialized successfully")
except Exception as e:
    CUTLET_AVAILABLE = False
    katsu = None
    print(f"⚠️ Warning: cutlet not available - {e}")
    print("Using simple romaji mapping instead")
# Try to import pyautogui, but handle X11 display errors
try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except Exception as e:
    print(f"Warning: pyautogui not available: {e}")
    PYAUTOGUI_AVAILABLE = False

def safe_pyautogui_size():
    """Safely get screen size with fallback"""
    if PYAUTOGUI_AVAILABLE:
        try:
            return pyautogui.size()
        except:
            pass
    return 1920, 1080  # Default fallback

def safe_pyautogui_screenshot(region=None):
    """Safely take screenshot with fallback"""
    if PYAUTOGUI_AVAILABLE:
        try:
            if region:
                return pyautogui.screenshot(region=region)
            else:
                return pyautogui.screenshot()
        except:
            pass
    # Return a black image as fallback
    from PIL import Image
    if region:
        return Image.new('RGB', (region[2], region[3]), color='black')
    else:
        return Image.new('RGB', (1920, 1080), color='black')
import datetime
import tempfile
import cv2  # Sử dụng OpenCV thay thế pyscreenrec
import platform
import subprocess
import queue
# Try to import sounddevice with fallback
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except Exception as e:
    print(f"Warning: sounddevice not available: {e}")
    SOUNDDEVICE_AVAILABLE = False
    # Create a dummy sd module for fallback
    class DummySoundDevice:
        def rec(self, *args, **kwargs):
            return [[0.0, 0.0]]  # Return silent audio
        def wait(self, *args, **kwargs):
            pass
        def check_input_settings(self, *args, **kwargs):
            return None
    sd = DummySoundDevice()
import wave

# Kiểm tra tính khả dụng của PyAudio cho ghi âm hệ thống
try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
    print("PyAudio available for system audio recording")
except ImportError:
    PYAUDIO_AVAILABLE = False
    print("PyAudio not available - system audio recording disabled")

# Ghi chú: Ứng dụng có thể phát âm thanh khi chạy trong môi trường Visual Studio Code
# Chúng ta sẽ sử dụng VLC cho việc phát video với âm thanh
import sys
import pygame  # Dùng pygame để phát âm thanh (backup)

# Import VLC for video playback
try:
    import vlc
    VLC_AVAILABLE = True
    print("VLC Python bindings available")
except ImportError:
    VLC_AVAILABLE = False
    print("VLC Python bindings not available - falling back to OpenCV+pygame")

# Biến toàn cục để lưu trạng thái pygame
PYGAME_AVAILABLE = False
PYGAME_MIXER_AVAILABLE = False
NO_AUDIO_DEVICE = False  # Biến để theo dõi khi không có thiết bị âm thanh

try:
    # Khởi tạo pygame nếu chưa được khởi tạo
    if not pygame.get_init():
        pygame.init()
        print("Pygame initialized successfully")
    PYGAME_AVAILABLE = True

    # Thử khởi tạo mixer nếu chưa được khởi tạo
    try:
        if not pygame.mixer.get_init():
            # Thử với các tham số khác nhau để khởi tạo mixer
            try_options = [
                {"frequency": 44100, "size": -16, "channels": 2, "buffer": 512},
                {"frequency": 22050, "size": -16, "channels": 1, "buffer": 1024},
                {"frequency": 16000, "size": -16, "channels": 1, "buffer": 2048},
                {"frequency": 44100, "size": -16, "channels": 1, "buffer": 4096}  # Thêm tùy chọn với buffer lớn hơn
            ]

            # Thử từng cấu hình cho đến khi thành công
            mixer_initialized = False
            for options in try_options:
                try:
                    pygame.mixer.init(**options)
                    print(f"Khởi tạo pygame mixer thành công với: {options}")
                    mixer_initialized = True
                    PYGAME_MIXER_AVAILABLE = True
                    break
                except Exception as e:
                    print(f"Không thể khởi tạo pygame mixer với: {options} - Lỗi: {e}")
                    continue

            if not mixer_initialized:
                print("Không thể khởi tạo pygame mixer với bất kỳ cấu hình nào. Tiếp tục với hỗ trợ âm thanh hạn chế.")
                PYGAME_MIXER_AVAILABLE = False
        else:
            PYGAME_MIXER_AVAILABLE = True
            print("Pygame mixer đã được khởi tạo trước đó")

    except Exception as e:
        print(f"Lỗi khi khởi tạo pygame mixer: {e}")
        PYGAME_MIXER_AVAILABLE = False
except Exception as e:
    print(f"Lỗi khi khởi tạo pygame: {e}")
    PYGAME_AVAILABLE = False
    PYGAME_MIXER_AVAILABLE = False

# Hàm kiểm tra máy có thiết bị âm thanh không
def check_audio_devices():
    """Kiểm tra xem máy tính có thiết bị âm thanh không"""
    global NO_AUDIO_DEVICE

    if NO_AUDIO_DEVICE:
        return False

    if PYGAME_MIXER_AVAILABLE:
        return True

    # Kiểm tra lại bằng PyAudio
    try:
        import pyaudio
        p = pyaudio.PyAudio()

        # Kiểm tra có thiết bị nào không
        device_count = p.get_device_count()
        p.terminate()

        if device_count > 0:
            return True
        else:
            NO_AUDIO_DEVICE = True
            return False
    except:
        # Kiểm tra bằng sounddevice
        try:
            im