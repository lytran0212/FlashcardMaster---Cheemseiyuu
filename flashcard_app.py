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
            import sounddevice as sd
            devices = sd.query_devices()
            if len(devices) > 0:
                return True
            else:
                NO_AUDIO_DEVICE = True
                return False
        except:
            # Nếu không kiểm tra được, giả định không có thiết bị
            NO_AUDIO_DEVICE = True
            return False

# Hàm trợ giúp về âm thanh cho video
def has_audio_track(video_path):
    """Kiểm tra xem video có track âm thanh không bằng ffmpeg"""
    try:
        if not video_path or not os.path.exists(video_path):
            return False

        # Sử dụng ffmpeg để kiểm tra track âm thanh
        cmd = [FFMPEG_PATH, "-i", video_path, "-hide_banner"]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3)

        # Tìm dòng có "Audio" trong output của ffmpeg
        output = result.stderr.decode("utf-8", errors="ignore")
        return "Audio" in output or "audio" in output
    except Exception as e:
        print(f"Lỗi khi kiểm tra audio: {e}")
        return False

# Đường dẫn tuyệt đối đến ffmpeg.exe
# Thử nhiều đường dẫn có thể cho ffmpeg
def find_ffmpeg():
    # Danh sách các đường dẫn có thể
    possible_paths = [
        'ffmpeg',                                                      # Sử dụng PATH nếu có
        'D:\\ffmpeg-n6.1-latest-win64-gpl-shared-6.1\\bin\\ffmpeg.exe',  # Đường dẫn được cung cấp bởi người dùng
        'D:\\ffmpeg-7.1.1\\bin-shared\\x64\\bin.win64\\ffmpeg.exe',     # Đường dẫn gốc
        'D:\\ffmpeg-7.1.1\\bin\\ffmpeg.exe',                           # Thư mục bin thông thường
        'D:\\ffmpeg-7.1.1\\ffmpeg.exe'                                 # Thư mục gốc
    ]

    # Kiểm tra từng đường dẫn
    for path in possible_paths:
        try:
            # Nếu chỉ là tên lệnh, thử kiểm tra trong PATH
            if path == 'ffmpeg':
                result = subprocess.run(['ffmpeg', '-version'], 
                                      stdout=subprocess.PIPE, 
                                      stderr=subprocess.PIPE,
                                      timeout=3)
                if result.returncode == 0:
                    print(f"Tìm thấy ffmpeg trong PATH")
                    return path
            # Nếu là đường dẫn đầy đủ, kiểm tra file có tồn tại không
            else:
                if os.path.exists(path):
                    print(f"Tìm thấy ffmpeg tại: {path}")
                    return path
        except Exception as e:
            continue

    # Nếu không tìm thấy, trả về giá trị mặc định 'ffmpeg' (ưu tiên dùng từ PATH)
    print("Không tìm thấy ffmpeg ở bất kỳ vị trí nào, sử dụng giá trị mặc định 'ffmpeg'")
    return 'ffmpeg'

# Tìm đường dẫn ffmpeg
FFMPEG_PATH = find_ffmpeg()

class FlashcardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cheemsme Learning App")
        self.root.geometry("1000x700")
        self.root.minsize(900, 600)

        # Đặt icon cho cửa sổ ứng dụng (thay thế logo lông vũ)
        try:
            # Tìm icon trong thư mục gốc hoặc thư mục hiện tại
            icon_paths = [
                os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "generated-icon.png"),  # Thư mục gốc
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated-icon.png"),  # Thư mục Cheemsme
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "cheemsmee.png")  # Thư mục images
            ]

            icon_found = False
            for icon_path in icon_paths:
                if os.path.exists(icon_path):
                    # Tải hình ảnh và đặt làm icon cho cửa sổ
                    icon_img = Image.open(icon_path)
                    icon_photo = ImageTk.PhotoImage(icon_img)
                    self.root.iconphoto(True, icon_photo)
                    print(f"Đã đặt icon từ: {icon_path}")
                    icon_found = True
                    # Lưu tham chiếu để tránh garbage collection
                    self.icon_photo = icon_photo
                    break

            if not icon_found:
                print("Không tìm thấy icon, sử dụng icon mặc định")

        except Exception as e:
            print(f"Lỗi khi đặt icon cho ứng dụng: {e}")

        # Không sử dụng phím tắt A và S cho ghi hình nữa

        # Thiết lập biến
        self.flashcards = []
        self.current_index = 0
        self.is_recording = False
        self.recorder = None
        self.recording_thread = None
        self.temp_video_path = ""
        self.floating_widget = None  # Floating control widget
        
        # Video upload directory settings
        self.default_video_dir = r"D:\download"  # Default directory
        self.last_video_dir = self.default_video_dir  # Track last used directory

        # Initialize segmentation attributes with position mapping
        self.segments = []
        self.selected_segments = []
        self.segment_buttons = []
        self.segment_mappings = {}  # Position mapping from Sudachi tokenizer
        self.selected_segments_with_real_positions = []  # Position-aware selected segments

        # Initialize Enhanced JMdict Parser
        self.enhanced_parser = EnhancedJMdictParser(debug_mode=False)
        print("✅ Enhanced JMdict Parser initialized")

        # Biến lưu trạng thái hiển thị của các thành phần

        # Initialize theme system
        self.current_theme = "light"  # light or dark
        self.theme_colors = {
            "light": {
                "bg": "#ffffff",
                "fg": "#000000",
                "entry_bg": "#ffffff",
                "entry_fg": "#000000",
                "button_bg": "#f0f0f0",
                "button_fg": "#000000",
                "frame_bg": "#eaeae4", #hầu hết nền bao gồm cả JMdict
                "text_bg": "#ffffff",
                "text_fg": "#000000",
                "accent_fg": "#0066cc",  # Xanh đậm cho accent text
                "canvas_bg": "#eaeae4",  # Màu nền canvas segments
                # JMdict lookup specific colors
                "lookup_original_bg": "lightyellow",  # Nền vàng cho original text
                "lookup_main_fg": "darkred",          # Đỏ đậm cho main entry
                "lookup_blue_fg": "darkblue",         # Giữ darkblue
                "lookup_green_fg": "darkred",         # Đỏ đậm cho hán việt
                "lookup_gray_fg": "gray",             # Giữ gray
                "lookup_navy_fg": "navy",             # Giữ navy
                # Kanji analysis specific colors
                "kanji_title_fg": "darkblue",         # darkblue in light mode
                "kanji_blue_fg": "blue",              # blue in light mode
                "kanji_text_bg": "lightyellow",       # lightyellow in light mode
                "kanji_stats_fg": "darkgreen",        # darkgreen in light mode
                "kanji_main_fg": "darkred",           # darkred in light mode
                "kanji_error_fg": "red",              # red in light mode
                "kanji_window_bg": "#ffffff",         # white window background
                "kanji_meanings_bg": "white"          # white meanings text background
            },
            "dark": {
                "bg": "#16171f",
                "fg": "#ffffff",
                "entry_bg": "#23252f", 
                "entry_fg": "#cdcebe",
                "button_bg": "#23252f",
                "button_fg": "#d7dac1",
                "frame_bg": "#23252f",
                "text_bg": "#16171f",
                "text_fg": "#ffff99",  # Vàng nhạt cho text
                "accent_fg": "#87ceeb",  # Xanh nhạt cho accent text
                "canvas_bg": "#23252f",  # Màu nền canvas segments
                # JMdict lookup specific colors - user specified mappings
                "lookup_original_bg": "#2a2d3a",  # Nền tối cho original text
                "lookup_main_fg": "#6ed0d0",      # Darkred -> cyan cho main entry
                "lookup_blue_fg": "#cdbf72",      # darkblue -> #cdbf72
                "lookup_green_fg": "#c28b50",     # Đỏ đậm -> cam cho hán việt
                "lookup_gray_fg": "#cccccc",      # gray -> #cccccc
                "lookup_navy_fg": "#cdbf72",      # navy -> #cdbf72 (user choice)
                # Kanji analysis specific colors
                "kanji_title_fg": "#cdbf72",      # darkblue -> #cdbf72
                "kanji_blue_fg": "#cdbf72",       # blue -> #cdbf72
                "kanji_text_bg": "lightyellow",   # white -> lightyellow
                "kanji_stats_fg": "#6ed0d0",      # darkgreen -> cyan-like
                "kanji_main_fg": "#ff6b6b",       # darkred -> light red
                "kanji_error_fg": "#ff9999",      # red -> light red
                "kanji_window_bg": "#16171f",     # window background
                "kanji_meanings_bg": "lightyellow" # meanings text background
            }
        }

        # Initialize advanced search engine
        self.advanced_search = AdvancedJMdictSearch()
        self._search_engine_loaded = False

        # View mode for dictionary lookup (True=Treeview, False=Canvas)
        # Load saved preference or default to Canvas mode
        self.use_treeview_mode = self._load_view_mode_preference()
        self.show_original_text = tk.BooleanVar(value=True)
        self.show_romaji = tk.BooleanVar(value=True)
        self.show_hanviet = tk.BooleanVar(value=True)
        self.show_meaning = tk.BooleanVar(value=True)
        self.show_notes = tk.BooleanVar(value=True)

        # Tạo frame chính
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # Tạo giao diện - thay đổi thứ tự
        self.create_toolbar()  # Di chuyển toolbar lên trên cùng

        # Tạo frame chứa cả form và display có thể điều chỉnh bằng PanedWindow
        self.content_paned = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.content_paned.pack(fill=tk.BOTH, expand=True)

        # Tạo các thành phần giao diện
        self.create_flashcard_form()
        self.create_flashcard_display()

        # Tải dữ liệu nếu có
        self.load_flashcards()

        # Tạo floating widget
        self.create_floating_widget()

        # Initialize test window
        self.test_window = None

        # Áp dụng theme mặc định
        self.apply_theme()

    def create_toolbar(self):
        """Tạo thanh công cụ với các nút chức năng"""
        toolbar = ttk.Frame(self.main_frame)
        toolbar.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))

        # Left-side buttons
        ttk.Button(toolbar, text="New Deck", command=self.new_deck).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Save Deck", command=self.save_deck).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Load Deck", command=self.load_deck).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Flashcard List", command=self.show_flashcard_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Delete Card", command=self.delete_current_card).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Recording Widget", command=self.show_floating_widget).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="📝 Test", command=self.open_test_window).pack(side=tk.LEFT, padx=5)

        # Dark mode toggle
        self.theme_btn = ttk.Button(toolbar, text="🌙 Dark Mode", command=self.toggle_theme)
        self.theme_btn.pack(side=tk.LEFT, padx=5)

        # Review button
        self.review_btn = ttk.Button(toolbar, text="Review", command=self.open_review_window)
        self.review_btn.pack(side=tk.LEFT, padx=5)

        # Right-side navigation area (card counter + cheems)
        navigation = ttk.Frame(toolbar)
        navigation.pack(side=tk.RIGHT)

        # Try loading Cheems image, fallback to emoji button
        try:
            script_dir = os.path.dirname(os.path.realpath(__file__))
            cheems_img_path = os.path.join(script_dir, 'images', 'cheemsmee.png')
            if os.path.exists(cheems_img_path):
                cheems_img = Image.open(cheems_img_path)
                cheems_img = cheems_img.resize((48, 48), Image.LANCZOS)
                self.cheems_photo = ImageTk.PhotoImage(cheems_img)
                cheems_button = ttk.Button(navigation, image=self.cheems_photo, command=self.show_cheems_notification)
                cheems_button.pack(side=tk.RIGHT, padx=5)
            else:
                cheems_button = ttk.Button(navigation, text="🐕", command=self.show_cheems_notification, width=2)
                cheems_button.pack(side=tk.RIGHT, padx=5)
        except Exception as e:
            cheems_button = ttk.Button(navigation, text="🐕", command=self.show_cheems_notification, width=2)
            cheems_button.pack(side=tk.RIGHT, padx=5)
            print(f"Lỗi khi tải hình ảnh Cheems: {e}")

        self.card_counter = ttk.Label(navigation, text="0/0")
        self.card_counter.pack(side=tk.LEFT, padx=10)

        self.update_navigation_state()


    def open_review_window(self):
        """Open a vertical popup window to review segments collected so far."""
        # Collect all segments from existing flashcards' selectedSegments or segments lists
        review_items = []  # each item: {text, romaji, hanviet, meaning}

        # Gather from current in-memory flashcards
        for card_index, card in enumerate(getattr(self, 'flashcards', [])):
            if not isinstance(card, dict):
                continue

            sel = card.get('selectedSegments')

            # Case: selectedSegments is a dict with 'selected_text'
            if isinstance(sel, dict):
                # selected_text is the simple list of strings (most common)
                if sel.get('selected_text'):
                    segment_meanings_map = card.get('segmentMeanings', {}) or {}
                    for i, txt in enumerate(sel.get('selected_text')):
                        # per-segment meaning: priority -> selected_meanings list -> segmentMeanings map
                        meaning_val = ''
                        if isinstance(sel.get('selected_meanings'), (list, tuple)):
                            try:
                                meaning_val = sel.get('selected_meanings')[i] or ''
                            except Exception:
                                meaning_val = ''
                        if not meaning_val and segment_meanings_map:
                            try:
                                key = self._normalize_segment_for_display(str(txt))
                                meaning_val = segment_meanings_map.get(key) or segment_meanings_map.get(str(txt)) or ''
                            except Exception:
                                meaning_val = ''
                        review_items.append({'text': str(txt), 'romaji': '', 'hanviet': '', 'meaning': meaning_val, 'video': card.get('gifUrl') or card.get('video') or '', 'card_index': card_index})
                    continue

                # selected_segments may be list of dicts with meta
                if sel.get('selected_segments'):
                    for seg in sel.get('selected_segments'):
                        if isinstance(seg, dict):
                            text = seg.get('text') or seg.get('surface') or seg.get('surface_form') or ''
                            review_items.append({
                                'text': text,
                                'romaji': seg.get('romaji', '') or '',
                                'hanviet': seg.get('hanviet', '') or '',
                                'meaning': seg.get('meaning', '') or '',
                                'video': card.get('gifUrl') or card.get('video') or ''
                            })
                        else:
                            review_items.append({'text': str(seg), 'romaji': '', 'hanviet': '', 'meaning': '', 'video': card.get('gifUrl') or card.get('video') or '', 'card_index': card_index})
                    continue

                # all_segments + selected_indices
                if sel.get('all_segments') and sel.get('selected_indices'):
                    all_segs = sel.get('all_segments', [])
                    segment_meanings_map = card.get('segmentMeanings', {}) or {}
                    for idx in sel.get('selected_indices', []):
                        try:
                            stext = all_segs[idx]
                        except Exception:
                            continue
                        meaning_val = ''
                        if isinstance(sel.get('all_meanings'), (list, tuple)):
                            try:
                                meaning_val = sel.get('all_meanings')[idx] or ''
                            except Exception:
                                meaning_val = ''
                        if not meaning_val and segment_meanings_map:
                            try:
                                key = self._normalize_segment_for_display(str(stext))
                                meaning_val = segment_meanings_map.get(key) or segment_meanings_map.get(str(stext)) or ''
                            except Exception:
                                meaning_val = ''
                        review_items.append({'text': str(stext), 'romaji': '', 'hanviet': '', 'meaning': meaning_val, 'video': card.get('gifUrl') or card.get('video') or '', 'card_index': card_index})
                    continue

            # Case: selectedSegments is a list (legacy) or tuple
            if isinstance(sel, (list, tuple)) and sel:
                segment_meanings_map = card.get('segmentMeanings', {}) or {}
                for seg in sel:
                    if isinstance(seg, dict):
                        text = seg.get('text') or seg.get('surface') or ''
                        meaning_val = seg.get('meaning', '') or ''
                        if not meaning_val and segment_meanings_map:
                            try:
                                key = self._normalize_segment_for_display(str(text))
                                meaning_val = segment_meanings_map.get(key) or segment_meanings_map.get(str(text)) or ''
                            except Exception:
                                meaning_val = ''
                        review_items.append({'text': text, 'romaji': seg.get('romaji', ''), 'hanviet': seg.get('hanviet', ''), 'meaning': meaning_val, 'video': card.get('gifUrl') or card.get('video') or '', 'card_index': card_index})
                    else:
                        meaning_val = ''
                        if segment_meanings_map:
                            try:
                                key = self._normalize_segment_for_display(str(seg))
                                meaning_val = segment_meanings_map.get(key) or segment_meanings_map.get(str(seg)) or ''
                            except Exception:
                                meaning_val = ''
                        review_items.append({'text': str(seg), 'romaji': '', 'hanviet': '', 'meaning': meaning_val, 'video': card.get('gifUrl') or card.get('video') or '', 'card_index': card_index})
                continue

            # Fallback: check other common keys
            if card.get('segments') and isinstance(card.get('segments'), list):
                segment_meanings_map = card.get('segmentMeanings', {}) or {}
                for seg in card.get('segments'):
                    meaning_val = ''
                    if segment_meanings_map:
                        try:
                            key = self._normalize_segment_for_display(str(seg))
                            meaning_val = segment_meanings_map.get(key) or segment_meanings_map.get(str(seg)) or ''
                        except Exception:
                            meaning_val = ''
                    review_items.append({'text': str(seg), 'romaji': '', 'hanviet': '', 'meaning': meaning_val, 'video': card.get('gifUrl') or card.get('video') or '', 'card_index': card_index})

        # Also include any currently composed selected segments in the active form
        # self.selected_segments contains indices into self.segments
        if getattr(self, 'segments', None) and getattr(self, 'selected_segments', None):
            # Use temp_video_path / combined_video_path as the preview video for unsaved card
            tmp_vid = getattr(self, 'temp_video_path', None) or getattr(self, 'combined_video_path', None) or ''
            for idx in self.selected_segments:
                try:
                    txt = self.segments[idx]
                    review_items.append({'text': str(txt), 'romaji': '', 'hanviet': '', 'meaning': '', 'video': tmp_vid, 'card_index': -1})
                except Exception:
                    continue

        # If still empty, notify user
        if not review_items:
            messagebox.showinfo("Review", "No segments available to review.")
            return

        # Create popup (vertical layout: details on top, video on bottom)
        self.review_window = tk.Toplevel(self.root)
        self.review_window.title("Segment Review")
        self.review_window.geometry("760x700")  # Increased height for vertical layout
        self.review_window.transient(self.root)

        # Keep index
        self._review_index = 0
        self._review_items = review_items

        # Main vertical container
        main_container = ttk.Frame(self.review_window, padding=8)
        main_container.pack(fill=tk.BOTH, expand=True)

        # Top section: details (segment text + details + nav)
        details_section = ttk.Frame(main_container)
        details_section.pack(fill=tk.BOTH, expand=True)

        # Add segment counter at the top left
        counter_frame = ttk.Frame(details_section)
        counter_frame.pack(fill=tk.X, pady=(5, 0))
        self.segment_counter_label = ttk.Label(counter_frame, text="Segment 0/0", font=("Arial", 10, "bold"))
        self.segment_counter_label.pack(side=tk.LEFT, anchor=tk.W)

        self.review_segment_label = ttk.Label(details_section, text="", font=("Arial", 24, "bold"), wraplength=700, justify="center")
        self.review_segment_label.pack(pady=(5, 20), fill=tk.X)

        details_frame = ttk.LabelFrame(details_section, text="Details", padding=8)
        details_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(details_frame, text="Romaji:", font=("Arial", 12)).pack(anchor=tk.W, pady=(6, 0))
        self.review_romaji = ttk.Label(details_frame, text="", wraplength=700, font=("Arial", 14))
        self.review_romaji.pack(anchor=tk.W, pady=(0, 6))

        ttk.Label(details_frame, text="Hán Việt:", font=("Arial", 12)).pack(anchor=tk.W, pady=(6, 0))
        self.review_hanviet = ttk.Label(details_frame, text="", wraplength=700, font=("Arial", 14))
        self.review_hanviet.pack(anchor=tk.W, pady=(0, 6))

        ttk.Label(details_frame, text="Meaning:", font=("Arial", 12)).pack(anchor=tk.W, pady=(6, 0))
        self.review_meaning = ttk.Label(details_frame, text="", wraplength=700, font=("Arial", 14))
        self.review_meaning.pack(anchor=tk.W, pady=(0, 6))
        
        # Card reference section
        card_ref_frame = ttk.Frame(details_frame)
        card_ref_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(card_ref_frame, text="Card:", font=("Arial", 12)).pack(side=tk.LEFT, padx=(0, 5))
        self.review_card_number = ttk.Label(card_ref_frame, text="", font=("Arial", 14, "bold"))
        self.review_card_number.pack(side=tk.LEFT, padx=(0, 10))
        
        self.review_open_card_btn = ttk.Button(card_ref_frame, text="Open Card", command=self._open_card_from_review)
        self.review_open_card_btn.pack(side=tk.LEFT)
        
        # Video controls directly under the card reference section
        video_controls_frame = ttk.Frame(details_frame)
        video_controls_frame.pack(fill=tk.X, pady=(5, 0))
        
        # Video controls for review preview
        review_vid_controls = ttk.Frame(video_controls_frame)
        review_vid_controls.pack(side=tk.LEFT, fill=tk.X)
        
        # Play/Pause will call _review_play_video if not started, or toggle if started
        self.review_play_pause_btn = ttk.Button(review_vid_controls, text="▶️ Play", command=self._review_toggle_play)
        self.review_play_pause_btn.pack(side=tk.LEFT, padx=4)

        self.review_restart_btn = ttk.Button(review_vid_controls, text="🔄 Restart", command=self._review_restart)
        self.review_restart_btn.pack(side=tk.LEFT, padx=4)

        # Open external fallback
        self.review_open_external = ttk.Button(review_vid_controls, text="🔊 Open External", command=lambda: self.open_external_video(getattr(self, '_current_review_video_path', None)))
        self.review_open_external.pack(side=tk.LEFT, padx=4)
        
        # Add list button for segments dropdown
        self.review_list_btn = ttk.Button(review_vid_controls, text="📋 List", command=self._show_segments_dropdown)
        self.review_list_btn.pack(side=tk.LEFT, padx=4)
        
        # Video info label (right side of controls)
        self.review_video_info = ttk.Label(video_controls_frame, text="No video", anchor="center")
        self.review_video_info.pack(side=tk.RIGHT, fill=tk.X, expand=True, pady=(0, 0))
        
        # Add video frame below the controls
        video_frame = ttk.Frame(details_frame)
        video_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        # Navigation buttons at the very bottom
        nav_frame = ttk.Frame(details_section)
        nav_frame.pack(fill=tk.X, pady=(12, 0))

        self.review_prev_btn = ttk.Button(nav_frame, text="Previous", command=lambda: self.next_review_item(-1))
        self.review_prev_btn.pack(side=tk.LEFT, padx=5)

        self.review_next_btn = ttk.Button(nav_frame, text="Next", command=lambda: self.next_review_item(1))
        self.review_next_btn.pack(side=tk.RIGHT, padx=5)

        # Video frame with no height restriction
        self.review_video_frame = tk.Frame(video_frame, bg='black')
        self.review_video_frame.pack(fill=tk.BOTH, expand=True)
        # No pack_propagate(False) to allow the video frame to resize

        # Attach close handler and show first item
        try:
            self.review_window.protocol("WM_DELETE_WINDOW", self._close_review_window)
        except Exception:
            pass

        # initialize current review video path
        self._current_review_video_path = None

        # Show first item
        self._show_review_item(0)

    def _show_review_item(self, index):
        """Display review item at index (wraps around)."""
        if not hasattr(self, '_review_items') or not self._review_items:
            return

        index = index % len(self._review_items)
        self._review_index = index
        item = self._review_items[index]
        
        # Update segment counter in the top-left corner
        total_segments = len(self._review_items)
        self.segment_counter_label.config(text=f"Segment {index + 1}/{total_segments}")

        # Update main segment label (first view is segment text)
        self.review_segment_label.config(text=item.get('text', ''))

        # Update details (use helper functions as fallback)
        romaji_text = item.get('romaji') or ''
        if not romaji_text:
            try:
                romaji_text = self._get_romaji_for_word(item.get('text', '')) or ''
            except Exception:
                romaji_text = ''

        hanviet_text = item.get('hanviet') or ''
        if not hanviet_text:
            try:
                hanviet_text = self._get_hanviet_for_word(item.get('text', '')) or ''
            except Exception:
                hanviet_text = ''

        self.review_romaji.config(text=romaji_text)
        self.review_hanviet.config(text=hanviet_text)
        self.review_meaning.config(text=item.get('meaning', '') or '')
        
        # Update card reference and Open button state
        card_index = item.get('card_index', -1)
        if card_index >= 0:
            self.review_card_number.config(text=f"{card_index + 1}")
            self.review_open_card_btn.config(state=tk.NORMAL)
        else:
            self.review_card_number.config(text="Not saved")
            self.review_open_card_btn.config(state=tk.DISABLED)

        # Stop any review preview playback and load this item's video into preview
        try:
            # stop previous preview playback
            try:
                self._review_stop_video()
            except Exception:
                pass

            vid = item.get('video') or ''
            if vid and os.path.exists(vid):
                self._current_review_video_path = vid
                self.review_video_info.config(text=os.path.basename(vid))
                self.review_play_pause_btn.config(text="▶️ Play")
            else:
                self._current_review_video_path = None
                self.review_video_info.config(text="No video")
                self.review_play_pause_btn.config(text="▶️ Play")
        except Exception:
            pass

        # Update prev/next state
        if len(self._review_items) <= 1:
            self.review_prev_btn.config(state=tk.DISABLED)
            self.review_next_btn.config(state=tk.DISABLED)
        else:
            self.review_prev_btn.config(state=tk.NORMAL)
            self.review_next_btn.config(state=tk.NORMAL)

    def next_review_item(self, step=1):
        """Move to next/previous review item."""
        if not hasattr(self, '_review_items') or not self._review_items:
            return

        new_index = (getattr(self, '_review_index', 0) + step) % len(self._review_items)
        self._show_review_item(new_index)


    def _close_review_window(self):
        """Close review window cleanly and clear references."""
        try:
            if hasattr(self, 'review_window') and self.review_window:
                # destroy the window first
                self.review_window.destroy()
        except Exception:
            pass
        # clear attribute
        try:
            setattr(self, 'review_window', None)
        except Exception:
            pass
            
    def _open_card_from_review(self):
        """Open the flashcard associated with the current review segment without closing the review window"""
        if not hasattr(self, '_review_items') or not self._review_items or not hasattr(self, '_review_index'):
            return
            
        # Get current review item
        item = self._review_items[self._review_index]
        card_index = item.get('card_index')
        
        # Validate card index
        if card_index is None or card_index < 0 or card_index >= len(self.flashcards):
            messagebox.showinfo("Info", "Cannot open this card. It may not be saved yet.")
            return
        
        # Navigate to the card in the main window without closing the review window
        self.current_index = card_index
        self.display_current_card()
        
        # Focus back to the main window to show the updated card
        self.root.focus_force()
        
        # Show a brief highlight effect on the card to indicate it was opened from review
        self.root.after(100, lambda: self._highlight_card_briefly())

    def _highlight_card_briefly(self):
        """Add a brief highlight effect to the display frame to indicate a card was opened from review"""
        original_bg = self.display_frame.cget("background")
        highlight_color = "#ffeb99"  # Light yellow
        
        # Flash the background color
        self.display_frame.configure(style="Highlight.TLabelframe")
        self.root.update_idletasks()
        
        # Return to normal after a short delay
        self.root.after(500, lambda: self.display_frame.configure(style="TLabelframe"))
    
    def _show_segments_dropdown(self):
        """Show dropdown list of all segments for quick selection"""
        # Check if review items exist
        if not hasattr(self, '_review_items') or not self._review_items:
            messagebox.showinfo("Info", "No segments available")
            return
            
        # Create dropdown window
        dropdown = tk.Menu(self.review_window, tearoff=0)
        
        # Add all segments to dropdown menu with their numbers
        for i, item in enumerate(self._review_items):
            segment_text = item.get('text', f"Segment {i+1}")
            # Truncate very long segments for menu display
            truncated_text = segment_text if len(segment_text) <= 25 else segment_text[:22] + "..."
            # Add segment number to the display text
            display_text = f"{i+1}. {truncated_text}"
            # Use lambda with default argument to avoid late binding issue
            dropdown.add_command(label=display_text, command=lambda idx=i: self._show_review_item(idx))
        
        # Display the dropdown below the List button
        try:
            x = self.review_list_btn.winfo_rootx()
            y = self.review_list_btn.winfo_rooty() + self.review_list_btn.winfo_height()
            dropdown.post(x, y)
        except Exception as e:
            print(f"Error showing dropdown: {e}")



    def create_flashcard_form(self):
        """Tạo form nhập thẻ flashcard mới"""
        # Tạo frame bên ngoài để chứa form và thanh cuộn - đặt trong PanedWindow
        form_outer_frame = ttk.Frame(self.content_paned)
        self.content_paned.add(form_outer_frame, weight=1)

        # Tạo canvas để hỗ trợ cuộn - thiết lập độ rộng cố định
        form_canvas = tk.Canvas(form_outer_frame, width=300)
        form_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Thêm thanh cuộn dọc
        form_scrollbar = ttk.Scrollbar(form_outer_frame, orient=tk.VERTICAL, command=form_canvas.yview)
        form_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Cấu hình canvas để sử dụng thanh cuộn
        form_canvas.configure(yscrollcommand=form_scrollbar.set)

        # Tạo frame chứa nội dung bên trong canvas
        form_frame = ttk.LabelFrame(form_canvas, text="Create New Flashcard", padding="10")
        canvas_window = form_canvas.create_window((0, 0), window=form_frame, anchor="nw", width=280)

        # Store reference for theme updates
        self.form_frame = form_frame
        self.form_canvas = form_canvas

        # Cập nhật kích thước khi form_frame thay đổi
        def config_frame_size(event=None):
            form_canvas.configure(scrollregion=form_canvas.bbox("all"))
            form_canvas.itemconfig(canvas_window, width=form_canvas.winfo_width()-20)

        form_frame.bind("<Configure>", config_frame_size)
        form_canvas.bind("<Configure>", config_frame_size)

        # Original Text (front of card)
        ttk.Label(form_frame, text="Original Text *").pack(anchor=tk.W, pady=(5, 0))
        self.original_text = ttk.Entry(form_frame, width=30)
        self.original_text.pack(fill=tk.X, pady=(0, 10))

        # Romaji with Auto button
        romaji_frame = ttk.Frame(form_frame)
        romaji_frame.pack(fill=tk.X, pady=(5, 0))

        ttk.Label(romaji_frame, text="Romaji").pack(side=tk.LEFT, anchor=tk.W)

        # Auto Romaji button
        self.auto_romaji_btn = ttk.Button(
            romaji_frame, 
            text="🔄 Auto", 
            command=self._convert_to_colored_romaji,
            width=8
        )
        self.auto_romaji_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # Entry cho romaji và frame hiển thị romaji có màu
        self.romaji = ttk.Entry(form_frame, width=30)
        self.romaji.pack(fill=tk.X, pady=(0, 5))

        # Frame hiển thị romaji có màu
        self.colored_romaji_frame = ttk.Frame(form_frame)
        self.colored_romaji_frame.pack(fill=tk.X, pady=(0, 10))

        # Meaning
        ttk.Label(form_frame, text="Meaning").pack(anchor=tk.W, pady=(5, 0))
        self.meaning = ttk.Entry(form_frame, width=30)
        self.meaning.pack(fill=tk.X, pady=(0, 10))

        # Text Segmentation Section
        segmentation_frame = ttk.LabelFrame(form_frame, text="Text Segmentation", padding=5)
        segmentation_frame.pack(fill=tk.X, pady=(0, 10))

        # Segment button (works directly on Original Text)
        segment_btn_frame = ttk.Frame(segmentation_frame)
        segment_btn_frame.pack(fill=tk.X, pady=5)

        segment_btn = ttk.Button(segment_btn_frame, text="🔀 Segment Text", command=self.perform_segmentation, width=15)
        segment_btn.pack(side=tk.LEFT)

        # Add explanation label
        ttk.Label(segmentation_frame, text="Segments will be created from Original Text above", 
                 font=("Arial", 9), foreground="gray").pack(anchor=tk.W, pady=(5, 0))

        clear_segments_btn = ttk.Button(segment_btn_frame, text="Clear", command=self.clear_segments, width=8)
        clear_segments_btn.pack(side=tk.LEFT, padx=(5, 0))

        # Add Merge button next to Clear button
        merge_segments_btn = ttk.Button(segment_btn_frame, text="Merge", command=self.merge_selected_segments, width=8)
        merge_segments_btn.pack(side=tk.LEFT, padx=(5, 0))

        # Segments display area
        segments_label = ttk.Label(segmentation_frame, text="Segments (click to select):")
        segments_label.pack(anchor=tk.W, pady=(10, 0))

        # Scrollable frame for segments - áp dụng theme với scroll ngang
        colors = self.theme_colors[self.current_theme]
        self.segments_canvas = tk.Canvas(segmentation_frame, height=50, bg=colors["canvas_bg"])
        segments_scrollbar = ttk.Scrollbar(segmentation_frame, orient="horizontal", command=self.segments_canvas.xview)
        self.segments_canvas.pack(side=tk.TOP, fill=tk.X, expand=True)
        segments_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.segments_canvas.configure(xscrollcommand=segments_scrollbar.set)

        self.segments_display_frame = ttk.Frame(self.segments_canvas)
        self.segments_canvas_window = self.segments_canvas.create_window((0, 0), window=self.segments_display_frame, anchor="nw")

        # Initialize segment variables
        self.segments = []
        self.selected_segments = []
        self.segment_buttons = []

        # Update canvas scroll region when segments frame changes - cho scroll ngang
        def update_segments_scroll_region(event=None):
            self.segments_canvas.configure(scrollregion=self.segments_canvas.bbox("all"))
            # Điều chỉnh chiều cao canvas để vừa với nội dung
            self.segments_display_frame.update_idletasks()
            frame_height = self.segments_display_frame.winfo_reqheight()
            if frame_height > 0:
                self.segments_canvas.configure(height=min(frame_height + 10, 50))  # Tối đa 50px

        self.segments_display_frame.bind("<Configure>", update_segments_scroll_region)

        # Selected segments display
        selected_label = ttk.Label(segmentation_frame, text="Selected segments:")
        selected_label.pack(anchor=tk.W, pady=(10, 0))

        self.selected_segments_text = tk.Text(segmentation_frame, height=3, width=30, wrap=tk.WORD)
        self.selected_segments_text.pack(fill=tk.X, pady=(0, 5))
        self.selected_segments_text.config(state=tk.DISABLED)

        # Notes
        ttk.Label(form_frame, text="Notes").pack(anchor=tk.W, pady=(5, 0))
        self.notes = tk.Text(form_frame, width=30, height=5)
        self.notes.pack(fill=tk.X, pady=(0, 10))

        # Thêm khung ghi màn hình
        recording_frame = ttk.LabelFrame(form_frame, text="Screen Recording")
        recording_frame.pack(fill=tk.X, pady=10)

        # Thêm tùy chọn chọn khu vực màn hình
        screen_options_frame = ttk.LabelFrame(recording_frame, text="Screen Recording Options")
        screen_options_frame.pack(fill=tk.X, pady=5, padx=5)

        # Biến lưu lựa chọn khu vực ghi màn hình
        self.screen_capture_mode = tk.StringVar(value="fullscreen")

        # Các radio button cho lựa chọn khu vực
        ttk.Radiobutton(
            screen_options_frame,
            text="Capture Full Screen",
            variable=self.screen_capture_mode,
            value="fullscreen"
        ).pack(anchor=tk.W, padx=10, pady=(5, 0))

        ttk.Radiobutton(
            screen_options_frame,
            text="Capture Selected Window",
            variable=self.screen_capture_mode,
            value="window"
        ).pack(anchor=tk.W, padx=10)

        # Thêm thông tin trợ giúp
        ttk.Label(
            screen_options_frame, 
            text="Note: Select 'Window' option to capture a specific area around your cursor.",
            font=("Arial", 8),
            foreground="gray"
        ).pack(anchor=tk.W, padx=10, pady=(5, 5))



        self.record_btn_form = ttk.Button(recording_frame, text="Start Recording Screen", command=self.toggle_recording)
        self.record_btn_form.pack(pady=10, fill=tk.X)

        # Hiển thị trạng thái video đã ghi
        self.record_status = ttk.Label(recording_frame, text="No video recorded", anchor="center")
        self.record_status.pack(pady=5)

        # Thêm nhãn hiển thị thông tin video
        self.video_info_label = ttk.Label(recording_frame, text="Last video: None", anchor="center")
        self.video_info_label.pack(pady=5)

        # Thêm nút upload video
        upload_button_frame = ttk.Frame(form_frame)
        upload_button_frame.pack(fill=tk.X, pady=(10, 5))
        ttk.Button(upload_button_frame, text="📁 Upload Video", command=self.upload_video).pack(fill=tk.X)

        # Thêm nút chức năng
        add_button_frame = ttk.Frame(form_frame)
        add_button_frame.pack(fill=tk.X, pady=(5, 10))
        ttk.Button(add_button_frame, text="Add Flashcard", command=self.add_flashcard).pack(fill=tk.X)

    def create_flashcard_display(self):
        """Tạo khu vực hiển thị flashcard"""
        self.display_frame = ttk.LabelFrame(self.content_paned, text="Flashcard", padding="10")
        self.content_paned.add(self.display_frame, weight=2)  # Phần hiển thị có weight lớn hơn để chiếm nhiều không gian

        # Tạo navigation control ở phía trên display_frame
        navigation_frame = ttk.Frame(self.display_frame)
        navigation_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))

        # Thêm nút Previous và Next ở bên trái theo yêu cầu (giữ vùng màu xanh, bỏ vùng màu đỏ)
        self.prev_btn_display = ttk.Button(navigation_frame, text="Previous", command=self.prev_card)
        self.prev_btn_display.pack(side=tk.LEFT, padx=5)

        self.card_counter_display = ttk.Label(navigation_frame, text="0/0")
        self.card_counter_display.pack(side=tk.LEFT, padx=10)

        self.next_btn_display = ttk.Button(navigation_frame, text="Next", command=self.next_card)
        self.next_btn_display.pack(side=tk.LEFT, padx=5)

        # Thêm nút Flip Card
        self.flip_btn_display = ttk.Button(navigation_frame, text="Flip Card", command=lambda: self.flip_card("back" if self.current_side == "front" else "front"))
        self.flip_btn_display.pack(side=tk.LEFT, padx=5)

        # Đã loại bỏ nút Edit Card ở đây theo yêu cầu (giữ lại nút edit ở dưới)

        # Thêm nút Hide để ẩn/hiện các thành phần
        self.hide_btn = ttk.Button(navigation_frame, text="Hide ▼", command=self.toggle_hide_menu)
        self.hide_btn.pack(side=tk.LEFT, padx=5)

        # Thêm nút Edit Card kế bên nút Hide
        self.edit_btn_display = ttk.Button(navigation_frame, text="Edit Card", command=self.edit_current_card)
        self.edit_btn_display.pack(side=tk.LEFT, padx=5)

        # Thêm nút Analyze Kanji kế bên nút Edit Card
        self.analyze_kanji_btn = ttk.Button(navigation_frame, text="Analyze Kanji", command=self.analyze_kanji)
        self.analyze_kanji_btn.pack(side=tk.LEFT, padx=5)

        # Thêm nút Dictionary Lookup kế bên nút Analyze Kanji
        self.dictionary_lookup_btn = ttk.Button(navigation_frame, text="Dictionary Lookup", command=self.lookup_dictionary)
        self.dictionary_lookup_btn.pack(side=tk.LEFT, padx=5)

        # Tạo hiệu ứng lật thẻ
        self.card_frame = ttk.Frame(self.display_frame)
        self.card_frame.pack(fill=tk.BOTH, expand=True, pady=5)  # Giảm pady từ 10 xuống 5

        # Mặt trước (front)
        self.front_frame = ttk.Frame(self.card_frame, padding="10")  # Giảm padding để có thêm không gian cho text
        self.front_frame.pack(fill=tk.BOTH, expand=True)

        # Header frame for audio recording button at top-right
        self.front_header = ttk.Frame(self.front_frame)
        self.front_header.pack(fill=tk.X, pady=(0, 5))

        # Audio recording list button at top-right
        self.audio_list_btn = ttk.Button(
            self.front_header, 
            text="🎤 Audio List", 
            command=self.show_audio_recording_list,
            width=12
        )
        self.audio_list_btn.pack(side=tk.RIGHT)

        # Text chính trước khi hiển thị video - tăng độ rộng để dàn trải text sát đến viền
        # Sử dụng font có chiều rộng lớn hơn để dãn text mà không bị mất ký tự
        # Sử dụng anchor="center" và justify="center" để căn giữa
        self.front_text = ttk.Label(self.front_frame, font=("Arial Black", 18, "bold"), wraplength=900, justify="center", anchor="center")
        # Giảm pady, không dùng expand=True để dịch chuyển văn bản lên phía trên
        self.front_text.pack(pady=(0, 5), fill=tk.X, padx=5, ipadx=0)

        # Thêm tooltip và khả năng copy khi hover chuột
        self.front_text_tooltip = None
        self.front_text.bind("<Enter>", lambda e: self._show_copy_tooltip(self.front_text, "front"))
        self.front_text.bind("<Leave>", lambda e: self._hide_copy_tooltip())
        self.front_text.bind("<ButtonPress-3>", lambda e: self._copy_text_to_clipboard(self.front_text.cget("text")))

        # Container cho video MP4 - tăng kích thước để có thêm không gian hiển thị
        self.video_frame = ttk.Frame(self.front_frame, width=900, height=550)  # Tăng kích thước video
        self.video_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))  # Giảm pady
        self.video_frame.pack_propagate(False)  # Ngăn không cho frame co lại

        # Label hiển thị thông báo khi không có video
        self.video_label = ttk.Label(self.video_frame, text="No video available", anchor="center")
        self.video_label.pack(fill=tk.BOTH, expand=True)

        # Biến lưu đường dẫn video hiện tại
        self.current_video_path = None

        # Mặt sau (back) với scrollable content
        self.back_frame = ttk.Frame(self.card_frame, padding="10")

        # Tạo Canvas và Scrollbar cho mặt sau với theme
        colors = self.theme_colors[self.current_theme]
        self.back_canvas = tk.Canvas(self.back_frame, highlightthickness=0, bg=colors["canvas_bg"])
        self.back_scrollbar = ttk.Scrollbar(self.back_frame, orient="vertical", command=self.back_canvas.yview)
        self.back_scrollable_frame = ttk.Frame(self.back_canvas)

        # Configure canvas với căn giữa
        def _configure_scroll_region(event):
            # Cập nhật scroll region
            self.back_canvas.configure(scrollregion=self.back_canvas.bbox("all"))

            # Căn giữa nội dung
            canvas_width = self.back_canvas.winfo_width()
            frame_width = self.back_scrollable_frame.winfo_reqwidth()

            # Tính toán vị trí x để căn giữa
            if canvas_width > frame_width:
                x_pos = (canvas_width - frame_width) // 2
            else:
                x_pos = 0

            # Cập nhật vị trí window
            self.back_canvas.coords(self.back_canvas_window, x_pos, 0)

        self.back_scrollable_frame.bind("<Configure>", _configure_scroll_region)
        self.back_canvas.bind("<Configure>", _configure_scroll_region)

        # Tạo window trong canvas với tham chiếu để có thể cập nhật sau
        self.back_canvas_window = self.back_canvas.create_window((0, 0), window=self.back_scrollable_frame, anchor="nw")
        self.back_canvas.configure(yscrollcommand=self.back_scrollbar.set)

        # Pack canvas và scrollbar
        self.back_canvas.pack(side="left", fill="both", expand=True)
        self.back_scrollbar.pack(side="right", fill="y")

        # Bind mouse wheel cho scroll (cross-platform)
        def _on_mousewheel(event):
            # Windows và MacOS
            if event.delta:
                self.back_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            # Linux
            elif event.num == 4:
                self.back_canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.back_canvas.yview_scroll(1, "units")

        def _bind_mousewheel(event):
            self.back_canvas.bind_all("<MouseWheel>", _on_mousewheel)  # Windows/Mac
            self.back_canvas.bind_all("<Button-4>", _on_mousewheel)    # Linux scroll up
            self.back_canvas.bind_all("<Button-5>", _on_mousewheel)    # Linux scroll down

        def _unbind_mousewheel(event):
            self.back_canvas.unbind_all("<MouseWheel>")
            self.back_canvas.unbind_all("<Button-4>")
            self.back_canvas.unbind_all("<Button-5>")

        self.back_canvas.bind('<Enter>', _bind_mousewheel)
        self.back_canvas.bind('<Leave>', _unbind_mousewheel)

        # Nội dung mặt sau (sử dụng scrollable frame thay vì back_frame)
        self.back_content = self.back_scrollable_frame

        # Original text - căn giữa toàn bộ các nhãn và nội dung, mở rộng ra sát viền
        self.back_original = ttk.Label(self.back_content, font=("Arial", 14, "bold"), wraplength=1500, anchor="center", justify="center")
        self.back_original.pack(pady=(10, 15), fill=tk.X, expand=False, padx=0, ipadx=0)
        # Thêm tooltip và copy functionality
        self.back_original.bind("<Enter>", lambda e: self._show_copy_tooltip(self.back_original, "original"))
        self.back_original.bind("<Leave>", lambda e: self._hide_copy_tooltip())
        self.back_original.bind("<ButtonPress-3>", lambda e: self._copy_text_to_clipboard(self.back_original.cget("text")))

        # Romaji - sử dụng lookup_main_fg (green trong light, cyan trong dark)
        colors = self.theme_colors[self.current_theme]
        self.back_romaji = ttk.Label(self.back_content, font=("Arial", 14, "bold"), wraplength=1500, anchor="center", justify="center", foreground=colors["kanji_stats_fg"])
        self.back_romaji.pack(pady=(0, 15), fill=tk.X, expand=False, padx=0, ipadx=0)
        # Thêm tooltip và copy functionality
        self.back_romaji.bind("<Enter>", lambda e: self._show_copy_tooltip(self.back_romaji, "romaji"))
        self.back_romaji.bind("<Leave>", lambda e: self._hide_copy_tooltip())
        self.back_romaji.bind("<ButtonPress-3>", lambda e: self._copy_text_to_clipboard(self.back_romaji.cget("text")))

        # Hán Việt - sử dụng lookup_green_fg (darkred trong light, cam trong dark)
        self.back_hanviet = ttk.Label(self.back_content, font=("Arial", 14, "bold"), wraplength=1500, anchor="center", justify="center", foreground=colors["lookup_green_fg"])
        self.back_hanviet.pack(pady=(0, 15), fill=tk.X, expand=False, padx=0, ipadx=0)
        # Thêm tooltip và copy functionality
        self.back_hanviet.bind("<Enter>", lambda e: self._show_copy_tooltip(self.back_hanviet, "hanviet"))
        self.back_hanviet.bind("<Leave>", lambda e: self._hide_copy_tooltip())
        self.back_hanviet.bind("<ButtonPress-3>", lambda e: self._copy_text_to_clipboard(self.back_hanviet.cget("text")))

        # Meaning
        self.back_meaning = ttk.Label(self.back_content, font=("Arial", 14, "bold"), wraplength=1500, anchor="center", justify="center")
        self.back_meaning.pack(pady=(0, 15), fill=tk.X, expand=False, padx=0, ipadx=0)
        # Thêm tooltip và copy functionality
        self.back_meaning.bind("<Enter>", lambda e: self._show_copy_tooltip(self.back_meaning, "meaning"))
        self.back_meaning.bind("<Leave>", lambda e: self._hide_copy_tooltip())
        self.back_meaning.bind("<ButtonPress-3>", lambda e: self._copy_text_to_clipboard(self.back_meaning.cget("text")))

        # Notes
        self.back_notes = ttk.Label(self.back_content, font=("Arial", 14, "bold"), wraplength=1500, anchor="center", justify="center")
        self.back_notes.pack(pady=(0, 20), fill=tk.X, expand=False, padx=0, ipadx=0)
        # Thêm tooltip và copy functionality
        self.back_notes.bind("<Enter>", lambda e: self._show_copy_tooltip(self.back_notes, "notes"))
        self.back_notes.bind("<Leave>", lambda e: self._hide_copy_tooltip())
        self.back_notes.bind("<ButtonPress-3>", lambda e: self._copy_text_to_clipboard(self.back_notes.cget("text")))

        # Thêm sự kiện lật thẻ
        self.front_frame.bind("<Button-1>", lambda e: self.flip_card("back"))
        self.back_frame.bind("<Button-1>", lambda e: self.flip_card("front"))

        # Mặc định hiển thị mặt trước
        self.current_side = "front"

    def flip_card(self, side):
        """Lật thẻ flashcard"""
        # Dừng video trước khi lật thẻ để tránh vấn đề hiển thị
        if hasattr(self, 'is_video_playing') and self.is_video_playing:
            self._stop_video()

        if side == "back" and self.current_side == "front":
            self.front_frame.pack_forget()
            self.back_frame.pack(fill=tk.BOTH, expand=True)
            self.current_side = "back"
            # Khi ở mặt sau, không hiển thị video

            # Áp dụng tùy chọn hiển thị khi lật sang mặt sau
            self.apply_display_settings()

        elif side == "front" and self.current_side == "back":
            self.back_frame.pack_forget()
            self.front_frame.pack(fill=tk.BOTH, expand=True)
            self.current_side = "front"

            # Khi lật về mặt trước, luôn hiển thị video nếu có
            if self.current_video_path and os.path.exists(self.current_video_path):
                # Tạo một khoảng thời gian ngắn để đảm bảo giao diện đã được cập nhật trước khi hiển thị video
                self.root.after(100, lambda: self.display_video(self.current_video_path))

    def toggle_hide_menu(self):
        """Hiển thị/ẩn menu tùy chọn hiển thị cho flashcard"""
        # Kiểm tra xem menu đã tồn tại chưa
        if hasattr(self, 'hide_menu') and self.hide_menu:
            # Đóng menu nếu đang mở
            self.hide_menu.destroy()
            self.hide_menu = None
            self.hide_btn.config(text="Hide ▼")
            return

        # Tạo menu mới
        self.hide_menu = tk.Toplevel(self.root)
        self.hide_menu.title("Display Options")
        self.hide_menu.transient(self.root)  # Làm cho cửa sổ này phụ thuộc vào cửa sổ chính

        # Tính toán vị trí hiển thị (dưới nút hide)
        x = self.hide_btn.winfo_rootx()
        y = self.hide_btn.winfo_rooty() + self.hide_btn.winfo_height()
        self.hide_menu.geometry(f"+{x}+{y}")

        # Khung cho các tùy chọn
        options_frame = ttk.Frame(self.hide_menu, padding=10)
        options_frame.pack(fill=tk.BOTH, expand=True)

        # Tiêu đề
        ttk.Label(options_frame, text="Show/Hide Components", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))

        # Các checkbox tùy chọn hiển thị
        ttk.Checkbutton(options_frame, text="Original Text", variable=self.show_original_text, 
                      command=self.apply_display_settings).pack(anchor=tk.W, pady=2)

        ttk.Checkbutton(options_frame, text="Romaji", variable=self.show_romaji,
                      command=self.apply_display_settings).pack(anchor=tk.W, pady=2)

        ttk.Checkbutton(options_frame, text="Hán Việt", variable=self.show_hanviet,
                      command=self.apply_display_settings).pack(anchor=tk.W, pady=2)

        ttk.Checkbutton(options_frame, text="Meaning", variable=self.show_meaning,
                      command=self.apply_display_settings).pack(anchor=tk.W, pady=2)

        ttk.Checkbutton(options_frame, text="Notes", variable=self.show_notes,
                      command=self.apply_display_settings).pack(anchor=tk.W, pady=2)

        # Các nút thao tác
        buttons_frame = ttk.Frame(options_frame)
        buttons_frame.pack(fill=tk.X, pady=(10, 0))

        # Nút chọn tất cả
        select_all_btn = ttk.Button(buttons_frame, text="Select All", command=self.select_all_components)
        select_all_btn.pack(side=tk.LEFT, padx=2)

        # Nút bỏ chọn tất cả
        clear_all_btn = ttk.Button(buttons_frame, text="Clear All", command=self.clear_all_components)
        clear_all_btn.pack(side=tk.LEFT, padx=2)

        # Nút đóng
        close_btn = ttk.Button(buttons_frame, text="Close", command=lambda: self.hide_menu.destroy())
        close_btn.pack(side=tk.RIGHT, padx=2)

        # Cập nhật nút hide
        self.hide_btn.config(text="Hide ▲")

        # Xử lý sự kiện khi đóng cửa sổ
        self.hide_menu.protocol("WM_DELETE_WINDOW", lambda: [self.hide_btn.config(text="Hide ▼"), self.hide_menu.destroy()])

    def select_all_components(self):
        """Chọn tất cả các thành phần hiển thị"""
        self.show_original_text.set(True)
        self.show_romaji.set(True)
        self.show_hanviet.set(True)
        self.show_meaning.set(True)
        self.show_notes.set(True)
        self.apply_display_settings()

    def clear_all_components(self):
        """Bỏ chọn tất cả các thành phần hiển thị"""
        self.show_original_text.set(False)
        self.show_romaji.set(False)
        self.show_hanviet.set(False)
        self.show_meaning.set(False)
        self.show_notes.set(False)
        self.apply_display_settings()

    def apply_display_settings(self):
        """Áp dụng cài đặt hiển thị cho flashcard hiện tại"""
        # Chỉ áp dụng khi đang ở mặt sau của thẻ
        if self.current_side == "back" and self.flashcards and self.current_index >= 0 and self.current_index < len(self.flashcards):
            # Lấy thẻ hiện tại
            card = self.flashcards[self.current_index]

            # Xóa tất cả các widget khỏi giao diện để sắp xếp lại đúng thứ tự
            for element in [self.back_original, self.back_romaji, self.back_hanviet, self.back_meaning, self.back_notes]:
                element.pack_forget()

            # Danh sách các phần tử và điều kiện hiển thị tương ứng
            components = [
                (self.back_original, self.show_original_text.get()),
                (self.back_romaji, self.show_romaji.get()),
                (self.back_hanviet, self.show_hanviet.get()),
                (self.back_meaning, self.show_meaning.get()),
                (self.back_notes, self.show_notes.get())
            ]

            # Hiển thị từng phần tử theo thứ tự được xác định
            for element, should_show in components:
                if should_show:
                    element.pack(fill=tk.X, pady=(0, 5))

            # Hiển thị khung phân tích chi tiết ở cuối cùng - nếu nó đã được khởi tạo
            if hasattr(self, 'back_detailed_romaji_frame') and self.back_detailed_romaji_frame:
                # Chỉ pack lại khi hiển thị phân tích chi tiết và một trong các thành phần chính được bật (thường là từ gốc)
                if self.show_original_text.get() or self.show_romaji.get() or self.show_hanviet.get():
                    self.back_detailed_romaji_frame.pack(fill=tk.X, expand=True, pady=(5, 5))

    def _convert_to_colored_romaji(self):
        """Chuyển đổi text tiếng Nhật thành romaji có màu"""
        # Lấy text gốc
        original_text = self.original_text.get().strip()
        if not original_text:
            messagebox.showinfo("Info", "Please enter Japanese text in the 'Original Text' field first.")
            return

        try:
            # Xóa bất kỳ label romaji có màu nào đã tồn tại
            for widget in self.colored_romaji_frame.winfo_children():
                widget.destroy()

            # Kiểm tra xem module japanese_analyzer có sẵn không
            japanese_analyzer_module_available = False
            try:
                import sys
                import os
                # Thêm thư mục hiện tại vào sys.path để đảm bảo import được
                current_dir = os.path.dirname(os.path.abspath(__file__))
                if current_dir not in sys.path:
                    sys.path.append(current_dir)

                # Import module và các hàm cần thiết
                from japanese_analyzer import get_colored_romaji_html, get_parallel_text_html, analyze_japanese, kanji_to_sino_vietnamese
                from japanese_analyzer import load_japanese_libraries, LIBRARIES_AVAILABLE

                # Kiểm tra và cài đặt thư viện nếu cần
                has_libraries = load_japanese_libraries()
                if not has_libraries:
                    messagebox.showinfo("Installing Libraries", 
                                       "Installing required Japanese analysis libraries... This may take a moment.")
                    load_japanese_libraries(force_reload=True)

                japanese_analyzer_module_available = True
            except Exception as module_error:
                print(f"Không thể import hoặc sử dụng japanese_analyzer module: {module_error}")
                messagebox.showerror("Error", f"Could not load Japanese analysis module: {module_error}")

            if japanese_analyzer_module_available:
                try:
                    # Phân tích và hiển thị các từ
                    word_data = analyze_japanese(original_text)
                    if not word_data:
                        messagebox.showinfo("Information", 
                                           "Could not analyze Japanese text. Please install required libraries: pip install pykakasi fugashi ipadic jaconv")
                        return

                    if word_data:
                        # Tạo romaji text đơn giản cho entry field
                        plain_romaji = ' '.join([word.get('romaji', '') for word in word_data])
                        self.romaji.delete(0, tk.END)
                        self.romaji.insert(0, plain_romaji)

                        # Tạo một khung cuộn cho hiển thị 3 dòng: kanji-romaji
                        scrollable_frame = ttk.Frame(self.colored_romaji_frame)
                        scrollable_frame.pack(fill=tk.X, pady=5)

                        # Tạo canvas và thanh cuộn ngang + dọc - áp dụng theme
                        colors = self.theme_colors[self.current_theme]
                        canvas = tk.Canvas(scrollable_frame, height=120, highlightthickness=0, bg=colors["canvas_bg"])
                        x_scrollbar = ttk.Scrollbar(scrollable_frame, orient="horizontal", command=canvas.xview)
                        y_scrollbar = ttk.Scrollbar(scrollable_frame, orient="vertical", command=canvas.yview)

                        # Đặt canvas và scrollbar
                        canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
                        x_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
                        y_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                        canvas.configure(xscrollcommand=x_scrollbar.set, yscrollcommand=y_scrollbar.set)

                        # Frame bên trong canvas
                        inner_frame = ttk.Frame(canvas)
                        canvas_window = canvas.create_window((0, 0), window=inner_frame, anchor="nw")

                        # Function để căn giữa content trong canvas
                        def center_content_in_canvas():
                            try:
                                canvas.update_idletasks()
                                canvas_width = canvas.winfo_width()
                                content_width = inner_frame.winfo_reqwidth()

                                if content_width < canvas_width:
                                    # Căn giữa khi content nhỏ hơn canvas
                                    center_x = canvas_width // 2
                                    canvas.coords(canvas_window, center_x, 0)
                                    canvas.itemconfig(canvas_window, anchor="n")
                                else:
                                    # Để ở vị trí 0 khi content lớn hơn (cho phép scroll)
                                    canvas.coords(canvas_window, 0, 0)
                                    canvas.itemconfig(canvas_window, anchor="nw")
                            except:
                                pass

                        # Bỏ dòng romaji ở đầu để tránh trùng lặp

                        # Hiển thị từng từ trong grid layout (theo cột)
                        for i, word in enumerate(word_data):
                            kanji = word.get('kanji', '')
                            romaji = word.get('romaji', '')

                            # Xử lý Hán Việt nếu là ký tự kanji
                            han_viet = ""
                            try:
                                for char in kanji:
                                    if ord(char) > 0x4E00 and ord(char) < 0x9FFF:  # Phạm vi unicode của kanji
                                        han_viet_char = kanji_to_sino_vietnamese(char)
                                        han_viet += han_viet_char + " "
                                    else:
                                        han_viet += char + " "
                                han_viet = han_viet.strip()
                            except Exception as e:
                                print(f"Lỗi khi chuyển đổi Hán Việt: {e}")
                                han_viet = ""

                            # Tạo một frame riêng cho mỗi cột để căn chỉnh chính xác
                            word_column = ttk.Frame(inner_frame)
                            word_column.grid(row=1, column=i, padx=2, pady=0, sticky="n")  # Căn trên và để dynamic width

                            # Thêm kanji vào phía trên cùng của cột - loại bỏ fixed width
                            kanji_label = ttk.Label(
                                word_column,
                                text=kanji,
                                font=("Arial", 16, "bold"),
                                anchor="center",
                                justify="center"
                            )
                            kanji_label.pack(pady=(0, 0))

                            # Thêm Hán Việt (nếu có) vào giữa
                            if han_viet and han_viet != kanji:
                                # Sử dụng Text widget thay vì ttk.Label để cho phép chọn và copy nội dung
                                # Lấy màu nền của frame cha một cách an toàn hơn
                                try:
                                    parent_bg = word_column.cget("background")
                                except Exception as e:
                                    parent_bg = "white"  # Màu nền mặc định nếu không lấy được
                                    print(f"Không thể lấy màu nền: {e}, sử dụng màu mặc định")

                                # Tạo Text widget với dynamic width để hiển thị đầy đủ nội dung
                                colors = self.theme_colors[self.current_theme]
                                han_viet_text = tk.Text(
                                    word_column,
                                    height=1, 
                                    width=len(han_viet) + 2,  # Dynamic width dựa trên nội dung thực tế
                                    font=("Arial", 11, "bold"),
                                    bd=0,  # Không viền
                                    highlightthickness=0,  # Không highlight khi focus
                                    padx=2,  # Padding nhỏ để văn bản không quá sát viền
                                    pady=0,  # Không cần padding theo chiều dọc
                                    bg=colors["text_bg"],  # Sử dụng theme background
                                    fg=colors["text_fg"],  # Sử dụng theme text color (vàng nhạt cho dark mode)
                                    wrap="none"  # Không cho phép wrap text
                                )
                                han_viet_text.insert("1.0", han_viet)

                                # Căn chỉnh text vào giữa
                                han_viet_text.tag_configure("center", justify="center")
                                han_viet_text.tag_add("center", "1.0", "end")

                                # Dùng tên font hỗ trợ tiếng Việt tốt hơn (đối với một số hệ thống)
                                try:
                                    han_viet_text.configure(font=("Arial Unicode MS", 11, "bold"))
                                except:
                                    # Nếu font không khả dụng, sử dụng Arial bình thường
                                    pass

                                # Vô hiệu hóa chỉnh sửa sau khi định dạng xong
                                han_viet_text.configure(state="disabled")  # Chỉ đọc

                                # Thêm event bindings cho chức năng copy khi click
                                han_viet_text.bind("<Button-1>", lambda e: self._copy_text_to_clipboard(han_viet))

                                # Thêm tooltip khi hover
                                han_viet_text.bind("<Enter>", lambda e, widget=han_viet_text, 
                                                  content_type="Hán Việt": self._show_copy_tooltip(widget, content_type))
                                han_viet_text.bind("<Leave>", lambda e: self._hide_copy_tooltip())
                                han_viet_text.pack(pady=(0, 0))

                            # Thêm romaji vào dưới cùng - loại bỏ fixed width
                            colors = self.theme_colors[self.current_theme]
                            romaji_label = ttk.Label(
                                word_column,
                                text=romaji,
                                font=("Arial", 10, "italic"),
                                anchor="center",
                                justify="center",
                                foreground=colors["fg"]  # Sử dụng màu chữ trắng cho romaji
                            )
                            romaji_label.pack(pady=(0, 0))

                        # Cập nhật kích thước frame
                        inner_frame.update_idletasks()
                        canvas.config(scrollregion=canvas.bbox("all"))

                        # Gọi function căn giữa lần đầu
                        center_content_in_canvas()

                        # Xử lý sự kiện resize cho cả canvas và inner frame
                        def on_frame_configure(event):
                            canvas.configure(scrollregion=canvas.bbox("all"))
                            center_content_in_canvas()

                        def on_canvas_configure(event):
                            center_content_in_canvas()

                        inner_frame.bind("<Configure>", on_frame_configure)
                        canvas.bind("<Configure>", on_canvas_configure)

                except Exception as analyzer_error:
                    print(f"Lỗi khi phân tích tiếng Nhật: {analyzer_error}")
                    import traceback
                    traceback.print_exc()

                    messagebox.showinfo("Information", 
                                      "Could not analyze Japanese text. Please install required libraries: "
                                      "pip install pykakasi fugashi ipadic jaconv")

                    # Dự phòng: Chỉ hiển thị thông báo lỗi
                    tk.Label(
                        self.colored_romaji_frame,
                        text="Japanese analyzer error. Please install required libraries.",
                        foreground="red",
                        wraplength=300,
                        font=("Arial", 10)
                    ).pack(fill=tk.X, pady=5)
            else:
                # Nếu không có module phân tích tiếng Nhật, hiển thị thông báo yêu cầu cài đặt
                install_msg = tk.Label(
                    self.colored_romaji_frame,
                    text="Japanese analyzer not available.\nPlease install required libraries:\npip install pykakasi fugashi ipadic jaconv",
                    foreground="blue",
                    justify=tk.LEFT,
                    font=("Arial", 10)
                )
                install_msg.pack(pady=5, anchor=tk.W)

                # Dự phòng: Vẫn cập nhật ô Romaji với text gốc
                self.romaji.delete(0, tk.END)
                self.romaji.insert(0, original_text)  # Sử dụng text gốc thay vì phiên âm

        except Exception as e:
            messagebox.showerror("Error", f"Error converting to romaji: {str(e)}")
            import traceback
            traceback.print_exc()

    def perform_segmentation(self):
        """Thực hiện phân đoạn văn bản tiếng Nhật bằng Sudachi với position mapping"""
        # Lấy text trực tiếp từ trường Original Text
        text_to_segment = self.original_text.get().strip()
        if not text_to_segment:
            messagebox.showinfo("Info", "Hãy điền trường 'Original Text' trước khi phân đoạn.")
            return

        try:
            # Import Sudachi segmenter
            try:
                import sys
                import os
                current_dir = os.path.dirname(os.path.abspath(__file__))
                if current_dir not in sys.path:
                    sys.path.append(current_dir)

                from sudachi_segmenter import get_sudachi_segmenter
                segmenter = get_sudachi_segmenter(debug_mode=True)

                # Get tokenizer object to extract position information
                if segmenter and segmenter.tokenizer_obj:
                    from sudachipy import tokenizer
                    tokens = segmenter.tokenizer_obj.tokenize(text_to_segment, tokenizer.Tokenizer.SplitMode.A)

                    # Create segments with position mapping
                    self.segments = []
                    self.segment_mappings = {}  # Store position mapping

                    for i, token in enumerate(tokens):
                        surface = token.surface()
                        # Filter out very short particles and symbols
                        if len(surface.strip()) >= 1:  # Keep segments with at least 1 character
                            self.segments.append(surface)
                            segment_index = len(self.segments) - 1

                            # Store mapping: segment_index -> original_position
                            self.segment_mappings[segment_index] = {
                                "surface": surface,
                                "start_in_original": token.begin(),  # Real position in original text
                                "end_in_original": token.end(),      # Real end position in original text
                                "normalized": token.normalized_form(),
                                "pos": token.part_of_speech()
                            }

                    print(f"DEBUG: Created {len(self.segments)} segments with position mapping")
                    for idx, mapping in self.segment_mappings.items():
                        print(f"  Segment {idx}: '{mapping['surface']}' at position {mapping['start_in_original']}-{mapping['end_in_original']}")

                    if not self.segments:
                        messagebox.showinfo("Info", "Không thể phân đoạn văn bản. Vui lòng kiểm tra Sudachi segmenter.")
                        return

                    self.display_segments()
                else:
                    # Fallback using old method
                    segments = segmenter.segment_text_only(text_to_segment, max_segments=20)
                    if not segments:
                        messagebox.showinfo("Info", "Không thể phân đoạn văn bản. Vui lòng kiểm tra Sudachi segmenter.")
                        return
                    self.segments = segments
                    self.segment_mappings = {}  # Empty mapping for fallback
                    self.display_segments()

            except ImportError as import_error:
                messagebox.showerror("Error", f"Không thể import Sudachi segmenter: {import_error}")
                # Fallback: Sử dụng phân đoạn đơn giản theo ký tự
                self.segments = list(text_to_segment)
                self.segment_mappings = {}  # Empty mapping for fallback
                self.display_segments()

        except Exception as e:
            messagebox.showerror("Error", f"Lỗi khi phân đoạn văn bản: {str(e)}")
            import traceback
            traceback.print_exc()

    def display_segments(self):
        """Hiển thị các đoạn văn bản dưới dạng các nút có thể click"""
        # Xóa các nút cũ
        for widget in self.segments_display_frame.winfo_children():
            widget.destroy()

        self.segment_buttons = []

        # Tạo các nút cho từng segment
        for i, segment in enumerate(self.segments):
            segment_btn = tk.Button(
                self.segments_display_frame,
                text=segment,
                font=("Arial", 12),
                relief=tk.RAISED,
                borderwidth=2,
                command=lambda idx=i: self.toggle_segment_selection(idx),
                bg="lightgray",
                activebackground="lightblue"
            )
            segment_btn.pack(side=tk.LEFT, padx=2, pady=2)
            self.segment_buttons.append(segment_btn)

        # Cập nhật scroll region
        self.segments_display_frame.update_idletasks()
        self.segments_canvas.configure(scrollregion=self.segments_canvas.bbox("all"))
        # Điều chỉnh chiều cao canvas để vừa với nội dung
        frame_height = self.segments_display_frame.winfo_reqheight()
        if frame_height > 0:
            self.segments_canvas.configure(height=min(frame_height + 10, 50))

    def toggle_segment_selection(self, segment_index):
        """Chuyển đổi trạng thái chọn của một segment"""
        segment = self.segments[segment_index]

        if segment_index in self.selected_segments:
            # Bỏ chọn segment
            self.selected_segments.remove(segment_index)
            self.segment_buttons[segment_index].config(
                bg="lightgray",
                fg="black",
                relief=tk.RAISED,
                font=("Arial", 12)
            )
        else:
            # Chọn segment
            self.selected_segments.append(segment_index)
            self.segment_buttons[segment_index].config(
                bg="#aa6c67",
                fg="white",
                relief=tk.SUNKEN,
                font=("Arial", 12, "bold")
            )

        # Cập nhật hiển thị các segment đã chọn với position mapping
        self.update_selected_segments_display()
        self.update_selected_segments_with_positions()

    def update_selected_segments_display(self):
        """Cập nhật hiển thị các segment đã chọn"""
        # Sắp xếp các segment đã chọn theo thứ tự xuất hiện
        sorted_selected = sorted(self.selected_segments)
        selected_text = ""

        for idx in sorted_selected:
            if idx < len(self.segments):
                segment = self.segments[idx]
                selected_text += f"**{segment}** "

        # Cập nhật text area
        self.selected_segments_text.config(state=tk.NORMAL)
        self.selected_segments_text.delete("1.0", tk.END)
        self.selected_segments_text.insert("1.0", selected_text.strip())
        self.selected_segments_text.config(state=tk.DISABLED)

    def update_selected_segments_with_positions(self):
        """Cập nhật selected segments với vị trí chính xác từ mapping"""
        selected_with_positions = []

        for segment_idx in self.selected_segments:
            if hasattr(self, 'segment_mappings') and segment_idx in self.segment_mappings:
                # Use real position mapping from Sudachi
                mapping = self.segment_mappings[segment_idx]
                selected_with_positions.append({
                    "text": mapping["surface"],
                    "start": mapping["start_in_original"],  # ✅ Real position in original text
                    "end": mapping["end_in_original"],      # ✅ Real end position in original text
                    "index": segment_idx,
                    "normalized": mapping["normalized"],
                    "pos": mapping["pos"]
                })
                print(f"DEBUG: Selected segment '{mapping['surface']}' with real position {mapping['start_in_original']}-{mapping['end_in_original']}")
            else:
                # Fallback for segments without mapping (backward compatibility)
                if segment_idx < len(self.segments):
                    segment_text = self.segments[segment_idx]
                    selected_with_positions.append({
                        "text": segment_text,
                        "start": -1,  # Mark as unknown position
                        "end": -1,    # Mark as unknown position
                        "index": segment_idx,
                        "normalized": segment_text,
                        "pos": []
                    })
                    print(f"DEBUG: Selected segment '{segment_text}' without position mapping (fallback)")

        # Store for use when saving flashcard
        self.selected_segments_with_real_positions = selected_with_positions
        print(f"DEBUG: Updated {len(selected_with_positions)} selected segments with position data")

    def clear_segments(self):
        """Xóa tất cả segments và reset trạng thái"""
        # Xóa tất cả widget segments
        for widget in self.segments_display_frame.winfo_children():
            widget.destroy()

        # Reset các biến
        self.segments = []
        self.selected_segments = []
        self.segment_buttons = []
        self.segment_mappings = {}  # Clear position mapping

        # Clear position-aware selected segments
        if hasattr(self, 'selected_segments_with_real_positions'):
            self.selected_segments_with_real_positions = []

        # Xóa hiển thị selected segments
        self.selected_segments_text.config(state=tk.NORMAL)
        self.selected_segments_text.delete("1.0", tk.END)
        self.selected_segments_text.config(state=tk.DISABLED)

    def merge_selected_segments(self):
        """Merge adjacent selected segments into single segments"""
        if len(self.selected_segments) < 2:
            messagebox.showinfo("Info", "Please select at least 2 segments to merge.")
            return

        # Sort selected segments by index
        sorted_selected = sorted(self.selected_segments)

        # Find groups of adjacent segments
        adjacent_groups = []
        current_group = [sorted_selected[0]]

        for i in range(1, len(sorted_selected)):
            if sorted_selected[i] == sorted_selected[i-1] + 1:
                # Adjacent segment, add to current group
                current_group.append(sorted_selected[i])
            else:
                # Non-adjacent, start new group
                if len(current_group) > 1:
                    adjacent_groups.append(current_group)
                current_group = [sorted_selected[i]]

        # Don't forget the last group
        if len(current_group) > 1:
            adjacent_groups.append(current_group)

        if not adjacent_groups:
            messagebox.showinfo("Info", "Selected segments are not adjacent. Only adjacent segments can be merged.")
            return

        print(f"DEBUG: Found {len(adjacent_groups)} groups of adjacent segments to merge")

        # Perform merge for each group (process from right to left to maintain indices)
        for group in reversed(adjacent_groups):
            self._merge_segment_group(group)

        # Update display
        self.update_selected_segments_display()
        self.update_selected_segments_with_positions()

        messagebox.showinfo("Success", f"Merged {len(adjacent_groups)} groups of adjacent segments.")

    def _merge_segment_group(self, group_indices):
        """Merge a group of adjacent segments"""
        if len(group_indices) < 2:
            return

        # Get the text of all segments in the group
        merged_text = ""
        start_pos = None
        end_pos = None
        merged_mapping = None

        # Collect information from segments to merge
        for idx in group_indices:
            if idx < len(self.segments):
                merged_text += self.segments[idx]

            # Collect position information if available
            if hasattr(self, 'segment_mappings') and idx in self.segment_mappings:
                mapping = self.segment_mappings[idx]
                if start_pos is None:
                    start_pos = mapping["start_in_original"]
                    merged_mapping = mapping.copy()
                end_pos = mapping["end_in_original"]

        # Create new merged segment at the first position
        first_idx = group_indices[0]
        self.segments[first_idx] = merged_text

        # Update mapping for merged segment
        if merged_mapping and start_pos is not None and end_pos is not None:
            merged_mapping["surface"] = merged_text
            merged_mapping["normalized"] = merged_text
            merged_mapping["end_in_original"] = end_pos
            self.segment_mappings[first_idx] = merged_mapping
            print(f"DEBUG: Merged segment '{merged_text}' with position {start_pos}-{end_pos}")

        # Remove the other segments (from right to left to maintain indices)
        for idx in reversed(group_indices[1:]):
            if idx < len(self.segments):
                del self.segments[idx]
            if hasattr(self, 'segment_mappings') and idx in self.segment_mappings:
                del self.segment_mappings[idx]

            # Remove from selected segments
            if idx in self.selected_segments:
                self.selected_segments.remove(idx)

        # Update indices in selected_segments and segment_mappings
        # Decrease indices that are greater than removed indices
        segments_removed = len(group_indices) - 1
        for removed_idx in reversed(group_indices[1:]):
            # Update selected_segments
            self.selected_segments = [idx - 1 if idx > removed_idx else idx for idx in self.selected_segments]

            # Update segment_mappings keys
            if hasattr(self, 'segment_mappings'):
                new_mappings = {}
                for key, value in self.segment_mappings.items():
                    new_key = key - 1 if key > removed_idx else key
                    new_mappings[new_key] = value
                self.segment_mappings = new_mappings

        # Rebuild segment buttons display
        self._rebuild_segment_buttons()

    def _rebuild_segment_buttons(self):
        """Rebuild segment buttons after merge operation"""
        # Clear existing buttons
        for widget in self.segments_display_frame.winfo_children():
            widget.destroy()

        self.segment_buttons = []

        # Recreate buttons for current segments using tk.Button (same as display_segments)
        for i, segment in enumerate(self.segments):
            segment_btn = tk.Button(
                self.segments_display_frame,
                text=segment,
                font=("Arial", 12),
                relief=tk.RAISED,
                borderwidth=2,
                command=lambda idx=i: self.toggle_segment_selection(idx),
                bg="lightgray",
                activebackground="lightblue"
            )
            segment_btn.pack(side=tk.LEFT, padx=2, pady=2)
            self.segment_buttons.append(segment_btn)

            # Update button style based on selection (using tk.Button properties)
            if i in self.selected_segments:
                segment_btn.config(
                    bg="#aa6c67",
                    fg="white",
                    relief=tk.SUNKEN,
                    font=("Arial", 12, "bold")
                )

        # Update canvas scroll region and height (same as display_segments)
        self.segments_display_frame.update_idletasks()
        self.segments_canvas.configure(scrollregion=self.segments_canvas.bbox("all"))
        # Adjust canvas height to fit content
        frame_height = self.segments_display_frame.winfo_reqheight()
        if frame_height > 0:
            self.segments_canvas.configure(height=min(frame_height + 10, 50))

    def display_selected_segments(self, card):
        """Hiển thị selected segments trên giao diện xem flashcard với khả năng nhập liệu"""
        try:
            # Xóa hiển thị segments cũ nếu có
            if hasattr(self, 'back_segments_frame') and self.back_segments_frame:
                self.back_segments_frame.destroy()
                self.back_segments_frame = None

            # Kiểm tra xem card có selected segments không
            selected_segments_data = card.get("selectedSegments")
            if not selected_segments_data:
                return

            all_segments = selected_segments_data.get("all_segments", [])
            selected_indices = selected_segments_data.get("selected_indices", [])
            selected_text = selected_segments_data.get("selected_text", [])

            if not selected_text:
                return

            # Tạo frame để hiển thị selected segments
            self.back_segments_frame = ttk.LabelFrame(self.back_content, text="Selected Segments", padding=2)
            self.back_segments_frame.pack(fill=tk.X, pady=(5, 2))

            # Tạo frame chứa câu gốc với các từ được highlight
            sentence_frame = ttk.Frame(self.back_segments_frame)
            sentence_frame.pack(fill=tk.X, pady=(0, 10))

            # Hiển thị câu gốc với từ được chọn in đậm và gạch chân
            sentence_text = tk.Text(sentence_frame, height=2, wrap=tk.WORD, 
                                  font=("Arial", 14), bg="#f5f5f5", 
                                  relief=tk.FLAT, borderwidth=0, state=tk.NORMAL)
            sentence_text.pack(fill=tk.X, pady=5)

            # Configure tags cho formatting
            sentence_text.tag_configure("normal", font=("Arial", 14), foreground="black", justify="center")
            sentence_text.tag_configure("selected", font=("Arial", 14, "bold"), 
                                      underline=True, foreground="darkred", justify="center")
            sentence_text.tag_configure("center", justify="center")

            # Đặt độ ưu tiên cao cho tag "selected" để không bị ghi đè
            sentence_text.tag_raise("selected")

            # Lấy original text từ card
            original_text = card.get("originalText", "")
            if not original_text:
                # Fallback to old method if no original text
                for i, segment in enumerate(all_segments):
                    if i in selected_indices:
                        sentence_text.insert(tk.END, segment, "selected")
                    else:
                        sentence_text.insert(tk.END, segment, "normal")
                    sentence_text.insert(tk.END, " ", "normal")
            else:
                # Use original_text directly and apply highlighting
                sentence_text.insert(tk.END, original_text, "normal")

                # Debug logging
                print(f"DEBUG display_selected_segments:")
                print(f"  Original text: '{original_text}'")
                print(f"  Selected segments data: {selected_segments_data.get('selected_segments', [])}")

                # Apply highlighting cho selected segments using positions
                selected_segments = selected_segments_data.get("selected_segments", [])
                if selected_segments:
                    # Sử dụng position-based highlighting
                    for segment_info in selected_segments:
                        start_pos = segment_info["start"]
                        end_pos = segment_info["end"]
                        start_idx = f"1.{start_pos}"
                        end_idx = f"1.{end_pos}"
                        sentence_text.tag_add("selected", start_idx, end_idx)
                else:
                    # Fallback: tính position từ segments nếu chưa có position data
                    current_pos = 0
                    for i, segment in enumerate(all_segments):
                        segment_len = len(segment)
                        if i in selected_indices:
                            start_idx = f"1.{current_pos}"
                            end_idx = f"1.{current_pos + segment_len}"
                            sentence_text.tag_add("selected", start_idx, end_idx)
                        current_pos += segment_len

            sentence_text.config(state=tk.DISABLED)

            # Tạo frame đơn giản cho danh sách từ được chọn (tự động điều chỉnh chiều cao)
            words_container = ttk.Frame(self.back_segments_frame)
            words_container.pack(fill=tk.X, expand=False, pady=2)

            # Lưu trữ các entry để cập nhật card
            self.segment_meaning_entries = {}
            # Lưu trữ các widget để có thể chuyển đổi giữa label và entry
            self.segment_labels = {}
            self.segment_entries = {}
            self.edit_mode = False

            # Lấy dữ liệu đã chỉnh sửa từ card (nếu có)
            edited_segments = card.get("editedSegments", {})

            # Hiển thị từng từ được chọn với hán việt, romaji và khả năng nhập nghĩa nằm ngang
            for idx, word in enumerate(selected_text):
                word_frame = ttk.Frame(words_container)
                word_frame.pack(fill=tk.X, pady=2, padx=0)

                # Tạo frame chính để chứa tất cả thành phần theo hàng ngang
                main_row_frame = ttk.Frame(word_frame)
                main_row_frame.pack(fill=tk.X)

                # Cột 1: Từ được chọn với bullet point (hiển thị normalized form)
                normalized_word = self._normalize_segment_for_display(word)

                # Kiểm tra xem có dữ liệu đã chỉnh sửa không
                if normalized_word in edited_segments:
                    # Sử dụng dữ liệu đã chỉnh sửa
                    display_word = edited_segments[normalized_word]['word']
                    hanviet_text = edited_segments[normalized_word]['hanviet']
                    romaji_text = edited_segments[normalized_word]['romaji']
                    print(f"Phục hồi dữ liệu đã chỉnh sửa cho '{normalized_word}': {display_word}, [{hanviet_text}], {romaji_text}")
                else:
                    # Sử dụng dữ liệu mặc định
                    display_word = normalized_word
                    hanviet_text = self._get_hanviet_for_word(normalized_word)
                    romaji_text = self._get_romaji_for_word(normalized_word)

                colors = self.theme_colors[self.current_theme]
                word_label = ttk.Label(main_row_frame, text=f"- {display_word}", 
                                     font=("Arial", 12, "bold"), foreground=colors["lookup_blue_fg"], width=15, anchor="w")
                word_label.pack(side=tk.LEFT, padx=(0, 5))

                # Cột 2: Hán Việt
                hanviet_label = ttk.Label(main_row_frame, text=f"[{hanviet_text}]", 
                                        font=("Arial", 11, "bold"), foreground=colors["lookup_green_fg"], width=20, anchor="w")
                hanviet_label.pack(side=tk.LEFT, padx=(0, 5))

                # Cột 3: Romaji
                romaji_label = ttk.Label(main_row_frame, text=f"{romaji_text}:", 
                                       font=("Arial", 11, "bold"), foreground=colors["kanji_stats_fg"], width=15, anchor="w")
                romaji_label.pack(side=tk.LEFT, padx=(0, 5))

                # Lưu trữ labels để có thể chuyển đổi sau
                self.segment_labels[normalized_word] = {
                    'word_label': word_label,
                    'hanviet_label': hanviet_label,
                    'romaji_label': romaji_label,
                    'main_row_frame': main_row_frame,
                    'word_text': display_word,
                    'hanviet_text': hanviet_text,
                    'romaji_text': romaji_text
                }

                # Cột 4: Entry để nhập nghĩa (mở rộng để lấp đầy không gian còn lại)
                meaning_entry = tk.Text(main_row_frame, height=1, width=30, wrap=tk.WORD,
                                      font=("Arial", 10), bg=colors["text_bg"], fg=colors["text_fg"], 
                                      relief=tk.FLAT, borderwidth=0)
                meaning_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 0))

                # Thêm placeholder text
                placeholder = "(có thể nhập liệu ở đây)"
                meaning_entry.insert("1.0", placeholder)
                meaning_entry.config(fg="gray")

                # Auto-resize function
                def auto_resize_text(event, entry=meaning_entry):
                    """Tự động thay đổi chiều cao của text widget theo nội dung"""
                    content = entry.get("1.0", "end-1c")
                    if content.strip() and content.strip() != placeholder:
                        # Đếm số dòng thực tế
                        lines = content.split('\n')
                        line_count = len(lines)

                        # Tính toán chiều cao cần thiết (tối thiểu 1, tối đa 5 dòng)
                        new_height = max(1, min(line_count + 1, 5))
                        entry.config(height=new_height)

                        # Update scroll region của canvas chính
                        if hasattr(self, 'back_canvas'):
                            self.root.after_idle(lambda: self.back_canvas.configure(scrollregion=self.back_canvas.bbox("all")))
                    else:
                        entry.config(height=1)

                # Xử lý placeholder
                def on_focus_in(event, entry=meaning_entry, ph=placeholder):
                    if entry.get("1.0", tk.END).strip() == ph:
                        entry.delete("1.0", tk.END)
                        entry.config(fg=colors["text_fg"])
                    auto_resize_text(event, entry)

                def on_focus_out(event, entry=meaning_entry, ph=placeholder):
                    if not entry.get("1.0", tk.END).strip():
                        entry.insert("1.0", ph)
                        entry.config(fg="gray")
                    auto_resize_text(event, entry)

                def on_key_release(event, entry=meaning_entry):
                    auto_resize_text(event, entry)

                meaning_entry.bind("<FocusIn>", on_focus_in)
                meaning_entry.bind("<FocusOut>", on_focus_out)
                meaning_entry.bind("<KeyRelease>", on_key_release)
                meaning_entry.bind("<Button-1>", lambda e: meaning_entry.after_idle(lambda: auto_resize_text(e, meaning_entry)))

                # Lưu entry để có thể lấy dữ liệu sau này (key dùng normalized word)
                self.segment_meaning_entries[normalized_word] = meaning_entry

                # Tải nghĩa đã lưu nếu có (kiểm tra cả surface form và normalized form)
                existing_meanings = card.get("segmentMeanings", {})
                if normalized_word in existing_meanings:
                    meaning_entry.delete("1.0", tk.END)
                    meaning_entry.insert("1.0", existing_meanings[normalized_word])
                    meaning_entry.config(fg=colors["text_fg"])
                elif word in existing_meanings:  # Fallback cho dữ liệu cũ
                    meaning_entry.delete("1.0", tk.END)
                    meaning_entry.insert("1.0", existing_meanings[word])
                    meaning_entry.config(fg=colors["text_fg"])



            # Nút lưu nghĩa và nút sửa
            save_button_frame = ttk.Frame(self.back_segments_frame)
            save_button_frame.pack(fill=tk.X, pady=(10, 0))

            # Nút sửa (bên trái)
            self.edit_segments_btn = ttk.Button(save_button_frame, text="✏️ Sửa", 
                                              command=lambda: self._toggle_edit_segments_mode(card))
            self.edit_segments_btn.pack(side=tk.RIGHT, padx=(0, 10))

            # Nút lưu nghĩa (bên phải)
            save_meanings_btn = ttk.Button(save_button_frame, text="💾 Lưu nghĩa của các từ", 
                                         command=lambda: self._save_segment_meanings(card))
            save_meanings_btn.pack(side=tk.RIGHT)

        except Exception as e:
            print(f"Lỗi khi hiển thị selected segments: {e}")
            import traceback
            traceback.print_exc()

    def _get_hanviet_for_word(self, word):
        """Lấy âm Hán Việt cho một từ"""
        try:
            from japanese_analyzer import kanji_to_sino_vietnamese

            hanviet_parts = []
            for char in word:
                # Kiểm tra nếu là kanji
                if ord(char) >= 0x4E00 and ord(char) <= 0x9FFF:
                    han_viet_char = kanji_to_sino_vietnamese(char)
                    if han_viet_char and han_viet_char != char:
                        hanviet_parts.append(han_viet_char.upper())
                    else:
                        hanviet_parts.append("?")
                else:
                    # Nếu không phải kanji, bỏ qua
                    pass

            return " ".join(hanviet_parts) if hanviet_parts else "N/A"
        except Exception as e:
            print(f"Lỗi khi tạo âm Hán Việt cho từ '{word}': {e}")
            return "N/A"

    def _normalize_segment_for_display(self, surface_form):
        """Chỉ normalize token cuối, giữ nguyên các token đầu"""
        print(f"DEBUG: Starting normalize '{surface_form}'")
        
        try:
            from sudachi_segmenter import get_sudachi_segmenter
            from sudachipy import tokenizer
            print(f"DEBUG: Successfully imported sudachi modules")

            segmenter = get_sudachi_segmenter()
            print(f"DEBUG: Segmenter object: {segmenter}")
            print(f"DEBUG: Segmenter type: {type(segmenter)}")
            
            if not segmenter:
                print("DEBUG: No segmenter available - returning original")
                return surface_form
                
            print(f"DEBUG: Segmenter.tokenizer_obj: {segmenter.tokenizer_obj}")
            print(f"DEBUG: Tokenizer_obj type: {type(segmenter.tokenizer_obj)}")
            
            if not segmenter.tokenizer_obj:
                print("DEBUG: No tokenizer_obj available - returning original")
                return surface_form

            # Tokenize surface form
            print(f"DEBUG: About to tokenize '{surface_form}'")
            tokens = segmenter.tokenizer_obj.tokenize(surface_form, tokenizer.Tokenizer.SplitMode.A)
            print(f"DEBUG: Tokenization result: {tokens}")
            print(f"DEBUG: Number of tokens: {len(tokens) if tokens else 0}")

            if tokens:
                # Handle merged segments: chỉ normalize token cuối cùng
                normalized_parts = []
                for i, token in enumerate(tokens):
                    surface = token.surface()
                    normalized = token.normalized_form()
                    print(f"DEBUG: Token {i}: surface='{surface}', normalized='{normalized}'")
                    
                    if i == len(tokens) - 1:  # Token cuối cùng
                        if normalized:
                            normalized_parts.append(normalized)
                        else:
                            normalized_parts.append(surface)
                    else:  # Các token đầu - giữ nguyên
                        normalized_parts.append(surface)

                # Ghép tất cả parts lại thành một từ hoàn chỉnh
                result = ''.join(normalized_parts) if normalized_parts else surface_form
                print(f"DEBUG: Final result '{surface_form}' -> '{result}'")
                return result
            else:
                print(f"DEBUG: No tokens found - returning original '{surface_form}'")
                return surface_form

        except Exception as e:
            print(f"DEBUG: Exception in normalize: {e}")
            print(f"DEBUG: Exception type: {type(e)}")
            import traceback
            traceback.print_exc()
            return surface_form  # Fallback

    def _get_romaji_for_word(self, word):
        """Lấy romaji cho một từ, sử dụng normalized form để có kết quả chính xác hơn"""
        try:
            # Normalize word trước khi tạo romaji
            normalized_word = self._normalize_segment_for_display(word)

            # Sử dụng cùng japanese_analyzer module như nút Auto Romaji
            from japanese_analyzer import analyze_japanese

            # Phân tích từ đã normalize
            word_data = analyze_japanese(normalized_word)
            if word_data and len(word_data) > 0:
                # Lấy romaji từ kết quả phân tích
                romaji_parts = []
                for item in word_data:
                    romaji = item.get('romaji', '')
                    if romaji:
                        romaji_parts.append(romaji)

                if romaji_parts:
                    return ' '.join(romaji_parts)

            # Fallback nếu không phân tích được
            return normalized_word

        except Exception as e:
            print(f"Lỗi khi tạo romaji cho từ '{word}': {e}")
            return word

    def _save_segment_meanings(self, card):
        """Lưu nghĩa của các từ đã nhập vào card"""
        try:
            if not hasattr(self, 'segment_meaning_entries'):
                return

            # Lấy nghĩa từ các entry
            segment_meanings = {}
            for word, entry in self.segment_meaning_entries.items():
                meaning_text = entry.get("1.0", tk.END).strip()
                # Bỏ qua placeholder text
                if meaning_text and meaning_text != "(có thể nhập liệu ở đây)":
                    segment_meanings[word] = meaning_text

            # Lưu vào card
            card["segmentMeanings"] = segment_meanings

            # Cập nhật flashcard trong danh sách
            if self.flashcards and 0 <= self.current_index < len(self.flashcards):
                self.flashcards[self.current_index] = card
                self.save_flashcards()

            # Hiển thị thông báo
            messagebox.showinfo("Thành công", f"Đã lưu nghĩa cho {len(segment_meanings)} từ!")

        except Exception as e:
            print(f"Lỗi khi lưu nghĩa các từ: {e}")
            messagebox.showerror("Lỗi", f"Không thể lưu nghĩa: {str(e)}")
            import traceback
            traceback.print_exc()

    def _toggle_edit_segments_mode(self, card):
        """Chuyển đổi giữa chế độ xem và sửa segments"""
        try:
            if not self.edit_mode:
                # Chuyển sang chế độ sửa
                self._convert_labels_to_entries()
                self.edit_segments_btn.config(text="💾 Lưu sửa")
                self.edit_mode = True
            else:
                # Chuyển về chế độ xem và lưu thay đổi
                self._save_edited_segments(card)
                self._convert_entries_to_labels()
                self.edit_segments_btn.config(text="✏️ Sửa")
                self.edit_mode = False

        except Exception as e:
            print(f"Lỗi khi chuyển đổi chế độ sửa: {e}")
            messagebox.showerror("Lỗi", f"Không thể chuyển đổi chế độ sửa: {str(e)}")
            import traceback
            traceback.print_exc()

    def _convert_labels_to_entries(self):
        """Chuyển labels thành entries để sửa"""
        try:
            for word, label_data in self.segment_labels.items():
                main_frame = label_data['main_row_frame']

                # Ẩn các labels
                label_data['word_label'].pack_forget()
                label_data['hanviet_label'].pack_forget()
                label_data['romaji_label'].pack_forget()

                # Tạo các entries
                word_entry = tk.Entry(main_frame, font=("Arial", 12, "bold"), 
                                    fg="darkblue", width=15)
                word_entry.insert(0, label_data['word_text'])
                word_entry.pack(side=tk.LEFT, padx=(0, 5))

                hanviet_entry = tk.Entry(main_frame, font=("Arial", 11), 
                                       fg="darkgreen", width=20)
                hanviet_entry.insert(0, label_data['hanviet_text'])
                hanviet_entry.pack(side=tk.LEFT, padx=(0, 5))

                romaji_entry = tk.Entry(main_frame, font=("Arial", 11), 
                                      fg="darkred", width=15)
                romaji_entry.insert(0, label_data['romaji_text'])
                romaji_entry.pack(side=tk.LEFT, padx=(0, 5))

                # Lưu entries
                self.segment_entries[word] = {
                    'word_entry': word_entry,
                    'hanviet_entry': hanviet_entry,
                    'romaji_entry': romaji_entry
                }

        except Exception as e:
            print(f"Lỗi khi chuyển labels thành entries: {e}")

    def _convert_entries_to_labels(self):
        """Chuyển entries về labels sau khi sửa"""
        try:
            for word, entry_data in self.segment_entries.items():
                if word in self.segment_labels:
                    label_data = self.segment_labels[word]

                    # Lấy giá trị mới từ entries
                    new_word = entry_data['word_entry'].get().strip()
                    new_hanviet = entry_data['hanviet_entry'].get().strip()
                    new_romaji = entry_data['romaji_entry'].get().strip()

                    # Cập nhật labels với giá trị mới
                    label_data['word_label'].config(text=f"- {new_word}")
                    label_data['hanviet_label'].config(text=f"[{new_hanviet}]")
                    label_data['romaji_label'].config(text=f"{new_romaji}:")

                    # Cập nhật dữ liệu
                    label_data['word_text'] = new_word
                    label_data['hanviet_text'] = new_hanviet
                    label_data['romaji_text'] = new_romaji

                    # Xóa entries
                    entry_data['word_entry'].destroy()
                    entry_data['hanviet_entry'].destroy()
                    entry_data['romaji_entry'].destroy()

                    # Hiển thị lại labels
                    label_data['word_label'].pack(side=tk.LEFT, padx=(0, 5))
                    label_data['hanviet_label'].pack(side=tk.LEFT, padx=(0, 5))
                    label_data['romaji_label'].pack(side=tk.LEFT, padx=(0, 5))

            # Xóa entries đã lưu
            self.segment_entries = {}

        except Exception as e:
            print(f"Lỗi khi chuyển entries về labels: {e}")

    def _save_edited_segments(self, card):
        """Lưu thông tin segments đã sửa vào card"""
        try:
            if not hasattr(self, 'segment_entries'):
                return

            # Tạo dictionary lưu thông tin đã sửa
            edited_segments = {}
            for word, entry_data in self.segment_entries.items():
                new_word = entry_data['word_entry'].get().strip()
                new_hanviet = entry_data['hanviet_entry'].get().strip()
                new_romaji = entry_data['romaji_entry'].get().strip()

                edited_segments[word] = {
                    'word': new_word,
                    'hanviet': new_hanviet,
                    'romaji': new_romaji
                }

            # Lưu vào card
            card["editedSegments"] = edited_segments

            # Cập nhật flashcard trong danh sách
            if self.flashcards and 0 <= self.current_index < len(self.flashcards):
                self.flashcards[self.current_index] = card
                self.save_flashcards()

            # Hiển thị thông báo
            messagebox.showinfo("Thành công", f"Đã lưu chỉnh sửa cho {len(edited_segments)} từ!")

        except Exception as e:
            print(f"Lỗi khi lưu segments đã sửa: {e}")
            messagebox.showerror("Lỗi", f"Không thể lưu chỉnh sửa: {str(e)}")
            import traceback
            traceback.print_exc()

    def add_flashcard(self):
        """Thêm một flashcard mới vào danh sách"""
        original = self.original_text.get().strip()
        if not original:
            messagebox.showerror("Error", "Original text is required")
            return

        # Kiểm tra xem có video đã ghi từ trước khi thêm flashcard hay không
        video_path = None

        # Ưu tiên sử dụng video đã ghép với âm thanh (combined_video_path)
        if hasattr(self, 'combined_video_path') and self.combined_video_path and os.path.exists(self.combined_video_path):
            # Có video có âm thanh, sử dụng video đã ghép
            video_path = os.path.join("videos", os.path.basename(self.combined_video_path))
            print(f"Sử dụng video đã ghép có âm thanh: {video_path}")
        elif hasattr(self, 'temp_video_path') and self.temp_video_path and os.path.exists(self.temp_video_path):
            # Kiểm tra xem đây là video upload hay video ghi màn hình
            if os.path.isabs(self.temp_video_path):
                # Đây là video upload (đường dẫn tuyệt đối), sử dụng đường dẫn gốc
                video_path = self.temp_video_path
                print(f"Sử dụng video đã upload: {video_path}")
            else:
                # Đây là video ghi màn hình (đường dẫn tương đối), sử dụng thư mục videos
                video_path = os.path.join("videos", os.path.basename(self.temp_video_path))
                print(f"Sử dụng video ghi màn hình: {video_path}")

        # Lưu thông tin phân tích tiếng Nhật nếu có
        romaji_text = self.romaji.get().strip()
        analyzed_data = None

        # Thử phân tích tiếng Nhật nếu không có romaji
        if not romaji_text and original:
            try:
                # Thử import module phân tích
                try:
                    from japanese_analyzer import analyze_japanese
                    # Nếu không có romaji nhưng có text gốc, thử phân tích
                    word_data = analyze_japanese(original)
                    if word_data:
                        romaji_text = ' '.join([word.get('romaji', '') for word in word_data])
                        analyzed_data = word_data
                except Exception as import_error:
                    print(f"Không thể import japanese_analyzer: {import_error}")
            except Exception as e:
                print(f"Error analyzing Japanese text: {e}")

        # Lưu thông tin selected segments với real position data từ Sudachi
        selected_segments_data = None
        if hasattr(self, 'selected_segments') and self.selected_segments and hasattr(self, 'segments'):
            # Use position-aware data if available
            if hasattr(self, 'selected_segments_with_real_positions') and self.selected_segments_with_real_positions:
                # Use real position data from Sudachi tokenizer ✅
                selected_segments_data = {
                    "original_text": original,
                    "selected_segments": self.selected_segments_with_real_positions,  # ✅ Real positions
                    "all_segments": self.segments,  # Backward compatibility
                    "selected_indices": self.selected_segments,  # Backward compatibility
                    "selected_text": [self.segments[i] for i in self.selected_segments if i < len(self.segments)]  # Backward compatibility
                }
                print(f"DEBUG: Using real position data from Sudachi for {len(self.selected_segments_with_real_positions)} segments")
            else:
                # Fallback: Calculate positions (old method) ❌
                selected_segments_with_positions = []
                current_pos = 0

                for i, segment in enumerate(self.segments):
                    segment_length = len(segment)
                    if i in self.selected_segments:
                        selected_segments_with_positions.append({
                            "text": segment,
                            "start": current_pos,
                            "end": current_pos + segment_length,
                            "index": i
                        })
                    current_pos += segment_length

                selected_segments_data = {
                    "original_text": original,
                    "selected_segments": selected_segments_with_positions,
                    "all_segments": self.segments,
                    "selected_indices": self.selected_segments,
                    "selected_text": [self.segments[i] for i in self.selected_segments if i < len(self.segments)]
                }
                print(f"DEBUG: Using fallback position calculation for {len(selected_segments_with_positions)} segments")

        new_card = {
            "originalText": original,
            "original": original,  # Thêm trường original để đảm bảo tương thích khi chỉnh sửa
            "front": original,  # Thêm trường front để đảm bảo tương thích khi chỉnh sửa
            "romaji": romaji_text,
            "meaning": self.meaning.get().strip(),
            "notes": self.notes.get("1.0", tk.END).strip(),
            "gifUrl": video_path,  # Đường dẫn đến video MP4 đã ghi (nếu có)
            "analyzedData": analyzed_data,  # Thêm dữ liệu phân tích nếu có
            "selectedSegments": selected_segments_data  # Thêm thông tin segments đã chọn
        }

        # Debug logging để kiểm tra
        print(f"DEBUG: Tạo flashcard mới:")
        print(f"  - Original text: {original}")
        print(f"  - Video path: {video_path}")
        print(f"  - temp_video_path: {getattr(self, 'temp_video_path', 'None')}")
        print(f"  - combined_video_path: {getattr(self, 'combined_video_path', 'None')}")

        self.flashcards.append(new_card)

        # Cập nhật chỉ số hiện tại để trỏ đến thẻ vừa thêm
        self.current_index = len(self.flashcards) - 1

        # Reset form
        self.original_text.delete(0, tk.END)
        self.romaji.delete(0, tk.END)
        self.meaning.delete(0, tk.END)
        self.notes.delete("1.0", tk.END)

        # Reset segmentation form
        self.clear_segments()

        # Hiển thị thẻ mới vừa thêm
        self.display_current_card()

        # Lưu flashcards
        self.save_flashcards()
        self.update_navigation_state()

        # Reset đường dẫn video tạm và combined (để tránh sử dụng lại cho thẻ tiếp theo)
        if hasattr(self, 'record_status'):
            self.record_status.config(text="No video recorded")
        if hasattr(self, 'video_info_label'):
            self.video_info_label.config(text="Last video: None")

        # Xóa cả hai đường dẫn video
        self.temp_video_path = None
        if hasattr(self, 'combined_video_path'):
            self.combined_video_path = None

        messagebox.showinfo("Success", "Flashcard added successfully")

    # Đã loại bỏ phương thức handle_key_press vì không còn sử dụng phím tắt A và S nữa

    def toggle_recording(self):
        """Bật/tắt ghi màn hình"""
        if not self.is_recording:
            # Hiển thị hộp thoại xác nhận trước khi bắt đầu ghi
            recording_mode = self.screen_capture_mode.get()
            mode_text = "toàn màn hình" if recording_mode == "fullscreen" else "cửa sổ đã chọn"

            # Sử dụng cài đặt mặc định: chỉ ghi âm thanh hệ thống
            record_system = True
            record_mic = False
            audio_device = "Auto detect"

            # Tạo thông báo đơn giản
            audio_text = "Ghi âm thanh hệ thống"

            # Hiển thị hộp thoại xác nhận
            confirm = messagebox.askyesno(
                "Chuẩn bị ghi màn hình", 
                f"Chuẩn bị ghi màn hình {mode_text}.\n\n" +
                f"{audio_text}\n\n" +
                "Khi chọn chế độ 'cửa sổ đã chọn', bạn sẽ có 5 giây để click vào cửa sổ muốn ghi.\n\n" +
                "Bạn có muốn tiếp tục không?"
            )

            if confirm:
                # Lưu trạng thái ghi âm để sử dụng trong quá trình ghi
                self.do_record_system_audio = record_system
                self.do_record_mic_audio = record_mic
                self.audio_device_to_use = audio_device

                # Thiết lập sẵn nhưng chưa bắt đầu ghi thực sự
                self.setup_recording()

                # Bắt đầu ghi hình ngay lập tức
                self.start_recording()

                # Cập nhật trạng thái nút
                if hasattr(self, 'record_btn_form'):
                    self.record_btn_form.config(text="Stop Recording")
        else:
            self.stop_recording()

    def setup_recording(self):
        """Thiết lập trước khi ghi video thực sự"""
        try:
            # Tạo tên file tạm thời
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.temp_video_path = f"recording_{timestamp}.mp4"

            # Tạo thư mục tạm thời để lưu các frame
            self.temp_dir = tempfile.mkdtemp()
            self.frames = []

            # Cập nhật UI
            if hasattr(self, 'record_status'):
                self.record_status.config(text="Ready to record (Press A)")

            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to setup recording: {str(e)}")
            if hasattr(self, 'record_btn_form'):
                self.record_btn_form.config(text="Start Recording Screen & Audio")
            return False

    def start_recording(self):
        """Bắt đầu ghi màn hình và âm thanh sử dụng OpenCV và PyAutoGUI"""
        try:
            self.is_recording = True

            # Cập nhật nút ghi hình trên form
            if hasattr(self, 'record_btn_form'):
                self.record_btn_form.config(text="Stop Recording")

            # Tạo tên file tạm thời nếu chưa có
            if not hasattr(self, 'temp_video_path') or not self.temp_video_path:
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                self.temp_video_path = f"recording_{timestamp}.mp4"

                # Tạo thư mục tạm thời để lưu các frame
                self.temp_dir = tempfile.mkdtemp()
                self.frames = []

            # Bắt đầu ghi màn hình trên một thread riêng
            self.recording_thread = threading.Thread(
                target=self._record_screen_thread,
                args=(20,)  # Record at 10 FPS - giảm từ 15 để tránh lag
            )
            self.recording_thread.daemon = True
            self.recording_thread.start()

            # Lưu thời điểm bắt đầu ghi
            self.start_time = time.time()

            # Cập nhật trạng thái ghi
            if hasattr(self, 'record_status'):
                self.record_status.config(text="Recording in progress...")

        except Exception as e:
            self.is_recording = False
            messagebox.showerror("Error", f"Failed to start recording: {str(e)}")
            if hasattr(self, 'record_btn_form'):
                self.record_btn_form.config(text="Start Recording Screen & Audio")

    def _record_screen_thread(self, fps=20):
        """Hàm chạy trên thread riêng để ghi màn hình và âm thanh sử dụng PyAutoGUI và sounddevice"""
        try:
            # Đặt khoảng thời gian giữa các khung hình
            frame_interval = 1.0 / fps
            frame_count = 0

            # Xác định vùng ghi màn hình dựa trên chế độ đã chọn
            recording_mode = self.screen_capture_mode.get() if hasattr(self, 'screen_capture_mode') else "fullscreen"

            if recording_mode == "fullscreen":
                # Lấy kích thước toàn màn hình
                screen_width, screen_height = safe_pyautogui_size()
                self.capture_region = None  # Ghi toàn màn hình
                print(f"Recording full screen: {screen_width}x{screen_height}")
            else:
                # Chọn cửa sổ để ghi
                try:
                    # Hiển thị Alt+Tab switcher và detect cửa sổ được chọn
                    selected_window = self._select_window_with_alttab()

                    if selected_window:
                        # Lấy thông tin cửa sổ được chọn
                        x, y, width, height = selected_window
                        self.capture_region = (x, y, width, height)
                        screen_width, screen_height = width, height
                        print(f"Recording selected window: {width}x{height} at ({x}, {y})")
                    else:
                        # Nếu không chọn được cửa sổ, quay lại mode toàn màn hình
                        print("No window selected, fallback to fullscreen")
                        screen_width, screen_height = safe_pyautogui_size()
                        self.capture_region = None

                except Exception as e:
                    # Nếu có lỗi, quay lại mode toàn màn hình
                    print(f"Error selecting window: {e}, fallback to fullscreen")
                    screen_width, screen_height = safe_pyautogui_size()
                    self.capture_region = None

            # Khởi tạo VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(self.temp_video_path, fourcc, fps, (screen_width, screen_height))

            # Cấu hình ghi âm
            audio_samplerate = 44100  # Hz
            audio_channels = 2  # Stereo

            # Tạo file âm thanh tạm 
            audio_filename = os.path.splitext(self.temp_video_path)[0] + '_audio.wav'
            self.audio_path = audio_filename

            # Bắt đầu ghi âm trên một thread khác
            self.audio_frames = []
            self.audio_recording = True

            # Khởi tạo danh sách timestamp cho các frame
            self.frame_timestamps = []
            self.recording_start_time = time.time()

            # Thread ghi âm
            audio_thread = threading.Thread(target=self._record_audio_thread, 
                                          args=(audio_samplerate, audio_channels))
            audio_thread.daemon = True
            audio_thread.start()

            # Lưu frames vào danh sách thay vì ghi trực tiếp vào video
            self.captured_frames = []

            while self.is_recording:
                # Ghi timestamp chính xác khi chụp frame
                current_timestamp = time.time() - self.recording_start_time

                # Chụp màn hình dựa trên khu vực đã chọn
                if self.capture_region:
                    # Ghi màn hình cho khu vực đã chọn
                    x0, y0, width, height = self.capture_region
                    screenshot = safe_pyautogui_screenshot(region=(x0, y0, width, height))
                else:
                    # Ghi toàn màn hình
                    screenshot = safe_pyautogui_screenshot()

                # Chuyển đổi thành định dạng OpenCV
                frame = np.array(screenshot)
                # Chuyển từ định dạng RGB (từ PIL) sang BGR (cho OpenCV)
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

                # Lưu frame và timestamp
                self.captured_frames.append(frame.copy())
                self.frame_timestamps.append(current_timestamp)
                frame_count += 1

                # Đợi để đạt được fps mong muốn (nhưng không ảnh hưởng timestamp)
                time.sleep(frame_interval)

            # Ghi timestamp kết thúc
            self.recording_end_time = time.time()
            self.total_recording_duration = self.recording_end_time - self.recording_start_time

            print(f"Đã ghi {len(self.captured_frames)} frames trong {self.total_recording_duration:.2f} giây")
            print(f"Tốc độ ghi trung bình: {len(self.captured_frames)/self.total_recording_duration:.2f} FPS")

            # Tạo video từ frames với timestamp chính xác
            self._create_video_from_frames_with_timestamps(fps, screen_width, screen_height)

            # Dừng ghi âm và lưu file
            self.audio_recording = False

            # Đợi thread âm thanh kết thúc - tăng timeout để đảm bảo thu được toàn bộ audio
            print("Đang đợi thread ghi âm kết thúc... Đừng dừng ứng dụng")
            audio_thread.join(timeout=10.0)  # Tăng timeout lên 10 giây

            # Thêm thời gian chờ phụ sau khi thread hoàn tất để đảm bảo dữ liệu đã được ghi đĩa
            print("Thread ghi âm đã kết thúc, đợi thêm để đảm bảo buffer được ghi xuống đĩa...")
            time.sleep(1.0)  # Đợi thêm 1 giây sau khi thread kết thúc

            # Ghép video và âm thanh sử dụng ffmpeg
            self._combine_audio_video()

        except Exception as e:
            print(f"Error recording screen: {e}")
            self.audio_recording = False
            if 'out' in locals():
                out.release()

    def _create_video_from_frames_with_timestamps(self, target_fps, width, height):
        """Tạo video từ frames đã ghi với timestamp chính xác để đồng bộ với audio"""
        try:
            print("Đang tạo video từ frames với timestamp chính xác...")

            if not self.captured_frames or not self.frame_timestamps:
                print("Không có frames hoặc timestamps để tạo video")
                return

            # Tính toán thời lượng thực tế của recording
            actual_duration = self.frame_timestamps[-1] if self.frame_timestamps else self.total_recording_duration
            print(f"Thời lượng recording thực tế: {actual_duration:.2f} giây")
            print(f"Số frames đã ghi: {len(self.captured_frames)}")

            # Tính FPS thực tế từ dữ liệu đã ghi
            actual_fps = len(self.captured_frames) / actual_duration if actual_duration > 0 else target_fps
            print(f"FPS thực tế đã ghi: {actual_fps:.2f}")

            # Sử dụng FPS thực tế thay vì target_fps để tránh lag
            output_fps = min(actual_fps, target_fps)  # Không vượt quá target_fps
            print(f"FPS output sử dụng: {output_fps:.2f}")

            # Khởi tạo VideoWriter với FPS đã tối ưu
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(self.temp_video_path, fourcc, output_fps, (width, height))

            # Sử dụng trực tiếp các frames đã ghi theo thứ tự thời gian
            # Thay vì tìm kiếm frame, chỉ cần ghi tuần tự
            frames_written = 0
            for frame in self.captured_frames:
                out.write(frame)
                frames_written += 1

            # Giải phóng tài nguyên
            out.release()

            print(f"Đã tạo video thành công với {frames_written} frames")
            print(f"Thời lượng video: {frames_written / output_fps:.2f} giây")
            print(f"Video path: {self.temp_video_path}")

            # Xóa frames đã lưu để tiết kiệm bộ nhớ
            self.captured_frames.clear()
            self.frame_timestamps.clear()

        except Exception as e:
            print(f"Lỗi khi tạo video từ frames: {e}")
            import traceback
            traceback.print_exc()

    def _show_audio_devices_dialog(self):
        """Hiển thị hộp thoại chứa danh sách các thiết bị âm thanh có sẵn"""
        try:
            # Tạo cửa sổ mới
            devices_window = tk.Toplevel(self.root)
            devices_window.title("Audio Devices")
            devices_window.geometry("600x500")
            devices_window.transient(self.root)
            devices_window.grab_set()

            # Khung cho thiết bị ghi âm
            devices_frame = ttk.LabelFrame(devices_window, text="Available Audio Devices")
            devices_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            # Tạo Text widget để hiển thị thông tin thiết bị
            device_info = ttk.Frame(devices_frame)
            device_info.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

            # Text widget với scrollbar
            text_widget = tk.Text(device_info, wrap=tk.WORD, height=20, width=70)
            scrollbar = ttk.Scrollbar(device_info, command=text_widget.yview)
            text_widget.config(yscrollcommand=scrollbar.set)

            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            # Lấy thông tin PyAudio
            text_widget.insert(tk.END, "=== PyAudio Devices (System Audio) ===\n\n")
            try:
                import pyaudio
                p = pyaudio.PyAudio()

                # Liệt kê tất cả thiết bị
                for i in range(p.get_device_count()):
                    info = p.get_device_info_by_index(i)
                    device_text = f"Device {i}: {info['name']}\n"
                    device_text += f"    Input channels: {info['maxInputChannels']}\n"
                    device_text += f"    Output channels: {info['maxOutputChannels']}\n"
                    device_text += f"    Default sample rate: {info['defaultSampleRate']}\n"

                    # Highlight thiết bị loopback hoặc VoiceMeeter
                    name_lower = str(info['name']).lower()
                    if ('loopback' in name_lower or 'stereo mix' in name_lower or 
                        'what u hear' in name_lower or 'voicemeeter' in name_lower):
                        device_text += "    [This device can capture system audio]\n"
                        text_widget.insert(tk.END, device_text, "highlight")
                    else:
                        text_widget.insert(tk.END, device_text)

                    text_widget.insert(tk.END, "\n")

                # Check default devices
                try:
                    default_input = p.get_default_input_device_info()
                    text_widget.insert(tk.END, f"Default INPUT device: {default_input['index']} - {default_input['name']}\n")
                except Exception as e:
                    text_widget.insert(tk.END, f"No default INPUT device: {str(e)}\n")

                try:
                    default_output = p.get_default_output_device_info()
                    text_widget.insert(tk.END, f"Default OUTPUT device: {default_output['index']} - {default_output['name']}\n")
                except Exception as e:
                    text_widget.insert(tk.END, f"No default OUTPUT device: {str(e)}\n")

                p.terminate()
            except Exception as e:
                text_widget.insert(tk.END, f"PyAudio not available: {str(e)}\n")

            # Add sounddevice info
            text_widget.insert(tk.END, "\n\n=== Sounddevice Devices (Microphone) ===\n\n")
            try:
                import sounddevice as sd
                devices = sd.query_devices()

                for i, device in enumerate(devices):
                    device_text = f"Device {i}: {device['name']}\n"
                    device_text += f"    Input channels: {device['max_input_channels']}\n"
                    device_text += f"    Output channels: {device['max_output_channels']}\n"
                    device_text += f"    Default sample rate: {device['default_samplerate']}\n"
                    text_widget.insert(tk.END, device_text)
                    text_widget.insert(tk.END, "\n")

                # Check default devices
                try:
                    default_input = sd.query_devices(kind='input')
                    text_widget.insert(tk.END, f"Default INPUT device: {default_input['name']}\n")
                except Exception as e:
                    text_widget.insert(tk.END, f"No default INPUT device: {str(e)}\n")
            except Exception as e:
                text_widget.insert(tk.END, f"Sounddevice not available: {str(e)}\n")

            # Định dạng highlight cho thiết bị loopback
            text_widget.tag_configure("highlight", background="#FFFF99")

            # Thêm nút OK
            ttk.Button(
                devices_window, 
                text="OK", 
                command=devices_window.destroy
            ).pack(pady=10)

            # Make text widget read-only
            text_widget.config(state=tk.DISABLED)

        except Exception as e:
            messagebox.showerror("Error", f"Could not display audio devices: {str(e)}")
            import traceback
            traceback.print_exc()

    def _record_audio_thread(self, samplerate, channels):
        """Ghi âm từ thiết bị ghi âm mặc định và/hoặc âm thanh hệ thống"""
        print(f"===== DEBUG: Bắt đầu quá trình _record_audio_thread =====")
        print(f"Bắt đầu ghi âm. Thiết bị âm thanh: {self.system_audio_device_var.get() if hasattr(self, 'system_audio_device_var') else 'Auto detect'}")
        # Kiểm tra sẵn có của các module ghi âm
        print(f"PyAudio available: {'pyaudio' in sys.modules}")
        print(f"sounddevice available: {'sounddevice' in sys.modules}")
        print(f"PYAUDIO_AVAILABLE global: {PYAUDIO_AVAILABLE if 'PYAUDIO_AVAILABLE' in globals() else 'Not defined'}")
        try:
            # Sử dụng cài đặt mặc định: chỉ ghi âm thanh hệ thống
            record_system = True
            record_mic = False

            # Ưu tiên sử dụng các biến đã lưu trước đó trong toggle_recording
            if hasattr(self, 'do_record_system_audio'):
                record_system = self.do_record_system_audio

            if hasattr(self, 'do_record_mic_audio'):
                record_mic = self.do_record_mic_audio

            # Đảm bảo luôn có ít nhất một nguồn ghi âm
            if not record_system and not record_mic:
                print("Cảnh báo: Không có nguồn âm thanh nào được chọn. Tạo file âm thanh trống.")

            # Sử dụng thiết bị âm thanh mặc định
            selected_device = "Auto detect"
            if hasattr(self, 'audio_device_to_use'):
                selected_device = self.audio_device_to_use

            # Gán biến để sử dụng trong các phương thức ghi âm
            self.selected_audio_device = selected_device

            # Lấy giá trị khuếch đại âm thanh từ thanh trượt hoặc giá trị mặc định
            # Bỏ khuếch đại âm thanh để tránh âm thanh bị rè
            self.audio_gain = getattr(self, 'audio_gain_var', tk.DoubleVar(value=1.0)).get()

            print(f"Tùy chọn ghi âm: Hệ thống={record_system}, Microphone={record_mic}, Gain={self.audio_gain}x")
            print(f"PYAUDIO_AVAILABLE = {PYAUDIO_AVAILABLE}")
            print(f"Bắt đầu ghi âm với sample rate {samplerate}Hz, {channels} channels")

            # Tạo thư mục videos nếu chưa tồn tại
            videos_dir = os.path.join(os.getcwd(), "videos")
            if not os.path.exists(videos_dir):
                os.makedirs(videos_dir)

            # Đảm bảo audio_path trong thư mục videos
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.audio_path = os.path.join(videos_dir, f"audio_{timestamp}.wav")
            self.system_audio_path = os.path.join(videos_dir, f"system_audio_{timestamp}.wav")
            self.mic_audio_path = os.path.join(videos_dir, f"mic_audio_{timestamp}.wav")

            print(f"File âm thanh sẽ được lưu tại: {self.audio_path}")

            # Quyết định phương thức ghi âm dựa trên tùy chọn người dùng và thư viện có sẵn
            # Check again if PyAudio is available
            use_pyaudio = record_system and (
                ('PYAUDIO_AVAILABLE' in globals() and PYAUDIO_AVAILABLE) or 
                ('pyaudio' in sys.modules)
            )
            print(f"PyAudio available for recording: {use_pyaudio}")

            if record_system and use_pyaudio:
                if record_mic:
                    # Ghi cả system và mic - chạy 2 thread riêng
                    print("Đang ghi ÂM THANH HỆ THỐNG VÀ MICROPHONE")
                    system_thread = threading.Thread(
                        target=self._record_system_audio_with_pyaudio,
                        args=(samplerate, channels, self.system_audio_path)
                    )
                    system_thread.daemon = True
                    system_thread.start()

                    # Ghi âm từ microphone trong thread hiện tại
                    self._record_audio_with_sounddevice(samplerate, channels, self.mic_audio_path)

                    # Đợi thread system audio kết thúc - tăng timeout để đảm bảo thu được toàn bộ audio system
                    print("Đang đợi thread ghi âm hệ thống kết thúc...")
                    system_thread.join(timeout=10.0)  # Tăng timeout lên 10 giây

                    # Thêm thời gian chờ phụ sau khi thread hoàn tất
                    print("Thread ghi âm hệ thống đã kết thúc, đợi thêm để đảm bảo buffer được ghi xuống đĩa...")
                    time.sleep(1.0)  # Đợi thêm 1 giây sau khi thread kết thúc

                    # Kết hợp 2 nguồn âm thanh
                    self._mix_audio_streams(self.system_audio_path, self.mic_audio_path, self.audio_path)
                else:
                    # Chỉ ghi system audio không có microphone
                    print("Chỉ ghi ÂM THANH HỆ THỐNG (không ghi microphone)")
                    self._record_system_audio_with_pyaudio(samplerate, channels, self.audio_path)
            elif record_system and not use_pyaudio:
                # PyAudio không khả dụng, thử dùng sounddevice cho system audio
                print("PyAudio không khả dụng, sử dụng sounddevice cho ghi âm hệ thống")
                self._record_audio_with_sounddevice(samplerate, channels, self.audio_path)
            elif record_mic:
                # Chỉ ghi microphone
                print("Chỉ ghi ÂM THANH MICROPHONE")
                self._record_audio_with_sounddevice(samplerate, channels, self.audio_path)
            else:
                # Không ghi âm thanh nào
                print("Không có tùy chọn ghi âm nào được bật. Sẽ tạo video không có âm thanh.")
                # Tạo file âm thanh trống để tránh lỗi
                try:
                    import wave
                    import struct
                    import math

                    print(f"Tạo file âm thanh trống: {self.audio_path}")
                    duration = 1.0  # 1 giây âm thanh trống

                    # Tạo file WAV trống
                    with wave.open(self.audio_path, 'wb') as wf:
                        wf.setnchannels(channels)
                        wf.setsampwidth(2)  # 16-bit
                        wf.setframerate(samplerate)

                        # Tạo dữ liệu âm thanh im lặng (zero amplitude)
                        num_frames = int(duration * samplerate)
                        silent_data = struct.pack('h', 0) * channels * num_frames
                        wf.writeframes(silent_data)

                    print(f"Đã tạo thành công file âm thanh trống với {duration} giây im lặng")
                except Exception as e:
                    print(f"Lỗi khi tạo file âm thanh trống: {e}")

            if os.path.exists(self.audio_path):
                print(f"Âm thanh đã được lưu tại {self.audio_path}")
                print(f"Kích thước file: {os.path.getsize(self.audio_path)} bytes")
            else:
                print("CẢNH BÁO: File âm thanh không được tạo")

        except Exception as e:
            print(f"Lỗi khi ghi âm: {e}")
            import traceback
            traceback.print_exc()

    def _mix_audio_streams(self, system_path, mic_path, output_path):
        """Kết hợp âm thanh hệ thống và microphone thành một file"""
        try:
            import shutil
            if not os.path.exists(system_path) or not os.path.exists(mic_path):
                print("Thiếu file âm thanh để kết hợp")
                # Nếu không có một file, sao chép file còn lại làm file đầu ra
                if os.path.exists(system_path):
                    shutil.copy2(system_path, output_path)
                    print(f"Đã sử dụng file âm thanh hệ thống")
                elif os.path.exists(mic_path):
                    shutil.copy2(mic_path, output_path)
                    print(f"Đã sử dụng file âm thanh microphone")
                return

            # Sử dụng ffmpeg để mix hai file âm thanh
            cmd = [
                FFMPEG_PATH,
                "-y",  # Ghi đè file nếu đã tồn tại
                "-i", system_path,  # File âm thanh hệ thống
                "-i", mic_path,     # File âm thanh microphone
                "-filter_complex", "amix=inputs=2:duration=longest:dropout_transition=2", # Trộn âm thanh
                "-ac", "2",         # Output 2 channel
                output_path         # File đầu ra
            ]

            print(f"Đang kết hợp âm thanh hệ thống và microphone: {' '.join(cmd)}")
            subprocess.run(cmd, check=True)

            print(f"Đã kết hợp âm thanh thành công: {output_path}")

        except Exception as e:
            print(f"Lỗi khi kết hợp âm thanh: {e}")
            if os.path.exists(system_path):
                shutil.copy2(system_path, output_path)
                print(f"Fallback: Đã sử dụng file âm thanh hệ thống")
            elif os.path.exists(mic_path):
                shutil.copy2(mic_path, output_path)
                print(f"Fallback: Đã sử dụng file âm thanh microphone")

    def _record_system_audio_with_pyaudio(self, samplerate, channels, output_path):
        """Ghi âm thanh hệ thống sử dụng PyAudio với WASAPI"""
        print(f"===== DEBUG: Bắt đầu ghi âm hệ thống =====")
        print(f"Platform: {platform.system()}")
        print(f"Output path: {output_path}")
        try:
            print(f"Bắt đầu ghi âm HỆ THỐNG với PyAudio vào file {output_path}")

            # Kiểm tra nếu chế độ ghi âm khẩn cấp được bật
            use_universal_mode = True  # Luôn bật chế độ này cho ghi âm hệ thống đáng tin cậy hơn
            print(f"Chế độ ghi âm Universal Mode: {use_universal_mode}")

            # Nếu đang sử dụng chế độ khẩn cấp, sử dụng microphone để ghi âm từ thiết bị phát
            if use_universal_mode and platform.system() == 'Windows':
                print("Sử dụng chế độ ghi âm Universal cho Windows")
                self._record_audio_with_sounddevice(samplerate, channels, output_path)
                # Kiểm tra file âm thanh đã tạo
                if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
                    print(f"Đã tạo file âm thanh thành công: {output_path} ({os.path.getsize(output_path)} bytes)")
                    return
                else:
                    print("Không thể tạo file âm thanh với chế độ universal. Quay về phương pháp thông thường...")

            # Đảm bảo chúng ta có module pyaudio
            import sys
            if 'pyaudio' not in sys.modules:
                import pyaudio

            p = pyaudio.PyAudio()

            # Tìm thiết bị loopback cho âm thanh hệ thống
            device_info = None
            wasapi_loopback_device = None
            voicemeeter_devices = []

            # Hiển thị thông tin tất cả thiết bị âm thanh
            print("Danh sách thiết bị âm thanh:")
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                print(f"{i}: {info['name']} - Input channels: {info['maxInputChannels']} - Output channels: {info['maxOutputChannels']}")

                name_lower = str(info['name']).lower()
                # Phát hiện tất cả các thiết bị VoiceMeeter
                if 'voicemeeter' in name_lower or 'vb-audio' in name_lower:
                    voicemeeter_devices.append((i, info))
                    print(f"   --> Thiết bị VoiceMeeter được phát hiện")

                # Tìm thiết bị loopback cho âm thanh hệ thống
                if info['maxInputChannels'] > 0:
                    # Mở rộng danh sách phát hiện thiết bị loopback
                    if ('loopback' in name_lower or 'stereo mix' in name_lower or 
                        'what u hear' in name_lower or 'voicemeeter' in name_lower or
                        'cable output' in name_lower or 'virtual' in name_lower or
                        'output capture' in name_lower or 'vb-audio' in name_lower):

                        # Thiết bị đặc biệt dành cho VoiceMeeter với tai nghe
                        is_voicemeeter_special = ('vaio' in name_lower or 
                                               'vb-audio' in name_lower or 
                                               'aux' in name_lower)

                        # Ưu tiên thiết bị VoiceMeeter VAIO với tai nghe
                        if is_voicemeeter_special:
                            wasapi_loopback_device = i
                            device_info = info
                            print(f"Đã tìm thấy thiết bị VoiceMeeter ưu tiên: {info['name']}")
                        # Nếu chưa tìm thấy VoiceMeeter đặc biệt, lưu thiết bị thông thường
                        elif wasapi_loopback_device is None:
                            wasapi_loopback_device = i
                            device_info = info
                            print(f"Đã tìm thấy thiết bị ghi âm hệ thống: {info['name']}")

            # Kiểm tra nếu người dùng đã chọn thiết bị cụ thể từ combobox hoặc từ tùy chọn ghi âm
            specific_device = None
            if hasattr(self, 'selected_audio_device'):
                specific_device = self.selected_audio_device
                print(f"Sử dụng thiết bị từ tùy chọn ghi âm: {specific_device}")
            elif hasattr(self, 'system_audio_device_var'):
                specific_device = self.system_audio_device_var.get()
                print(f"Sử dụng thiết bị từ combobox: {specific_device}")

            if specific_device and specific_device != "Auto detect":
                print(f"Tìm thiết bị đã chọn: {specific_device}")
                # Tìm chính xác thiết bị đã chọn
                device_found = False

                # Tìm kiếm trực tiếp thiết bị VoiceMeeter Output/A1 cho tai nghe
                is_voicemeeter_selected = False
                if 'voicemeeter' in specific_device.lower():
                    is_voicemeeter_selected = True
                    print(f"Đã chọn thiết bị VoiceMeeter, cần tìm kiếm đặc biệt...")

                for i in range(p.get_device_count()):
                    info = p.get_device_info_by_index(i)
                    name = str(info['name'])

                    # Kiểm tra thiết bị chọn cụ thể
                    if specific_device in name:
                        wasapi_loopback_device = i
                        device_info = info
                        device_found = True
                        print(f"Đã tìm thấy thiết bị đã chọn: {info['name']}")
                        break

                # Nếu đang sử dụng VoiceMeeter nhưng không tìm thấy thiết bị cụ thể
                if not device_found and is_voicemeeter_selected:
                    print("Tìm thiết bị VoiceMeeter thay thế...")

                    # Ưu tiên tìm thiết bị VB-Audio đặc biệt
                    vb_audio_candidates = []
                    for i, info in voicemeeter_devices:
                        # Ghi log tất cả thiết bị VoiceMeeter tìm thấy
                        print(f"VoiceMeeter device: {i}: {info['name']} - Input: {info['maxInputChannels']}")

                        # Ưu tiên thiết bị VAIO/A1 cho tai nghe
                        name_lower = str(info['name']).lower()
                        if ('vaio' in name_lower or 'aux' in name_lower or 'a1' in name_lower or 
                            'vb-audio' in name_lower):
                            if info['maxInputChannels'] > 0:  # Ưu tiên thiết bị input
                                wasapi_loopback_device = i
                                device_info = info
                                device_found = True
                                print(f"Đã chọn thiết bị VoiceMeeter A1/VAIO: {info['name']}")
                                break
                            else:
                                vb_audio_candidates.append((i, info))

                    # Nếu không tìm được thiết bị input đặc biệt, sử dụng output
                    if not device_found and vb_audio_candidates:
                        i, info = vb_audio_candidates[0]
                        wasapi_loopback_device = i
                        device_info = info
                        device_found = True
                        print(f"Đã chọn thiết bị VoiceMeeter output: {info['name']}")

                    # Nếu vẫn không tìm thấy, sử dụng thiết bị VoiceMeeter bất kỳ
                    if not device_found and voicemeeter_devices:
                        i, info = voicemeeter_devices[0]
                        wasapi_loopback_device = i
                        device_info = info
                        device_found = True
                        print(f"Đã chọn thiết bị VoiceMeeter bất kỳ: {info['name']}")

            # Trên Linux (Replit), phương pháp khác
            if platform.system() == 'Linux':
                print("Hệ thống Linux được phát hiện, đang tìm thiết bị cho phép ghi âm hệ thống...")

                # Thử tìm thiết bị monitor hoặc output cho Linux
                for i in range(p.get_device_count()):
                    info = p.get_device_info_by_index(i)
                    name_lower = str(info['name']).lower()
                    # Tìm các thiết bị monitor hoặc thiết bị đặc biệt trên Linux
                    if ('monitor' in name_lower or 'output' in name_lower or 'pulse' in name_lower or 'default' in name_lower) and info['maxInputChannels'] > 0:
                        wasapi_loopback_device = i
                        device_info = info
                        print(f"Linux: Tìm thấy thiết bị phù hợp cho ghi âm hệ thống: {info['name']}")

                # Nếu không tìm được, sử dụng thiết bị mặc định
                if wasapi_loopback_device is None:
                    try:
                        # Trên Linux thường thiết bị 0 là mặc định và có thể hoạt động
                        wasapi_loopback_device = 0
                        device_info = p.get_device_info_by_index(0)
                        print(f"Linux: Sử dụng thiết bị đầu tiên: {device_info['name']}")
                    except Exception as e:
                        print(f"Không thể lấy thiết bị đầu tiên: {e}")

            # Nếu không tìm được thiết bị loopback cụ thể, sử dụng các thiết bị đặc biệt dựa trên hệ điều hành
            elif wasapi_loopback_device is None:
                if platform.system() == 'Windows':
                    # Tìm thiết bị mặc định
                    try:
                        default_device = p.get_default_output_device_info()
                        wasapi_loopback_device = int(default_device['index'])
                        device_info = default_device
                        print(f"Windows: Sử dụng thiết bị output mặc định cho WASAPI loopback: {default_device['name']}")
                    except Exception as e:
                        print(f"Không thể lấy thiết bị mặc định: {e}")
                        # Thiết bị đầu tiên có input
                        for i in range(p.get_device_count()):
                            info = p.get_device_info_by_index(i)
                            if info['maxInputChannels'] > 0:
                                wasapi_loopback_device = i
                                device_info = info
                                print(f"Sử dụng thiết bị input đầu tiên: {info['name']}")
                                break
                elif platform.system() == 'Darwin':  # macOS
                    print("Trên macOS, có thể cần cài đặt BlackHole để ghi âm hệ thống")

            # Nếu vẫn không tìm được thiết bị
            if wasapi_loopback_device is None or device_info is None:
                print("Không tìm thấy thiết bị phù hợp để ghi âm hệ thống")
                return

            print(f"Đang sử dụng thiết bị {wasapi_loopback_device}: {device_info['name']}")

            # Hiển thị thông tin bổ sung về thiết bị
            print(f"Thông tin thiết bị: {device_info}")

            # Mở stream - thử với loopback trên Windows
            stream_kwargs = {
                "format": pyaudio.paInt16,
                "channels": channels,
                "rate": samplerate,
                "input": True,
                "input_device_index": wasapi_loopback_device,
                "frames_per_buffer": 1024
            }

            # Thêm tham số as_loopback cho Windows (chỉ chạy trên Windows và PyAudio phiên bản mới)
            if platform.system() == 'Windows':
                # Thử kiểm tra version để quyết định có sử dụng as_loopback không
                pa_version = p.get_version_text() if hasattr(p, 'get_version_text') else "Unknown"
                print(f"PyAudio version: {pa_version}")

                if hasattr(pyaudio, 'get_portaudio_version'):
                    pa_version_num = pyaudio.get_portaudio_version()
                    print(f"PortAudio version: {pa_version_num}")

                # Thử thêm as_loopback nếu có thể
                try:
                    stream_kwargs["as_loopback"] = True
                    print("Added as_loopback=True parameter")
                except Exception as e:
                    print(f"WASAPI loopback không được hỗ trợ: {e}")

            print(f"Stream parameters: {stream_kwargs}")
            stream = p.open(**stream_kwargs)

            print("Đã bắt đầu ghi âm HỆ THỐNG...")
            self.audio_frames = []

            # Ghi âm
            while self.audio_recording:
                try:
                    data = stream.read(1024, exception_on_overflow=False)
                    # Không khuếch đại âm thanh để tránh rè
                    self.audio_frames.append(data)
                except Exception as e:
                    print(f"Lỗi khi đọc từ stream: {e}")
                time.sleep(0.01)  # Giảm CPU usage

            # Dừng và đóng stream
            stream.stop_stream()
            stream.close()
            p.terminate()

            # Kiểm tra nếu không có frame audio nào được ghi
            if not self.audio_frames:
                print("CẢNH BÁO: Không ghi được âm thanh hệ thống")
                return

            # Lưu audio frames vào file WAV với padding 1 giây
            with wave.open(output_path, 'wb') as wf:
                wf.setnchannels(channels)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(samplerate)

                # Ghi frames âm thanh đã thu được
                audio_data = b''.join(self.audio_frames)
                wf.writeframes(audio_data)

                # Thêm 1 giây im lặng vào cuối để tránh bị cắt âm thanh
                # Số bytes = (sample rate) * (số channels) * (bytes per sample)
                silence_bytes = b'\x00' * samplerate * channels * 2
                wf.writeframes(silence_bytes)

                # Ghi thêm một lần nữa để đảm bảo buffer được flush
                wf.writeframes(b'')

            print(f"Đã ghi âm hệ thống thành công (với padding thêm 1 giây im lặng). File âm thanh: {output_path}")

            # Thử chuẩn hóa âm thanh sau khi ghi (vì có thể âm lượng quá nhỏ)
            try:
                import subprocess
                normalized_file = output_path.replace('.wav', '_normalized.wav')
                cmd = [
                    FFMPEG_PATH,
                    '-y',
                    '-i', output_path,
                    '-af', 'highpass=f=200,lowpass=f=10000', # Chỉ lọc tần số, không chuẩn hóa hay khuếch đại âm lượng
                    normalized_file
                ]
                subprocess.run(cmd, check=True)

                # Nếu chuẩn hóa thành công, thay thế file cũ
                if os.path.exists(normalized_file) and os.path.getsize(normalized_file) > 0:
                    import shutil
                    shutil.move(normalized_file, output_path)
                    print(f"Đã lọc tần số cho file {output_path} (không khuếch đại âm lượng)")
            except Exception as e:
                print(f"Không thể chuẩn hóa âm lượng: {e}")

        except Exception as e:
            print(f"Lỗi khi ghi âm hệ thống: {e}")
            import traceback
            traceback.print_exc()

    def _record_audio_with_sounddevice(self, samplerate, channels, output_path):
        """Ghi âm từ thiết bị microphone sử dụng sounddevice (phương thức dự phòng)"""
        try:
            print(f"Bắt đầu ghi âm MICROPHONE bằng sounddevice vào file {output_path}")

            # Đảm bảo không khuếch đại âm thanh để tránh âm thanh bị rè
            self.audio_gain = 1.0  # Không khuếch đại (giá trị 1.0 = không thay đổi âm lượng)
            print(f"Không sử dụng khuếch đại âm thanh để tránh âm thanh bị rè")

            # Liệt kê thiết bị âm thanh
            print("Danh sách thiết bị sounddevice:")
            devices = sd.query_devices()
            for i, device in enumerate(devices):
                print(f"{i}: {device['name']} (input={device['max_input_channels']}, output={device['max_output_channels']})")

            # Tìm thiết bị mặc định
            try:
                default_device = sd.query_devices(kind='input')
                print(f"Thiết bị input mặc định: {default_device['name']}")
            except Exception as e:
                print(f"Không lấy được thiết bị mặc định: {e}")

            # Bắt đầu ghi âm
            self.audio_frames = []
            with sd.InputStream(samplerate=samplerate, channels=channels, 
                               callback=self._audio_callback):
                while self.audio_recording:
                    time.sleep(0.1)  # Giảm CPU usage

            # Kiểm tra nếu không có frame audio nào được ghi
            if not self.audio_frames:
                print("Không có audio frame nào được ghi - Tạo file âm thanh trống")
                # Tạo file WAV trống để tránh lỗi không tìm thấy file
                with wave.open(output_path, 'wb') as wf:
                    wf.setnchannels(channels)
                    wf.setsampwidth(2)  # 16-bit
                    wf.setframerate(samplerate)
                    # Tạo 1 giây im lặng
                    wf.writeframes(b'\x00' * samplerate * channels * 2)
                print(f"Đã tạo file âm thanh trống: {output_path}")
                return

            # Lưu audio frames vào file WAV - thêm padding để tránh bị cắt âm thanh
            with wave.open(output_path, 'wb') as wf:
                wf.setnchannels(channels)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(samplerate)

                # Ghi frames âm thanh đã thu được
                audio_data = b''.join(self.audio_frames)
                wf.writeframes(audio_data)

                # Thêm 1 giây im lặng vào cuối để tránh bị cắt âm thanh
                # Số bytes = (sample rate) * (số channels) * (bytes per sample)
                silence_bytes = b'\x00' * samplerate * channels * 2
                wf.writeframes(silence_bytes)

                # Ghi thêm một lần nữa để đảm bảo buffer được flush
                wf.writeframes(b'')

            print(f"Ghi âm microphone hoàn tất (với padding thêm 1 giây im lặng): {output_path}")

        except Exception as e:
            print(f"Lỗi khi ghi âm với sounddevice: {e}")
            import traceback
            traceback.print_exc()

    def _audio_callback(self, indata, frames, time, status):
        """Callback để xử lý dữ liệu âm thanh đầu vào"""
        if status:
            print(f"Trạng thái callback âm thanh: {status}")

        if self.audio_recording:
            try:
                # Không khuếch đại âm thanh để tránh rè
                # Chuyển đổi sang int16 không qua khuếch đại
                import numpy as np
                int_data = (indata * 32767).astype(np.int16)

                # Lưu dữ liệu
                self.audio_frames.append(int_data.tobytes())
            except Exception as e:
                print(f"Lỗi trong audio callback: {e}")

    def _combine_audio_video(self):
        """Kết hợp file video và âm thanh thành một MP4 hoàn chỉnh sử dụng subprocess gọi ffmpeg"""
        # In thêm thông tin chẩn đoán để tìm hiểu vấn đề về âm thanh
        try:
            print("Bắt đầu quá trình kết hợp audio và video")

            # Kiểm tra xem ffmpeg có được cài đặt không
            try:
                ffmpeg_check = subprocess.run([FFMPEG_PATH, '-version'], 
                                            stdout=subprocess.PIPE, 
                                            stderr=subprocess.PIPE, 
                                            timeout=3)
                if ffmpeg_check.returncode == 0:
                    print(f"FFMPEG đã được cài đặt tại: {FFMPEG_PATH}")
                else:
                    print(f"FFMPEG không hoạt động đúng tại: {FFMPEG_PATH}")
                    messagebox.showwarning("FFMPEG Không Hoạt Động", 
                                         f"FFMPEG không hoạt động đúng tại đường dẫn: {FFMPEG_PATH}\nVideo sẽ được lưu không có âm thanh.")
                    return
            except Exception as e:
                print(f"Lỗi khi kiểm tra FFMPEG: {e}")
                print(f"Đường dẫn FFMPEG đã cấu hình: {FFMPEG_PATH}")
                # Thông báo cho người dùng
                messagebox.showwarning("FFMPEG Không Có Sẵn", 
                                     f"Không thể chạy FFMPEG tại đường dẫn: {FFMPEG_PATH}\n"
                                     "Video sẽ được lưu không có âm thanh.\n"
                                     f"Lỗi: {str(e)}")
                return

            # Tạo thư mục videos nếu chưa tồn tại
            videos_dir = os.path.join(os.getcwd(), "videos")
            if not os.path.exists(videos_dir):
                os.makedirs(videos_dir)

            # Tạo file đầu ra trong thư mục videos
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = os.path.join(videos_dir, f"combined_{timestamp}.mp4")

            # Tạo âm thanh mặc định (silence) nếu không có âm thanh được ghi
            # Kiểm tra nhiều đường dẫn âm thanh có thể có
            audio_path = getattr(self, 'audio_path', None)
            temp_audio_path = getattr(self, 'temp_audio_path', None)

            print(f"Checking audio paths:")
            print(f"audio_path: {audio_path}")
            print(f"temp_audio_path: {temp_audio_path}")

            # Kiểm tra tồn tại từng đường dẫn
            if audio_path and os.path.exists(audio_path):
                print(f"Found audio file at: {audio_path}")
                self.audio_path = audio_path
                audio_exists = True
            elif temp_audio_path and os.path.exists(temp_audio_path):
                print(f"Found temp audio file at: {temp_audio_path}")
                self.audio_path = temp_audio_path
                audio_exists = True
            else:
                print("No audio file found at any path")
                audio_exists = False

            if not audio_exists:
                print("Không tìm thấy file âm thanh, đang tạo âm thanh trống...")

                if hasattr(self, 'temp_video_path') and self.temp_video_path and os.path.exists(self.temp_video_path):
                    # Lấy thông tin về video để tạo âm thanh trống cùng độ dài
                    try:
                        # Sử dụng ffprobe để lấy thời lượng video
                        cmd = [
                            FFMPEG_PATH, 
                            "-i", self.temp_video_path, 
                            "-show_entries", "format=duration",
                            "-v", "quiet",
                            "-of", "csv=p=0"
                        ]
                        duration_output = subprocess.check_output(cmd, text=True).strip()
                        duration = float(duration_output)
                        print(f"Thời lượng video: {duration} giây")

                        # Tạo file âm thanh trống với thời lượng bằng video
                        self.audio_path = os.path.join(videos_dir, f"silence_{timestamp}.wav")
                        silence_cmd = [
                            FFMPEG_PATH,
                            "-f", "lavfi",
                            "-i", f"anullsrc=r=44100:cl=stereo",
                            "-t", str(duration),
                            "-q:a", "0",
                            "-c:a", "pcm_s16le",
                            self.audio_path
                        ]
                        subprocess.run(silence_cmd, check=True)
                        print(f"Đã tạo âm thanh trống: {self.audio_path}")
                        audio_exists = True
                    except Exception as e:
                        print(f"Lỗi khi tạo âm thanh trống: {e}")
                        messagebox.showinfo("Không Có Âm Thanh", 
                                        "Không thể tạo âm thanh. Video sẽ được lưu không có âm thanh.")
                        return
                else:
                    messagebox.showinfo("Không Có Âm Thanh", 
                                    "Không tìm thấy file âm thanh. Video sẽ được lưu không có âm thanh.")
                    return

            if not hasattr(self, 'temp_video_path') or not self.temp_video_path or not os.path.exists(self.temp_video_path):
                print("Không tìm thấy file video, không thể ghép với âm thanh")
                messagebox.showerror("Lỗi", "Không tìm thấy file video để ghép với âm thanh.")
                return

            # Kiểm tra kích thước của file âm thanh
            audio_size = os.path.getsize(self.audio_path)
            print(f"Kích thước file âm thanh: {audio_size} bytes")
            if audio_size < 100:  # Nếu file âm thanh quá nhỏ, có thể không có dữ liệu
                print("File âm thanh quá nhỏ, có thể không có âm thanh được ghi")
                messagebox.showwarning("File Âm Thanh Rỗng", 
                                     "File âm thanh dường như không có dữ liệu. Video có thể sẽ không có âm thanh.")

            print(f"Đang ghép video ({self.temp_video_path}) và audio ({self.audio_path})")
            print(f"File đầu ra: {output_file}")

            # Lọc tần số âm thanh trước khi ghép (không khuếch đại âm lượng)
            normalized_audio = os.path.join(videos_dir, f"normalized_{timestamp}.wav")
            normalize_cmd = [
                FFMPEG_PATH,
                '-y',
                '-i', self.audio_path,
                '-af', 'highpass=f=200,lowpass=f=10000',  # Chỉ lọc tần số, không tăng volume
                normalized_audio
            ]

            try:
                print("Đang lọc tần số âm thanh (không khuếch đại âm lượng)...")
                normalize_process = subprocess.run(normalize_cmd, 
                                                 stdout=subprocess.PIPE, 
                                                 stderr=subprocess.PIPE,
                                                 timeout=30)  # Thêm timeout 30 giây

                print(f"Kết quả chuẩn hóa âm thanh: {normalize_process.returncode}")
                if normalize_process.stderr:
                    print(f"Stderr: {normalize_process.stderr.decode()}")

                # Sử dụng audio đã chuẩn hóa nếu tạo thành công
                if os.path.exists(normalized_audio) and os.path.getsize(normalized_audio) > 0:
                    print(f"Âm thanh đã được lọc tần số (không khuếch đại): {normalized_audio}")
                    audio_input = normalized_audio
                else:
                    print("Không thể chuẩn hóa âm thanh, sử dụng bản gốc")
                    audio_input = self.audio_path

                # Gọi ffmpeg để ghép video và âm thanh - sử dụng cách đơn giản hơn
                # Xác định độ dài audio và video
                audio_duration_cmd = [
                    FFMPEG_PATH,
                    "-i", audio_input,
                    "-show_entries", "format=duration",
                    "-v", "quiet",
                    "-of", "csv=p=0"
                ]
                video_duration_cmd = [
                    FFMPEG_PATH,
                    "-i", self.temp_video_path,
                    "-show_entries", "format=duration",
                    "-v", "quiet",
                    "-of", "csv=p=0"
                ]

                try:
                    audio_duration = float(subprocess.check_output(audio_duration_cmd, text=True).strip())
                    video_duration = float(subprocess.check_output(video_duration_cmd, text=True).strip())

                    print(f"Thời lượng audio: {audio_duration} giây")
                    print(f"Thời lượng video: {video_duration} giây")

                    # Nếu audio dài hơn video, tạo video kéo dài khung hình cuối cùng
                    if audio_duration > video_duration:
                        print(f"Audio dài hơn video {audio_duration - video_duration} giây - tạo video kéo dài frame cuối")
                        # Chuẩn bị file video mới có độ dài bằng audio
                        extended_video = os.path.join(videos_dir, f"extended_{timestamp}.mp4")

                        # Lấy fps của video
                        fps_cmd = [
                            FFMPEG_PATH,
                            "-i", self.temp_video_path,
                            "-show_entries", "stream=r_frame_rate",
                            "-v", "quiet",
                            "-of", "csv=p=0"
                        ]
                        fps_str = subprocess.check_output(fps_cmd, text=True).strip()
                        # fps có thể trả về dạng phân số như "30000/1001", cần tính toán
                        if '/' in fps_str:
                            num, den = map(int, fps_str.split('/'))
                            fps = num / den
                        else:
                            fps = float(fps_str)

                        # Tạo video mở rộng bằng cách giữ frame cuối cùng
                        extend_cmd = [
                            FFMPEG_PATH,
                            "-y",
                            "-i", self.temp_video_path,  # Video gốc
                            "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration={audio_duration-video_duration}[v]",  # Kéo dài frame cuối
                            "-map", "[v]",  # Dùng output của filter
                            "-c:v", "libx264",  # Codec video
                            "-pix_fmt", "yuv420p",  # Pixel format chuẩn
                            extended_video  # Output
                        ]

                        print(f"Đang tạo video mở rộng với lệnh: {' '.join(extend_cmd)}")
                        extend_result = subprocess.run(extend_cmd, 
                                                    stdout=subprocess.PIPE, 
                                                    stderr=subprocess.PIPE,
                                                    timeout=120)  # Timeout 2 phút

                        if extend_result.returncode == 0 and os.path.exists(extended_video):
                            print(f"Đã tạo video mở rộng thành công: {extended_video}")
                            # Sử dụng video mở rộng cho quá trình ghép âm thanh
                            input_video = extended_video
                        else:
                            print(f"Không thể tạo video mở rộng: {extend_result.stderr.decode()}")
                            input_video = self.temp_video_path  # Sử dụng video gốc nếu lỗi
                    else:
                        input_video = self.temp_video_path  # Sử dụng video gốc nếu audio ngắn hơn
                except Exception as duration_err:
                    print(f"Lỗi khi xác định độ dài media: {duration_err}")
                    input_video = self.temp_video_path  # Sử dụng video gốc nếu có lỗi

                # Lệnh ghép video và audio
                command = [
                    FFMPEG_PATH, 
                    '-y',                      # Ghi đè lên file nếu đã tồn tại
                    '-i', input_video,         # Input video (có thể là video đã mở rộng)
                    '-i', audio_input,         # Input audio đã chuẩn hóa
                    '-c:v', 'copy',            # Copy video stream nguyên vẹn để tránh re-encoding
                    '-c:a', 'aac',             # Encode audio dạng AAC
                    '-b:a', '192k',            # Bitrate audio
                    output_file
                ]

                # Chạy lệnh ghép
                print("Đang ghép video và âm thanh...")
                result = subprocess.run(command, 
                                      stdout=subprocess.PIPE, 
                                      stderr=subprocess.PIPE,
                                      timeout=60)  # Timeout 60 giây

                # Kiểm tra kết quả
                if result.returncode == 0:
                    print(f"Video và âm thanh đã được kết hợp thành công: {output_file}")

                    # Kiểm tra file đầu ra
                    if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                        print(f"File đầu ra hợp lệ, kích thước: {os.path.getsize(output_file)} bytes")

                        # Lưu đường dẫn của video đã ghép (combined)
                        self.combined_video_path = output_file
                        print(f"Đường dẫn video đã ghép được cập nhật: {self.combined_video_path}")

                        # Xóa file video tạm thời ban đầu (không audio) nếu khác với file đã ghép
                        try:
                            if (self.temp_video_path != output_file and os.path.exists(self.temp_video_path) and 
                                not 'combined' in self.temp_video_path):
                                print(f"Xóa file video tạm không có audio: {self.temp_video_path}")
                                os.remove(self.temp_video_path)
                                print("Đã xóa file video tạm không có audio")
                        except Exception as video_cleanup_error:
                            print(f"Không thể xóa file video tạm: {video_cleanup_error}")

                        # Cập nhật đường dẫn video chính thành file đã ghép
                        self.temp_video_path = output_file
                        print(f"Đường dẫn video chính đã được cập nhật: {self.temp_video_path}")

                        # Thông báo thành công
                        messagebox.showinfo("Thành Công", "Video đã được ghi với âm thanh thành công!")
                    else:
                        print(f"File đầu ra không tồn tại hoặc rỗng: {output_file}")
                        messagebox.showerror("Lỗi", "Không tạo được file video với âm thanh")

                else:
                    print(f"Lỗi khi ghép audio và video, mã lỗi: {result.returncode}")
                    print(f"STDERR: {result.stderr.decode()}")
                    messagebox.showerror("Lỗi", f"Không thể kết hợp âm thanh và video.\nLỗi: {result.stderr.decode()[:200]}")

                # Xóa các file tạm
                try:
                    # Xóa file âm thanh đã chuẩn hóa
                    if os.path.exists(normalized_audio):
                        print(f"Xóa file âm thanh đã chuẩn hóa: {normalized_audio}")
                        os.remove(normalized_audio)
                        print("Đã xóa file âm thanh đã chuẩn hóa")

                    # Xóa file âm thanh gốc nếu đã hoàn tất ghép thành công
                    if os.path.exists(output_file) and os.path.getsize(output_file) > 0 and os.path.exists(self.audio_path):
                        print(f"Xóa file âm thanh gốc: {self.audio_path}")
                        os.remove(self.audio_path)
                        print("Đã xóa file âm thanh gốc")
                except Exception as cleanup_error:
                    print(f"Không thể xóa file âm thanh tạm: {cleanup_error}")

            except subprocess.TimeoutExpired:
                print("Quá trình xử lý ffmpeg mất quá nhiều thời gian và đã bị hủy.")
                messagebox.showerror("Timeout", "Quá trình xử lý ffmpeg mất quá nhiều thời gian và đã bị hủy.")
            except Exception as combine_error:
                print(f"Lỗi khi ghép audio và video: {combine_error}")
                import traceback
                traceback.print_exc()
                messagebox.showerror("Lỗi", f"Không thể kết hợp âm thanh và video.\nLỗi: {str(combine_error)}")

        except Exception as e:
            print(f"Lỗi trong quá trình ghép audio và video: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Lỗi", f"Không thể kết hợp âm thanh và video.\nLỗi: {str(e)}")

    def stop_recording(self):
        """Dừng ghi màn hình và lưu file MP4"""
        try:
            # Dừng ghi màn hình
            self.is_recording = False
            if hasattr(self, 'record_btn_form'):
                self.record_btn_form.config(text="Start Recording Screen & Audio")

            # Đợi xử lý kết thúc
            if hasattr(self, 'recording_thread') and self.recording_thread:
                self.recording_thread.join(timeout=5.0)

            # Hiển thị thông báo hoàn thành
            print(f"Recording completed successfully")

            # Lưu video
            self.save_temp_video()

            # Thêm âm thanh vào video
            # Gọi _combine_audio_video để tạo file combined (video + audio)
            self._combine_audio_video()

            # Hiển thị thông báo
            if hasattr(self, 'record_status'):
                # Ưu tiên hiển thị thông tin video combined (có âm thanh)
                if hasattr(self, 'combined_video_path') and self.combined_video_path:
                    self.record_status.config(text=f"Video with audio ready for flashcard")
                    if hasattr(self, 'video_info_label'):
                        self.video_info_label.config(text=f"Video: {os.path.basename(self.combined_video_path)}")

                    # Hiển thị thông báo cho người dùng
                    messagebox.showinfo("Recording Complete", 
                                      "Video recording with audio is ready!\n\n"
                                      "To save this to a flashcard:\n"
                                      "1. Fill in the text fields\n"
                                      "2. Click 'Add Flashcard'")
                else:
                    self.record_status.config(text=f"Video recorded (no audio): {os.path.basename(self.temp_video_path)}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop recording: {str(e)}")
            self.is_recording = False
            if hasattr(self, 'record_btn_form'):
                self.record_btn_form.config(text="Start Recording Screen & Audio")

    def save_temp_video(self):
        """Lưu video tạm thời"""
        try:
            if not hasattr(self, 'temp_video_path') or not self.temp_video_path or not os.path.exists(self.temp_video_path):
                messagebox.showerror("Error", "Recording file not found")
                return False

            # Tạo thư mục videos nếu chưa tồn tại
            videos_dir = os.path.join(os.getcwd(), "videos")
            if not os.path.exists(videos_dir):
                os.makedirs(videos_dir)
                print(f"Đã tạo thư mục videos: {videos_dir}")

            # Tạo tên video tạm
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            video_filename = f"temp_recording_{timestamp}.mp4"
            saved_path = os.path.join(videos_dir, video_filename)

            print(f"Lưu video từ {self.temp_video_path} sang {saved_path}")

            # Copy file video đã ghi
            import shutil
            shutil.copy2(self.temp_video_path, saved_path)
            print(f"Đã sao chép video thành công")

            # Kiểm tra file đã lưu
            if os.path.exists(saved_path):
                file_size = os.path.getsize(saved_path)
                print(f"Kích thước file đã lưu: {file_size} bytes")
                if file_size == 0:
                    print("CẢNH BÁO: File video rỗng")
            else:
                print("CẢNH BÁO: Không tìm thấy file video sau khi sao chép")

            # Cập nhật đường dẫn tạm
            self.temp_video_path = saved_path
            print(f"Đã cập nhật đường dẫn tạm: {self.temp_video_path}")

            return True
        except Exception as e:
            print(f"Lỗi khi lưu video tạm: {e}")
            import traceback
            traceback.print_exc()
            return False

    def save_video_to_current_card(self):
        """Lưu video MP4 vào thẻ hiện tại"""
        try:
            # Ưu tiên sử dụng video đã ghép với âm thanh (combined_video_path) nếu có
            video_to_use = None

            if hasattr(self, 'combined_video_path') and self.combined_video_path and os.path.exists(self.combined_video_path):
                video_to_use = self.combined_video_path
                print(f"Sử dụng video đã ghép với âm thanh: {video_to_use}")
            elif hasattr(self, 'temp_video_path') and self.temp_video_path and os.path.exists(self.temp_video_path):
                video_to_use = self.temp_video_path
                print(f"Sử dụng video không có âm thanh: {video_to_use}")
            else:
                messagebox.showerror("Error", "Recording file not found. Please record a video first.")
                return

            # Kiểm tra xem có flashcard nào không
            if not self.flashcards or self.current_index < 0 or self.current_index >= len(self.flashcards):
                messagebox.showerror("Error", "No flashcard selected to attach video to")
                return

            # Tạo thư mục videos nếu chưa tồn tại
            videos_dir = os.path.join(os.getcwd(), "videos")
            if not os.path.exists(videos_dir):
                os.makedirs(videos_dir)
                print(f"Đã tạo thư mục videos: {videos_dir}")

            # Đặt tên file dựa trên nội dung thẻ
            card = self.flashcards[self.current_index]
            # Loại bỏ các ký tự không hợp lệ cho tên file
            card_text = card["originalText"].replace(" ", "_").replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace("\"", "_").replace("<", "_").replace(">", "_").replace("|", "_")
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

            # Tạo tên file dựa trên loại video (có âm thanh hoặc không)
            video_prefix = "video_with_audio" if hasattr(self, 'combined_video_path') and self.combined_video_path else "video"
            video_filename = f"{video_prefix}_{card_text}_{timestamp}.mp4"
            video_path = os.path.join(videos_dir, video_filename)

            print(f"Lưu video từ {video_to_use} vào flashcard {card_text}")
            print(f"Đường dẫn đích: {video_path}")

            # Copy file video đã ghi
            import shutil
            shutil.copy2(video_to_use, video_path)

            # Kiểm tra file đã lưu
            if os.path.exists(video_path):
                file_size = os.path.getsize(video_path)
                print(f"Video đã được lưu, kích thước: {file_size} bytes")
            else:
                print("CẢNH BÁO: Video không được lưu thành công")
                messagebox.showerror("Error", "Failed to save video file")
                return

            # Cập nhật thông tin card - sử dụng đường dẫn tương đối
            relative_path = os.path.join("videos", os.path.basename(video_path))
            card["gifUrl"] = relative_path  # Sử dụng đường dẫn tương đối để dễ di chuyển

            # Cập nhật hiển thị và lưu
            self.save_flashcards()
            self.display_current_card()

            # Hiển thị thông báo
            if hasattr(self, 'combined_video_path') and self.combined_video_path:
                messagebox.showinfo("Success", "Video with audio saved to flashcard successfully")
            else:
                messagebox.showinfo("Success", "Video saved to flashcard successfully")

            # In thông tin debug
            print(f"Video đã lưu vào flashcard {self.current_index}: {card['originalText']}")
            print(f"Đường dẫn tương đối trong flashcard: {relative_path}")
            print(f"Đường dẫn tuyệt đối: {video_path}")

            # Xóa các file tạm thời không cần thiết sau khi đã lưu vào flashcard
            try:
                # Xóa file video tạm không có audio nếu có
                if (hasattr(self, 'temp_video_path') and self.temp_video_path and 
                    os.path.exists(self.temp_video_path) and 
                    self.temp_video_path != video_path and
                    "temp_recording" in self.temp_video_path):
                    print(f"Xóa file video tạm sau khi lưu vào flashcard: {self.temp_video_path}")
                    os.remove(self.temp_video_path)
                    print("Đã xóa file video tạm")

                # Xóa file video combined tạm nếu có và khác với file đã lưu
                if (hasattr(self, 'combined_video_path') and self.combined_video_path and 
                    os.path.exists(self.combined_video_path) and 
                    self.combined_video_path != video_path and
                    "combined" in self.combined_video_path):
                    print(f"Xóa file video combined tạm: {self.combined_video_path}")
                    os.remove(self.combined_video_path)
                    print("Đã xóa file video combined tạm")

                # Xóa file âm thanh gốc nếu còn
                if hasattr(self, 'audio_path') and self.audio_path and os.path.exists(self.audio_path):
                    print(f"Xóa file âm thanh gốc: {self.audio_path}")
                    os.remove(self.audio_path)
                    print("Đã xóa file âm thanh gốc")

                # Cập nhật đường dẫn video để tránh lỗi khi tiếp tục sử dụng
                self.temp_video_path = video_path
                if hasattr(self, 'combined_video_path'):
                    self.combined_video_path = video_path

                print("Đã xóa tất cả file tạm không cần thiết")
            except Exception as cleanup_error:
                print(f"Lỗi khi xóa file tạm: {cleanup_error}")
                # Không hiển thị lỗi cho người dùng vì việc xóa file tạm không ảnh hưởng đến chức năng chính

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save video: {str(e)}")
            print(f"Lỗi trong save_video_to_current_card: {e}")
            import traceback
            traceback.print_exc()

    def display_video(self, video_path):
        """Phát video MP4 với âm thanh sử dụng VLC hoặc fallback OpenCV+pygame"""
        print(f"Starting video playback: {video_path}")
        try:
            # Dừng video đang phát nếu có
            if hasattr(self, 'is_video_playing') and self.is_video_playing:
                self._stop_video()

            # Xóa frame phân tích trên mặt trước nếu có để tránh text trùng lặp
            if hasattr(self, 'front_analyzed_frame') and self.front_analyzed_frame:
                self.front_analyzed_frame.destroy()
                self.front_analyzed_frame = None

            # Xóa tất cả widget trong video_frame
            for widget in self.video_frame.winfo_children():
                widget.destroy()

            # Kiểm tra video có tồn tại không
            if not os.path.exists(video_path):
                print(f"Video path does not exist: {video_path}")
                return

            # Lưu đường dẫn video hiện tại
            self.current_video_path = video_path

            # Thử sử dụng VLC trước
            if VLC_AVAILABLE:
                self._display_video_vlc(video_path)
            else:
                # Fallback to old method
                self._display_video_opencv(video_path)

        except Exception as e:
            print(f"Error displaying video: {e}")
            messagebox.showerror("Video Error", f"Could not play video: {str(e)}")

    def _display_video_vlc(self, video_path):
        """Phát video sử dụng VLC"""
        print("Using VLC for video playback")

        # Tạo frame chứa controls video
        self.video_controls_frame = ttk.Frame(self.video_frame)
        self.video_controls_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # Frame cho các nút điều khiển
        controls_btn_frame = ttk.Frame(self.video_controls_frame)
        controls_btn_frame.pack(fill=tk.X, pady=5)

        # Nút play/pause video
        self.play_pause_btn = ttk.Button(
            controls_btn_frame,
            text="⏸️ Pause",
            command=self._toggle_vlc_play_pause
        )
        self.play_pause_btn.pack(side=tk.LEFT, padx=5)

        # Nút restart video
        restart_btn = ttk.Button(
            controls_btn_frame,
            text="🔄 Restart",
            command=self._restart_vlc_video
        )
        restart_btn.pack(side=tk.LEFT, padx=5)

        # Nút mở video trong trình phát bên ngoài
        open_external_btn = ttk.Button(
            controls_btn_frame,
            text="🔊 Open External",
            command=lambda: self.open_external_video(video_path)
        )
        open_external_btn.pack(side=tk.LEFT, padx=5)

        # Tạo nhãn hiển thị thông tin video
        self.video_info = ttk.Label(
            self.video_controls_frame, 
            text=f"Video: {os.path.basename(video_path)} (VLC)", 
            anchor="center"
        )
        self.video_info.pack(side=tk.RIGHT, fill=tk.X, padx=5)

        # Tạo frame cho video
        self.vlc_frame = tk.Frame(self.video_frame, bg='black')
        self.vlc_frame.pack(fill=tk.BOTH, expand=True)

        # Khởi tạo VLC
        try:
            # Tạo VLC instance với các options cho loop và audio
            vlc_args = [
                '--intf', 'dummy',  # No interface
                '--no-xlib',  # Disable X11
                '--quiet',  # Quiet mode
                '--loop',  # Enable looping
            ]

            self.vlc_instance = vlc.Instance(vlc_args)
            self.vlc_player = self.vlc_instance.media_player_new()

            # Set video output window
            if platform.system() == "Windows":
                self.vlc_player.set_hwnd(self.vlc_frame.winfo_id())
            else:
                self.vlc_player.set_xwindow(self.vlc_frame.winfo_id())

            # Load media
            media = self.vlc_instance.media_new(video_path)
            self.vlc_player.set_media(media)

            # Set up media list for looping
            self.vlc_media_list = self.vlc_instance.media_list_new([video_path])
            self.vlc_list_player = self.vlc_instance.media_list_player_new()
            self.vlc_list_player.set_media_list(self.vlc_media_list)
            self.vlc_list_player.set_media_player(self.vlc_player)
            self.vlc_list_player.set_playback_mode(vlc.PlaybackMode.loop)

            # Start playing with loop
            self.vlc_list_player.play()
            self.is_video_playing = True
            self.vlc_is_paused = False

            print("VLC video playback started with loop enabled")

        except Exception as e:
            print(f"Error initializing VLC: {e}")
            # Fallback to OpenCV method
            self._display_video_opencv(video_path)

    def _toggle_vlc_play_pause(self):
        """Toggle play/pause cho VLC player"""
        try:
            if hasattr(self, 'vlc_list_player') and self.vlc_list_player:
                if self.vlc_is_paused:
                    self.vlc_list_player.play()
                    self.play_pause_btn.config(text="⏸️ Pause")
                    self.vlc_is_paused = False
                    print("VLC video resumed")
                else:
                    self.vlc_list_player.pause()
                    self.play_pause_btn.config(text="▶️ Play")
                    self.vlc_is_paused = True
                    print("VLC video paused")
        except Exception as e:
            print(f"Error toggling VLC playback: {e}")

    def _restart_vlc_video(self):
        """Restart VLC video from beginning"""
        try:
            if hasattr(self, 'vlc_list_player') and self.vlc_list_player:
                self.vlc_list_player.stop()
                self.vlc_list_player.play()
                self.vlc_is_paused = False
                self.play_pause_btn.config(text="⏸️ Pause")
                print("VLC video restarted")
        except Exception as e:
            print(f"Error restarting VLC video: {e}")

    def _display_video_opencv(self, video_path):
        """Fallback: Phát video sử dụng OpenCV + pygame (phương pháp cũ)"""
        print("Using OpenCV + pygame for video playback (fallback)")

        # Lưu path video để sử dụng khi restart
        self.current_video_path = video_path

        # Tạo frame chứa controls video
        self.video_controls_frame = ttk.Frame(self.video_frame)
        self.video_controls_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # Frame cho các nút điều khiển
        controls_btn_frame = ttk.Frame(self.video_controls_frame)
        controls_btn_frame.pack(fill=tk.X, pady=5)

        # Nút play/pause video
        self.play_pause_btn = ttk.Button(
            controls_btn_frame,
            text="⏸️ Pause",
            command=self._toggle_play_pause
        )
        self.play_pause_btn.pack(side=tk.LEFT, padx=5)

        # Nút mở video trong trình phát bên ngoài
        open_external_btn = ttk.Button(
            controls_btn_frame,
            text="🔊 Open External",
            command=lambda: self.open_external_video(video_path)
        )
        open_external_btn.pack(side=tk.LEFT, padx=5)

        # Tạo nhãn hiển thị thông tin video
        self.video_info = ttk.Label(
            self.video_controls_frame, 
            text=f"Video: {os.path.basename(video_path)} (OpenCV)", 
            anchor="center"
        )
        self.video_info.pack(side=tk.RIGHT, fill=tk.X, padx=5)

        # Tạo canvas cho video
        self.video_canvas = tk.Canvas(self.video_frame, bg='black')
        self.video_canvas.pack(fill=tk.BOTH, expand=True)

        # Khởi tạo OpenCV video capture và pygame audio
        try:
            self.video_cap = cv2.VideoCapture(video_path)
            if not self.video_cap.isOpened():
                raise Exception("Cannot open video file")

            # Lấy thông tin video
            self.video_fps = self.video_cap.get(cv2.CAP_PROP_FPS)
            if self.video_fps <= 0:
                self.video_fps = 30  # Default FPS

            # Khởi tạo queue cho frames
            self.frame_queue = queue.Queue(maxsize=10)

            # Bắt đầu thread đọc frames
            self.is_video_playing = True
            self.is_paused = False
            self.video_looped = False

            # Thread đọc frames
            self.video_thread = threading.Thread(target=self._read_frames, args=(self.video_cap,))
            self.video_thread.daemon = True
            self.video_thread.start()

            # Bắt đầu cập nhật frames trên UI
            self._update_video_frame()

            print("OpenCV video playback started")

        except Exception as e:
            print(f"Error starting OpenCV video playback: {e}")
            # Hiển thị thông báo lỗi
            error_label = ttk.Label(self.video_frame, text=f"Cannot play video: {str(e)}", anchor="center")
            error_label.pack(fill=tk.BOTH, expand=True)
            self.video_canvas.pack(fill=tk.BOTH, expand=True)

            # Thử phát video với pygame để có âm thanh nếu đang chạy trong Visual Studio Code
            try:
                # Hiển thị thông báo đang chuẩn bị phát video
                loading_label = ttk.Label(self.video_canvas, text="Loading video...", font=("Arial", 14))
                loading_label.pack(expand=True)
                self.video_canvas.update()

                # Kiểm tra xem video có âm thanh không
                has_audio = has_audio_track(video_path)

                # Kiểm tra nếu pygame mixer khả dụng (chỉ trong môi trường có âm thanh)
                pygame_mixer_available = False
                try:
                    # Kiểm tra biến toàn cục hoặc thử khởi tạo
                    if 'PYGAME_MIXER_AVAILABLE' in globals() and PYGAME_MIXER_AVAILABLE:
                        pygame_mixer_available = True
                    elif pygame.get_init() and pygame.mixer.get_init():
                        pygame_mixer_available = True
                    elif not pygame.get_init():
                        pygame.init()
                        pygame.mixer.init()
                        pygame_mixer_available = True
                except Exception:
                    pygame_mixer_available = False

                # Nếu có âm thanh và pygame mixer khả dụng, phát âm thanh
                if has_audio and pygame_mixer_available:
                    # Phát âm thanh với pygame.mixer
                    try:
                        # Tách âm thanh ra file tạm để phát với pygame
                        temp_audio_file = os.path.join(tempfile.gettempdir(), 'temp_audio.wav')

                        # Cập nhật đường dẫn video nếu video là đường dẫn tương đối
                        if not os.path.isabs(video_path):
                            abs_video_path = os.path.abspath(video_path)
                            if os.path.exists(abs_video_path):
                                video_path = abs_video_path
                                print(f"Đã chuyển đổi sang đường dẫn tuyệt đối: {video_path}")

                        # In thông tin debug
                        print(f"Đang tách âm thanh từ video: {video_path}")
                        print(f"File tạm để lưu âm thanh: {temp_audio_file}")

                        # Sử dụng phương thức cải tiến để trích xuất âm thanh từ video
                        temp_audio_file = self.extract_audio_from_video(video_path)

                        if temp_audio_file and os.path.exists(temp_audio_file):
                            print(f"Đã tách âm thanh thành công: {temp_audio_file}")
                            # Tải và phát âm thanh
                            try:
                                # Thử lại với nhiều cấu hình âm thanh khác nhau nếu cần
                                try_options = [
                                    {"frequency": 44100, "size": -16, "channels": 2, "buffer": 512},
                                    {"frequency": 22050, "size": -16, "channels": 1, "buffer": 1024},
                                    {"frequency": 16000, "size": -16, "channels": 1, "buffer": 2048},
                                    {"frequency": 44100, "size": -16, "channels": 1, "buffer": 4096}
                                ]

                                mixer_initialized = False
                                for options in try_options:
                                    try:
                                        # Khởi tạo lại mixer nếu cần
                                        if pygame.mixer.get_init():
                                            pygame.mixer.quit()
                                        pygame.mixer.init(**options)
                                        print(f"Khởi tạo pygame mixer thành công với: {options}")
                                        mixer_initialized = True
                                        break
                                    except Exception as mixer_err:
                                        print(f"Không thể khởi tạo pygame mixer với: {options} - Lỗi: {mixer_err}")
                                        continue

                                if mixer_initialized:
                                    pygame.mixer.music.load(temp_audio_file)
                                    pygame.mixer.music.set_volume(1.0)
                                    pygame.mixer.music.play(-1)  # Lặp vô hạn

                                    # Lưu trạng thái âm thanh và đường dẫn để sử dụng sau này
                                    self.audio_playing = True
                                    self.temp_audio_file = temp_audio_file

                                    # Hiển thị thông báo thành công
                                    audio_status_label = ttk.Label(
                                        self.video_controls_frame,
                                        text="✓ Audio playing",
                                        foreground="green"
                                    )
                                    audio_status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)

                                    print("Âm thanh đang được phát bằng pygame")
                                else:
                                    raise Exception("Không thể khởi tạo pygame mixer với bất kỳ cấu hình nào")
                            except Exception as load_err:
                                print(f"Lỗi khi tải âm thanh: {load_err}")
                                # Thử sử dụng Sound thay vì music
                                try:
                                    sound = pygame.mixer.Sound(temp_audio_file)
                                    sound.play(-1)  # Lặp vô hạn
                                    self.current_sound = sound  # Lưu tham chiếu để có thể dừng sau này

                                    # Lưu trạng thái âm thanh và đường dẫn
                                    self.audio_playing = True
                                    self.temp_audio_file = temp_audio_file

                                    # Hiển thị thông báo thành công
                                    audio_status_label = ttk.Label(
                                        self.video_controls_frame,
                                        text="✓ Audio playing (Sound)",
                                        foreground="green"
                                    )
                                    audio_status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)

                                    print("Âm thanh đang được phát bằng Sound")
                                except Exception as sound_err:
                                    print(f"Không thể phát âm thanh bằng Sound: {sound_err}")
                                    raise Exception(f"Không thể phát âm thanh: {load_err}, {sound_err}")
                        else:
                            print("Không thể tách âm thanh từ video")
                            raise Exception("Failed to extract audio")

                    except Exception as audio_error:
                        print(f"Không thể phát âm thanh bằng pygame: {audio_error}")
                        # Thông báo lỗi âm thanh
                        audio_error_label = ttk.Label(
                            self.video_controls_frame,
                            text="! Audio available - use external player",
                            foreground="orange"
                        )
                        audio_error_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
                elif has_audio and not pygame_mixer_available:
                    # Video có âm thanh nhưng pygame mixer không khả dụng
                    audio_status_label = ttk.Label(
                        self.video_controls_frame,
                        text="! Audio available - use external player",
                        foreground="orange"
                    )
                    audio_status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
                    print("Video có âm thanh nhưng không thể phát trong ứng dụng")
                else:
                    # Video không có âm thanh
                    audio_status_label = ttk.Label(
                        self.video_controls_frame,
                        text="! This video has no audio",
                        foreground="blue"
                    )
                    audio_status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
                    print("Video không có âm thanh")

                # Xóa nhãn loading
                loading_label.destroy()

                # Khởi tạo biến cho việc hiển thị video bằng OpenCV
                self.is_video_playing = True
                self.is_paused = False
                self.video_cap = cv2.VideoCapture(video_path)

                if not self.video_cap.isOpened():
                    self.video_info.config(text="Không thể mở video")
                    return

                # Lấy thông tin video
                self.video_fps = self.video_cap.get(cv2.CAP_PROP_FPS)
                if self.video_fps <= 0:
                    self.video_fps = 30  # Default to 30 fps if not detected

                # Tạo frame queue
                self.frame_queue = queue.Queue(maxsize=30)  # Buffer for 30 frames

                # Bắt đầu thread để đọc frame
                self.video_thread = threading.Thread(target=self._read_frames, args=(self.video_cap,))
                self.video_thread.daemon = True
                self.video_thread.start()

                # Bắt đầu hiển thị video
                self._update_video_frame()

            except Exception as pygame_error:
                print(f"Lỗi khi khởi tạo pygame: {pygame_error}")
                # Quay lại phương pháp cũ, chỉ hiển thị video không có âm thanh

                # Hiển thị thông báo đang chuẩn bị phát video
                loading_label = ttk.Label(self.video_canvas, text="Loading video (no audio)...", font=("Arial", 14))
                loading_label.pack(expand=True)
                self.video_canvas.update()

                # Khởi tạo biến
                self.is_video_playing = True
                self.is_paused = False
                self.autoplay = True  # Tự động phát video
                self.video_cap = cv2.VideoCapture(video_path)

                if not self.video_cap.isOpened():
                    self.video_info.config(text="Không thể mở video")
                    return

                # Lấy thông tin video
                self.video_fps = self.video_cap.get(cv2.CAP_PROP_FPS)
                if self.video_fps <= 0:
                    self.video_fps = 30  # Default to 30 fps if not detected

                # Tạo frame queue
                self.frame_queue = queue.Queue(maxsize=30)  # Buffer for 30 frames

                # Bắt đầu thread để đọc frame
                self.video_thread = threading.Thread(target=self._read_frames, args=(self.video_cap,))
                self.video_thread.daemon = True
                self.video_thread.start()

                # Xóa nhãn loading
                loading_label.destroy()

                # Bắt đầu hiển thị video
                self._update_video_frame()

                # Thêm thông báo về âm thanh cho người dùng
                note_label = ttk.Label(
                    self.video_controls_frame,
                    text="Note: Use external player for audio",
                    foreground="blue"
                )
                note_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)

        except Exception as e:
            print(f"Error displaying video: {e}")
            import traceback
            traceback.print_exc()
            self.video_label = ttk.Label(self.video_frame, text=f"Lỗi khi tải video: {str(e)}")
            self.video_label.pack(fill=tk.BOTH, expand=True)

    def _choose_audio_file(self):
        """Cho phép người dùng chọn file âm thanh để phát cùng với video"""
        try:
            # Mở dialog chọn file
            file_path = filedialog.askopenfilename(
                title="Chọn file âm thanh",
                filetypes=[
                    ("Audio Files", "*.wav;*.mp3;*.ogg"), 
                    ("WAV Files", "*.wav"), 
                    ("MP3 Files", "*.mp3"),
                    ("All Files", "*.*")
                ]
            )

            # Kiểm tra nếu người dùng đã chọn file
            if file_path and os.path.exists(file_path):
                # Lưu đường dẫn file âm thanh đã chọn
                self.selected_audio_path = file_path

                # Hiển thị thông tin file đã chọn
                audio_filename = os.path.basename(file_path)

                # Xóa label thông tin âm thanh cũ nếu có
                if hasattr(self, 'audio_info'):
                    self.audio_info.destroy()

                # Tạo label mới
                self.audio_info = ttk.Label(
                    self.video_controls_frame,
                    text=f"Audio: {audio_filename}",
                    anchor="center"
                )
                self.audio_info.pack(side=tk.LEFT, fill=tk.X, padx=5)

                # Xóa nút phát âm thanh cũ nếu có
                if hasattr(self, 'play_audio_btn'):
                    self.play_audio_btn.destroy()

                # Tạo nút phát âm thanh mới
                self.play_audio_btn = ttk.Button(
                    self.video_controls_frame,
                    text="🔊 Play Audio",
                    command=lambda: self._play_selected_audio()
                )
                self.play_audio_btn.pack(side=tk.LEFT, padx=5)

                # Thông báo thành công
                messagebox.showinfo("Thành công", f"Đã chọn file âm thanh: {audio_filename}")

                # Tự động phát âm thanh
                self._play_selected_audio()

                return True

            return False

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể chọn file âm thanh: {str(e)}")
            print(f"Lỗi khi chọn file âm thanh: {e}")
            return False

    def _play_selected_audio(self):
        """Phát file âm thanh đã chọn trực tiếp trong ứng dụng"""
        if hasattr(self, 'selected_audio_path') and self.selected_audio_path and os.path.exists(self.selected_audio_path):
            # Sử dụng phương thức play_audio đã cập nhật
            return self.play_audio(self.selected_audio_path)
        else:
            print("Không có file âm thanh để phát")
            messagebox.showinfo("Thông báo", "Không có file âm thanh nào được chọn")
            return False

    def _toggle_audio(self):
        """Bật/tắt âm thanh của video đang phát sử dụng pygame"""
        if not hasattr(self, 'audio_muted'):
            self.audio_muted = False

        # Đảo trạng thái âm thanh
        self.audio_muted = not self.audio_muted

        # Cập nhật giao diện dựa trên trạng thái âm thanh mới
        if self.audio_muted:
            if hasattr(self, 'audio_toggle_btn'):
                self.audio_toggle_btn.config(text="🔇 Audio Off")
            print("Video audio muted")
            # Tắt âm thanh nếu đang phát
            try:
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    pygame.mixer.music.set_volume(0.0)
                    print("Âm thanh đã tắt")
            except Exception as e:
                print(f"Không thể tắt âm thanh: {e}")
        else:
            if hasattr(self, 'audio_toggle_btn'):
                self.audio_toggle_btn.config(text="🔊 Audio On")
            print("Video audio unmuted")
            # Bật âm thanh nếu đang phát
            try:
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    pygame.mixer.music.set_volume(1.0)
                    print("Âm thanh đã bật")
            except Exception as e:
                print(f"Không thể bật âm thanh: {e}")

        # Kiểm tra nếu đang phát video, cập nhật âm thanh
        if hasattr(self, 'is_video_playing') and self.is_video_playing and self.current_video_path:
            print(f"Video đang phát: {self.current_video_path}, trạng thái âm thanh: {'Tắt' if self.audio_muted else 'Bật'}")

    def _toggle_play_pause(self):
        """Tạm dừng hoặc tiếp tục phát video và âm thanh"""
        if not hasattr(self, 'is_paused'):
            self.is_paused = False

        # Đảo trạng thái pause
        self.is_paused = not self.is_paused

        if self.is_paused:
            # Tạm dừng video
            self.play_pause_btn.config(text="▶️ Play")
            # Tạm dừng âm thanh nếu đang phát
            try:
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    pygame.mixer.music.pause()
                    print("Âm thanh tạm dừng")
            except Exception as e:
                print(f"Không thể tạm dừng âm thanh: {e}")
        else:
            # Tiếp tục phát video
            self.play_pause_btn.config(text="⏸️ Pause")
            # Tiếp tục phát âm thanh nếu đang phát
            try:
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    pygame.mixer.music.unpause()
                    print("Âm thanh tiếp tục phát")
            except Exception as e:
                print(f"Không thể tiếp tục phát âm thanh: {e}")

        print(f"Video playback: {'Paused' if self.is_paused else 'Playing'}")

    def _read_frames(self, cap):
        """Đọc frame từ video và đưa vào queue (chạy trên thread riêng)"""
        try:
            # Lấy kích thước của video_frame để điều chỉnh video cho phù hợp
            self.root.update_idletasks()  # Cập nhật để lấy kích thước chính xác
            frame_width_container = self.video_frame.winfo_width()
            frame_height_container = self.video_frame.winfo_height()

            # Đảm bảo giá trị tối thiểu
            if frame_width_container < 100:
                frame_width_container = 600
            if frame_height_container < 100:
                frame_height_container = 400

            print(f"Video container size: {frame_width_container}x{frame_height_container}")

            while self.is_video_playing:
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        # Chuyển sang RGB để hiển thị trong Tkinter
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                        # Lấy kích thước gốc của frame
                        frame_height, frame_width = frame_rgb.shape[:2]

                        # Điều chỉnh kích thước để phù hợp với container (ưu tiên chiều rộng)
                        # Chiều rộng luôn bằng chiều rộng của container
                        new_width = frame_width_container
                        # Tính chiều cao để giữ tỷ lệ khung hình
                        new_height = int(frame_height * (new_width / frame_width))

                        # Kiểm tra nếu chiều cao vượt quá container, thu nhỏ lại
                        if new_height > frame_height_container:
                            new_height = frame_height_container
                            new_width = int(frame_width * (new_height / frame_height))

                        # Resize frame
                        frame_resized = cv2.resize(frame_rgb, (new_width, new_height))

                        # Thêm vào queue
                        if not self.frame_queue.full():
                            self.frame_queue.put(frame_resized)

                        # Nhịp độ đọc frame
                        time.sleep(1.0 / self.video_fps)
                    else:
                        # Hết video - thử nhiều cách để restart
                        print("Video ended, attempting to restart...")
                        self.video_looped = True

                        # Method 1: Reset position to 0
                        if cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                            print("Successfully reset video position to frame 0")
                        else:
                            # Method 2: Reset using time position
                            if cap.set(cv2.CAP_PROP_POS_MSEC, 0):
                                print("Successfully reset video position to 0ms")
                            else:
                                # Method 3: Recreate VideoCapture object
                                print("Standard reset failed, recreating VideoCapture...")
                                try:
                                    cap.release()
                                    cap = cv2.VideoCapture(self.current_video_path)
                                    if cap.isOpened():
                                        print("Successfully recreated VideoCapture for looping")
                                    else:
                                        print("Failed to recreate VideoCapture")
                                        break
                                except Exception as e:
                                    print(f"Error recreating VideoCapture: {e}")
                                    break
                else:
                    break

        except Exception as e:
            print(f"Error reading video frames: {e}")

    def _update_video_frame(self):
        """Cập nhật frame video trên canvas"""
        try:
            # Không cập nhật nếu video đã dừng
            if not self.is_video_playing:
                return

            # Không cập nhật nếu video đang tạm dừng
            if hasattr(self, 'is_paused') and self.is_paused:
                # Vẫn lập lịch kiểm tra tiếp theo để có thể tiếp tục khi không còn tạm dừng
                self.root.after(100, self._update_video_frame)
                return

            # Kiểm tra nếu video vừa lặp lại, reset và phát lại âm thanh từ đầu
            if hasattr(self, 'video_looped') and self.video_looped:
                print("Video đã lặp lại, đang đồng bộ lại âm thanh...")
                self.video_looped = False

                # Đảm bảo phát lại âm thanh từ đầu nếu đang sử dụng pygame
                if hasattr(self, 'audio_playing') and self.audio_playing:
                    try:
                        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                            # Dừng âm thanh hiện tại
                            pygame.mixer.music.stop()
                            # Đợi một chút để đảm bảo audio đã dừng hoàn toàn
                            time.sleep(0.1)
                            # Phát lại từ đầu với chế độ lặp lại
                            pygame.mixer.music.play(-1)  # -1 để phát âm thanh lặp lại vô hạn
                            print("Đã khởi động lại âm thanh khi video lặp lại (chế độ lặp lại)")
                    except Exception as audio_err:
                        print(f"Lỗi khi khởi động lại âm thanh: {audio_err}")

                # Thêm delay nhỏ để đảm bảo đồng bộ
                time.sleep(0.05)

            if not self.frame_queue.empty():
                # Lấy frame từ queue
                frame = self.frame_queue.get()

                # Chuyển frame thành ảnh hiển thị được trong Tkinter
                img = Image.fromarray(frame)
                img_tk = ImageTk.PhotoImage(image=img)

                # Lưu tham chiếu (để tránh garbage collection)
                self.current_image = img_tk

                # Xóa canvas và vẽ frame mới
                self.video_canvas.delete("all")

                # Lấy kích thước canvas hiện tại
                canvas_width = self.video_canvas.winfo_width()
                canvas_height = self.video_canvas.winfo_height()

                # Tính toán vị trí để canh giữa
                x_position = (canvas_width - img.width) // 2
                y_position = (canvas_height - img.height) // 2

                # Đảm bảo vị trí không âm
                x_position = max(0, x_position)
                y_position = max(0, y_position)

                # Vẽ frame
                self.video_canvas.create_image(x_position, y_position, anchor=tk.NW, image=img_tk)

                # Phát âm thanh cùng lúc với frame đầu tiên
                if not hasattr(self, 'audio_started') and hasattr(self, 'audio_playing') and self.audio_playing:
                    try:
                        # Thử nhiều cách khởi tạo khác nhau nếu mixer không sẵn sàng
                        if not pygame.mixer.get_init():
                            try_options = [
                                {"frequency": 44100, "size": -16, "channels": 2, "buffer": 512},
                                {"frequency": 22050, "size": -16, "channels": 1, "buffer": 1024},
                                {"frequency": 16000, "size": -16, "channels": 1, "buffer": 2048}
                            ]

                            for options in try_options:
                                try:
                                    pygame.mixer.quit()  # Tắt mixer hiện tại trước khi khởi động lại
                                    pygame.mixer.init(**options)
                                    print(f"Khởi tạo pygame mixer thành công khi chuẩn bị phát âm thanh: {options}")
                                    break
                                except Exception as init_err:
                                    print(f"Không thể khởi tạo mixer với {options}: {init_err}")
                                    continue

                        # Kiểm tra lại sau khi khởi tạo và phát nhạc
                        if pygame.mixer.get_init():
                            try:
                                pygame.mixer.music.play(-1)  # -1 để phát âm thanh lặp lại vô hạn
                                print("Phát âm thanh lần đầu cùng với video (chế độ lặp lại)")
                                self.audio_started = True
                            except Exception as play_err:
                                print(f"Lỗi khi phát âm thanh: {play_err}")
                                # Thử phương pháp thay thế với Sound thay vì music
                                if hasattr(self, 'temp_audio_file') and os.path.exists(self.temp_audio_file):
                                    try:
                                        sound = pygame.mixer.Sound(self.temp_audio_file)
                                        sound.play(loops=-1)  # Lặp lại liên tục
                                        self.current_sound = sound  # Lưu tham chiếu để dừng sau này
                                        print("Đã thử phát âm thanh bằng Sound (chế độ lặp lại)")
                                        self.audio_started = True
                                    except Exception as sound_err:
                                        print(f"Lỗi khi phát âm thanh với Sound: {sound_err}")
                        else:
                            print("Pygame mixer vẫn chưa được khởi tạo, không thể phát âm thanh")
                    except Exception as audio_err:
                        print(f"Lỗi khi phát âm thanh lần đầu: {audio_err}")

            # Lập lịch cập nhật frame tiếp theo (khoảng 30ms cho 30fps)
            self.root.after(30, self._update_video_frame)

        except Exception as e:
            print(f"Error updating video frame: {e}")
            import traceback
            traceback.print_exc()

    def _stop_video(self):
        """Dừng phát video và âm thanh, giải phóng tài nguyên"""
        self.is_video_playing = False

        # Dừng VLC player nếu đang sử dụng
        if hasattr(self, 'vlc_list_player') and self.vlc_list_player:
            try:
                self.vlc_list_player.stop()
                self.vlc_list_player = None
                print("VLC player stopped")
            except Exception as e:
                print(f"Error stopping VLC player: {e}")

        if hasattr(self, 'vlc_player') and self.vlc_player:
            try:
                self.vlc_player.stop()
                self.vlc_player.release()
                self.vlc_player = None
                print("VLC media player released")
            except Exception as e:
                print(f"Error releasing VLC player: {e}")

        if hasattr(self, 'vlc_instance'):
            self.vlc_instance = None

        # Dừng OpenCV video capture (fallback method)
        if hasattr(self, 'video_cap') and self.video_cap is not None:
            self.video_cap.release()
            self.video_cap = None

        # Dừng âm thanh pygame (chỉ khi không dùng VLC)
        if hasattr(self, 'audio_playing') and self.audio_playing:
            try:
                # Dừng âm thanh nếu đang dùng mixer.music
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    pygame.mixer.music.stop()
                    self.audio_playing = False
                    print("Dừng phát âm thanh (pygame.mixer.music)")

                # Dừng âm thanh nếu đang dùng Sound object
                if hasattr(self, 'current_sound') and self.current_sound:
                    self.current_sound.stop()
                    self.current_sound = None
                    self.audio_playing = False
                    print("Dừng phát âm thanh (pygame.mixer.Sound)")
            except Exception as e:
                print(f"Lỗi khi dừng âm thanh: {e}")

        # Xóa frame phân tích trên mặt trước nếu có để tránh text trùng lặp
        if hasattr(self, 'front_analyzed_frame') and self.front_analyzed_frame:
            self.front_analyzed_frame.destroy()
            self.front_analyzed_frame = None

        print("Video stopped")


    # --- Review preview playback helpers ---
    def _review_play_video(self, video_path):
        """Play a video inside the review popup preview frame."""
        try:
            # Stop any previous review playback
            self._review_stop_video()
            if not video_path or not os.path.exists(video_path):
                self.review_video_info.config(text="No video available")
                return

            self._current_review_video_path = video_path
            self.review_video_info.config(text=os.path.basename(video_path))

            # Use VLC if available
            if VLC_AVAILABLE:
                try:
                    # create instance/player specific to review to avoid colliding with main player
                    self._review_vlc_instance = vlc.Instance(['--intf', 'dummy', '--no-xlib', '--quiet'])
                    self._review_vlc_player = self._review_vlc_instance.media_player_new()
                    # set window handle
                    if platform.system() == 'Windows':
                        self._review_vlc_player.set_hwnd(self.review_video_frame.winfo_id())
                    else:
                        self._review_vlc_player.set_xwindow(self.review_video_frame.winfo_id())
                    media = self._review_vlc_instance.media_new(video_path)
                    self._review_vlc_player.set_media(media)
                    self._review_vlc_player.play()
                    self._review_vlc_playing = True
                    self.review_play_pause_btn.config(text="⏸️ Pause")
                    return
                except Exception as e:
                    print(f"Review VLC playback error: {e}")

            # Fallback: open external if we can't embed
            self.review_video_info.config(text="Opening external player")
            try:
                self.open_external_video(video_path)
            except Exception:
                pass

        except Exception as e:
            print(f"_review_play_video error: {e}")

    def _review_stop_video(self):
        """Stop review preview playback and release resources."""
        try:
            if hasattr(self, '_review_vlc_player') and self._review_vlc_player:
                try:
                    self._review_vlc_player.stop()
                except Exception:
                    pass
                try:
                    self._review_vlc_player.release()
                except Exception:
                    pass
                self._review_vlc_player = None
            if hasattr(self, '_review_vlc_instance'):
                try:
                    self._review_vlc_instance = None
                except Exception:
                    pass
            self._review_vlc_playing = False
            self.review_play_pause_btn.config(text="▶️ Play")
        except Exception as e:
            print(f"_review_stop_video error: {e}")

    def _review_toggle_play(self):
        """Toggle play/pause for the review preview video."""
        try:
            if getattr(self, '_review_vlc_playing', False):
                # pause
                try:
                    if hasattr(self, '_review_vlc_player') and self._review_vlc_player:
                        self._review_vlc_player.pause()
                        self._review_vlc_playing = False
                        self.review_play_pause_btn.config(text="▶️ Play")
                        return
                except Exception:
                    pass

            # otherwise, play
            if getattr(self, '_current_review_video_path', None):
                self._review_play_video(self._current_review_video_path)

        except Exception as e:
            print(f"_review_toggle_play error: {e}")

    def _review_restart(self):
        """Restart the current review video."""
        try:
            if getattr(self, '_current_review_video_path', None):
                self._review_play_video(self._current_review_video_path)
        except Exception as e:
            print(f"_review_restart error: {e}")

    def open_external_video(self, video_path):
        """Mở video bằng ứng dụng mặc định của hệ thống"""
        try:
            if platform.system() == 'Darwin':       # macOS
                subprocess.call(('open', video_path))
            elif platform.system() == 'Windows':    # Windows
                os.startfile(video_path)
            else:                                   # Linux
                subprocess.call(('xdg-open', video_path))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to play video: {str(e)}")

    def display_current_card(self):
        """Hiển thị flashcard hiện tại"""
        # In thông tin debug
        print(f"Hiển thị thẻ với current_index: {self.current_index}")
        print(f"Số lượng flashcards: {len(self.flashcards) if self.flashcards else 0}")

        # Dừng video đang phát (nếu có)
        if hasattr(self, 'is_video_playing') and self.is_video_playing:
            self._stop_video()

        # Kiểm tra xem có flashcard nào không và chỉ số hiện tại có hợp lệ không
        if not self.flashcards or self.current_index < 0 or self.current_index >= len(self.flashcards):
            # Xóa hiển thị
            self.front_text.config(text="")
            self.back_original.config(text="")
            self.back_romaji.config(text="")
            self.back_hanviet.config(text="")
            self.back_meaning.config(text="")
            self.back_notes.config(text="")

            # Xóa hiển thị video
            for widget in self.video_frame.winfo_children():
                widget.destroy()
            self.video_label = ttk.Label(self.video_frame, text="No video available", anchor="center")
            self.video_label.pack(fill=tk.BOTH, expand=True)

            self.current_video_path = None

            # Cập nhật số thẻ ở cả hai nơi
            self.card_counter.config(text="0/0")
            if hasattr(self, 'card_counter_display'):
                self.card_counter_display.config(text="0/0")

            print("Không có flashcard để hiển thị")
            return

        # Lấy thông tin thẻ hiện tại
        card = self.flashcards[self.current_index]
        print(f"Hiển thị thẻ: {card.get('originalText', '')}")

        # Hiển thị mặt trước - sử dụng căn giữa để dàn đều chữ
        original_text = card.get("originalText", "")
        # Remove any previously created front_text_widget and restore label
        if hasattr(self, 'front_text_widget') and self.front_text_widget:
            try:
                self.front_text_widget.destroy()
            except Exception:
                pass
            self.front_text_widget = None
            # Restore the original label above the video frame
            try:
                self.front_text.pack_forget()
            except Exception:
                pass
            try:
                self.front_text.pack(pady=(0, 5), fill=tk.X, padx=5, before=self.video_frame)
            except Exception:
                # fallback: normal pack
                self.front_text.pack(pady=(0, 5), fill=tk.X, padx=5)
        # If the card has selected segments, create a Text widget so we can
        # apply bold+underline to the selected ranges. Otherwise use the label.
        selected_segments_data = card.get("selectedSegments") or {}
        has_selected = False
        if selected_segments_data:
            # Accept either position-aware 'selected_segments' or legacy 'selected_indices'
            if selected_segments_data.get("selected_segments"):
                has_selected = True
            elif selected_segments_data.get("selected_indices"):
                has_selected = True

        if has_selected and original_text:
            # Create a read-only Text widget to display the original text with highlights
            # Hide the original label (so it doesn't appear under the video)
            try:
                self.front_text.pack_forget()
            except Exception:
                pass


            # Create Text widget without forcing a single-line height; set widget font so line-height measurement is correct
            default_font = ("Arial Black", 18)
            text_widget = tk.Text(self.front_frame, wrap=tk.WORD, bd=0, relief=tk.FLAT, highlightthickness=0, font=default_font, padx=0, pady=0)
            # Pack the text widget before the video frame so it appears above the video
            try:
                # Reduced padding to minimize space between text and video
                text_widget.pack(pady=(0, 5), fill=tk.X, padx=5, before=self.video_frame)
            except Exception:
                text_widget.pack(pady=(0, 5), fill=tk.X, padx=5)
            # Configure tags: normal (centered) and selected (bold+underline)
            # No spacing to avoid gap between lines
            text_widget.tag_configure("normal", foreground=self.theme_colors[self.current_theme]["fg"], justify="center", spacing1=0, spacing3=0)
            # Choose selected-segment color per theme: light -> lookup_main_fg (darkred), dark -> lookup_blue_fg (#cdbf72)
            if self.current_theme == 'dark':
                sel_color = self.theme_colors[self.current_theme].get("lookup_blue_fg", "#cdbf72")
            else:
                sel_color = self.theme_colors[self.current_theme].get("lookup_main_fg", "darkred")
            text_widget.tag_configure("selected", font=("Arial Black", 18, "bold"), underline=True, foreground=sel_color, justify="center", spacing1=0, spacing3=0)

            # Insert full text and apply 'normal' first
            text_widget.insert("1.0", original_text, "normal")

            # Auto-size the Text height to the number of visual (wrapped) lines in the content
            try:
                # Ensure layout is updated so bbox queries are valid
                text_widget.update_idletasks()
                # Get bbox of first and last character to compute content pixel height
                first_bbox = text_widget.bbox("1.0")
                last_bbox = text_widget.bbox("end-1c")
                max_lines = 8  # Reduced from 12 to minimize text widget height
                display_lines = 1
                if first_bbox and last_bbox:
                    # bbox returns (x, y, width, height)
                    _, first_y, _, first_h = first_bbox
                    _, last_y, _, last_h = last_bbox
                    total_pix_height = (last_y + last_h) - first_y
                    if first_h > 0:
                        # number of lines exactly - no adding extra line
                        display_lines = int((total_pix_height + first_h - 1) // first_h)
                else:
                    # fallback to logical newline count if bbox unavailable
                    try:
                        display_lines = int(text_widget.index('end-1c').split('.')[0])
                    except Exception:
                        display_lines = 1

                # Cap the height to a reasonable max to avoid huge widgets
                display_lines = max(1, min(max_lines, display_lines))
                text_widget.configure(height=display_lines)
            except Exception:
                # fallback to a single-line height if something goes wrong
                try:
                    text_widget.configure(height=1)
                except Exception:
                    pass

            # Helper: convert a character-offset (0-based) into a tkinter Text index "line.column"
            def _char_to_text_index(text, pos):
                try:
                    pos = int(pos)
                except Exception:
                    return None
                if pos < 0:
                    pos = 0
                if pos > len(text):
                    pos = len(text)
                # line number is number of newlines before pos
                line = text.count('\n', 0, pos) + 1
                # find last newline before pos to compute column
                last_nl = text.rfind('\n', 0, pos)
                if last_nl == -1:
                    col = pos
                else:
                    col = pos - last_nl - 1
                return f"{line}.{col}"

            # Apply highlighting using positions when available
            selected_segments = selected_segments_data.get("selected_segments") or []
            if selected_segments:
                for seg in selected_segments:
                    try:
                        start_pos = seg.get("start", 0)
                        end_pos = seg.get("end", 0)
                        start_idx = _char_to_text_index(original_text, start_pos)
                        end_idx = _char_to_text_index(original_text, end_pos)
                        if start_idx and end_idx:
                            text_widget.tag_add("selected", start_idx, end_idx)
                    except Exception:
                        # ignore malformed segment entries
                        continue
            else:
                # Fallback using selected_indices and all_segments
                all_segments = selected_segments_data.get("all_segments", [])
                selected_indices = selected_segments_data.get("selected_indices", [])
                current_pos = 0
                for i, seg_text in enumerate(all_segments):
                    seg_len = len(seg_text)
                    if i in selected_indices:
                        start_idx = _char_to_text_index(original_text, current_pos)
                        end_idx = _char_to_text_index(original_text, current_pos + seg_len)
                        if start_idx and end_idx:
                            text_widget.tag_add("selected", start_idx, end_idx)
                    current_pos += seg_len

            # Make read-only and set background to the frame background (matches surrounding canvas),
            # remove the default border/background blending
            text_widget.config(state=tk.DISABLED, bg=self.theme_colors[self.current_theme]["frame_bg"])            
            self.front_text_widget = text_widget
        else:
            # No selected segments — use plain label
            self.front_text.config(text=original_text, anchor="center")

        # Xóa frame phân tích trên mặt trước nếu có để tránh text trùng lặp
        if hasattr(self, 'front_analyzed_frame') and self.front_analyzed_frame:
            self.front_analyzed_frame.destroy()
            self.front_analyzed_frame = None

        # Kiểm tra xem card có chứa dữ liệu phân tích không
        analyzed_data = card.get("analyzedData")
        original_text = card.get("originalText", "")

        # Xử lý phân tích tiếng Nhật cho mặt trước nếu có
        if analyzed_data and hasattr(self, 'front_text') and self.front_text:
            try:
                # Thử tạo hiển thị phân tích trên mặt trước (tương tự như trong _convert_to_colored_romaji)
                from japanese_analyzer import kanji_to_sino_vietnamese

                # Tạo frame mới cho hiển thị kanji-romaji ở mặt trước (nếu chưa có)
                if not hasattr(self, 'front_analyzed_frame') or not self.front_analyzed_frame:
                    self.front_analyzed_frame = ttk.Frame(self.front_frame)
                    self.front_analyzed_frame.pack(fill=tk.X, expand=True, pady=(0, 10))

                # Xóa nội dung cũ
                for widget in self.front_analyzed_frame.winfo_children():
                    widget.destroy()

                # Tạo khung cuộn cho hiển thị kanji-romaji
                scrollable_frame = ttk.Frame(self.front_analyzed_frame)
                scrollable_frame.pack(fill=tk.X, pady=5)

                # Tạo canvas cho cuộn ngang
                canvas = tk.Canvas(scrollable_frame, height=90, highlightthickness=0)
                scrollbar = ttk.Scrollbar(scrollable_frame, orient="horizontal", command=canvas.xview)

                # Đặt canvas và scrollbar
                canvas.pack(side=tk.TOP, fill=tk.X, expand=True)
                scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
                canvas.configure(xscrollcommand=scrollbar.set)

                # Frame bên trong canvas
                inner_frame = ttk.Frame(canvas)
                canvas_window = canvas.create_window((0, 0), window=inner_frame, anchor="nw")

                # Function để căn giữa content trong canvas
                def center_content_in_canvas():
                    try:
                        canvas.update_idletasks()
                        canvas_width = canvas.winfo_width()
                        content_width = inner_frame.winfo_reqwidth()

                        if content_width < canvas_width:
                            # Căn giữa khi content nhỏ hơn canvas
                            center_x = canvas_width // 2
                            canvas.coords(canvas_window, center_x, 0)
                            canvas.itemconfig(canvas_window, anchor="n")
                        else:
                            # Để ở vị trí 0 khi content lớn hơn (cho phép scroll)
                            canvas.coords(canvas_window, 0, 0)
                            canvas.itemconfig(canvas_window, anchor="nw")
                    except:
                        pass

                # Lấy romaji đơn giản để hiển thị - không thêm khoảng cách giữa các từ để dãn ra
                plain_romaji = ''.join([word.get('romaji', '') for word in analyzed_data])

                # Đặt ô entry mô phỏng ở hàng đầu tiên với căn giữa và không có padding, tăng độ rộng wraplength
                romaji_label = ttk.Label(
                    inner_frame,
                    text=plain_romaji,
                    font=("Arial", 12),  # Tăng font size để text dãn rộng hơn
                    background="#f0f0f0",
                    padding=(0, 5),  # Không có padding bên trái/phải
                    anchor="center",
                    justify="center",
                    wraplength=2000  # Tăng độ rộng tối đa cho text
                )
                romaji_label.grid(row=0, column=0, columnspan=len(analyzed_data), sticky="ew", pady=(0, 5), padx=0, ipadx=0)

                # Hiển thị từng từ
                for i, word in enumerate(analyzed_data):
                    kanji = word.get('kanji', '')
                    romaji = word.get('romaji', '')

                    # Xử lý Hán Việt
                    han_viet = ""
                    try:
                        for char in kanji:
                            if ord(char) > 0x4E00 and ord(char) < 0x9FFF:
                                han_viet_char = kanji_to_sino_vietnamese(char)
                                han_viet += han_viet_char + " "
                            else:
                                han_viet += char + " "
                        han_viet = han_viet.strip()
                    except Exception as e:
                        print(f"Lỗi khi chuyển đổi Hán Việt: {e}")
                        han_viet = ""

                    # Tạo một frame riêng cho mỗi cột để căn chỉnh chính xác
                    word_column = ttk.Frame(inner_frame)
                    word_column.grid(row=1, column=i, padx=2, pady=0, sticky="ew")  # Thêm sticky="ew" để dãn theo chiều ngang

                    # Tính toán độ rộng cần thiết cho cột - điều chỉnh để text dãn ra hai bên
                    kanji_width = len(kanji) * 1.5  # Hệ số lớn hơn cho kanji để dãn ra hai bên
                    romaji_width = len(romaji) * 1.2  # Hệ số cho romaji
                    min_width = max(kanji_width, romaji_width)  # Lấy giá trị lớn nhất
                    display_width = int(max(min_width, 4))  # Tăng độ rộng tối thiểu lên 4

                    # Thêm kanji vào phía trên cùng của cột
                    kanji_label = ttk.Label(
                        word_column,
                        text=kanji,
                        font=("Arial", 16, "bold"),
                        anchor="center",
                        width=display_width,
                        justify="center"
                    )
                    kanji_label.pack(pady=(0, 0), fill=tk.X)

                    # Thêm Hán Việt (nếu có) vào giữa
                    if han_viet and han_viet != kanji:
                        colors = self.theme_colors[self.current_theme]
                        han_viet_label = ttk.Label(
                            word_column,
                            text=han_viet,
                            font=("Arial", 11, "bold"),
                            anchor="center",
                            width=display_width,
                            justify="center",
                            foreground=colors["text_fg"]  # Vàng nhạt cho Han Viet trong dark mode
                        )
                        han_viet_label.pack(pady=(0, 0), fill=tk.X)

                    # Thêm romaji vào dưới cùng, đảm bảo nó được căn giữa với kanji
                    colors = self.theme_colors[self.current_theme]
                    romaji_label = ttk.Label(
                        word_column,
                        text=romaji,
                        font=("Arial", 10, "italic"),
                        anchor="center",
                        width=display_width,
                        justify="center",
                        foreground=colors["fg"]  # Màu trắng cho romaji
                    )
                    romaji_label.pack(pady=(0, 0), fill=tk.X)

                # Cập nhật kích thước frame
                inner_frame.update_idletasks()
                canvas.config(scrollregion=canvas.bbox("all"))

                # Gọi function căn giữa lần đầu
                center_content_in_canvas()

                # Xử lý sự kiện resize cho cả canvas và inner frame
                def on_frame_configure(event):
                    canvas.configure(scrollregion=canvas.bbox("all"))
                    center_content_in_canvas()

                def on_canvas_configure(event):
                    center_content_in_canvas()

                inner_frame.bind("<Configure>", on_frame_configure)
                canvas.bind("<Configure>", on_canvas_configure)

            except Exception as display_error:
                print(f"Lỗi khi hiển thị phân tích tiếng Nhật: {display_error}")
                import traceback
                traceback.print_exc()

        # Hiển thị mặt sau - thêm căn giữa và justify cho tất cả các nội dung
        self.back_original.config(text=card.get("originalText", ""), anchor="center", justify="center")

        # Hiển thị romaji thông thường
        self.back_romaji.config(text=card.get("romaji", ""), anchor="center", justify="center")

        # Hiển thị Hán Việt thông thường
        # Nếu card đã có sẵn hanviet thì hiển thị, nếu không thì tạo mới
        hanviet_text = card.get("hanviet", "")
        if not hanviet_text and original_text:
            try:
                # Thử chuyển đổi text gốc sang âm Hán Việt
                from japanese_analyzer import kanji_to_sino_vietnamese

                # Xử lý từng ký tự trong text gốc
                temp_hanviet = ""
                for char in original_text:
                    # Nếu là kanji thì chuyển đổi
                    if ord(char) > 0x4E00 and ord(char) < 0x9FFF:
                        han_viet_char = kanji_to_sino_vietnamese(char)
                        temp_hanviet += han_viet_char + " "
                    else:
                        temp_hanviet += char + " "

                hanviet_text = temp_hanviet.strip()

                # Lưu lại vào card để lần sau không cần tính lại
                if self.current_index < len(self.flashcards):
                    self.flashcards[self.current_index]["hanviet"] = hanviet_text

            except Exception as e:
                print(f"Lỗi khi chuyển đổi sang Hán Việt: {e}")

        # Cập nhật hiển thị Hán Việt
        self.back_hanviet.config(text=hanviet_text, anchor="center", justify="center")

        # Hiển thị phần phân tích romaji chi tiết giống phần nhập liệu
        original_text = card.get("originalText", "")

        # Tạo frame để hiển thị romaji chi tiết
        if hasattr(self, 'back_detailed_romaji_frame'):
            # Xóa frame cũ nếu có
            self.back_detailed_romaji_frame.destroy()

        # Tạo frame mới cho phần romaji phân tích chi tiết
        self.back_detailed_romaji_frame = ttk.Frame(self.back_content)
        # Không pack frame ngay, sẽ được pack lại trong apply_display_settings()

        # Kiểm tra xem có dữ liệu phân tích không hoặc có thể phân tích mới
        analyzed_data = card.get("analyzedData", None)

        if not analyzed_data and original_text:
            # Thử phân tích nếu không có dữ liệu sẵn
            try:
                from japanese_analyzer import analyze_japanese, kanji_to_sino_vietnamese
                analyzed_data = analyze_japanese(original_text)
            except Exception as e:
                print(f"Không thể phân tích text: {e}")

        if analyzed_data:
            # Tạo frame chính với navigation buttons cho phân tích romaji chi tiết
            main_frame = ttk.Frame(self.back_detailed_romaji_frame)
            main_frame.pack(fill=tk.X, expand=True)

            # Tạo frame container cho navigation
            nav_container = ttk.Frame(main_frame)
            nav_container.pack(fill=tk.X, expand=True)

            # Nút mũi tên trái (ở giữa theo chiều dọc, bên trái theo chiều ngang)
            left_arrow_btn = ttk.Button(nav_container, text="◀", width=3)
            left_arrow_btn.pack(side=tk.LEFT, padx=(0, 5))

            # Tạo canvas không có scrollbar - chiều cao đủ lớn để hiển thị 3 hàng  
            colors = self.theme_colors[self.current_theme]
            canvas = tk.Canvas(nav_container, height=150, highlightthickness=0, bg=colors["canvas_bg"])
            canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            # Nút mũi tên phải (ở giữa theo chiều dọc, bên phải theo chiều ngang)
            right_arrow_btn = ttk.Button(nav_container, text="▶", width=3)
            right_arrow_btn.pack(side=tk.RIGHT, padx=(5, 0))

            # Biến để theo dõi vị trí scroll hiện tại
            self.detailed_romaji_scroll_pos = 0
            self.detailed_romaji_scroll_step = 50  # Pixel mỗi lần scroll

            # Frame bên trong canvas
            inner_frame = ttk.Frame(canvas)
            canvas_window = canvas.create_window((0, 0), window=inner_frame, anchor="nw")

            # Function để căn giữa content trong canvas
            def center_content_in_canvas():
                try:
                    canvas.update_idletasks()
                    canvas_width = canvas.winfo_width()
                    content_width = inner_frame.winfo_reqwidth()

                    if content_width < canvas_width:
                        # Căn giữa khi content nhỏ hơn canvas
                        center_x = canvas_width // 2
                        canvas.coords(canvas_window, center_x, 0)
                        canvas.itemconfig(canvas_window, anchor="n")
                    else:
                        # Để ở vị trí 0 khi content lớn hơn (cho phép scroll)
                        canvas.coords(canvas_window, 0, 0)
                        canvas.itemconfig(canvas_window, anchor="nw")
                except:
                    pass

            # Hiển thị từng từ trong một dòng với các cột
            word_row = ttk.Frame(inner_frame)
            word_row.pack(fill=tk.X, expand=True)

            # Tạo frame riêng cho từng hàng thay vì chia theo cột
            # Hàng 1: Hiển thị text tiếng Nhật (gồm tất cả ký tự)
            japanese_row = ttk.Frame(inner_frame)
            japanese_row.pack(fill=tk.X, pady=(0, 2))

            # Hàng 2: Hiển thị âm Hán Việt (chỉ của kanji)
            hanviet_row = ttk.Frame(inner_frame)
            hanviet_row.pack(fill=tk.X, pady=(0, 2))

            # Hàng 3: Hiển thị romaji
            romaji_row = ttk.Frame(inner_frame)
            romaji_row.pack(fill=tk.X, pady=(0, 2))

            # Tạo một từ điển ánh xạ từ kanji sang Hán Việt và romaji trước
            character_map = []

            for word in analyzed_data:
                kanji = word.get('kanji', '')
                romaji = word.get('romaji', '')
                word_type = word.get('type', '')

                # Xác định màu sắc dựa trên loại từ
                if word_type == 'verb':
                    color = 'red'
                elif word_type == 'noun':
                    color = 'blue'
                elif word_type == 'adjective':
                    color = 'green'
                elif word_type == 'adverb':
                    color = 'purple'
                elif word_type == 'particle':
                    color = 'orange' 
                else:
                    color = 'black'

                # Tính Hán Việt cho từng ký tự
                hanviet_chars = []
                has_kanji = False

                try:
                    from japanese_analyzer import kanji_to_sino_vietnamese

                    for char in kanji:
                        if ord(char) > 0x4E00 and ord(char) < 0x9FFF:  # Kanji
                            has_kanji = True
                            hv = kanji_to_sino_vietnamese(char)
                            hanviet_chars.append(hv)
                        else:
                            hanviet_chars.append("")  # Không phải kanji thì để trống
                except Exception as e:
                    print(f"Lỗi khi tính Hán Việt: {e}")
                    hanviet_chars = ["" for _ in kanji]

                # Thêm vào mapping
                character_map.append({
                    'kanji': kanji,
                    'hanviet_chars': hanviet_chars,
                    'romaji': romaji,
                    'color': color,
                    'has_kanji': has_kanji
                })

            # Tạo ba hàng riêng biệt cho tiếng Nhật, Hán Việt và romaji
            jp_row = ttk.Frame(inner_frame)
            jp_row.pack(fill=tk.X, expand=True, pady=(0, 2))

            hv_row = ttk.Frame(inner_frame)
            hv_row.pack(fill=tk.X, expand=True, pady=(0, 2))

            romaji_row = ttk.Frame(inner_frame)
            romaji_row.pack(fill=tk.X, expand=True, pady=(0, 2))

            # Hiển thị từng từ đã được phân tích đúng từ analyze_japanese()
            # KHÔNG phân tách lại theo char_type để tránh lỗi ngữ pháp
            for word_info in character_map:
                kanji = word_info['kanji']
                romaji = word_info['romaji']
                hanviet_chars = word_info['hanviet_chars']
                color = word_info['color']
                has_kanji = word_info['has_kanji']

                # Tính Hán Việt cho toàn bộ từ (không phân tách)
                word_hanviet = ""
                if has_kanji:
                    # Kết hợp tất cả Hán Việt của các ký tự kanji trong từ
                    hanviet_parts = [hv for hv in hanviet_chars if hv]
                    word_hanviet = " ".join(hanviet_parts)

                # Hiển thị nguyên từ như analyze_japanese() đã phân tích
                text = kanji              # Toàn bộ từ (ví dụ: 手放し, 黙って)
                hanviet = word_hanviet    # Hán Việt của cả từ
                romaji_text = romaji      # Romaji của cả từ (ví dụ: tebanashi, damatte)
                text_color = color

                # Container cho cả cụm thẳng hàng
                char_column = ttk.Frame(inner_frame)
                char_column.pack(side=tk.LEFT, padx=5, pady=2)

                # Ký tự tiếng Nhật (hàng 1) - hiển thị toàn bộ từ
                jp_label = ttk.Label(
                    char_column,
                    text=text,
                    font=("Arial", 16, "bold"),
                    anchor="center"
                )
                jp_label.pack()

                # Hán Việt (hàng 2) - hiển thị Hán Việt của cả từ
                if hanviet:
                    hv_label = ttk.Label(
                        char_column,
                        text=hanviet,
                        font=("Arial", 12, "bold"),
                        foreground="purple",
                        anchor="center"
                    )
                    hv_label.pack()
                else:
                    empty_label = ttk.Label(
                        char_column,
                        text=" "
                    )
                    empty_label.pack()

                # Romaji (hàng 3) - hiển thị romaji của cả từ
                if romaji_text:
                    romaji_label = ttk.Label(
                        char_column,
                        text=romaji_text,
                        font=("Arial", 10, "italic"),
                        foreground=text_color,
                        anchor="center"
                    )
                    romaji_label.pack()

            # Cập nhật kích thước frame
            inner_frame.update_idletasks()
            canvas.config(scrollregion=canvas.bbox("all"))

            # Gọi function căn giữa lần đầu
            center_content_in_canvas()

            # Xử lý sự kiện resize cho cả canvas và inner frame
            def on_frame_configure(event):
                canvas.configure(scrollregion=canvas.bbox("all"))
                center_content_in_canvas()

            def on_canvas_configure(event):
                center_content_in_canvas()

            inner_frame.bind("<Configure>", on_frame_configure)
            canvas.bind("<Configure>", on_canvas_configure)

            # Hàm scroll trái
            def scroll_left():
                canvas_width = canvas.winfo_width()
                scroll_region = canvas.bbox("all")
                if scroll_region:
                    total_width = scroll_region[2] - scroll_region[0]
                    if total_width > canvas_width:
                        current_x = canvas.canvasx(0)
                        new_x = max(0, current_x - self.detailed_romaji_scroll_step)
                        canvas.xview_moveto(new_x / total_width)

            # Hàm scroll phải
            def scroll_right():
                canvas_width = canvas.winfo_width()
                scroll_region = canvas.bbox("all")
                if scroll_region:
                    total_width = scroll_region[2] - scroll_region[0]
                    if total_width > canvas_width:
                        current_x = canvas.canvasx(0)
                        max_x = total_width - canvas_width
                        new_x = min(max_x, current_x + self.detailed_romaji_scroll_step)
                        canvas.xview_moveto(new_x / total_width)

            # Hàm xử lý bấm giữ nút
            def start_continuous_scroll(direction):
                def continuous_scroll():
                    if hasattr(self, 'scroll_active') and self.scroll_active:
                        if direction == 'left':
                            scroll_left()
                        else:
                            scroll_right()
                        # Lặp lại sau 100ms
                        self.root.after(100, continuous_scroll)

                self.scroll_active = True
                continuous_scroll()

            def stop_continuous_scroll():
                self.scroll_active = False

            # Gán sự kiện cho các nút
            left_arrow_btn.bind("<Button-1>", lambda e: scroll_left())
            left_arrow_btn.bind("<ButtonPress-1>", lambda e: start_continuous_scroll('left'))
            left_arrow_btn.bind("<ButtonRelease-1>", lambda e: stop_continuous_scroll())

            right_arrow_btn.bind("<Button-1>", lambda e: scroll_right())
            right_arrow_btn.bind("<ButtonPress-1>", lambda e: start_continuous_scroll('right'))
            right_arrow_btn.bind("<ButtonRelease-1>", lambda e: stop_continuous_scroll())

        self.back_meaning.config(text=card.get("meaning", ""), anchor="center", justify="center")
        self.back_notes.config(text=card.get("notes", ""), anchor="center", justify="center")

        # Hiển thị selected segments nếu có
        self.display_selected_segments(card)

        # Dừng phát audio hiện tại nếu có
        try:
            if hasattr(self, 'current_playing_audio') and pygame.mixer.get_init():
                pygame.mixer.music.stop()
                print("Đã dừng audio đang phát trước đó")
        except Exception as e:
            print(f"Lỗi khi dừng audio: {e}")

        # Kiểm tra có video không
        video_path = card.get("gifUrl")
        audio_path = card.get("audioPath")

        # Đặt biến tạm để theo dõi
        self.current_card_audio_path = None

        # Kiểm tra và hiển thị video
        if video_path and os.path.exists(video_path):
            # Hiển thị video trong khung
            print(f"Hiển thị video: {video_path}")
            self.current_video_path = video_path
            # Kiểm tra mặt nào đang hiển thị để chỉ hiển thị video khi ở mặt trước
            if self.current_side == "front":
                self.display_video(video_path)
        else:
            # Debug thông tin để xác định lỗi
            print(f"DEBUG: Không thể hiển thị video")
            print(f"  - video_path: {video_path}")
            print(f"  - video_path exists: {os.path.exists(video_path) if video_path else 'N/A'}")

            # Xóa hiển thị video
            for widget in self.video_frame.winfo_children():
                widget.destroy()

            # Tạo frame để hiển thị thông tin
            info_frame = ttk.Frame(self.video_frame)
            info_frame.pack(fill=tk.BOTH, expand=True)

            # Hiển thị thông báo không có video
            no_video_label = ttk.Label(info_frame, text="No video available", anchor="center")
            no_video_label.pack(fill=tk.BOTH, expand=True)
            print("Không có video để hiển thị")

            self.current_video_path = None

        # Kiểm tra và phát audio tương ứng với flashcard này
        if audio_path:
            print(f"Audio của flashcard này: {audio_path}")
            self.current_card_audio_path = audio_path

            # Nếu đường dẫn là tương đối, chuyển thành tuyệt đối
            abs_audio_path = audio_path
            if not os.path.isabs(audio_path):
                abs_audio_path = os.path.abspath(audio_path)

            # Kiểm tra file có tồn tại không
            if os.path.exists(abs_audio_path):
                print(f"Audio file tồn tại: {abs_audio_path}")
                # Nếu không đang phát video hoặc video không có audio, phát audio riêng
                if not hasattr(self, 'is_video_playing') or not self.is_video_playing:
                    # Chỉ tự động phát audio nếu không có video hoặc khi video không có audio
                    try:
                        self.play_audio(abs_audio_path)
                    except Exception as audio_err:
                        print(f"Không thể phát audio riêng: {audio_err}")
            else:
                print(f"Audio file không tồn tại: {abs_audio_path}")
        else:
            print("Flashcard này không có audio riêng")

        # Cập nhật thông tin số thẻ ở cả hai nơi
        counter_text = f"{self.current_index + 1}/{len(self.flashcards)}"
        self.card_counter.config(text=counter_text)
        if hasattr(self, 'card_counter_display'):
            self.card_counter_display.config(text=counter_text)
        # Đồng bộ trạng thái các nút điều hướng ngay sau khi hiển thị thẻ
        try:
            self.update_navigation_state()
        except Exception:
            pass



    def show_flashcard_list(self):
        """Hiển thị danh sách tất cả các flashcard"""
        if not self.flashcards:
            messagebox.showinfo("Info", "No flashcards to display")
            return

        # Tạo cửa sổ mới để hiển thị danh sách
        list_window = tk.Toplevel(self.root)
        list_window.title("Flashcard List")
        list_window.geometry("800x600")  # Tăng kích thước cửa sổ
        list_window.minsize(700, 500)  # Tăng kích thước tối thiểu

        # Tạo frame chính
        main_frame = ttk.Frame(list_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Tạo tiêu đề
        ttk.Label(main_frame, text="All Flashcards", font=("Arial", 16, "bold")).pack(pady=10)

        # Tạo frame cuộn cho danh sách
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Thanh cuộn
        y_scrollbar = ttk.Scrollbar(list_frame)
        y_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Thêm thanh cuộn ngang để xử lý chữ dài
        x_scrollbar = ttk.Scrollbar(list_frame, orient="horizontal")
        x_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        # Tạo style tùy chỉnh cho Treeview
        style = ttk.Style()
        current_theme = style.theme_use()

        # Tăng chiều cao hàng trong Treeview
        style.configure("Treeview", rowheight=30, font=('Arial', 10))

        # Tạo Treeview để hiển thị danh sách với chế độ chọn nhiều (extended)
        columns = ("index", "original", "romaji", "meaning")
        tree = ttk.Treeview(list_frame, columns=columns, show="headings", 
                         yscrollcommand=y_scrollbar.set,
                         xscrollcommand=x_scrollbar.set,
                         selectmode="extended")

        # Đặt tiêu đề cột
        tree.heading("index", text="#")
        tree.heading("original", text="Original Text")
        tree.heading("romaji", text="Romaji")
        tree.heading("meaning", text="Meaning")

        # Đặt độ rộng cột - tăng độ rộng cho văn bản dài hơn
        tree.column("index", width=50, anchor=tk.CENTER, minwidth=50)
        tree.column("original", width=300, anchor=tk.W, minwidth=250, stretch=True)
        tree.column("romaji", width=250, anchor=tk.W, minwidth=200, stretch=True)
        tree.column("meaning", width=300, anchor=tk.W, minwidth=250, stretch=True)

        # Thêm dữ liệu
        for i, card in enumerate(self.flashcards):
            # Sửa: Dùng đúng tên trường của flashcard (originalText thay vì original)
            tree.insert("", tk.END, values=(
                i+1, 
                card.get("originalText", ""), 
                card.get("romaji", ""),
                card.get("meaning", "")
            ))

            # Cấu hình tag cho từng hàng để tạo màu luân phiên
            if i % 2 == 0:
                tree.tag_configure(f"row{i}", background="#f0f0f0")
                tree.item(tree.get_children()[-1], tags=(f"row{i}",))

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scrollbar.config(command=tree.yview)
        x_scrollbar.config(command=tree.xview)

        # Chọn flashcard hiện tại
        if self.flashcards and len(self.flashcards) > 0:
            for item in tree.get_children():
                if tree.item(item)['values'][0] - 1 == self.current_index:
                    tree.selection_set(item)
                    tree.see(item)
                    break

        # Tạo frame cho các nút điều khiển
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=10)

        # Xử lý sự kiện khi chọn một mục
        def on_select(event):
            selected = tree.selection()
            if selected and len(selected) == 1:
                # Chỉ cập nhật current_index nếu chọn 1 mục
                item = tree.item(selected[0])
                index = int(item['values'][0]) - 1  # Lấy index (trừ 1 vì hiển thị từ 1)
                self.current_index = index
                self.display_current_card()
                # Không đóng cửa sổ

                # Cập nhật trạng thái nút Go To
                go_to_btn.config(state=tk.NORMAL)
            elif selected and len(selected) > 1:
                # Nếu chọn nhiều mục, cho phép xóa nhưng không chuyển đến
                go_to_btn.config(state=tk.DISABLED)

            # Cập nhật trạng thái nút Delete
            if selected:
                delete_btn.config(state=tk.NORMAL)
            else:
                delete_btn.config(state=tk.DISABLED)
                go_to_btn.config(state=tk.DISABLED)

        tree.bind("<<TreeviewSelect>>", on_select)

        # Hàm di chuyển đến flashcard đã chọn
        def go_to_selected():
            selected = tree.selection()
            if selected and len(selected) == 1:
                item = tree.item(selected[0])
                index = int(item['values'][0]) - 1
                self.current_index = index
                self.display_current_card()
                list_window.destroy()  # Đóng cửa sổ danh sách

        # Hàm xóa các flashcard đã chọn
        def delete_selected():
            selected = tree.selection()
            if not selected:
                return

            # Số lượng mục đã chọn
            count = len(selected)

            # Xác nhận xóa
            confirm = messagebox.askyesno(
                "Confirm Delete", 
                f"Are you sure you want to delete {count} selected flashcard(s)?"
            )

            if not confirm:
                return

            # Lấy các indices cần xóa và sắp xếp giảm dần
            indices_to_delete = []
            for item_id in selected:
                item = tree.item(item_id)
                index = int(item['values'][0]) - 1
                indices_to_delete.append(index)

            # Sắp xếp giảm dần để xóa từ cuối lên
            indices_to_delete.sort(reverse=True)

            # Xóa từ bộ nhớ
            for index in indices_to_delete:
                del self.flashcards[index]

            # Xóa từ giao diện
            for item_id in selected:
                tree.delete(item_id)

            # Cập nhật lại số thứ tự
            for i, item_id in enumerate(tree.get_children()):
                values = list(tree.item(item_id)['values'])
                values[0] = i + 1  # Cập nhật số thứ tự
                tree.item(item_id, values=values)

            # Cập nhật current_index
            if self.flashcards:
                if self.current_index >= len(self.flashcards):
                    self.current_index = len(self.flashcards) - 1
                self.display_current_card()
            else:
                # Reset hiển thị nếu không còn thẻ nào
                self.current_index = 0
                self.front_text.configure(text="")
                if hasattr(self, 'video_label'):
                    self.video_label.configure(text="No video available")

            # Cập nhật UI
            self.update_navigation_state()
            self.save_flashcards()

            # Hiển thị thông báo
            messagebox.showinfo("Success", f"{count} flashcard(s) deleted successfully")

            # Cập nhật trạng thái các nút
            delete_btn.config(state=tk.DISABLED)
            go_to_btn.config(state=tk.DISABLED)

        # Thêm các nút điều khiển
        delete_btn = ttk.Button(control_frame, text="Delete Selected", command=delete_selected, state=tk.DISABLED)
        delete_btn.pack(side=tk.LEFT, padx=(0, 5))

        go_to_btn = ttk.Button(control_frame, text="Go To Selected", command=go_to_selected, state=tk.DISABLED)
        go_to_btn.pack(side=tk.LEFT, padx=5)

        ttk.Button(control_frame, text="Close", command=list_window.destroy).pack(side=tk.RIGHT)

        # Focus vào tree view
        tree.focus_set()

    def edit_current_card(self):
        """Chỉnh sửa flashcard hiện tại"""
        if not self.flashcards or self.current_index < 0 or self.current_index >= len(self.flashcards):
            messagebox.showinfo("Info", "No flashcard to edit")
            return

        # Lấy thẻ hiện tại
        current_card = self.flashcards[self.current_index]

        # Tạo cửa sổ mới để chỉnh sửa
        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Flashcard")
        edit_window.geometry("650x600")
        edit_window.minsize(600, 550)

        # Tạo frame chính có thanh cuộn
        main_frame = ttk.Frame(edit_window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tạo canvas và thanh cuộn
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        canvas.configure(yscrollcommand=scrollbar.set)

        # Frame nội dung
        content_frame = ttk.Frame(canvas)
        canvas_window = canvas.create_window((0, 0), window=content_frame, anchor="nw", width=canvas.winfo_width())

        # Cập nhật kích thước khi content_frame thay đổi
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        content_frame.bind("<Configure>", configure_scroll_region)
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_window, width=e.width))

        # Tạo hai phần: Mặt trước và mặt sau
        front_frame = ttk.LabelFrame(content_frame, text="Front Side", padding=10)
        front_frame.pack(fill=tk.X, pady=10)

        back_frame = ttk.LabelFrame(content_frame, text="Back Side", padding=10)
        back_frame.pack(fill=tk.X, pady=10)

        # --- Phần mặt trước ---
        # Original Text
        ttk.Label(front_frame, text="Original Text *").pack(anchor=tk.W, pady=(5, 0))
        original_text_entry = ttk.Entry(front_frame, width=50)
        original_text_entry.pack(fill=tk.X, pady=(0, 10))
        # Ưu tiên lấy từ originalText, fallback sang front và original
        original_text_value = current_card.get("originalText", "") or current_card.get("front", "") or current_card.get("original", "")
        original_text_entry.insert(0, original_text_value)

        # Video Management Section
        video_management_frame = ttk.LabelFrame(front_frame, text="Video Management", padding=5)
        video_management_frame.pack(fill=tk.X, pady=5)

        # Get current video list and selected video
        video_list = current_card.get("video_list", [])
        selected_video = current_card.get("gifUrl", "")

        # If old format (single video), migrate to new format
        if selected_video and selected_video not in video_list:
            video_list.append(selected_video)

        # Store video list in edit window for reference
        edit_window.video_list = video_list.copy()
        edit_window.selected_video = selected_video

        # Video list display with checkboxes
        video_list_frame = ttk.Frame(video_management_frame)
        video_list_frame.pack(fill=tk.X, pady=5)

        ttk.Label(video_list_frame, text="Available Videos:").pack(anchor=tk.W)

        # Scrollable frame for video list
        video_scroll_frame = ttk.Frame(video_list_frame)
        video_scroll_frame.pack(fill=tk.X, pady=5)

        video_listbox_frame = tk.Frame(video_scroll_frame)
        video_listbox_frame.pack(fill=tk.X)

        # Store video selection variables
        edit_window.video_vars = {}
        edit_window.video_selection_var = tk.StringVar(value=selected_video)

        # Function to update video list display
        def update_video_list_display():
            # Clear existing widgets
            for widget in video_listbox_frame.winfo_children():
                widget.destroy()

            if not edit_window.video_list:
                ttk.Label(video_listbox_frame, text="No videos available").pack(anchor=tk.W, pady=2)
                return

            # Create radio buttons for video selection
            for i, video_path in enumerate(edit_window.video_list):
                if os.path.exists(video_path):
                    video_frame = ttk.Frame(video_listbox_frame)
                    video_frame.pack(fill=tk.X, pady=2)

                    # Radio button for selection
                    radio_btn = ttk.Radiobutton(
                        video_frame,
                        text=f"{os.path.basename(video_path)}",
                        variable=edit_window.video_selection_var,
                        value=video_path
                    )
                    radio_btn.pack(side=tk.LEFT)

                    # Preview button
                    preview_btn = ttk.Button(
                        video_frame,
                        text="Preview",
                        command=lambda vp=video_path: self.open_external_video(vp),
                        width=8
                    )
                    preview_btn.pack(side=tk.LEFT, padx=5)

                    # Delete button
                    delete_btn = ttk.Button(
                        video_frame,
                        text="Delete",
                        command=lambda vp=video_path: remove_video_from_list(vp),
                        width=8
                    )
                    delete_btn.pack(side=tk.LEFT, padx=2)

        def remove_video_from_list(video_path):
            if messagebox.askyesno("Confirm Delete", f"Remove {os.path.basename(video_path)} from list?"):
                if video_path in edit_window.video_list:
                    edit_window.video_list.remove(video_path)
                # If deleted video was selected, clear selection
                if edit_window.video_selection_var.get() == video_path:
                    edit_window.video_selection_var.set("")
                update_video_list_display()

        # Initial display
        update_video_list_display()

        # Video management buttons
        video_btn_frame = ttk.Frame(video_management_frame)
        video_btn_frame.pack(fill=tk.X, pady=5)



        # Upload video button
        upload_video_btn = ttk.Button(
            video_btn_frame,
            text="Upload Video",
            command=lambda: self._upload_video_for_edit(edit_window, update_video_list_display)
        )
        upload_video_btn.pack(side=tk.LEFT, padx=5)

        # Store the update function for later use
        edit_window.update_video_list_display = update_video_list_display

        # --- Phần mặt sau ---
        # Original Text 
        ttk.Label(back_frame, text="Original Text (for analysis)").pack(anchor=tk.W, pady=(5, 0))
        back_original_entry = ttk.Entry(back_frame, width=50)
        back_original_entry.pack(fill=tk.X, pady=(0, 5))
        # Ưu tiên lấy từ originalText, fallback sang original và front
        back_original_value = current_card.get("originalText", "") or current_card.get("original", "") or current_card.get("front", "")
        back_original_entry.insert(0, back_original_value)

        # Auto romaji button frame
        romaji_frame = ttk.Frame(back_frame)
        romaji_frame.pack(fill=tk.X, pady=(5, 0))

        ttk.Label(romaji_frame, text="Romaji").pack(side=tk.LEFT, anchor=tk.W)

        # Auto button
        auto_romaji_btn = ttk.Button(
            romaji_frame, 
            text="🔄 Auto", 
            command=lambda: self._convert_romaji_for_edit(back_original_entry, romaji_entry),
            width=8
        )
        auto_romaji_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # Romaji
        romaji_entry = ttk.Entry(back_frame, width=50)
        romaji_entry.pack(fill=tk.X, pady=(0, 10))
        romaji_entry.insert(0, current_card.get("romaji", ""))

        # Đồng bộ hóa giữa hai ô Original Text
        def sync_original_text_entries(source_entry, target_entry):
            """Đồng bộ nội dung giữa hai ô Original Text"""
            def on_change(*args):
                try:
                    # Tạm thời unbind để tránh vòng lặp vô hạn
                    target_entry.unbind('<KeyRelease>')
                    # Cập nhật nội dung
                    target_entry.delete(0, tk.END)
                    target_entry.insert(0, source_entry.get())
                    # Bind lại
                    target_entry.bind('<KeyRelease>', lambda e: sync_original_text_entries(target_entry, source_entry))
                except Exception:
                    pass
            return on_change

        # Bind sự kiện đồng bộ
        original_text_entry.bind('<KeyRelease>', sync_original_text_entries(original_text_entry, back_original_entry))
        back_original_entry.bind('<KeyRelease>', sync_original_text_entries(back_original_entry, original_text_entry))

        # Meaning
        ttk.Label(back_frame, text="Meaning").pack(anchor=tk.W, pady=(5, 0))
        meaning_entry = ttk.Entry(back_frame, width=50)
        meaning_entry.pack(fill=tk.X, pady=(0, 10))
        meaning_entry.insert(0, current_card.get("meaning", ""))

        # Notes
        ttk.Label(back_frame, text="Notes").pack(anchor=tk.W, pady=(5, 0))
        notes_text = tk.Text(back_frame, width=50, height=5)
        notes_text.pack(fill=tk.X, pady=(0, 10))
        notes_text.insert("1.0", current_card.get("notes", ""))

        # Audio hiện tại nếu có
        audio_frame = ttk.Frame(back_frame)
        audio_frame.pack(fill=tk.X, pady=5)

        audio_path = current_card.get("audioPath", "")
        if audio_path and os.path.exists(audio_path):
            ttk.Label(audio_frame, text=f"Current Audio: {os.path.basename(audio_path)}").pack(anchor=tk.W)
            audio_preview_btn = ttk.Button(
                audio_frame, 
                text="Play Audio",
                command=lambda: self.play_audio(audio_path)
            )
            audio_preview_btn.pack(anchor=tk.W, pady=5)
        else:
            ttk.Label(audio_frame, text="No audio attached").pack(anchor=tk.W)

        # Nút để ghi âm mới
        audio_btn_frame = ttk.Frame(back_frame)
        audio_btn_frame.pack(fill=tk.X, pady=5)



        # Biến để lưu đường dẫn audio mới
        self.edit_new_audio_path = None

        # Các nút điều khiển
        btn_frame = ttk.Frame(content_frame)
        btn_frame.pack(fill=tk.X, pady=20)

        # Nút Save và Cancel
        ttk.Button(
            btn_frame, 
            text="Cancel",
            command=edit_window.destroy
        ).pack(side=tk.RIGHT, padx=5)

        ttk.Button(
            btn_frame, 
            text="Save Changes",
            command=lambda: self._save_edited_card_with_videos(
                edit_window,
                original_text_entry.get(),
                back_original_entry.get(),
                romaji_entry.get(),
                meaning_entry.get(),
                notes_text.get("1.0", tk.END).strip()
            )
        ).pack(side=tk.RIGHT, padx=5)

    def _convert_romaji_for_edit(self, original_entry, romaji_entry):
        """Chuyển đổi text tiếng Nhật thành romaji cho chế độ chỉnh sửa"""
        japanese_text = original_entry.get()
        if not japanese_text:
            return

        try:
            # Kiểm tra xem module japanese_analyzer có sẵn không
            japanese_analyzer_module_available = False
            try:
                from japanese_analyzer import get_colored_romaji_html, get_parallel_text_html, analyze_japanese, kanji_to_sino_vietnamese
                japanese_analyzer_module_available = True
            except Exception as module_error:
                print(f"Không thể import japanese_analyzer module: {module_error}")

            if japanese_analyzer_module_available:
                # Phân tích và lấy romaji
                romaji_text = ""
                word_info = analyze_japanese(japanese_text)

                for word in word_info:
                    romaji_text += word.get('romaji', '')

                # Cập nhật entry
                romaji_entry.delete(0, tk.END)
                romaji_entry.insert(0, romaji_text)
        except Exception as e:
            print(f"Lỗi khi chuyển đổi sang romaji: {e}")

    def _upload_video_for_edit(self, edit_window, update_display_func):
        """Upload video file cho edit mode"""
        file_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm"),
                ("All files", "*.*")
            ]
        )

        if file_path:
            # Add to video list
            if file_path not in edit_window.video_list:
                edit_window.video_list.append(file_path)
                # Auto-select the newly added video
                edit_window.video_selection_var.set(file_path)
                # Update display
                update_display_func()
                messagebox.showinfo("Success", f"Video added: {os.path.basename(file_path)}")
            else:
                messagebox.showinfo("Info", "Video already in list.")

    def _record_for_edit(self, edit_window, card_text, update_display_func):
        """Ghi video mới cho thẻ đang chỉnh sửa"""
        # Lưu lại text cho thẻ để khi quay lại từ ghi có thể hiển thị lại
        self.temp_edit_text = card_text
        self.temp_edit_window = edit_window
        self.temp_update_display_func = update_display_func

        # Ẩn cửa sổ edit để ghi màn hình
        edit_window.withdraw()

        # Bắt đầu ghi màn hình
        self.setup_recording()
        self.toggle_recording()

        # Tạo popup thông báo đang ghi
        self.recording_popup = tk.Toplevel(self.root)
        self.recording_popup.title("Recording")
        self.recording_popup.geometry("300x150")
        self.recording_popup.resizable(False, False)

        ttk.Label(
            self.recording_popup, 
            text="Recording in progress...\nPress the Stop button when done.",
            font=("Arial", 12),
            justify="center"
        ).pack(pady=20)

        stop_btn = ttk.Button(
            self.recording_popup,
            text="Stop Recording",
            command=lambda: self._stop_recording_for_edit(edit_window)
        )
        stop_btn.pack(pady=10)

        # Đặt vị trí popup ở giữa màn hình
        self.recording_popup.update_idletasks()
        width = self.recording_popup.winfo_width()
        height = self.recording_popup.winfo_height()
        x = (self.recording_popup.winfo_screenwidth() // 2) - (width // 2)
        y = (self.recording_popup.winfo_screenheight() // 2) - (height // 2)
        self.recording_popup.geometry(f"{width}x{height}+{x}+{y}")

    def _stop_recording_for_edit(self, edit_window):
        """Dừng ghi màn hình và lưu video cho chế độ chỉnh sửa"""
        # Dừng ghi
        self.toggle_recording()

        # Đóng popup
        if hasattr(self, 'recording_popup') and self.recording_popup:
            self.recording_popup.destroy()

        # Lưu video tạm thời
        temp_path = self.save_temp_video()

        # Hiển thị lại cửa sổ edit
        edit_window.deiconify()

        # Thêm video mới vào danh sách
        if temp_path and hasattr(edit_window, 'video_list'):
            if temp_path not in edit_window.video_list:
                edit_window.video_list.append(temp_path)
                # Auto-select video mới
                edit_window.video_selection_var.set(temp_path)
                # Cập nhật hiển thị
                if hasattr(self, 'temp_update_display_func'):
                    self.temp_update_display_func()
                messagebox.showinfo("Success", "Video recorded and added to list!")
            else:
                messagebox.showinfo("Success", "Video recorded successfully!")
        elif temp_path:
            messagebox.showinfo("Success", "Video recorded successfully. Save changes to apply.")

    def _record_audio_for_edit(self, edit_window):
        """Ghi âm mới cho thẻ đang chỉnh sửa"""
        # Ẩn cửa sổ edit để ghi âm
        edit_window.withdraw()

        # Bắt đầu ghi âm
        self.toggle_audio_only_recording()

        # Tạo popup thông báo đang ghi
        self.audio_recording_popup = tk.Toplevel(self.root)
        self.audio_recording_popup.title("Audio Recording")
        self.audio_recording_popup.geometry("300x150")
        self.audio_recording_popup.resizable(False, False)

        ttk.Label(
            self.audio_recording_popup, 
            text="Audio recording in progress...\nPress the Stop button when done.",
            font=("Arial", 12),
            justify="center"
        ).pack(pady=20)

        stop_btn = ttk.Button(
            self.audio_recording_popup,
            text="Stop Recording",
            command=lambda: self._stop_audio_recording_for_edit(edit_window)
        )
        stop_btn.pack(pady=10)

        # Đặt vị trí popup ở giữa màn hình
        self.audio_recording_popup.update_idletasks()
        width = self.audio_recording_popup.winfo_width()
        height = self.audio_recording_popup.winfo_height()
        x = (self.audio_recording_popup.winfo_screenwidth() // 2) - (width // 2)
        y = (self.audio_recording_popup.winfo_screenheight() // 2) - (height // 2)
        self.audio_recording_popup.geometry(f"{width}x{height}+{x}+{y}")

    def _stop_audio_recording_for_edit(self, edit_window):
        """Dừng ghi âm và lưu cho chế độ chỉnh sửa"""
        # Dừng ghi
        self.stop_audio_only_recording()

        # Đóng popup
        if hasattr(self, 'audio_recording_popup') and self.audio_recording_popup:
            self.audio_recording_popup.destroy()

        # Lưu đường dẫn audio
        if hasattr(self, 'temp_audio_path') and self.temp_audio_path:
            self.edit_new_audio_path = self.temp_audio_path

        # Hiển thị lại cửa sổ edit
        edit_window.deiconify()

        # Thông báo đã lưu
        if hasattr(self, 'temp_audio_path') and self.temp_audio_path:
            messagebox.showinfo("Success", "Audio recorded successfully. Save changes to apply.")

    def _save_edited_card_with_videos(self, edit_window, front_text, original_text, romaji, meaning, notes):
        """Lưu các thay đổi vào flashcard với danh sách video mới"""
        if not front_text:
            messagebox.showwarning("Warning", "Original Text (front) is required")
            return

        # Cập nhật thẻ hiện tại
        current_card = self.flashcards[self.current_index]

        # Cập nhật thông tin cơ bản - sử dụng front_text cho cả front và originalText
        current_card["front"] = front_text
        current_card["original"] = front_text  # Sử dụng front_text để đồng bộ
        current_card["originalText"] = front_text  # Sử dụng front_text để hiển thị chính xác
        current_card["romaji"] = romaji
        current_card["meaning"] = meaning
        current_card["notes"] = notes

        # Cập nhật danh sách video và video được chọn
        if hasattr(edit_window, 'video_list'):
            current_card["video_list"] = edit_window.video_list.copy()
            selected_video = edit_window.video_selection_var.get()
            if selected_video and selected_video in edit_window.video_list:
                current_card["gifUrl"] = selected_video
            elif not edit_window.video_list:
                # Nếu không có video nào, xóa gifUrl
                current_card["gifUrl"] = ""

        # Cập nhật audio nếu có
        if hasattr(self, 'edit_new_audio_path') and self.edit_new_audio_path:
            current_card["audioPath"] = self.edit_new_audio_path

        # Lưu lại dữ liệu
        self.save_flashcards()

        # Hiển thị lại thẻ hiện tại
        self.display_current_card()

        # Đóng cửa sổ chỉnh sửa
        edit_window.destroy()

        # Thông báo thành công
        messagebox.showinfo("Success", "Flashcard updated successfully with video list!")

    def _save_edited_card(self, edit_window, front_text, original_text, romaji, meaning, notes):
        """Lưu các thay đổi vào flashcard"""
        if not front_text:
            messagebox.showwarning("Warning", "Original Text (front) is required")
            return

        # Cập nhật thẻ hiện tại
        current_card = self.flashcards[self.current_index]

        # Cập nhật thông tin cơ bản - sử dụng front_text cho cả front và originalText
        current_card["front"] = front_text
        current_card["original"] = front_text  # Sử dụng front_text để đồng bộ
        current_card["originalText"] = front_text  # Sử dụng front_text để hiển thị chính xác
        current_card["romaji"] = romaji
        current_card["meaning"] = meaning
        current_card["notes"] = notes

        # Cập nhật video nếu có
        if hasattr(self, 'edit_new_video_path') and self.edit_new_video_path:
            current_card["gifUrl"] = self.edit_new_video_path

        # Cập nhật audio nếu có
        if hasattr(self, 'edit_new_audio_path') and self.edit_new_audio_path:
            current_card["audioPath"] = self.edit_new_audio_path

        # Lưu lại dữ liệu
        self.save_flashcards()

        # Hiển thị lại thẻ hiện tại
        self.display_current_card()

        # Đóng cửa sổ chỉnh sửa
        edit_window.destroy()

        # Thông báo thành công
        messagebox.showinfo("Success", "Flashcard updated successfully")

    def delete_current_card(self):
        """Xóa flashcard hiện tại khỏi bộ"""
        if not self.flashcards:
            messagebox.showinfo("Info", "No flashcards to delete")
            return

        if messagebox.askyesno("Confirm", "Are you sure you want to delete the current flashcard?"):
            # Xóa flashcard hiện tại
            del self.flashcards[self.current_index]

            # Cập nhật vị trí nếu cần
            if self.current_index >= len(self.flashcards) and self.flashcards:
                self.current_index = len(self.flashcards) - 1

            # Hiển thị flashcard mới hoặc thông báo không còn flashcard
            if self.flashcards:
                self.display_current_card()
                messagebox.showinfo("Success", "Flashcard deleted")
            else:
                self.front_text.config(text="No flashcards available")
                self.card_counter.config(text="0/0")
                self.card_counter_display.config(text="0/0")
                # Ẩn các nút điều hướng
                self.prev_btn.config(state=tk.DISABLED)
                self.next_btn.config(state=tk.DISABLED)
                self.prev_btn_display.config(state=tk.DISABLED)
                self.next_btn_display.config(state=tk.DISABLED)
                messagebox.showinfo("Info", "No more flashcards. Add a new one to continue.")

            # Lưu thay đổi
            self.save_flashcards()

    def next_card(self):
        """Chuyển đến thẻ tiếp theo"""
        # Dừng video hiện tại nếu đang phát
        if hasattr(self, 'is_video_playing') and self.is_video_playing:
            self._stop_video()

        # Dừng audio hiện tại nếu đang phát
        self._stop_current_audio()

        if self.flashcards and self.current_index < len(self.flashcards) - 1:
            self.current_index += 1
            # Lưu debug log trước khi hiển thị flashcard
            print(f"Chuyển đến flashcard tiếp theo: {self.current_index + 1}/{len(self.flashcards)}")

            # Xóa thông báo audio cũ nếu có
            if hasattr(self, 'audio_status_label') and self.audio_status_label:
                try:
                    self.audio_status_label.destroy()
                except:
                    pass

            self.display_current_card()
            self.update_navigation_state()

    def prev_card(self):
        """Chuyển đến thẻ trước đó"""
        # Dừng video hiện tại nếu đang phát
        if hasattr(self, 'is_video_playing') and self.is_video_playing:
            self._stop_video()

        # Dừng audio hiện tại nếu đang phát
        self._stop_current_audio()

        if self.flashcards and self.current_index > 0:
            self.current_index -= 1
            # Lưu debug log trước khi hiển thị flashcard
            print(f"Chuyển đến flashcard trước đó: {self.current_index + 1}/{len(self.flashcards)}")

            # Xóa thông báo audio cũ nếu có
            if hasattr(self, 'audio_status_label') and self.audio_status_label:
                try:
                    self.audio_status_label.destroy()
                except:
                    pass

            self.display_current_card()
            self.update_navigation_state()

    def _show_copy_tooltip(self, widget, content_type):
        """Hiển thị tooltip khi hover chuột trên văn bản"""
        if hasattr(self, 'tooltip') and self.tooltip:
            self.tooltip.destroy()

        # Tạo tooltip mới
        text = widget.cget("text")
        if not text:
            return

        # Chọn message phù hợp với loại nội dung
        if content_type == "front":
            tooltip_text = "Nhấp chuột phải để sao chép văn bản ban đầu"
        elif content_type == "original":
            tooltip_text = "Nhấp chuột phải để sao chép văn bản gốc"
        elif content_type == "romaji":
            tooltip_text = "Nhấp chuột phải để sao chép romaji"
        elif content_type == "hanviet":
            tooltip_text = "Nhấp chuột phải để sao chép âm Hán Việt"
        elif content_type == "meaning":
            tooltip_text = "Nhấp chuột phải để sao chép nghĩa"
        elif content_type == "notes":
            tooltip_text = "Nhấp chuột phải để sao chép ghi chú"
        else:
            tooltip_text = "Nhấp chuột phải để sao chép văn bản"

        # Tạo cửa sổ tooltip
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)  # Bỏ viền cửa sổ

        # Tính toán vị trí
        x = self.root.winfo_pointerx() + 10
        y = self.root.winfo_pointery() + 10
        self.tooltip.geometry(f"+{x}+{y}")

        # Tạo nội dung tooltip
        tip_label = ttk.Label(self.tooltip, text=tooltip_text, background="#ffffe0", relief="solid", borderwidth=1)
        tip_label.pack(ipadx=5, ipady=2)

    def _hide_copy_tooltip(self):
        """Ẩn tooltip khi di chuyển chuột ra khỏi văn bản"""
        if hasattr(self, 'tooltip') and self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

    def _copy_text_to_clipboard(self, text):
        """Sao chép văn bản vào clipboard"""
        if not text:
            return

        # Sao chép vào clipboard
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

        # Tạo thông báo đã sao chép
        if hasattr(self, 'copy_message') and self.copy_message:
            self.copy_message.destroy()

        # Tạo cửa sổ thông báo
        self.copy_message = tk.Toplevel(self.root)
        self.copy_message.wm_overrideredirect(True)  # Bỏ viền cửa sổ

        # Tính toán vị trí giữa màn hình
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = int(screen_width/2 - 100)
        y = int(screen_height/2 - 25)
        self.copy_message.geometry(f"200x50+{x}+{y}")

        # Tạo nội dung thông báo
        message_frame = ttk.Frame(self.copy_message, padding=10)
        message_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(message_frame, text="Đã sao chép vào clipboard!", font=("Arial", 10), anchor="center").pack()

        # Tự động đóng sau 1 giây
        self.copy_message.after(1000, self.copy_message.destroy)

    def update_navigation_state(self):
        """Cập nhật trạng thái các nút điều hướng"""
        if not self.flashcards:
            # Cập nhật bộ đếm ở toolbar chính (đã loại bỏ nút ở vùng đỏ)
            self.card_counter.config(text="0/0")

            # Cập nhật bộ đếm và nút ở phần display flashcard (vùng xanh)
            if hasattr(self, 'card_counter_display'):
                self.card_counter_display.config(text="0/0")
            if hasattr(self, 'prev_btn_display'):
                self.prev_btn_display.config(state=tk.DISABLED)
                self.next_btn_display.config(state=tk.DISABLED)
            return

        # Trạng thái dựa trên vị trí hiện tại
        prev_state = tk.NORMAL if self.current_index > 0 else tk.DISABLED
        next_state = tk.NORMAL if self.current_index < len(self.flashcards) - 1 else tk.DISABLED
        counter_text = f"{self.current_index + 1}/{len(self.flashcards)}"

        # Cập nhật bộ đếm ở toolbar chính (đã loại bỏ nút ở vùng đỏ)
        self.card_counter.config(text=counter_text)

        # Cập nhật bộ đếm và nút ở phần display flashcard (vùng xanh)
        if hasattr(self, 'card_counter_display'):
            self.card_counter_display.config(text=counter_text)
        if hasattr(self, 'prev_btn_display'):
            self.prev_btn_display.config(state=prev_state)
            self.next_btn_display.config(state=next_state)

    def new_deck(self):
        """Tạo bộ thẻ mới"""
        if self.flashcards:
            confirm = messagebox.askyesno("Confirm", "Are you sure you want to create a new deck? All unsaved changes will be lost.")
            if not confirm:
                return

        self.flashcards = []
        self.current_index = 0
        self.display_current_card()
        self.update_navigation_state()
        self.save_flashcards()

    def save_deck(self):
        """Lưu bộ thẻ vào một file"""
        if not self.flashcards:
            messagebox.showinfo("Info", "No flashcards to save")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Save Flashcard Deck"
        )

        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.flashcards, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Success", f"Deck saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save deck: {str(e)}")

    def load_deck(self):
        """Tải bộ thẻ từ file"""
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Open Flashcard Deck"
        )

        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                if isinstance(data, list):
                    self.flashcards = data
                    self.current_index = 0 if self.flashcards else -1
                    self.display_current_card()
                    self.update_navigation_state()
                    self.save_flashcards()
                    messagebox.showinfo("Success", "Deck loaded successfully")
                else:
                    messagebox.showerror("Error", "Invalid deck format")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load deck: {str(e)}")

    def save_flashcards(self):
        """Lưu flashcards vào file cục bộ để tự động tải lại sau này"""
        try:
            with open("flashcards_data.json", 'w', encoding='utf-8') as f:
                json.dump(self.flashcards, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving flashcards: {e}")

    def load_flashcards(self):
        """Tải flashcards từ file cục bộ nếu có"""
        try:
            if os.path.exists("flashcards_data.json"):
                with open("flashcards_data.json", 'r', encoding='utf-8') as f:
                    data = json.load(f)

                if isinstance(data, list):
                    self.flashcards = data
                    self.current_index = 0 if self.flashcards else -1

                    # In thêm thông tin debug
                    print(f"Đã tải {len(self.flashcards)} flashcards từ file")
                    if self.flashcards:
                        for i, card in enumerate(self.flashcards):
                            print(f"Card {i+1}: {card.get('originalText', '')}, Video: {card.get('gifUrl', 'None')}")

                    # Hiển thị flashcard và cập nhật trạng thái
                    self.display_current_card()
                    self.update_navigation_state()
                else:
                    print("Dữ liệu tải không phải là danh sách flashcards")
            else:
                print("Không tìm thấy file flashcards_data.json")
        except Exception as e:
            print(f"Error loading flashcards: {e}")

    def toggle_audio_only_recording(self):
        """Bật/tắt ghi âm riêng biệt (không ghi màn hình)"""
        if not hasattr(self, 'is_audio_only_recording') or not self.is_audio_only_recording:
            self.start_audio_only_recording()
        else:
            self.stop_audio_only_recording()

    def start_audio_only_recording(self):
        """Bắt đầu ghi âm riêng biệt"""
        try:
            self.is_audio_only_recording = True

            # Không còn sử dụng nút ghi âm riêng

            # Tạo thư mục audio nếu chưa tồn tại
            audio_dir = os.path.join(os.getcwd(), "audio")
            if not os.path.exists(audio_dir):
                os.makedirs(audio_dir)
                print(f"Đã tạo thư mục audio: {audio_dir}")

            # Tạo tên file âm thanh theo timestamp
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.temp_audio_path = os.path.join(audio_dir, f"audio_only_{timestamp}.wav")
            print(f"File âm thanh sẽ được lưu tại: {self.temp_audio_path}")

            # Bắt đầu ghi âm trên một thread riêng
            self.audio_only_thread = threading.Thread(target=self._record_audio_only_thread)
            self.audio_only_thread.daemon = True
            self.audio_only_thread.start()

            messagebox.showinfo("Recording", "Audio recording started. Press 'Stop Audio Recording' when finished.")

        except Exception as e:
            self.is_audio_only_recording = False
            messagebox.showerror("Error", f"Failed to start audio recording: {str(e)}")
            # Đã bỏ nút ghi âm riêng

    def _record_audio_only_thread(self):
        """Ghi âm riêng biệt"""
        try:
            print("Bắt đầu ghi âm riêng biệt")

            # Cấu hình ghi âm
            samplerate = 44100  # Hz
            channels = 2  # Stereo
            self.audio_only_frames = []

            # Bỏ khuếch đại âm thanh để tránh âm thanh bị rè
            self.audio_gain = 1.0  # Không khuếch đại
            print(f"Không sử dụng khuếch đại âm thanh để tránh âm thanh bị rè")

            # Callback để xử lý dữ liệu âm thanh
            def audio_only_callback(indata, frames, time, status):
                if status:
                    print(f"Audio callback status: {status}")
                # Không khuếch đại âm thanh để tránh bị rè
                # Chuyển đổi thành dữ liệu 16-bit mà không khuếch đại
                audio_data = (indata * 32767).astype(np.int16)
                self.audio_only_frames.append(audio_data.tobytes())

            # Bắt đầu ghi âm
            with sd.InputStream(samplerate=samplerate, channels=channels, callback=audio_only_callback):
                print("Đang ghi âm...")
                # Vòng lặp chính để ghi âm
                while self.is_audio_only_recording:
                    time.sleep(0.1)  # Giảm CPU usage

            # Thêm thời gian chờ ngắn sau khi ra khỏi vòng lặp
            print("Đã thoát vòng lặp ghi âm, đợi thêm để đảm bảo buffer được xử lý...")
            time.sleep(0.5)

            # Lưu file âm thanh
            if self.audio_only_frames:
                # Đảm bảo thư mục cha tồn tại
                audio_dir = os.path.dirname(self.temp_audio_path)
                if not os.path.exists(audio_dir):
                    os.makedirs(audio_dir)
                    print(f"Đã tạo thư mục cha: {audio_dir}")

                print(f"Đang lưu file âm thanh tới {self.temp_audio_path}")
                # Thêm thời gian chờ trước khi ghi file để đảm bảo buffer được xử lý
                time.sleep(0.2)

                with wave.open(self.temp_audio_path, 'wb') as wf:
                    wf.setnchannels(channels)
                    wf.setsampwidth(2)  # 16-bit
                    wf.setframerate(samplerate)
                    # Nối tất cả frames lại
                    all_frames = b''.join(self.audio_only_frames)

                    # Thêm 0.5 giây silence vào cuối để tránh bị cắt
                    silence_duration = 0.5  # giây
                    silence_sample_count = int(samplerate * silence_duration) * channels
                    silence_data = b'\x00\x00' * silence_sample_count  # 16-bit silence (0)

                    # Ghi dữ liệu âm thanh + silence vào cuối
                    wf.writeframes(all_frames)
                    wf.writeframes(silence_data)

                print(f"Đã lưu file âm thanh: {self.temp_audio_path}")

                # Kiểm tra file âm thanh
                if os.path.exists(self.temp_audio_path):
                    file_size = os.path.getsize(self.temp_audio_path)
                    print(f"Kích thước file âm thanh: {file_size} bytes")
                    if file_size == 0:
                        print("CẢNH BÁO: File âm thanh rỗng")
            else:
                print("Không có dữ liệu âm thanh để lưu")

        except Exception as e:
            print(f"Lỗi khi ghi âm: {e}")
            import traceback
            traceback.print_exc()

    def stop_audio_only_recording(self):
        """Dừng ghi âm riêng biệt và lưu file âm thanh"""
        try:
            if hasattr(self, 'is_audio_only_recording') and self.is_audio_only_recording:
                print("Dừng ghi âm riêng biệt")
                self.is_audio_only_recording = False

                # Đợi thread ghi âm kết thúc - kéo dài thời gian đợi để đảm bảo ghi xong toàn bộ audio
                if hasattr(self, 'audio_only_thread') and self.audio_only_thread.is_alive():
                    # Tăng timeout để đảm bảo thread kết thúc hoàn toàn và ghi toàn bộ dữ liệu audio
                    print("Đang đợi thread ghi âm kết thúc...")
                    self.audio_only_thread.join(timeout=5.0)
                    # Thêm thời gian chờ phụ để đảm bảo dữ liệu đã được ghi đĩa
                    time.sleep(0.5)
                    print("Thread ghi âm đã kết thúc")

                # Đã bỏ nút ghi âm riêng

                # Kiểm tra file âm thanh đã được lưu
                if hasattr(self, 'temp_audio_path') and os.path.exists(self.temp_audio_path):
                    file_size = os.path.getsize(self.temp_audio_path)
                    if file_size > 0:
                        messagebox.showinfo("Success", f"Audio recording saved ({file_size} bytes)")

                        # Hiển thị dialog hỏi người dùng có muốn lưu âm thanh vào thẻ hiện tại không
                        if messagebox.askyesno("Save to Current Card", "Do you want to save this audio to the current flashcard?"):
                            self.save_audio_to_current_card()

                        # Tự động phát âm thanh để người dùng kiểm tra
                        self.play_audio(self.temp_audio_path)
                    else:
                        messagebox.showerror("Error", "Audio recording is empty")
                else:
                    messagebox.showerror("Error", "Audio recording file not found")
        except Exception as e:
            print(f"Lỗi khi dừng ghi âm: {e}")
            messagebox.showerror("Error", f"Failed to stop audio recording: {str(e)}")

    def save_audio_to_current_card(self):
        """Lưu file âm thanh riêng vào thẻ hiện tại"""
        try:
            if not hasattr(self, 'temp_audio_path') or not self.temp_audio_path or not os.path.exists(self.temp_audio_path):
                messagebox.showerror("Error", "Audio file not found. Please record audio first.")
                return

            # Kiểm tra xem có flashcard nào không
            if not self.flashcards or self.current_index < 0 or self.current_index >= len(self.flashcards):
                messagebox.showerror("Error", "No flashcard selected to attach audio to")
                return

            # Tạo thư mục audio nếu chưa tồn tại
            audio_dir = os.path.join(os.getcwd(), "audio")
            if not os.path.exists(audio_dir):
                os.makedirs(audio_dir)
                print(f"Đã tạo thư mục audio: {audio_dir}")

            # Đặt tên file dựa trên nội dung thẻ
            card = self.flashcards[self.current_index]
            # Loại bỏ các ký tự không hợp lệ cho tên file
            card_text = card["originalText"].replace(" ", "_").replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace("\"", "_").replace("<", "_").replace(">", "_").replace("|", "_")
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            audio_filename = f"{card_text}_{timestamp}.wav"
            audio_path = os.path.join(audio_dir, audio_filename)

            print(f"Lưu âm thanh từ {self.temp_audio_path} vào flashcard {card_text}")
            print(f"Đường dẫn đích: {audio_path}")

            # Sao chép file
            import shutil
            shutil.copy2(self.temp_audio_path, audio_path)

            # Cập nhật thông tin thẻ - sử dụng đường dẫn tương đối giống với video
            relative_audio_path = os.path.join("audio", os.path.basename(audio_path))
            self.flashcards[self.current_index]["audioPath"] = relative_audio_path

            # In thông tin debug cho audio path
            print(f"Audio đã lưu vào flashcard {self.current_index}: {card['originalText']}")
            print(f"Đường dẫn tương đối trong flashcard: {relative_audio_path}")
            print(f"Đường dẫn tuyệt đối: {audio_path}")

            # Lưu flashcards
            self.save_flashcards()

            # Cập nhật hiển thị
            self.display_current_card()

            messagebox.showinfo("Success", f"Audio saved to flashcard: {audio_filename}")
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save audio to flashcard: {str(e)}")
            return False

    def extract_audio_from_video(self, video_path):
        """Trích xuất âm thanh từ video thành file wav tạm thời"""
        try:
            if has_audio_track(video_path):
                # Tạo tên file âm thanh duy nhất dựa trên đường dẫn video
                video_unique_id = os.path.basename(video_path).replace('.', '_')
                temp_audio_path = os.path.join(tempfile.gettempdir(), f'temp_audio_{video_unique_id}.wav')
                print(f"Tạo file âm thanh tạm thời: {temp_audio_path}")

                # Kiểm tra và xóa file tạm hiện có (nếu có) để tránh xung đột
                if os.path.exists(temp_audio_path):
                    try:
                        os.remove(temp_audio_path)
                        print(f"Đã xóa file tạm hiện có: {temp_audio_path}")
                    except Exception as rm_err:
                        print(f"Không thể xóa file tạm hiện có: {rm_err}")

                # Sử dụng ffmpeg để tách âm thanh - phiên bản cải tiến
                try:
                    # Phương pháp 1: Sử dụng -map a
                    cmd = [FFMPEG_PATH, "-i", video_path, "-q:a", "0", "-map", "a", "-y", temp_audio_path]
                    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)

                    # Kiểm tra kết quả
                    if os.path.exists(temp_audio_path) and os.path.getsize(temp_audio_path) > 0:
                        print(f"Trích xuất âm thanh thành công (phương pháp 1): {temp_audio_path}")
                        # Lưu đường dẫn để có thể sử dụng ở nhiều nơi khác nhau
                        self.temp_audio_file = temp_audio_path
                        return temp_audio_path

                    # Nếu phương pháp 1 thất bại, thử phương pháp 2
                    print("Phương pháp 1 thất bại, thử phương pháp 2...")
                    cmd = [FFMPEG_PATH, "-i", video_path, "-vn", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2", "-y", temp_audio_path]
                    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)

                    if os.path.exists(temp_audio_path) and os.path.getsize(temp_audio_path) > 0:
                        print(f"Trích xuất âm thanh thành công (phương pháp 2): {temp_audio_path}")
                        # Lưu đường dẫn để có thể sử dụng ở nhiều nơi khác nhau
                        self.temp_audio_file = temp_audio_path
                        return temp_audio_path

                    # In lỗi từ ffmpeg
                    stderr = result.stderr.decode('utf-8', errors='ignore')
                    print(f"Lỗi ffmpeg: {stderr}")

                    return None
                except subprocess.TimeoutExpired:
                    print("Quá thời gian chờ ffmpeg xử lý")
                    return None

            print(f"Video không có âm thanh hoặc không thể xác định: {video_path}")
            return None
        except Exception as e:
            print(f"Lỗi khi trích xuất âm thanh: {e}")
            import traceback
            traceback.print_exc()
            return None

    def play_audio(self, audio_path):
        """Phát âm thanh trực tiếp trong ứng dụng sử dụng các phương pháp thay thế"""
        try:
            # Kiểm tra và dừng audio hiện tại nếu có
            self._stop_current_audio()

            if not audio_path or not os.path.exists(audio_path):
                print(f"Không tìm thấy file âm thanh: {audio_path}")
                messagebox.showerror("Error", "Audio file not found")
                return False

            print(f"Phát âm thanh mới: {audio_path}")

            # Cập nhật trạng thái để ghi nhớ file audio đang phát hiện tại
            self.current_playing_audio = audio_path

            # Hiển thị thông báo trạng thái audio trong giao diện
            try:
                # Xóa nhãn trạng thái cũ nếu có
                if hasattr(self, 'audio_status_label') and self.audio_status_label:
                    self.audio_status_label.destroy()

                # Tạo nhãn mới
                self.audio_status_label = ttk.Label(
                    self.video_controls_frame if hasattr(self, 'video_controls_frame') else self.media_frame,
                    text=f"▶️ Playing: {os.path.basename(audio_path)}",
                    foreground="green"
                )
                self.audio_status_label.pack(side=tk.BOTTOM, pady=5)
            except Exception as ui_err:
                print(f"Không thể hiển thị nhãn trạng thái audio: {ui_err}")

            # Thử phát với pygame
            try:
                import pygame

                # Khởi tạo pygame.mixer nếu chưa
                if not hasattr(self, 'pygame_mixer_init'):
                    try:
                        pygame.mixer.init()
                        self.pygame_mixer_init = True
                        print("Pygame mixer initialized")
                    except Exception as mixer_err:
                        print(f"Không thể khởi tạo pygame mixer: {mixer_err}")
                        raise ImportError("Pygame mixer initialization failed")

                # Phát âm thanh mới
                try:
                    pygame.mixer.music.load(audio_path)
                    pygame.mixer.music.play(-1)  # Lặp lại liên tục (-1)
                    print(f"Đang phát audio (lặp lại) với pygame: {os.path.basename(audio_path)}")
                    return True
                except Exception as play_err:
                    print(f"Lỗi khi phát với pygame: {play_err}")
                    raise ImportError("Pygame playback failed")

            except ImportError as pygame_err:
                # Sử dụng phương pháp thay thế nếu pygame không khả dụng
                print(f"Pygame không khả dụng: {pygame_err}, sử dụng phương pháp thay thế")

                # Kiểm tra xem đang ở hệ điều hành nào
                system = platform.system().lower()

                # Sử dụng subprocess cho mọi hệ điều hành
                try:
                    print(f"Đang mở file audio với hệ điều hành {system}")
                    # Ở Replit (Linux), sử dụng xdg-open
                    self.external_player_process = subprocess.Popen(
                        ['xdg-open', audio_path],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                    print(f"Phát bằng trình phát bên ngoài: {os.path.basename(audio_path)}")
                    return True
                except Exception as ext_err:
                    print(f"Không thể phát bằng trình phát bên ngoài: {ext_err}")
                    return False

        except Exception as e:
            print(f"Lỗi chung khi phát âm thanh: {e}")
            return False

    def _stop_current_audio(self):
        """Dừng audio đang phát hiện tại nếu có"""
        try:
            # Dừng pygame audio nếu đang phát
            if hasattr(self, 'pygame_mixer_init') and self.pygame_mixer_init:
                if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                    pygame.mixer.music.stop()
                    print("Đã dừng pygame audio đang phát")

            # Dừng external player nếu đang chạy
            if hasattr(self, 'external_player_process') and self.external_player_process:
                try:
                    self.external_player_process.terminate()
                    print("Đã dừng trình phát bên ngoài")
                except:
                    pass
                self.external_player_process = None

            # Reset trạng thái
            self.current_playing_audio = None

        except Exception as e:
            print(f"Lỗi khi dừng audio: {e}")

    def show_audio_recording_list(self):
        """Hiển thị danh sách audio recordings cho flashcard hiện tại"""
        if not self.flashcards or self.current_index >= len(self.flashcards):
            messagebox.showwarning("Warning", "No flashcard selected")
            return

        current_card = self.flashcards[self.current_index]

        # Tạo window cho audio list
        audio_window = tk.Toplevel(self.root)
        audio_window.title("Audio Recording List")
        audio_window.geometry("600x500")
        audio_window.minsize(550, 450)
        audio_window.transient(self.root)

        # Main frame
        main_frame = ttk.Frame(audio_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        ttk.Label(main_frame, text="🎤 Audio Recordings", font=("Arial", 14, "bold")).pack(pady=(0, 10))

        # Audio list frame with scrollbar
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Audio recordings với nút phát trực tiếp
        audio_recordings = current_card.get("audio_recordings", [])

        # Frame chứa danh sách audio với nút phát
        audio_items_frame = ttk.Frame(list_frame)
        audio_items_frame.pack(fill=tk.BOTH, expand=True)

        # Scrollable canvas
        canvas = tk.Canvas(audio_items_frame)
        scrollbar = ttk.Scrollbar(audio_items_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Biến lưu các widget của audio items
        audio_item_widgets = []
        selected_audio_index = None

        def update_audio_list():
            # Xóa tất cả widgets cũ
            for widget_list in audio_item_widgets:
                for widget in widget_list:
                    widget.destroy()
            audio_item_widgets.clear()

            # Tạo item mới cho mỗi audio recording
            for i, audio_path in enumerate(audio_recordings):
                item_frame = ttk.Frame(scrollable_frame)
                item_frame.pack(fill=tk.X, padx=5, pady=2)

                # Checkbox để chọn
                select_var = tk.BooleanVar()
                select_cb = tk.Checkbutton(item_frame, variable=select_var, 
                                         command=lambda idx=i, var=select_var: on_audio_select(idx, var))
                select_cb.pack(side=tk.LEFT)

                # Label hiển thị tên file
                if os.path.exists(audio_path):
                    filename = os.path.basename(audio_path)
                    display_text = f"{i+1}. {filename}"
                    text_color = "black"
                else:
                    filename = os.path.basename(audio_path)
                    display_text = f"{i+1}. [Missing] {filename}"
                    text_color = "red"

                file_label = tk.Label(item_frame, text=display_text, 
                                    fg=text_color, anchor="w")
                file_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

                # Nút phát trực tiếp
                def create_play_command(audio_file):
                    return lambda: self.play_audio(audio_file) if os.path.exists(audio_file) else messagebox.showerror("Error", "Audio file not found")

                play_btn = ttk.Button(item_frame, text="▶️", width=3,
                                    command=create_play_command(audio_path))
                play_btn.pack(side=tk.RIGHT, padx=(5, 0))

                # Lưu widgets
                audio_item_widgets.append([item_frame, select_cb, file_label, play_btn])

            # Cập nhật scroll region
            scrollable_frame.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_audio_select(index, var):
            nonlocal selected_audio_index
            if var.get():
                # Bỏ chọn tất cả các item khác
                for i, widget_list in enumerate(audio_item_widgets):
                    if i != index and len(widget_list) > 1:
                        widget_list[1].deselect()  # widget_list[1] là checkbox
                selected_audio_index = index
            else:
                if selected_audio_index == index:
                    selected_audio_index = None

        def get_selected_audio_index():
            for i, widget_list in enumerate(audio_item_widgets):
                if len(widget_list) > 1:
                    checkbox = widget_list[1]  # widget_list[1] là checkbox
                    if hasattr(checkbox, 'var') and checkbox.var.get():
                        return i
                    elif hasattr(checkbox, 'instate') and checkbox.instate(['selected']):
                        return i
            return None

        update_audio_list()

        # Status label
        status_label = ttk.Label(main_frame, text="Ready to record", foreground="blue")
        status_label.pack(pady=(5, 10))

        # Control buttons frame
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(10, 0))

        # Play button
        def play_selected_audio():
            selected_idx = get_selected_audio_index()
            if selected_idx is None:
                # Auto-select first item if none selected
                if audio_recordings and audio_item_widgets:
                    audio_item_widgets[0][1].select()  # Select first checkbox
                    selected_idx = 0
                else:
                    messagebox.showwarning("Warning", "No audio recordings available")
                    return

            if selected_idx < len(audio_recordings):
                audio_path = audio_recordings[selected_idx]
                if os.path.exists(audio_path):
                    self.play_audio(audio_path)
                    status_label.config(text=f"Playing: {os.path.basename(audio_path)}", foreground="green")
                else:
                    messagebox.showerror("Error", "Audio file not found")
                    status_label.config(text="Audio file not found", foreground="red")

        play_btn = ttk.Button(control_frame, text="▶️ Play Selected", command=play_selected_audio)
        play_btn.pack(side=tk.LEFT, padx=(0, 5))

        # Record new audio button
        def record_new_audio():
            if hasattr(self, 'is_recording_audio_list') and self.is_recording_audio_list:
                # Stop recording
                status_label.config(text="Stopping recording...", foreground="orange")
                self.stop_audio_list_recording()
                record_btn.config(text="🎤 Record New")
                # Update the audio_recordings list reference and refresh display
                def update_after_recording():
                    # Refresh the current card data to get latest audio recordings
                    if self.flashcards and self.current_index < len(self.flashcards):
                        updated_recordings = self.flashcards[self.current_index].get("audio_recordings", [])
                        audio_recordings.clear()
                        audio_recordings.extend(updated_recordings)
                        update_audio_list()
                        # Auto-select the newest recording (last one)
                        if audio_recordings:
                            audio_listbox.selection_clear(0, tk.END)
                            audio_listbox.selection_set(len(audio_recordings) - 1)
                            audio_listbox.see(len(audio_recordings) - 1)
                        status_label.config(text="Recording saved! Click Play to hear it.", foreground="green")
                        # Auto-play the new recording
                        if audio_recordings:
                            newest_audio = audio_recordings[-1]
                            if os.path.exists(newest_audio):
                                audio_window.after(500, lambda: self.play_audio(newest_audio))
                    else:
                        status_label.config(text="Error: No flashcard found", foreground="red")

                audio_window.after(1000, update_after_recording)
                audio_window.after(5000, lambda: status_label.config(text="Ready to record", foreground="blue"))
            else:
                # Start recording
                status_label.config(text="Recording... Click Stop when done", foreground="red")
                self.start_audio_list_recording()
                record_btn.config(text="⏹️ Stop Recording")

        record_btn = ttk.Button(control_frame, text="🎤 Record New", command=record_new_audio)
        record_btn.pack(side=tk.LEFT, padx=5)

        # Delete button
        def delete_selected_audio():
            selected_idx = get_selected_audio_index()
            if selected_idx is None:
                messagebox.showwarning("Warning", "Please select an audio recording to delete")
                return

            if selected_idx < len(audio_recordings):
                if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this audio recording?"):
                    audio_path = audio_recordings[selected_idx]
                    try:
                        if os.path.exists(audio_path):
                            os.remove(audio_path)
                        audio_recordings.pop(selected_idx)
                        current_card["audio_recordings"] = audio_recordings
                        self.save_flashcards()
                        update_audio_list()
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to delete audio: {e}")

        delete_btn = ttk.Button(control_frame, text="🗑️ Delete", command=delete_selected_audio)
        delete_btn.pack(side=tk.LEFT, padx=5)

        # Close button
        close_btn = ttk.Button(control_frame, text="Close", command=audio_window.destroy)
        close_btn.pack(side=tk.RIGHT)

        # Store reference for recording functions
        self.audio_list_window = audio_window
        self.audio_recordings_list = audio_recordings

    def start_audio_list_recording(self):
        """Bắt đầu ghi âm cho audio list"""
        try:
            self.is_recording_audio_list = True

            # Tạo file tạm thời
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.temp_audio_list_path = os.path.join(tempfile.gettempdir(), f"audio_list_recording_{timestamp}.wav")

            # Bắt đầu thread ghi âm
            self.audio_list_thread = threading.Thread(target=self._record_audio_list_thread)
            self.audio_list_thread.daemon = True
            self.audio_list_thread.start()

            print("Started audio list recording")

        except Exception as e:
            print(f"Error starting audio list recording: {e}")
            self.is_recording_audio_list = False

    def _record_audio_list_thread(self):
        """Thread ghi âm cho audio list"""
        try:
            samplerate = 44100
            channels = 1

            def audio_callback(indata, frames, time, status):
                if status:
                    print(f"Audio recording status: {status}")
                self.audio_list_data.append(indata.copy())

            self.audio_list_data = []

            with sd.InputStream(samplerate=samplerate, channels=channels, callback=audio_callback):
                while hasattr(self, 'is_recording_audio_list') and self.is_recording_audio_list:
                    time.sleep(0.1)

            # Lưu file âm thanh
            if self.audio_list_data:
                audio_data = np.concatenate(self.audio_list_data, axis=0)
                with wave.open(self.temp_audio_list_path, 'wb') as wf:
                    wf.setnchannels(channels)
                    wf.setsampwidth(2)
                    wf.setframerate(samplerate)
                    wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
                print(f"Audio list recording saved: {self.temp_audio_list_path}")

        except Exception as e:
            print(f"Error in audio list recording thread: {e}")

    def stop_audio_list_recording(self):
        """Dừng ghi âm cho audio list"""
        try:
            self.is_recording_audio_list = False

            if hasattr(self, 'audio_list_thread'):
                self.audio_list_thread.join(timeout=3.0)

            # Lưu file vào danh sách audio recordings
            if hasattr(self, 'temp_audio_list_path') and os.path.exists(self.temp_audio_list_path):
                # Kiểm tra kích thước file
                file_size = os.path.getsize(self.temp_audio_list_path)
                if file_size < 1000:  # File quá nhỏ (dưới 1KB)
                    print("Recording file too small, may be empty")
                    try:
                        os.remove(self.temp_audio_list_path)
                    except:
                        pass
                    return

                # Tạo tên file mới trong thư mục audio
                audio_dir = os.path.join(os.path.dirname(__file__), "audio")
                if not os.path.exists(audio_dir):
                    os.makedirs(audio_dir)

                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                new_audio_path = os.path.join(audio_dir, f"recording_{timestamp}.wav")

                # Copy file từ temp sang thư mục audio
                import shutil
                try:
                    shutil.move(self.temp_audio_list_path, new_audio_path)
                    print(f"Audio file moved to: {new_audio_path}")
                except Exception as move_err:
                    print(f"Error moving file: {move_err}")
                    shutil.copy2(self.temp_audio_list_path, new_audio_path)
                    os.remove(self.temp_audio_list_path)
                    print(f"Audio file copied to: {new_audio_path}")

                # Thêm vào danh sách recordings của flashcard hiện tại
                if self.flashcards and self.current_index < len(self.flashcards):
                    current_card = self.flashcards[self.current_index]
                    if "audio_recordings" not in current_card:
                        current_card["audio_recordings"] = []
                    current_card["audio_recordings"].append(new_audio_path)
                    self.save_flashcards()
                    print(f"Audio recording added to flashcard: {new_audio_path}")

                    # Verify the recording was saved
                    saved_recordings = current_card.get("audio_recordings", [])
                    print(f"Total recordings for this card: {len(saved_recordings)}")
                else:
                    print("No flashcard to save recording to")

        except Exception as e:
            print(f"Error stopping audio list recording: {e}")
            import traceback
            traceback.print_exc()

    def upload_video(self):
        """Upload video file từ máy tính và đưa vào trạng thái chờ (giống như ghi hình)"""
        try:
            # Mở dialog chọn file video
            filetypes = [
                ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm"),
                ("MP4 files", "*.mp4"),
                ("AVI files", "*.avi"),
                ("MOV files", "*.mov"),
                ("All files", "*.*")
            ]

            # Use default or last used directory, with fallback to home if directory doesn't exist
            initial_dir = self.last_video_dir
            if not os.path.exists(initial_dir):
                initial_dir = self.default_video_dir
            if not os.path.exists(initial_dir):
                initial_dir = os.path.expanduser("~")
            
            video_path = filedialog.askopenfilename(
                title="Chọn video để upload",
                filetypes=filetypes,
                initialdir=initial_dir
            )

            if not video_path:
                return  # User cancelled

            # Update last used directory when user selects a video
            self.last_video_dir = os.path.dirname(video_path)
            print(f"DEBUG: Updated last video directory to: {self.last_video_dir}")

            # Kiểm tra file có tồn tại không
            if not os.path.exists(video_path):
                messagebox.showerror("Lỗi", "File video không tồn tại")
                return

            # Đặt video vào trạng thái chờ (giống như sau khi ghi hình xong)
            self.temp_video_path = video_path

            # Cập nhật thông tin hiển thị trạng thái chờ
            video_name = os.path.basename(video_path)
            self.record_status.config(text=f"Video ready: {video_name}")
            self.video_info_label.config(text=f"Uploaded: {video_name}")

            # KHÔNG hiển thị video ngay lập tức - để video ở trạng thái chờ
            # Video chỉ được hiển thị khi đã tạo flashcard và xem lại

            print(f"Video uploaded và đang chờ: {video_name}")
            print("Video sẽ được gắn vào flashcard khi nhấn 'Add Flashcard'")

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể upload video: {str(e)}")
            print(f"Lỗi upload video: {e}")
            import traceback
            traceback.print_exc()

    def show_cheems_notification(self):
        """Hiển thị thông báo Cheemsmee khi nhấn vào biểu tượng"""
        try:
            # Thử import mô-đun show_cheems_notification với đường dẫn tuyệt đối
            script_dir = os.path.dirname(os.path.realpath(__file__))
            sys.path.append(script_dir)  # Thêm thư mục hiện tại vào sys.path
            from show_cheems_notification import show_notification
            show_notification(self.root)
        except ImportError as e:
            print(f"Không thể import module show_cheems_notification: {e}")
            # Nếu không import được, dùng phiên bản cũ
            # Tạo cửa sổ thông báo mới
            cheems_window = tk.Toplevel(self.root)
            cheems_window.title("BIẾN ƯỚC MƠ CỦA BẠN THÀNH SỰ THẬT CÙNG CHEEMSMEE")
            cheems_window.transient(self.root)  # Làm cho cửa sổ này phụ thuộc vào cửa sổ chính

            # Thiết lập kích thước và vị trí
            window_width = 550
            window_height = 250
            x = self.root.winfo_rootx() + (self.root.winfo_width() - window_width) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - window_height) // 2
            cheems_window.geometry(f"{window_width}x{window_height}+{x}+{y}")

            # Tạo frame chính
            main_frame = ttk.Frame(cheems_window, padding=20)
            main_frame.pack(fill=tk.BOTH, expand=True)

            try:
                # Tìm đường dẫn cho file hình ảnh Cheems pixel vàng
                script_dir = os.path.dirname(os.path.realpath(__file__))
                cheems_img_path = os.path.join(script_dir, 'images', 'cheemsmee.png')

                # Kiểm tra nếu file tồn tại
                if os.path.exists(cheems_img_path):
                    # Tải hình ảnh Cheems pixel vàng
                    cheems_img = Image.open(cheems_img_path)
                    cheems_img = cheems_img.resize((150, 150), Image.LANCZOS)  # Điều chỉnh kích thước

                    # Lưu trữ tham chiếu để tránh garbage collection
                    photo = ImageTk.PhotoImage(cheems_img)
                    # Gán biến ảnh vào đối tượng cửa sổ để tránh bị thu hồi bộ nhớ
                    cheems_window._photo_reference = photo

                    # Hiển thị hình ảnh
                    img_label = ttk.Label(main_frame, image=photo)
                    img_label.pack(pady=(0, 20))
                else:
                    # Nếu không có file hình, hiển thị biểu tượng emoji
                    emoji_label = ttk.Label(main_frame, text="🐕", font=("Arial", 72))
                    emoji_label.pack(pady=(0, 20))
            except Exception as e:
                print(f"Lỗi khi tải hình ảnh Cheemsmee: {e}")
                # Hiển thị biểu tượng emoji khi có lỗi
                emoji_label = ttk.Label(main_frame, text="🐕", font=("Arial", 72))
                emoji_label.pack(pady=(0, 20))

            # Tiêu đề
            title_label = ttk.Label(
                main_frame, 
                text="BIẾN ƯỚC MƠ CỦA BẠN THÀNH SỰ THẬT CÙNG CHEEMSMEE",
                font=("Arial", 12, "bold"),
                foreground="#FF5733",
                justify="center",
                wraplength=500
            )
            title_label.pack(pady=(0, 10))

            # Nội dung
            content_label = ttk.Label(
                main_frame,
                text="ĐÂY CHÍNH LÀ LÚC LUYỆN TẬP ĐỂ TRỞ THÀNH VUA SHADOWING, CHÚA TỂ KAIWA, KẺ HUỶ DIỆT ACCENT, THUỶ TỔ KI MÔ CHÍ Í Í!!",
                font=("Arial", 10,"bold"),
                wraplength=500,
                justify="center"
            )
            content_label.pack(pady=(0, 20))

            # Nút đóng
            close_btn = ttk.Button(main_frame, text="Tiếp tục luyện tập!", command=cheems_window.destroy)
            close_btn.pack(pady=(10, 0))

    # Đã di chuyển đoạn code này vào _stop_current_audio

    def _select_window_with_alttab(self):
        """
        Hiển thị Alt+Tab switcher và cho phép người dùng chọn cửa sổ để capture
        Trả về tuple (x, y, width, height) của cửa sổ được chọn hoặc None nếu không chọn được
        """
        try:
            # Hiển thị hướng dẫn cho người dùng
            instruction_msg = messagebox.askquestion(
                "Select Window", 
                "Chọn cửa sổ để ghi màn hình:\n\n" +
                "1. Click 'Yes' để mở Alt+Tab switcher\n" +
                "2. Sử dụng Alt+Tab để chọn cửa sổ mong muốn\n" +
                "3. Nhả phím để chọn cửa sổ\n\n" +
                "Click 'No' để quay lại chế độ fullscreen."
            )

            if instruction_msg == 'no':
                return None

            print("Mở Alt+Tab switcher để chọn cửa sổ")

            # Tạo hộp thoại thông báo trước khi mở Alt+Tab
            pre_info = messagebox.showinfo(
                "Chuẩn bị chọn cửa sổ",
                "Sau khi click OK, Alt+Tab sẽ được mở.\n\n" +
                "Bạn sẽ có 8 giây để:\n" +
                "1. Sử dụng Tab/mũi tên để chọn cửa sổ\n" +
                "2. Nhấn Enter để chọn cửa sổ mong muốn\n\n" +
                "Sẵn sàng? Click OK để bắt đầu!"
            )

            # Tạo cửa sổ hướng dẫn trước khi mở Alt+Tab
            info_window = tk.Toplevel()
            info_window.title("Chọn cửa sổ với Alt+Tab")
            info_window.geometry("400x180+50+50")
            info_window.attributes('-topmost', True)
            info_window.configure(bg='lightgreen')

            # Biến để theo dõi trạng thái Alt+Tab
            alt_tab_active = tk.BooleanVar(value=False)
            selected_window_info = {"window": None}

            info_label = tk.Label(
                info_window,
                text="Sẽ mở Alt+Tab switcher sau 3 giây!\nGiữ Alt và nhấn Tab để chọn cửa sổ.",
                font=("Arial", 11, "bold"),
                bg='lightgreen',
                wraplength=350,
                justify='center'
            )
            info_label.pack(pady=10)

            # Countdown để chuẩn bị
            countdown_var = tk.StringVar()
            countdown_var.set("3")

            countdown_label = tk.Label(
                info_window,
                textvariable=countdown_var,
                font=("Arial", 20, "bold"),
                bg='lightgreen',
                fg='red'
            )
            countdown_label.pack(pady=5)

            status_label = tk.Label(
                info_window,
                text="Chuẩn bị...",
                font=("Arial", 10),
                bg='lightgreen'
            )
            status_label.pack(pady=5)

            # Nút để người dùng có thể hủy
            cancel_btn = tk.Button(
                info_window,
                text="Hủy",
                command=lambda: [selected_window_info.update({"window": "cancelled"}), info_window.destroy()]
            )
            cancel_btn.pack(pady=5)

            def countdown_and_activate():
                countdown_time = 3

                def update_countdown():
                    nonlocal countdown_time
                    if countdown_time > 0:
                        countdown_var.set(str(countdown_time))
                        status_label.config(text="Chuẩn bị mở Alt+Tab...")
                        countdown_time -= 1
                        info_window.after(1000, update_countdown)
                    else:
                        # Bắt đầu quá trình Alt+Tab
                        activate_alt_tab()

                def activate_alt_tab():
                    try:
                        status_label.config(text="Alt+Tab đang ACTIVE! Chọn cửa sổ!")
                        countdown_var.set("ALT")
                        countdown_label.config(fg='blue')

                        # Nhấn và giữ Alt
                        print("Bắt đầu nhấn Alt...")
                        pyautogui.keyDown('alt')
                        time.sleep(0.1)

                        # Nhấn Tab để mở switcher
                        print("Nhấn Tab để mở switcher...")
                        pyautogui.press('tab')
                        time.sleep(0.3)

                        alt_tab_active.set(True)

                        # Đợi người dùng chọn với timeout 6 giây
                        monitor_alt_tab_selection()

                    except Exception as e:
                        print(f"Lỗi khi kích hoạt Alt+Tab: {e}")
                        selected_window_info["window"] = "error"
                        info_window.destroy()

                def monitor_alt_tab_selection():
                    selection_time = 6

                    def check_selection():
                        nonlocal selection_time

                        if selected_window_info["window"] is not None:
                            return  # Đã có kết quả

                        if selection_time > 0:
                            countdown_var.set(str(selection_time))
                            status_label.config(text="Nhấn Enter để chọn hoặc ESC để hủy")
                            selection_time -= 1
                            info_window.after(1000, check_selection)
                        else:
                            # Timeout - nhả Alt và đóng
                            print("Timeout - nhả Alt")
                            try:
                                pyautogui.keyUp('alt')
                            except:
                                pass
                            selected_window_info["window"] = "timeout"
                            info_window.destroy()

                    check_selection()

                update_countdown()

            # Bắt sự kiện phím để detect khi người dùng nhấn Enter hoặc ESC
            def on_key_event(event):
                if alt_tab_active.get():
                    if event.keysym == 'Return':  # Enter
                        print("Người dùng nhấn Enter - chọn cửa sổ")
                        try:
                            pyautogui.keyUp('alt')  # Nhả Alt để chọn
                        except:
                            pass
                        selected_window_info["window"] = "selected"
                        info_window.destroy()
                    elif event.keysym == 'Escape':  # ESC
                        print("Người dùng nhấn ESC - hủy")
                        try:
                            pyautogui.keyUp('alt')
                        except:
                            pass
                        selected_window_info["window"] = "cancelled"
                        info_window.destroy()

            # Bind keyboard events
            info_window.bind('<Key>', on_key_event)
            info_window.focus_set()

            # Bắt đầu countdown
            countdown_and_activate()

            # Chờ cửa sổ đóng
            try:
                info_window.wait_window()
            except:
                pass

            # Đảm bảo Alt được nhả trong mọi trường hợp
            try:
                pyautogui.keyUp('alt')
            except:
                pass

            # Kiểm tra kết quả
            if selected_window_info["window"] in ["cancelled", "timeout", "error", None]:
                print(f"Không chọn được cửa sổ: {selected_window_info['window']}")
                return None

            # Sau khi người dùng đã chọn, lấy thông tin cửa sổ hiện tại
            print("Đang phân tích cửa sổ được chọn...")

            # Phương pháp thay thế: Sử dụng screenshot để phát hiện cửa sổ active
            try:
                # Lấy screenshot để phân tích vùng active
                screenshot = safe_pyautogui_screenshot()
                screen_width, screen_height = screenshot.size

                # Chờ một chút để đảm bảo cửa sổ đã được focus
                time.sleep(0.5)

                # Lấy vị trí chuột hiện tại như reference point
                mouse_x, mouse_y = pyautogui.position()

                # Ước tính kích thước cửa sổ dựa trên các kích thước phổ biến
                # Tạo một danh sách các kích thước cửa sổ phổ biến để thử
                common_sizes = [
                    (1920, 1080), (1366, 768), (1280, 720), (1024, 768),
                    (1200, 800), (1000, 700), (800, 600), (1440, 900)
                ]

                # Chọn kích thước phù hợp nhất dựa trên kích thước màn hình
                selected_width = min(1200, int(screen_width * 0.85))
                selected_height = min(800, int(screen_height * 0.85))

                # Tính toán vị trí cửa sổ (căn giữa màn hình)
                x = max(0, (screen_width - selected_width) // 2)
                y = max(0, (screen_height - selected_height) // 2)

                # Đảm bảo cửa sổ không vượt quá biên màn hình
                if x + selected_width > screen_width:
                    x = screen_width - selected_width
                if y + selected_height > screen_height:
                    y = screen_height - selected_height

                print(f"Ước tính cửa sổ được chọn: {selected_width}x{selected_height} at ({x}, {y})")
                return (x, y, selected_width, selected_height)

            except Exception as e:
                print(f"Lỗi khi phân tích cửa sổ: {e}")
                # Fallback: Trả về kích thước trung bình
                screen_width, screen_height = pyautogui.size()
                width = min(1000, int(screen_width * 0.8))
                height = min(700, int(screen_height * 0.8))
                x = (screen_width - width) // 2
                y = (screen_height - height) // 2
                return (x, y, width, height)

        except Exception as e:
            print(f"Lỗi trong _select_window_with_alttab: {e}")
            import traceback
            traceback.print_exc()
            return None

    def create_floating_widget(self):
        """Tạo widget nổi với nút Start/Stop recording"""
        # Tạo cửa sổ floating widget
        self.floating_widget = tk.Toplevel(self.root)
        self.floating_widget.title("Recording Control")
        self.floating_widget.geometry("200x100")

        # Đặt widget luôn hiển thị trên cùng
        self.floating_widget.attributes('-topmost', True)

        # Đặt vị trí widget ở góc phải màn hình
        screen_width = self.floating_widget.winfo_screenwidth()
        screen_height = self.floating_widget.winfo_screenheight()
        x = screen_width - 220  # 200 width + 20 margin
        y = 50  # Margin từ trên xuống
        self.floating_widget.geometry(f"200x100+{x}+{y}")

        # Biến để lưu trạng thái kéo thả
        self._drag_data = {"x": 0, "y": 0}

        # Bind sự kiện để có thể di chuyển widget
        self.floating_widget.bind("<Button-1>", self._start_drag)
        self.floating_widget.bind("<B1-Motion>", self._do_drag)

        # Tạo frame chứa các nút
        control_frame = ttk.Frame(self.floating_widget, padding="10")
        control_frame.pack(fill=tk.BOTH, expand=True)

        # Bind drag events cho frame cũng
        control_frame.bind("<Button-1>", self._start_drag)
        control_frame.bind("<B1-Motion>", self._do_drag)

        # Nút Start Recording
        self.start_record_btn = ttk.Button(
            control_frame, 
            text="🔴 Start Record", 
            command=self.floating_start_recording
        )
        self.start_record_btn.pack(fill=tk.X, pady=(0, 3))

        # Nút Stop Recording
        self.stop_record_btn = ttk.Button(
            control_frame, 
            text="⏹️ Stop Record", 
            command=self.floating_stop_recording,
            state='disabled'
        )
        self.stop_record_btn.pack(fill=tk.X, pady=(0, 3))

        # Frame cho các nút điều khiển nhỏ
        small_buttons_frame = ttk.Frame(control_frame)
        small_buttons_frame.pack(fill=tk.X, pady=(3, 0))

        # Nút Hide widget
        hide_btn = ttk.Button(
            small_buttons_frame,
            text="Hide",
            command=self.toggle_floating_widget,
            width=8
        )
        hide_btn.pack(side=tk.LEFT, padx=(0, 2))

        # Nút Close widget
        close_btn = ttk.Button(
            small_buttons_frame,
            text="Close",
            command=self.close_floating_widget,
            width=8
        )
        close_btn.pack(side=tk.RIGHT)

    def _start_drag(self, event):
        """Bắt đầu kéo widget"""
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _do_drag(self, event):
        """Thực hiện kéo widget"""
        x = self.floating_widget.winfo_x() + event.x - self._drag_data["x"]
        y = self.floating_widget.winfo_y() + event.y - self._drag_data["y"]
        self.floating_widget.geometry(f"+{x}+{y}")

    def close_floating_widget(self):
        """Đóng floating widget"""
        if self.floating_widget:
            self.floating_widget.destroy()
            self.floating_widget = None

    def floating_start_recording(self):
        """Bắt đầu recording từ floating widget"""
        if not self.is_recording:
            # Cập nhật trạng thái nút
            self.start_record_btn.config(state='disabled')
            self.stop_record_btn.config(state='normal')

            # Gọi phương thức recording có sẵn
            self.start_recording()

            print("Đã bắt đầu recording từ floating widget")

    def floating_stop_recording(self):
        """Dừng recording từ floating widget"""
        if self.is_recording:
            # Dừng recording
            self.stop_recording()
            self.is_recording = False
            self.start_record_btn.config(state='normal')
            self.stop_record_btn.config(state='disabled')

            print("Đã dừng recording từ floating widget")

    def toggle_floating_widget(self):
        """Ẩn/hiện floating widget"""
        if self.floating_widget.winfo_viewable():
            self.floating_widget.withdraw()  # Ẩn widget
        else:
            self.floating_widget.deiconify()  # Hiện widget

    def show_floating_widget(self):
        """Hiển thị floating widget"""
        if self.floating_widget and self.floating_widget.winfo_exists():
            self.floating_widget.deiconify()
            self.floating_widget.lift()  # Đưa lên trên cùng
        else:
            # Tạo lại widget nếu đã bị đóng
            self.create_floating_widget()

    def load_kanji_banks(self):
        """Tải dữ liệu từ kanji bank files"""
        kanji_data = {}
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Tải kanji_bank_1.json
        try:
            bank1_path = os.path.join(script_dir, 'kanji_bank_1.json')
            if os.path.exists(bank1_path):
                with open(bank1_path, 'r', encoding='utf-8') as f:
                    bank1_data = json.load(f)
                    for entry in bank1_data:
                        if len(entry) >= 6:  # Đảm bảo entry có đủ thông tin
                            kanji = entry[0]
                            han_viet = entry[1]
                            meanings = entry[4] if isinstance(entry[4], list) else []
                            detail_info = entry[5] if isinstance(entry[5], dict) else {}

                            kanji_data[kanji] = {
                                'han_viet': han_viet,
                                'meanings': meanings,
                                'strokes': detail_info.get('Strokes', ''),
                                'radical': detail_info.get('Radical', ''),
                                'pen_strokes': detail_info.get('PenStrokes', ''),
                                'shape': detail_info.get('Shape', ''),
                                'unicode': detail_info.get('Unicode', '')
                            }
                print(f"Đã tải {len(bank1_data)} kanji từ kanji_bank_1.json")
        except Exception as e:
            print(f"Lỗi khi tải kanji_bank_1.json: {e}")

        # Tải kanji_bank_2.json
        try:
            bank2_path = os.path.join(script_dir, 'kanji_bank_2.json')
            if os.path.exists(bank2_path):
                with open(bank2_path, 'r', encoding='utf-8') as f:
                    bank2_data = json.load(f)
                    for entry in bank2_data:
                        if len(entry) >= 6:  # Đảm bảo entry có đủ thông tin
                            kanji = entry[0]
                            han_viet = entry[1]
                            meanings = entry[4] if isinstance(entry[4], list) else []
                            detail_info = entry[5] if isinstance(entry[5], dict) else {}

                            kanji_data[kanji] = {
                                'han_viet': han_viet,
                                'meanings': meanings,
                                'strokes': detail_info.get('Strokes', ''),
                                'radical': detail_info.get('Radical', ''),
                                'pen_strokes': detail_info.get('PenStrokes', ''),
                                'shape': detail_info.get('Shape', ''),
                                'unicode': detail_info.get('Unicode', '')
                            }
                print(f"Đã tải {len(bank2_data)} kanji từ kanji_bank_2.json")
        except Exception as e:
            print(f"Lỗi khi tải kanji_bank_2.json: {e}")

        return kanji_data

    def extract_kanji_from_text(self, text):
        """Trích xuất tất cả kanji từ văn bản"""
        import re
        # Pattern để tìm kanji (Unicode range cho kanji)
        kanji_pattern = r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]'
        kanji_list = re.findall(kanji_pattern, text)
        # Loại bỏ trùng lặp và giữ thứ tự xuất hiện
        unique_kanji = []
        seen = set()
        for k in kanji_list:
            if k not in seen:
                unique_kanji.append(k)
                seen.add(k)
        return unique_kanji

    def analyze_kanji(self):
        """Phân tích kanji trong original text của flashcard hiện tại"""
        if not self.flashcards:
            messagebox.showinfo("Thông báo", "Không có flashcard nào để phân tích!")
            return

        current_card = self.flashcards[self.current_index]
        original_text = current_card.get('originalText', '')

        if not original_text:
            messagebox.showinfo("Thông báo", "Flashcard hiện tại không có original text!")
            return

        # Trích xuất kanji từ text
        kanji_list = self.extract_kanji_from_text(original_text)

        if not kanji_list:
            messagebox.showinfo("Thông báo", "Không tìm thấy kanji nào trong original text!")
            return

        # Tải dữ liệu kanji banks
        kanji_data = self.load_kanji_banks()

        # Tạo cửa sổ hiển thị kết quả
        self.show_kanji_analysis_window(original_text, kanji_list, kanji_data)

    def show_kanji_analysis_window(self, original_text, kanji_list, kanji_data):
        """Hiển thị cửa sổ phân tích kanji"""
        # Get theme colors
        colors = self.theme_colors[self.current_theme]

        # Tạo cửa sổ mới
        analysis_window = tk.Toplevel(self.root)
        analysis_window.title("🔍 Phân Tích Kanji - FlashCard Master")
        analysis_window.geometry("900x700")
        analysis_window.resizable(True, True)
        analysis_window.configure(bg=colors["kanji_window_bg"])

        # Frame chính với scrollbar
        main_frame = ttk.Frame(analysis_window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tiêu đề
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 15))

        ttk.Label(title_frame, text="🔍 Phân Tích Kanji", font=("Arial", 18, "bold"), 
                 foreground=colors["kanji_title_fg"]).pack()

        # Frame hiển thị original text với background khác biệt
        text_display_frame = ttk.LabelFrame(title_frame, text="Văn bản gốc", padding="10",
                                           style="Lookup.TLabelframe")
        text_display_frame.pack(fill=tk.X, pady=(10, 5))

        text_display = tk.Text(text_display_frame, height=3, wrap=tk.WORD, font=("Arial", 12), 
                              bg=colors["kanji_text_bg"], relief="flat")
        text_display.pack(fill=tk.X)
        text_display.insert(tk.END, original_text)
        text_display.config(state=tk.DISABLED)

        # Thống kê
        stats_label = ttk.Label(title_frame, text=f"📊 Tìm thấy {len(kanji_list)} kanji • {len(kanji_data)} kanji trong database", 
                               font=("Arial", 11), foreground=colors["kanji_stats_fg"])
        stats_label.pack(pady=(5, 0))

        # Tạo canvas và scrollbar
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Hiển thị thông tin từng kanji
        for i, kanji in enumerate(kanji_list, 1):
            # Frame cho mỗi kanji với style lookup (viền nổi)
            kanji_frame = ttk.LabelFrame(scrollable_frame, text=f"{i}. {kanji}", padding="15",
                                       style="Lookup.TLabelframe")
            kanji_frame.pack(fill=tk.X, pady=8)

            if kanji in kanji_data:
                data = kanji_data[kanji]

                # Tạo layout 2 cột
                content_frame = ttk.Frame(kanji_frame)
                content_frame.pack(fill=tk.BOTH, expand=True)

                # Cột trái - thông tin cơ bản (thu hẹp lại)
                left_frame = ttk.Frame(content_frame)
                left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

                # Kanji lớn và âm Hán Việt
                ttk.Label(left_frame, text=kanji, font=("Arial", 36, "bold"), 
                         foreground=colors["kanji_main_fg"]).pack(anchor=tk.W)
                ttk.Label(left_frame, text=f"🔊 {data['han_viet']}", 
                         font=("Arial", 14, "bold"), foreground=colors["kanji_blue_fg"]).pack(anchor=tk.W, pady=(5, 10))

                # Nghĩa (với chiều rộng cố định)
                if data['meanings']:
                    ttk.Label(left_frame, text="📝 Nghĩa:", font=("Arial", 11, "bold")).pack(anchor=tk.W)
                    meanings_text = tk.Text(left_frame, height=2, width=35, wrap=tk.WORD, font=("Arial", 10),
                                          bg=colors["kanji_meanings_bg"], relief="flat", bd=1)
                    meanings_text.pack(anchor=tk.W, pady=(2, 10))

                    for meaning in data['meanings'][:2]:  # Chỉ hiển thị 2 nghĩa đầu
                        meanings_text.insert(tk.END, f"• {meaning}\n")
                    meanings_text.config(state=tk.DISABLED)

                # Cột phải - thông tin chi tiết (mở rộng hơn)
                right_frame = ttk.Frame(content_frame)
                right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

                # Thông tin chi tiết trong bảng với style lookup
                details_frame = ttk.LabelFrame(right_frame, text="Chi tiết", padding="10",
                                             style="Lookup.TLabelframe")
                details_frame.pack(fill=tk.BOTH)

                detail_info = [
                    ("🖋️ Số nét:", data['strokes']),
                    ("🏗️ Bộ thủ:", data['radical']),
                    ("🔣 Unicode:", data['unicode'])
                ]

                for label, value in detail_info:
                    if value:
                        row_frame = ttk.Frame(details_frame)
                        row_frame.pack(fill=tk.X, pady=2)
                        ttk.Label(row_frame, text=label, font=("Arial", 9, "bold")).pack(side=tk.LEFT)
                        ttk.Label(row_frame, text=value, font=("Arial", 9)).pack(side=tk.LEFT, padx=(5, 0))

                # Thứ tự nét (nếu có) với style lookup
                if data['pen_strokes']:
                    stroke_frame = ttk.LabelFrame(details_frame, text="Thứ tự nét", padding="5",
                                                style="Lookup.TLabelframe")
                    stroke_frame.pack(fill=tk.X, pady=(10, 0))
                    stroke_label = ttk.Label(stroke_frame, text=data['pen_strokes'], 
                                           font=("Courier", 10), wraplength=200)
                    stroke_label.pack()

            else:
                # Kanji không có trong database
                error_frame = ttk.Frame(kanji_frame)
                error_frame.pack(fill=tk.X)
                ttk.Label(error_frame, text=kanji, font=("Arial", 24, "bold")).pack(side=tk.LEFT)
                ttk.Label(error_frame, text="❌ Không tìm thấy trong database", 
                         foreground=colors["kanji_error_fg"], font=("Arial", 12)).pack(side=tk.LEFT, padx=(20, 0))

        # Pack canvas và scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Nút điều khiển
        button_frame = ttk.Frame(analysis_window)
        button_frame.pack(fill=tk.X, pady=10)

        # Nút export
        ttk.Button(button_frame, text="📄 Export Text", 
                  command=lambda: self.export_kanji_analysis(original_text, kanji_list, kanji_data)).pack(side=tk.LEFT, padx=5)

        # Nút đóng
        ttk.Button(button_frame, text="❌ Đóng", command=analysis_window.destroy).pack(side=tk.RIGHT, padx=5)

        # Bind mouse wheel cho scrolling (improved)
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        # Bind mouse wheel to multiple elements to ensure it works everywhere
        def bind_mousewheel(widget):
            widget.bind("<MouseWheel>", _on_mousewheel)
            widget.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))  # Linux
            widget.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))   # Linux

        # Bind to canvas and main window
        bind_mousewheel(canvas)
        bind_mousewheel(analysis_window)
        bind_mousewheel(scrollable_frame)

        # Also bind to child widgets when mouse enters them
        def bind_to_children(widget):
            bind_mousewheel(widget)
            for child in widget.winfo_children():
                try:
                    bind_to_children(child)
                except:
                    pass

        # Focus canvas when mouse enters to ensure scrolling works
        def on_canvas_enter(event):
            canvas.focus_set()
        canvas.bind("<Enter>", on_canvas_enter)

        # Bind to all child widgets
        bind_to_children(scrollable_frame)

    def export_kanji_analysis(self, original_text, kanji_list, kanji_data):
        """Export kết quả phân tích kanji ra file text"""
        try:
            from tkinter import filedialog

            # Chọn nơi lưu file
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                title="Lưu kết quả phân tích kanji"
            )

            if not file_path:
                return

            # Tạo nội dung export
            content = f"🔍 PHÂN TÍCH KANJI - FLASHCARD MASTER\n"
            content += f"={'=' * 60}\n"
            content += f"Thời gian: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            content += f"VĂN BẢN GỐC:\n{original_text}\n\n"
            content += f"THỐNG KÊ:\n"
            content += f"• Tìm thấy: {len(kanji_list)} kanji\n"
            content += f"• Database: {len(kanji_data)} kanji\n"
            content += f"• Kanji list: {' '.join(kanji_list)}\n\n"
            content += f"CHI TIẾT TỪNG KANJI:\n"
            content += f"{'-' * 60}\n\n"

            for i, kanji in enumerate(kanji_list, 1):
                content += f"{i}. KANJI: {kanji}\n"

                if kanji in kanji_data:
                    data = kanji_data[kanji]
                    content += f"   Âm Hán Việt: {data['han_viet']}\n"

                    if data['meanings']:
                        content += f"   Nghĩa:\n"
                        for meaning in data['meanings'][:5]:  # Lấy 5 nghĩa đầu
                            content += f"     • {meaning}\n"

                    content += f"   Số nét: {data['strokes']}\n"
                    content += f"   Bộ thủ: {data['radical']}\n"
                    content += f"   Unicode: {data['unicode']}\n"

                    if data['shape']:
                        content += f"   Cấu trúc: {data['shape']}\n"

                    if data['pen_strokes']:
                        content += f"   Thứ tự nét: {data['pen_strokes']}\n"
                else:
                    content += f"   ❌ Không tìm thấy trong database\n"

                content += f"\n{'-' * 40}\n\n"

            # Ghi file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            messagebox.showinfo("Thành công", f"Đã export kết quả phân tích ra:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể export file: {e}")

    def load_jmdict_data(self):
        """Load JMdict data từ term banks - chỉ load khi cần thiết"""
        if hasattr(self, '_jmdict_data') and self._jmdict_data:
            return self._jmdict_data

        try:
            # Show loading message
            loading_window = tk.Toplevel(self.root)
            loading_window.title("Loading Dictionary...")
            loading_window.geometry("300x100")
            loading_window.transient(self.root)
            loading_window.grab_set()

            # Center the loading window
            loading_window.update_idletasks()
            x = (loading_window.winfo_screenwidth() // 2) - (300 // 2)
            y = (loading_window.winfo_screenheight() // 2) - (100 // 2)
            loading_window.geometry(f"300x100+{x}+{y}")

            loading_label = ttk.Label(loading_window, text="Loading JMdict dictionary...\nPlease wait...")
            loading_label.pack(expand=True)

            progress = ttk.Progressbar(loading_window, mode='indeterminate')
            progress.pack(fill=tk.X, padx=20, pady=10)
            progress.start()

            loading_window.update()

            self._jmdict_data = []
            jmdict_folder = "JMdict_english_with_examples"

            # Check if folder exists
            if not os.path.exists(jmdict_folder):
                loading_window.destroy()
                messagebox.showerror("Error", f"JMdict folder not found: {jmdict_folder}")
                return []

            # Load tất cả term banks có sẵn
            term_bank_files = []
            for i in range(1, 53):  # Check for up to 52 term banks
                filename = f"term_bank_{i}.json"
                filepath = os.path.join(jmdict_folder, filename)
                if os.path.exists(filepath):
                    term_bank_files.append(filepath)

            if not term_bank_files:
                loading_window.destroy()
                messagebox.showerror("Error", "No term bank files found in JMdict folder")
                return []

            # Load data từ các files
            for filepath in term_bank_files:
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self._jmdict_data.extend(data)
                        loading_window.update()  # Update UI during loading
                except Exception as e:
                    print(f"Error loading {filepath}: {e}")
                    continue

            loading_window.destroy()

            if self._jmdict_data:
                messagebox.showinfo("Success", f"Loaded {len(self._jmdict_data):,} dictionary entries from {len(term_bank_files)} term banks")
            else:
                messagebox.showerror("Error", "No dictionary data could be loaded")

            return self._jmdict_data

        except Exception as e:
            if 'loading_window' in locals():
                loading_window.destroy()
            messagebox.showerror("Error", f"Failed to load JMdict data: {e}")
            return []

    def parse_jmdict_definition(self, definition):
        """Enhanced parser using new comprehensive pattern detection system"""
        try:
            # Use the new enhanced parser
            result = self.enhanced_parser.parse_definition(definition)
            return result if result else ["[No content found]"]
        except Exception as e:
            # Fallback to legacy parsing if enhanced parser fails
            print(f"Enhanced parser failed: {e}, falling back to legacy parsing")
            return self._legacy_parse_jmdict_definition(definition)

    def _legacy_parse_jmdict_definition(self, definition):
        """Legacy parser kept as fallback"""
        if isinstance(definition, str):
            return [definition]

        if not isinstance(definition, dict) or 'content' not in definition:
            return ["[Unknown format]"]

        content = definition['content']

        # Handle both list and dict formats
        if isinstance(content, list):
            # Format 1: Existing working format
            return self.parse_content_list(content)
        elif isinstance(content, dict):
            # Format 2: Problematic format - NEW FIX
            return self.parse_content_dict(content)
        else:
            return ["[Complex format]"]

    def parse_content_list(self, content_list):
        """Parse format 1: content is list (existing working format)"""
        results = []

        for item in content_list:
            if not isinstance(item, dict):
                continue

            data_type = item.get('data', {}).get('content', 'unknown')

            if data_type == 'glossary':
                # Extract meanings
                meanings = []
                item_content = item.get('content', {})

                if isinstance(item_content, dict):
                    meaning = item_content.get('content', '')
                    if meaning:
                        meanings.append(meaning)
                elif isinstance(item_content, list):
                    for meaning_item in item_content:
                        if isinstance(meaning_item, dict):
                            meaning = meaning_item.get('content', '')
                            if meaning:
                                meanings.append(meaning)

                if meanings:
                    results.append(f"💡 {', '.join(meanings)}")

            elif data_type == 'examples':
                # Extract examples
                item_content = item.get('content', [])
                if isinstance(item_content, list):
                    japanese_example = None
                    english_example = None

                    for example in item_content:
                        if isinstance(example, dict):
                            content_text = example.get('content', '')
                            style = example.get('style', {})
                            list_style = style.get('listStyleType', '')

                            if "'🇯🇵 '" in list_style:
                                japanese_example = content_text
                            elif "'🇬🇧 '" in list_style:
                                english_example = content_text

                    if japanese_example or english_example:
                        example_text = "📝 "
                        if japanese_example:
                            example_text += f"🇯🇵 {japanese_example}"
                        if english_example:
                            if japanese_example:
                                example_text += f"\n     🇬🇧 {english_example}"
                            else:
                                example_text += f"🇬🇧 {english_example}"
                        results.append(example_text)

        return results if results else ["[No content parsed]"]

    def parse_content_dict(self, content_dict):
        """Parse format 2: content is dict (previously problematic format - NEW FIX)"""
        results = []

        # Check if this is a glossary entry
        if content_dict.get('data', {}).get('content') == 'glossary':
            inner_content = content_dict.get('content', [])

            if isinstance(inner_content, list):
                # Case: content['content'] is list - extract meanings
                meanings = []
                for item in inner_content:
                    if isinstance(item, dict):
                        meaning = item.get('content', '')
                        if meaning:
                            meanings.append(meaning)

                if meanings:
                    results.append(f"💡 {', '.join(meanings)}")

            elif isinstance(inner_content, dict):
                # Case: content['content'] is dict - extract single meaning
                meaning = inner_content.get('content', '')
                if meaning:
                    results.append(f"💡 {meaning}")

        # Check for examples in dict format
        elif content_dict.get('data', {}).get('content') == 'examples':
            inner_content = content_dict.get('content', [])
            if isinstance(inner_content, list):
                japanese_example = None
                english_example = None

                for example in inner_content:
                    if isinstance(example, dict):
                        content_text = example.get('content', '')
                        style = example.get('style', {})
                        list_style = style.get('listStyleType', '')

                        if "'🇯🇵 '" in list_style:
                            japanese_example = content_text
                        elif "'🇬🇧 '" in list_style:
                            english_example = content_text

                if japanese_example or english_example:
                    example_text = "📝 "
                    if japanese_example:
                        example_text += f"🇯🇵 {japanese_example}"
                    if english_example:
                        if japanese_example:
                            example_text += f"\n     🇬🇧 {english_example}"
                        else:
                            example_text += f"🇬🇧 {english_example}"
                    results.append(example_text)

        return results if results else ["[No content parsed from dict format]"]

    def is_japanese_char(self, char):
        """Kiểm tra ký tự có phải tiếng Nhật không"""
        import unicodedata
        # Hiragana, Katakana, Kanji ranges
        return (
            '\u3040' <= char <= '\u309F' or  # Hiragana
            '\u30A0' <= char <= '\u30FF' or  # Katakana
            '\u4E00' <= char <= '\u9FAF' or  # CJK Unified Ideographs
            '\u3400' <= char <= '\u4DBF'     # CJK Extension A
        )

    def create_word_dictionary(self):
        """Tạo từ điển từ JMdict data để sử dụng cho tokenization"""
        if not hasattr(self, '_jmdict_data') or not self._jmdict_data:
            return {}

        word_dict = {}
        for entry in self._jmdict_data:
            if len(entry) < 6:
                continue

            kanji = entry[0]
            kana = entry[1]
            pos = entry[2]
            score = entry[4]
            definitions = entry[5]

            # Thêm cả kanji và kana vào từ điển
            if kanji and kanji.strip():
                word_dict[kanji] = {
                    'kanji': kanji,
                    'kana': kana,
                    'pos': pos,
                    'score': score,
                    'definitions': definitions,
                    'length': len(kanji)
                }

            if kana and kana.strip() and kana != kanji:
                word_dict[kana] = {
                    'kanji': kanji,
                    'kana': kana,
                    'pos': pos,
                    'score': score,
                    'definitions': definitions,
                    'length': len(kana)
                }

        return word_dict

    def japanese_tokenize(self, text):
        """Tokenize Japanese text using longest-match algorithm"""
        if not text:
            return []

        # Tạo từ điển nếu chưa có
        if not hasattr(self, '_word_dict'):
            print("Creating word dictionary for tokenization...")
            self._word_dict = self.create_word_dictionary()
            print(f"Created dictionary with {len(self._word_dict)} entries")

        tokens = []
        i = 0

        while i < len(text):
            # Skip non-Japanese characters
            if not self.is_japanese_char(text[i]):
                i += 1
                continue

            # Find longest matching word (maximum 10 characters)
            best_match = None
            best_length = 0

            for length in range(min(10, len(text) - i), 0, -1):
                candidate = text[i:i + length]
                if candidate in self._word_dict:
                    if length > best_length:
                        best_match = self._word_dict[candidate]
                        best_length = length
                        break  # Longest match found

            if best_match:
                tokens.append({
                    'text': text[i:i + best_length],
                    'start': i,
                    'end': i + best_length,
                    'entry': best_match
                })
                i += best_length
            else:
                # Single character if no match found
                if self.is_japanese_char(text[i]):
                    tokens.append({
                        'text': text[i],
                        'start': i,
                        'end': i + 1,
                        'entry': None
                    })
                i += 1

        return tokens

    def extract_ngrams(self, text, min_length=1, max_length=5):
        """Extract n-grams from Japanese text"""
        ngrams = []

        # Clean text - remove punctuation but keep Japanese chars
        import re
        clean_text = re.sub(r'[^\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', '', text)

        for i in range(len(clean_text)):
            for length in range(min_length, min(max_length + 1, len(clean_text) - i + 1)):
                ngram = clean_text[i:i + length]
                if all(self.is_japanese_char(c) for c in ngram):
                    ngrams.append({
                        'text': ngram,
                        'start': i,
                        'end': i + length,
                        'length': length
                    })

        return ngrams

    def search_jmdict(self, text, max_results=200):
        """Enhanced search using advanced search engine + comprehensive text segmentation"""
        print(f"🔍 COMPREHENSIVE search for: '{text}' (max: {max_results})")

        # Strategy 1: Use advanced search engine
        advanced_results = []
        if not self._search_engine_loaded:
            print("🔄 Loading advanced search engine...")
            if self.advanced_search.load_dictionary_data():
                self._search_engine_loaded = True
                print("✅ Advanced search engine loaded successfully")

        if self._search_engine_loaded:
            search_results = self.advanced_search.comprehensive_search(text, max_results // 2)
            if 'error' not in search_results:
                advanced_results = self.advanced_search.format_results_for_display(search_results)
                # Parse definitions for advanced results
                for result in advanced_results:
                    parsed_defs = []
                    if isinstance(result.get('definitions'), list):
                        for definition in result['definitions']:
                            parsed_defs.extend(self.parse_jmdict_definition(definition))
                    result['definitions'] = parsed_defs

        # Strategy 2: Multi-strategy segmentation search
        segmentation_results = self._comprehensive_segmentation_search(text, max_results // 2)

        # Strategy 3: Character-level search for remaining space
        remaining_slots = max_results - len(advanced_results) - len(segmentation_results)
        character_results = self._character_level_search(text, remaining_slots)

        # Combine all results and remove duplicates
        all_results = []
        seen_entries = set()

        # Priority 1: Advanced search results
        for result in advanced_results:
            key = f"{result.get('kanji', '')}_{result.get('kana', '')}"
            if key not in seen_entries:
                seen_entries.add(key)
                all_results.append(result)

        # Priority 2: Segmentation results  
        for result in segmentation_results:
            key = f"{result.get('kanji', '')}_{result.get('kana', '')}"
            if key not in seen_entries:
                seen_entries.add(key)
                all_results.append(result)

        # Priority 3: Character results
        for result in character_results:
            key = f"{result.get('kanji', '')}_{result.get('kana', '')}"
            if key not in seen_entries:
                seen_entries.add(key)
                all_results.append(result)

        print(f"📊 TOTAL FOUND {len(all_results)} unique results:")
        print(f"   Advanced search: {len(advanced_results)}")
        print(f"   Segmentation: {len(segmentation_results)}")
        print(f"   Character-level: {len(character_results)}")

        return all_results

    def _comprehensive_segmentation_search(self, text, max_results):
        """Multi-strategy segmentation để tìm tất cả từ/cụm từ trong text"""
        if not hasattr(self, '_jmdict_data') or not self._jmdict_data:
            return []

        results = []
        seen_entries = set()

        # Generate comprehensive segments
        segments = self._generate_all_possible_segments(text)

        print(f"🧩 Generated {len(segments)} potential segments")

        # Search each segment in dictionary
        for segment in segments[:50]:  # Limit segments to prevent slowdown
            segment_text = segment['text']

            # Try exact match first
            matches = self._find_exact_dictionary_matches(segment_text)

            for match in matches:
                key = f"{match['kanji']}_{match['kana']}"
                if key not in seen_entries and len(results) < max_results:
                    seen_entries.add(key)

                    # Parse definitions
                    parsed_defs = []
                    if isinstance(match.get('definitions'), list):
                        for definition in match['definitions']:
                            parsed_defs.extend(self.parse_jmdict_definition(definition))

                    results.append({
                        'kanji': match['kanji'],
                        'kana': match['kana'],
                        'pos': match.get('pos', ''),
                        'score': match.get('score', 0) + segment.get('priority', 0),
                        'definitions': parsed_defs,
                        'match_type': f"Segment match ({segment_text})",
                        'original_score': match.get('score', 0)
                    })

        return results

    def _character_level_search(self, text, max_results):
        """Tìm từ dựa trên từng character riêng lẻ"""
        if max_results <= 0:
            return []

        results = []
        seen_entries = set()

        import re
        # Extract unique kanji characters
        kanji_chars = list(set(re.findall(r'[\u4e00-\u9faf]', text)))

        print(f"🔤 Searching {len(kanji_chars)} unique kanji characters")

        for char in kanji_chars[:10]:  # Limit to prevent too many results
            matches = self._find_character_based_matches(char)

            for match in matches[:max_results // len(kanji_chars) if kanji_chars else max_results]:
                key = f"{match['kanji']}_{match['kana']}"
                if key not in seen_entries and len(results) < max_results:
                    seen_entries.add(key)

                    # Parse definitions
                    parsed_defs = []
                    if isinstance(match.get('definitions'), list):
                        for definition in match['definitions']:
                            parsed_defs.extend(self.parse_jmdict_definition(definition))

                    results.append({
                        'kanji': match['kanji'],
                        'kana': match['kana'],
                        'pos': match.get('pos', ''),
                        'score': match.get('score', 0),
                        'definitions': parsed_defs,
                        'match_type': f"Character match ({char})",
                        'original_score': match.get('score', 0)
                    })

        return results

    def _generate_all_possible_segments(self, text):
        """Generate all possible meaningful segments from text"""
        segments = []

        # Clean text
        import re
        clean_text = re.sub(r'[^\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', '', text)

        # Strategy 1: All possible substrings
        for length in range(min(8, len(clean_text)), 0, -1):
            for i in range(len(clean_text) - length + 1):
                segment = clean_text[i:i + length]
                priority = 100 - i + length * 10  # Earlier and longer = higher priority
                segments.append({'text': segment, 'start': i, 'priority': priority})

        # Remove duplicates and sort by priority
        seen = {}
        for seg in segments:
            key = seg['text']
            if key not in seen or seen[key]['priority'] < seg['priority']:
                seen[key] = seg

        unique_segments = list(seen.values())
        unique_segments.sort(key=lambda x: -x['priority'])

        return unique_segments

    def _find_exact_dictionary_matches(self, segment_text):
        """Tìm exact matches trong dictionary"""
        matches = []

        # Try word dictionary first
        word_dict = getattr(self, '_word_dict', {})
        if segment_text in word_dict:
            matches.append(word_dict[segment_text])

        # Try JMdict data
        for entry in self._jmdict_data[:5000]:  # Limit search
            if len(entry) < 6:
                continue

            kanji = entry[0]
            kana = entry[1]

            if kanji == segment_text or kana == segment_text:
                matches.append({
                    'kanji': kanji,
                    'kana': kana,
                    'pos': entry[2] if len(entry) > 2 else '',
                    'score': entry[4] if len(entry) > 4 else 0,
                    'definitions': entry[5] if len(entry) > 5 else []
                })

        return matches

    def _find_character_based_matches(self, char):
        """Tìm words chứa character cụ thể"""
        matches = []

        for entry in self._jmdict_data[:2000]:  # Limit for performance
            if len(entry) < 6:
                continue

            kanji = entry[0]
            kana = entry[1]

            if char in kanji:
                matches.append({
                    'kanji': kanji,
                    'kana': kana,
                    'pos': entry[2] if len(entry) > 2 else '',
                    'score': entry[4] if len(entry) > 4 else 0,
                    'definitions': entry[5] if len(entry) > 5 else []
                })

                if len(matches) >= 20:  # Limit per character
                    break

        return matches

    def _fallback_search(self, text, max_results=15):
        """Fallback to old search method if advanced engine fails"""
        if not hasattr(self, '_jmdict_data') or not self._jmdict_data:
            return []

        print(f"🔄 Fallback search for: '{text}'")

        # Old tokenization method
        tokens = self.japanese_tokenize(text)
        ngrams = self.extract_ngrams(text, min_length=2, max_length=5)

        results = []
        seen_entries = set()

        # Priority 1: Exact tokenized words
        for token in tokens:
            if token['entry'] and len(results) < max_results:
                entry = token['entry']
                key = f"{entry['kanji']}_{entry['kana']}"

                if key not in seen_entries:
                    seen_entries.add(key)

                    # Parse definitions - Show all definitions (removed [:2] limit)
                    parsed_defs = []
                    if isinstance(entry['definitions'], list):
                        for definition in entry['definitions']:
                            parsed_defs.extend(self.parse_jmdict_definition(definition))

                    # Calculate priority score
                    priority_score = entry['score'] + 1000  # Exact match bonus
                    priority_score += len(token['text']) * 50  # Length bonus
                    priority_score += (100 - token['start'])  # Position bonus (earlier = higher)

                    results.append({
                        'kanji': entry['kanji'],
                        'kana': entry['kana'],
                        'pos': entry['pos'],
                        'score': priority_score,
                        'definitions': parsed_defs,
                        'match_type': f"Exact token match ({token['text']})",
                        'original_score': entry['score']
                    })

        # Priority 2: N-gram matches
        word_dict = getattr(self, '_word_dict', {})
        for ngram in ngrams:
            if len(results) >= max_results:
                break

            ngram_text = ngram['text']
            if ngram_text in word_dict:
                entry = word_dict[ngram_text]
                key = f"{entry['kanji']}_{entry['kana']}"

                if key not in seen_entries:
                    seen_entries.add(key)

                    # Parse definitions - Show all definitions (removed [:2] limit)
                    parsed_defs = []
                    if isinstance(entry['definitions'], list):
                        for definition in entry['definitions']:
                            parsed_defs.extend(self.parse_jmdict_definition(definition))

                    # Calculate priority score
                    priority_score = entry['score'] + 500  # N-gram match bonus
                    priority_score += len(ngram_text) * 30  # Length bonus
                    priority_score += (50 - ngram['start'])  # Position bonus

                    results.append({
                        'kanji': entry['kanji'],
                        'kana': entry['kana'],
                        'pos': entry['pos'],
                        'score': priority_score,
                        'definitions': parsed_defs,
                        'match_type': f"N-gram match ({ngram_text})",
                        'original_score': entry['score']
                    })

        # Priority 3: Partial character matches (limited to avoid irrelevant results)
        if len(results) < max_results // 2:  # Only if we don't have enough good matches
            import re
            clean_text = re.sub(r'[^\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', '', text)

            for entry in self._jmdict_data[:1000]:  # Limit search scope
                if len(results) >= max_results:
                    break

                if len(entry) < 6:
                    continue

                kanji = entry[0]
                kana = entry[1]
                key = f"{kanji}_{kana}"

                if key in seen_entries:
                    continue

                # Only match if significant overlap
                if kanji and len(kanji) >= 2:
                    overlap = sum(1 for c in kanji if c in clean_text)
                    overlap_ratio = overlap / len(kanji)

                    if overlap_ratio >= 0.5:  # At least 50% character overlap
                        seen_entries.add(key)

                        # Parse definitions
                        parsed_defs = []
                        if isinstance(entry[5], list):
                            for definition in entry[5][:1]:
                                parsed_defs.extend(self.parse_jmdict_definition(definition))

                        results.append({
                            'kanji': kanji,
                            'kana': kana,
                            'pos': entry[2] if len(entry) > 2 else '',
                            'score': entry[4] + 100 if len(entry) > 4 else 100,
                            'definitions': parsed_defs,
                            'match_type': f"Partial character match ({overlap_ratio:.1%})",
                            'original_score': entry[4] if len(entry) > 4 else 0
                        })

        return results

    def lookup_dictionary(self):
        """Tra cứu từ điển JMdict cho flashcard hiện tại"""
        try:
            # Lấy original text từ flashcard hiện tại
            if not self.flashcards or self.current_index < 0:
                messagebox.showwarning("Warning", "No flashcard selected for dictionary lookup")
                return

            current_card = self.flashcards[self.current_index]
            original_text = current_card.get('originalText', '')

            if not original_text.strip():
                messagebox.showwarning("Warning", "No text found in current flashcard to lookup")
                return

            # Create and show progress window
            progress_window = self._create_progress_window("JMdict Dictionary Lookup", "Initializing...")

            try:
                # Update progress - Loading dictionary
                self._update_progress(progress_window, 20, "Loading JMdict dictionary data...")

                # Load JMdict data if not loaded - pass progress callback
                def progress_callback(percent, message):
                    if progress_window and progress_window.winfo_exists():
                        self._update_progress(progress_window, min(percent, 45), message)

                jmdict_data = self.advanced_search.load_dictionary_data(progress_callback=progress_callback)
                if not jmdict_data:
                    progress_window.destroy()
                    return

                # Update progress - Analyzing text
                self._update_progress(progress_window, 50, "Analyzing and segmenting text...")
                self.root.update()

                # Get nested search results with progress tracking
                nested_results = self._get_nested_search_results(original_text, progress_window)

                # Update progress - Processing results
                self._update_progress(progress_window, 90, "Processing search results...")
                self.root.update()

                # Final progress update
                if nested_results:
                    self._update_progress(progress_window, 100, "Creating display window...")
                    self.root.update()

            finally:
                # Close progress window
                if progress_window and progress_window.winfo_exists():
                    progress_window.destroy()

            # Prioritize entries coming from selected segments on the card (merge segments count as one)
            try:
                # Get selected segments from current card (if any)
                prioritized_segment_entries = []
                if self.flashcards and 0 <= self.current_index < len(self.flashcards):
                    current_card = self.flashcards[self.current_index]
                    segs_data = current_card.get('selectedSegments', {}) or {}
                    segments_list = segs_data.get('selected_text', []) if isinstance(segs_data, dict) else []

                    # Build a set of already seen main entries (kanji_kana) to avoid duplicates
                    seen_keys = set()
                    for nr in (nested_results or []):
                        main = nr.get('main_entry')
                        if main:
                            seen_keys.add(f"{main.get('kanji','')}_{main.get('kana','')}")
                        for rel in nr.get('related_results', []):
                            seen_keys.add(f"{rel.get('kanji','')}_{rel.get('kana','')}")

                    # For each selected segment, perform a concise search and prepend unique main entries
                    for seg in segments_list:
                        try:
                            # Use comprehensive_search + format_results_for_display to obtain entries
                            search_res = self.advanced_search.comprehensive_search(seg, max_results=20)
                            formatted = self.advanced_search.format_results_for_display(search_res) if search_res else []
                            if not formatted:
                                continue
                            main_entry = formatted[0]
                            key = f"{main_entry.get('kanji','')}_{main_entry.get('kana','')}"
                            if key in seen_keys:
                                # Skip if this entry already present in results
                                continue
                            seen_keys.add(key)
                            nested_entry = {
                                'segment': seg,
                                'main_entry': main_entry,
                                'related_results': formatted[1:] if len(formatted) > 1 else [],
                                'total_related': max(0, len(formatted) - 1)
                            }
                            prioritized_segment_entries.append(nested_entry)
                        except Exception:
                            # Best-effort: ignore segment-level failures
                            continue

                # Prepend prioritized segment entries so they appear first in the lookup UI
                if prioritized_segment_entries:
                    nested_results = prioritized_segment_entries + (nested_results or [])
            except Exception as e:
                print(f"Error while prioritizing segment entries for lookup: {e}")

            if not nested_results:
                messagebox.showinfo("Dictionary Lookup", "No matching words found in JMdict dictionary")
                return

            # Count total results for display
            total_results = sum(1 + len(entry.get('related_results', [])) for entry in nested_results)

            # Tạo window hiển thị kết quả
            lookup_window = tk.Toplevel(self.root)
            lookup_window.title("JMdict Dictionary Lookup")
            lookup_window.geometry("800x600")
            lookup_window.transient(self.root)

            # Apply theme to lookup window
            self._apply_theme_to_lookup_window(lookup_window)

            # Get theme colors for this window
            colors = self.theme_colors[self.current_theme]

            # Center window
            lookup_window.update_idletasks()
            x = (lookup_window.winfo_screenwidth() // 2) - (400)
            y = (lookup_window.winfo_screenheight() // 2) - (300)
            lookup_window.geometry(f"800x600+{x}+{y}")

            # Header
            header_frame = ttk.Frame(lookup_window)
            header_frame.pack(fill=tk.X, padx=10, pady=10)

            header_title = tk.Label(header_frame, text="📖 JMdict Dictionary Lookup", 
                                   font=("Arial", 16, "bold"), bg=colors["bg"], fg=colors["fg"])
            header_title.pack(side=tk.LEFT)

            header_count = tk.Label(header_frame, text=f"Found {total_results} matches", 
                                   font=("Arial", 10), bg=colors["bg"], fg=colors["fg"])
            header_count.pack(side=tk.RIGHT)

            # Original text
            text_frame = ttk.Frame(lookup_window)
            text_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

            original_text_label = tk.Label(text_frame, text="Original Text:", font=("Arial", 10, "bold"),
                                          bg=colors["bg"], fg=colors["fg"])
            original_text_label.pack(anchor=tk.W)
            original_label = tk.Label(text_frame, text=original_text, font=("Arial", 12), 
                                    bg=colors["lookup_original_bg"], fg=colors["lookup_main_fg"],
                                    relief="solid", borderwidth=1)
            original_label.pack(fill=tk.X, pady=(2, 0))

            # Results display - choose between Treeview and Canvas based on mode
            results_frame = ttk.Frame(lookup_window)
            results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

            if self.use_treeview_mode:
                # Create Virtual Scrolling Treeview
                self._create_virtual_treeview(results_frame, nested_results, colors)
            else:
                # Create Canvas scrolling view (original style)
                self._create_canvas_view(results_frame, nested_results, colors)

            # Bottom buttons
            button_frame = ttk.Frame(lookup_window)
            button_frame.pack(fill=tk.X, padx=10, pady=10)

            refresh_button = tk.Button(button_frame, text="🔄 Refresh Lookup", 
                                     bg=colors["button_bg"], fg=colors["button_fg"],
                                     command=lambda: [lookup_window.destroy(), self.lookup_dictionary()])
            refresh_button.pack(side=tk.LEFT, padx=5)

            # Switch View button
            switch_text = "📋 Switch to Canvas View" if self.use_treeview_mode else "🌳 Switch to Tree View"
            switch_button = tk.Button(button_frame, text=switch_text,
                                    bg=colors["button_bg"], fg=colors["button_fg"],
                                    command=lambda: [self._toggle_view_mode(), lookup_window.destroy(), self.lookup_dictionary()])
            switch_button.pack(side=tk.LEFT, padx=5)

            close_button = tk.Button(button_frame, text="❌ Close", 
                                   bg=colors["button_bg"], fg=colors["button_fg"],
                                   command=lookup_window.destroy)
            close_button.pack(side=tk.RIGHT, padx=5)



        except Exception as e:
            messagebox.showerror("Error", f"Dictionary lookup failed: {e}")
            print(f"Dictionary lookup error: {e}")

    def _create_virtual_treeview(self, parent_frame, nested_results, colors):
        """Create Virtual Scrolling Treeview for JMdict results to improve performance"""
        try:
            # Import ttk for Treeview
            from tkinter import ttk

            # Create Treeview with scrollbar
            tree_frame = ttk.Frame(parent_frame)
            tree_frame.pack(fill=tk.BOTH, expand=True)

            # Configure columns for the treeview (removed Kanji column)
            columns = ('kana', 'pos', 'definitions', 'score')
            tree = ttk.Treeview(tree_frame, columns=columns, show='tree headings', height=20)

            # Configure style for proper row height and spacing with alternating colors
            style = ttk.Style()
            style.configure("Treeview", rowheight=25)  # Increase row height to prevent overlap
            style.configure("Treeview.Heading", font=("Arial", 10, "bold"))

            # Configure alternating row colors
            style.configure("Treeview", background="#9F9F99")
            style.map("Treeview", background=[('selected', '#347083')])
            tree.tag_configure('oddrow', background="#d8d8d0")
            tree.tag_configure('evenrow', background='white')
            tree.configure(style="Treeview")

            # Configure column headings
            tree.heading('#0', text='Entry', anchor=tk.W)
            tree.heading('kana', text='Kana/Reading', anchor=tk.W)
            tree.heading('pos', text='Part of Speech', anchor=tk.W)
            tree.heading('definitions', text='Definitions', anchor=tk.W)
            tree.heading('score', text='Score', anchor=tk.W)

            # Configure column widths with better proportions (redistributed Kanji width)
            tree.column('#0', width=160, minwidth=120)  # Increased from 120
            tree.column('kana', width=200, minwidth=150)  # Increased from 180
            tree.column('pos', width=140, minwidth=100)  # Increased from 120
            tree.column('definitions', width=500, minwidth=400)  # Increased from 450
            tree.column('score', width=80, minwidth=60)

            # Add vertical scrollbar
            v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=v_scrollbar.set)

            # Add horizontal scrollbar
            h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=tree.xview)
            tree.configure(xscrollcommand=h_scrollbar.set)

            # Pack treeview and scrollbars
            tree.grid(row=0, column=0, sticky='nsew')
            v_scrollbar.grid(row=0, column=1, sticky='ns')
            h_scrollbar.grid(row=1, column=0, sticky='ew')

            # Configure grid weights
            tree_frame.grid_rowconfigure(0, weight=1)
            tree_frame.grid_columnconfigure(0, weight=1)

            # Populate tree with data using virtual scrolling approach
            self._populate_treeview_data(tree, nested_results)

            # Tree view sử dụng scrollbar thay vì mouse wheel
            # Mouse wheel scrolling là đặc quyền của canvas mode

            # Double-click handler to show detailed view
            def on_item_double_click(event):
                item = tree.selection()[0] if tree.selection() else None
                if item:
                    self._show_detailed_entry_view(tree, item, nested_results)

            tree.bind("<Double-1>", on_item_double_click)

            print(f"✅ Virtual Scrolling Treeview created with {len(nested_results)} entries")

        except Exception as e:
            print(f"❌ Error creating virtual treeview: {e}")
            # Fallback to display method if treeview fails
            self._display_nested_results_fallback(parent_frame, nested_results)

    def _populate_treeview_data(self, tree, nested_results):
        """Populate treeview with virtual scrolling data efficiently"""
        try:
            entry_count = 0

            for i, nested_entry in enumerate(nested_results):
                segment = nested_entry.get('segment', '')
                main_entry = nested_entry.get('main_entry')
                related_results = nested_entry.get('related_results', [])

                # Create parent item for each segment
                parent_text = f"Segment: {segment}"
                parent_id = tree.insert('', 'end', text=parent_text, open=True)

                # Add main entry if exists
                if main_entry:
                    entry_count += 1
                    kanji = main_entry.get('kanji', 'N/A')
                    kana = main_entry.get('kana', 'N/A')
                    pos = main_entry.get('pos', 'N/A')
                    score = main_entry.get('score', 0)

                    # Format definitions for display (first 2 for brevity)
                    definitions = main_entry.get('definitions', [])
                    def_text = '; '.join(str(d).replace('💡', '').replace('📝', '').strip()
                                       for d in definitions[:2])
                    if len(definitions) > 2:
                        def_text += f" ... (+{len(definitions)-2} more)"

                    # Limit definition text length to prevent column overflow
                    if len(def_text) > 120:
                        def_text = def_text[:117] + "..."

                    # Enhanced kana with romaji - Special handling for ambiguous entries
                    if main_entry.get('match_type') == 'exact_ambiguous':
                        # Show original kana form for ambiguous entries
                        ambiguity_group = main_entry.get('ambiguity_group', kana)
                        display_text = f"🔤 {ambiguity_group} → {kanji}({kana})"
                        enhanced_kana = self._add_romaji_to_kana(display_text).replace(f"{kanji}(", "").replace(")", "")
                    else:
                        enhanced_kana = self._add_romaji_to_kana(f"{kanji}({kana})").replace(f"{kanji}(", "").replace(")", "")

                    # Apply alternating row colors
                    row_tag = 'evenrow' if entry_count % 2 == 0 else 'oddrow'
                    tree.insert(parent_id, 'end', text=f"Main: {kanji}",
                              values=(enhanced_kana, pos, def_text, score), tags=(row_tag,))

                # Add related results
                for j, related in enumerate(related_results[:10]):  # Limit to prevent lag
                    entry_count += 1
                    kanji = related.get('kanji', 'N/A')
                    kana = related.get('kana', 'N/A')
                    pos = related.get('pos', 'N/A')
                    score = related.get('score', 0)

                    # Format definitions
                    definitions = related.get('definitions', [])
                    def_text = '; '.join(str(d).replace('💡', '').replace('📝', '').strip()
                                       for d in definitions[:2])
                    if len(definitions) > 2:
                        def_text += f" ... (+{len(definitions)-2} more)"

                    # Limit definition text length to prevent column overflow
                    if len(def_text) > 120:
                        def_text = def_text[:117] + "..."

                    # Enhanced kana with romaji
                    enhanced_kana = self._add_romaji_to_kana(f"{kanji}({kana})").replace(f"{kanji}(", "").replace(")", "")

                    # Apply alternating row colors
                    row_tag = 'evenrow' if entry_count % 2 == 0 else 'oddrow'
                    tree.insert(parent_id, 'end', text=f"Related {j+1}: {kanji}",
                              values=(enhanced_kana, pos, def_text, score), tags=(row_tag,))

            print(f"✅ Populated treeview with {entry_count} total entries")

        except Exception as e:
            print(f"❌ Error populating treeview: {e}")

    def _show_detailed_entry_view(self, tree, item_id, nested_results):
        """Show detailed view of selected entry in popup"""
        try:
            # Get item values (adjusted for removed Kanji column)
            item_values = tree.item(item_id, 'values')
            if not item_values:
                return

            # Extract kanji from tree text since Kanji column was removed
            item_text = tree.item(item_id, 'text')
            if 'Main: ' in item_text:
                kanji = item_text.replace('Main: ', '')
            elif 'Related' in item_text and ': ' in item_text:
                kanji = item_text.split(': ', 1)[1]
            else:
                kanji = item_text

            # Find full entry data
            full_entry = None
            for nested_entry in nested_results:
                main_entry = nested_entry.get('main_entry')
                if main_entry and main_entry.get('kanji') == kanji:
                    full_entry = main_entry
                    break

                # Check related results
                for related in nested_entry.get('related_results', []):
                    if related.get('kanji') == kanji:
                        full_entry = related
                        break
                if full_entry:
                    break

            if not full_entry:
                messagebox.showinfo("Info", "Entry details not found")
                return

            # Create detailed popup
            detail_window = tk.Toplevel(tree.master)
            detail_window.title(f"Detailed View: {kanji}")
            detail_window.geometry("600x400")
            detail_window.transient(tree.master)

            # Apply theme
            colors = self.theme_colors[self.current_theme]
            detail_window.configure(bg=colors["bg"])

            # Center window
            detail_window.update_idletasks()
            x = (detail_window.winfo_screenwidth() // 2) - 300
            y = (detail_window.winfo_screenheight() // 2) - 200
            detail_window.geometry(f"600x400+{x}+{y}")

            # Create scrollable text widget for full definitions
            text_frame = ttk.Frame(detail_window)
            text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            text_widget = tk.Text(text_frame, wrap=tk.WORD, font=("Arial", 11))
            text_scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
            text_widget.configure(yscrollcommand=text_scrollbar.set)

            # Pack text widget and scrollbar
            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            text_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            # Insert detailed information
            text_widget.insert(tk.END, f"Kanji: {full_entry.get('kanji', 'N/A')}\n", "title")
            text_widget.insert(tk.END, f"Kana: {full_entry.get('kana', 'N/A')}\n", "subtitle")
            text_widget.insert(tk.END, f"Part of Speech: {full_entry.get('pos', 'N/A')}\n", "subtitle")
            text_widget.insert(tk.END, f"Score: {full_entry.get('score', 0)}\n", "subtitle")
            text_widget.insert(tk.END, f"Match Type: {full_entry.get('match_type', 'N/A')}\n\n", "subtitle")

            text_widget.insert(tk.END, "Definitions:\n", "title")
            definitions = full_entry.get('definitions', [])
            for i, definition in enumerate(definitions, 1):
                text_widget.insert(tk.END, f"{i}. {definition}\n", "definition")

            # Configure text tags for styling
            text_widget.tag_configure("title", font=("Arial", 14, "bold"))
            text_widget.tag_configure("subtitle", font=("Arial", 12, "bold"))
            text_widget.tag_configure("definition", font=("Arial", 11))

            text_widget.config(state=tk.DISABLED)  # Make read-only

            # Close button
            close_button = tk.Button(detail_window, text="Close", command=detail_window.destroy)
            close_button.pack(pady=10)

        except Exception as e:
            print(f"❌ Error showing detailed view: {e}")
            messagebox.showerror("Error", f"Failed to show detailed view: {e}")

    def _display_nested_results_fallback(self, parent_frame, nested_results):
        """Fallback display method if treeview fails"""
        try:
            # Simple text display as fallback
            text_widget = tk.Text(parent_frame, wrap=tk.WORD, font=("Arial", 10))
            text_scrollbar = ttk.Scrollbar(parent_frame, orient=tk.VERTICAL, command=text_widget.yview)
            text_widget.configure(yscrollcommand=text_scrollbar.set)

            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            text_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            # Insert results as text
            for i, nested_entry in enumerate(nested_results):
                segment = nested_entry.get('segment', '')
                main_entry = nested_entry.get('main_entry')
                related_results = nested_entry.get('related_results', [])

                text_widget.insert(tk.END, f"\n{i+1}. Segment: {segment}\n", "title")

                if main_entry:
                    text_widget.insert(tk.END, f"Main: {main_entry.get('kanji', 'N/A')} ({main_entry.get('kana', 'N/A')})\n")
                    text_widget.insert(tk.END, f"POS: {main_entry.get('pos', 'N/A')} | Score: {main_entry.get('score', 0)}\n")

                    for definition in main_entry.get('definitions', [])[:3]:
                        text_widget.insert(tk.END, f"  - {definition}\n")

                for related in related_results[:5]:
                    text_widget.insert(tk.END, f"Related: {related.get('kanji', 'N/A')} ({related.get('kana', 'N/A')})\n")

            text_widget.config(state=tk.DISABLED)

        except Exception as e:
            print(f"❌ Fallback display also failed: {e}")

    def _toggle_view_mode(self):
        """Toggle between Treeview and Canvas view modes"""
        self.use_treeview_mode = not self.use_treeview_mode
        mode_name = "Treeview" if self.use_treeview_mode else "Canvas"
        print(f"🔄 Switched to {mode_name} view mode")

        # Save the preference to file
        self._save_view_mode_preference(self.use_treeview_mode)

    def _load_view_mode_preference(self):
        """Load view mode preference from file, default to Canvas (False)"""
        try:
            preference_file = os.path.join(os.getcwd(), 'view_mode_preference.json')
            if os.path.exists(preference_file):
                with open(preference_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('use_treeview_mode', False)  # Default to Canvas
            return False  # Default to Canvas mode
        except Exception as e:
            print(f"Warning: Could not load view mode preference: {e}")
            return False  # Default to Canvas mode

    def _save_view_mode_preference(self, use_treeview_mode):
        """Save view mode preference to file"""
        try:
            preference_file = os.path.join(os.getcwd(), 'view_mode_preference.json')
            data = {'use_treeview_mode': use_treeview_mode}
            with open(preference_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            mode_name = "Treeview" if use_treeview_mode else "Canvas"
            print(f"💾 Saved {mode_name} view mode preference")
        except Exception as e:
            print(f"Warning: Could not save view mode preference: {e}")

    def _create_progress_window(self, title, initial_message):
        """Create progress window for JMdict lookup"""
        try:
            # Create progress window
            progress_window = tk.Toplevel(self.root)
            progress_window.title(title)
            progress_window.geometry("400x150")
            progress_window.transient(self.root)
            progress_window.grab_set()  # Make modal

            # Center window
            progress_window.update_idletasks()
            x = (progress_window.winfo_screenwidth() // 2) - 200
            y = (progress_window.winfo_screenheight() // 2) - 75
            progress_window.geometry(f"400x150+{x}+{y}")

            # Get theme colors
            colors = self.theme_colors[self.current_theme]
            progress_window.configure(bg=colors["bg"])

            # Title label
            title_label = tk.Label(progress_window, text=title, 
                                 font=("Arial", 12, "bold"),
                                 bg=colors["bg"], fg=colors["fg"])
            title_label.pack(pady=(15, 10))

            # Progress bar
            from tkinter import ttk
            progress_bar = ttk.Progressbar(progress_window, length=300, mode='determinate')
            progress_bar.pack(pady=10)

            # Status label
            status_label = tk.Label(progress_window, text=initial_message,
                                  font=("Arial", 10),
                                  bg=colors["bg"], fg=colors["fg"])
            status_label.pack(pady=(5, 15))

            # Store references in the window object
            progress_window.progress_bar = progress_bar
            progress_window.status_label = status_label

            # Update display
            progress_window.update()

            return progress_window

        except Exception as e:
            print(f"Error creating progress window: {e}")
            return None

    def _update_progress(self, progress_window, percent, message):
        """Update progress window with new percentage and message"""
        try:
            if progress_window and progress_window.winfo_exists():
                progress_window.progress_bar['value'] = percent
                progress_window.status_label.config(text=message)
                progress_window.update()
        except Exception as e:
            print(f"Error updating progress: {e}")

    def _create_canvas_view(self, parent_frame, nested_results, colors):
        """Create original Canvas scrolling view (from sample.py)"""
        try:
            # Canvas và scrollbar (original implementation)
            canvas = tk.Canvas(parent_frame, highlightthickness=0, 
                             bg=colors["bg"], highlightcolor=colors["bg"])
            scrollbar = ttk.Scrollbar(parent_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)

            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )

            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            # Display nested results using original format
            self._display_nested_results(scrollable_frame, nested_results)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            # Improved mouse wheel scrolling: bind wheel handlers only while
            # the pointer is over the canvas/scrollable area. This avoids
            # stomping global bindings and makes scrolling work when hovering
            # the canvas (not only when over the vertical scrollbar).
            def _on_mousewheel(event):
                # Handle different platforms
                try:
                    if hasattr(event, 'delta') and event.delta:
                        # Windows and macOS
                        delta = -1 * int(event.delta / 120)
                    else:
                        # Linux (Button-4/5)
                        delta = -1 if getattr(event, 'num', None) == 4 else 1
                    canvas.yview_scroll(delta, "units")
                    return "break"
                except Exception:
                    return None

            # Bind mousewheel handlers only while cursor is over the canvas area
            def _bind_mousewheel(event=None):
                try:
                    # Use bind_all while pointer is over canvas so scrolling works
                    # even when focus is elsewhere, but limit the time range by
                    # unbinding on leave.
                    canvas.bind_all("<MouseWheel>", _on_mousewheel, add='+')
                    canvas.bind_all("<Button-4>", _on_mousewheel, add='+')
                    canvas.bind_all("<Button-5>", _on_mousewheel, add='+')
                except Exception:
                    pass

            def _unbind_mousewheel(event=None):
                try:
                    canvas.unbind_all("<MouseWheel>")
                    canvas.unbind_all("<Button-4>")
                    canvas.unbind_all("<Button-5>")
                except Exception:
                    pass

            # Attach enter/leave handlers to canvas and the internal frame so
            # the wheel events are active whenever the pointer is over the
            # displayed results area (canvas or the scrollable_frame).
            canvas.bind('<Enter>', _bind_mousewheel)
            canvas.bind('<Leave>', _unbind_mousewheel)
            scrollable_frame.bind('<Enter>', _bind_mousewheel)
            scrollable_frame.bind('<Leave>', _unbind_mousewheel)

            # Also add local bindings directly so some platforms send the
            # event to the widget under the pointer (fallback)
            canvas.bind("<MouseWheel>", _on_mousewheel)
            canvas.bind("<Button-4>", _on_mousewheel)
            canvas.bind("<Button-5>", _on_mousewheel)
            scrollable_frame.bind("<MouseWheel>", _on_mousewheel)
            scrollable_frame.bind("<Button-4>", _on_mousewheel)
            scrollable_frame.bind("<Button-5>", _on_mousewheel)

            print(f"✅ Canvas view created with {len(nested_results)} entries")

        except Exception as e:
            print(f"❌ Error creating canvas view: {e}")
            # Fallback to text display
            self._display_nested_results_fallback(parent_frame, nested_results)

    def _simple_kana_to_romaji(self, kana: str) -> str:
        """Simple kana to romaji conversion using basic mapping"""
        # Basic hiragana to romaji mapping
        hiragana_map = {
            'あ': 'a', 'い': 'i', 'う': 'u', 'え': 'e', 'お': 'o',
            'か': 'ka', 'き': 'ki', 'く': 'ku', 'け': 'ke', 'こ': 'ko',
            'が': 'ga', 'ぎ': 'gi', 'ぐ': 'gu', 'げ': 'ge', 'ご': 'go',
            'さ': 'sa', 'し': 'shi', 'す': 'su', 'せ': 'se', 'そ': 'so',
            'ざ': 'za', 'じ': 'ji', 'ず': 'zu', 'ぜ': 'ze', 'ぞ': 'zo',
            'た': 'ta', 'ち': 'chi', 'つ': 'tsu', 'て': 'te', 'と': 'to',
            'だ': 'da', 'ぢ': 'di', 'づ': 'du', 'で': 'de', 'ど': 'do',
            'な': 'na', 'に': 'ni', 'ぬ': 'nu', 'ね': 'ne', 'の': 'no',
            'は': 'ha', 'ひ': 'hi', 'ふ': 'fu', 'へ': 'he', 'ほ': 'ho',
            'ば': 'ba', 'び': 'bi', 'ぶ': 'bu', 'べ': 'be', 'ぼ': 'bo',
            'ぱ': 'pa', 'ぴ': 'pi', 'ぷ': 'pu', 'ぺ': 'pe', 'ぽ': 'po',
            'ま': 'ma', 'み': 'mi', 'む': 'mu', 'め': 'me', 'も': 'mo',
            'や': 'ya', 'ゆ': 'yu', 'よ': 'yo',
            'ら': 'ra', 'り': 'ri', 'る': 'ru', 'れ': 're', 'ろ': 'ro',
            'わ': 'wa', 'ゐ': 'wi', 'ゑ': 'we', 'を': 'wo', 'ん': 'n',
            'ー': '-', 'っ': ''  # small tsu (gemination)
        }

        # Common combinations mapping for better accuracy
        combinations = {
            'だい': 'dai', 'じょう': 'jou', 'じょ': 'jo', 'ちゃ': 'cha', 'しゃ': 'sha', 'しゅ': 'shu', 'しょ': 'sho',
            'きゃ': 'kya', 'きゅ': 'kyu', 'きょ': 'kyo', 'にゃ': 'nya', 'にゅ': 'nyu', 'にょ': 'nyo',
            'ひゃ': 'hya', 'ひゅ': 'hyu', 'ひょ': 'hyo', 'みゃ': 'mya', 'みゅ': 'myu', 'みょ': 'myo',
            'りゃ': 'rya', 'りゅ': 'ryu', 'りょ': 'ryo', 'ぎゃ': 'gya', 'ぎゅ': 'gyu', 'ぎょ': 'gyo',
            'じゃ': 'ja', 'じゅ': 'ju', 'びゃ': 'bya', 'びゅ': 'byu', 'びょ': 'byo',
            'ぴゃ': 'pya', 'ぴゅ': 'pyu', 'ぴょ': 'pyo', 'ちゅ': 'chu', 'ちょ': 'cho',
            'かく': 'kaku', 'ちゃん': 'chan'
        }

        # First try to replace common combinations
        result = kana
        for combo, romaji in combinations.items():
            result = result.replace(combo, romaji)

        # Handle remaining single characters
        final_result = ""
        i = 0
        while i < len(result):
            char = result[i]
            # Skip if this character is part of an already processed latin sequence
            if char.isascii() and char.isalpha():
                final_result += char
            elif char in hiragana_map:
                final_result += hiragana_map[char]
            else:
                final_result += char
            i += 1

        return final_result

    def _add_romaji_to_kana(self, text: str) -> str:
        """Add romaji alongside hiragana in parentheses"""
        print(f"🔍 _add_romaji_to_kana called with: '{text}'")

        if not text:
            return text

        try:
            import re
            # Pattern to find text(hiragana) format
            pattern = r'([^()]+)\(([ひらがなカタカナ\u3040-\u309F\u30A0-\u30FF]+)\)'

            def replace_kana_with_romaji(match):
                kanji_part = match.group(1)
                kana_part = match.group(2)

                print(f"  Found match: kanji='{kanji_part}', kana='{kana_part}'")

                # Convert kana to romaji
                if CUTLET_AVAILABLE:
                    try:
                        romaji = katsu.romaji(kana_part)
                        print(f"  Cutlet romaji: '{romaji}'")
                    except Exception as e:
                        print(f"  Cutlet failed: {e}, using simple mapping")
                        romaji = self._simple_kana_to_romaji(kana_part)
                else:
                    romaji = self._simple_kana_to_romaji(kana_part)
                    print(f"  Simple romaji: '{romaji}'")

                # Return format: kanji(kana - romaji)
                result = f"{kanji_part}({kana_part} - {romaji})"
                print(f"  Final result: '{result}'")
                return result

            # Replace all matches
            enhanced_text = re.sub(pattern, replace_kana_with_romaji, text)
            print(f"  Enhanced text: '{enhanced_text}'")
            return enhanced_text

        except Exception as e:
            print(f"❌ Error adding romaji: {e}")
            return text

    def _get_nested_search_results(self, original_text: str, progress_window=None) -> List[Dict]:
        """Get nested search results using advanced search engine"""
        try:
            if not self._search_engine_loaded:
                # Try to load the advanced search engine
                if progress_window:
                    self._update_progress(progress_window, 40, "Loading advanced search engine...")
                if not self.advanced_search.load_dictionary_data():
                    print("❌ Failed to load advanced search engine")
                    return []
                self._search_engine_loaded = True

            # Update progress for searching phase
            if progress_window:
                self._update_progress(progress_window, 70, "Performing comprehensive search...")

            # Use the new nested search function
            nested_results = self.advanced_search.segment_and_search_nested(original_text, max_results=300)
            print(f"🔍 Got {len(nested_results)} nested entries for '{original_text}'")

            return nested_results

        except Exception as e:
            print(f"Error in nested search: {e}")
            # Fallback to regular search if nested fails
            return self._fallback_to_regular_search(original_text)

    def _fallback_to_regular_search(self, original_text: str) -> List[Dict]:
        """Fallback to regular search if nested search fails"""
        try:
            # Use comprehensive search directly instead of search_jmdict to avoid attribute issues
            if not self._search_engine_loaded:
                if not self.advanced_search.load_dictionary_data():
                    print("❌ Failed to load advanced search engine for fallback")
                    return []
                self._search_engine_loaded = True

            search_results = self.advanced_search.comprehensive_search(original_text, max_results=50)
            if 'error' not in search_results:
                formatted_results = self.advanced_search.format_results_for_display(search_results)
                if formatted_results:
                    # Convert to nested format
                    nested_entry = {
                        'segment': original_text,
                        'main_entry': formatted_results[0] if formatted_results else None,
                        'related_results': formatted_results[1:] if len(formatted_results) > 1 else [],
                        'total_related': len(formatted_results) - 1 if len(formatted_results) > 1 else 0
                    }
                    return [nested_entry]
            return []
        except Exception as e:
            print(f"Error in fallback search: {e}")
            return []

    def _display_nested_results(self, parent_frame, nested_results: List[Dict]):
        """Display nested results with proper indentation"""
        for i, nested_entry in enumerate(nested_results):
            segment = nested_entry.get('segment', '')
            main_entry = nested_entry.get('main_entry')
            related_results = nested_entry.get('related_results', [])

            if not main_entry and not related_results:
                continue

            # Main entry frame với style lookup (viền nổi)
            main_frame = ttk.LabelFrame(parent_frame, 
                                      text=f"{i+1}. Dictionary Entry - {segment} (main from original text)", 
                                      padding="10",
                                      style="Lookup.TLabelframe")
            main_frame.pack(fill=tk.X, pady=8)

            # Display main entry if exists
            if main_entry:
                self._display_main_entry(main_frame, main_entry)

            # Display related results if any
            if related_results:
                self._display_related_results(main_frame, related_results)

    def _display_main_entry(self, parent_frame, entry: Dict):
        """Display main dictionary entry with ambiguity awareness"""
        colors = self.theme_colors[self.current_theme]

        # Kanji + Kana with Romaji - Special handling for ambiguous forms
        word_frame = ttk.Frame(parent_frame)
        word_frame.pack(fill=tk.X, pady=(0, 5))

        # Check if this is an ambiguous entry
        if entry.get('match_type') == 'exact_ambiguous':
            # For ambiguous forms, show original kana prominently with interpretation
            ambiguity_group = entry.get('ambiguity_group', entry['kana'])
            word_text = f"🔤 {ambiguity_group} → {entry['kanji']} ({entry['kana']})"
            print(f"🔍 Processing ambiguous entry: '{word_text}'")
        else:
            # Regular display
            word_text = f"{entry['kanji']} ({entry['kana']})"
            print(f"🔍 Processing main entry: '{word_text}'")

        # Add romaji to kana in parentheses
        enhanced_word_text = self._add_romaji_to_kana(word_text)
        print(f"✅ Enhanced text for main entry: '{enhanced_word_text}'")

        main_entry_label = tk.Label(word_frame, text=enhanced_word_text, font=("Arial", 14, "bold"),
                                   bg=colors["frame_bg"], fg=colors["lookup_main_fg"])
        main_entry_label.pack(side=tk.LEFT)

        # POS and match info
        info_frame = ttk.Frame(parent_frame)
        info_frame.pack(fill=tk.X, pady=(0, 5))

        pos_label = tk.Label(info_frame, text=f"Part of Speech: {entry.get('pos', 'n/a')}", 
                           font=("Arial", 9), bg=colors["frame_bg"], fg=colors["fg"])
        pos_label.pack(side=tk.LEFT)

        match_label = tk.Label(info_frame, text=f"| {entry.get('match_type', 'exact match')}", 
                             font=("Arial", 9), bg=colors["frame_bg"], fg=colors["lookup_blue_fg"])
        match_label.pack(side=tk.LEFT, padx=(10, 0))

        score_label = tk.Label(info_frame, text=f"| Score: {entry.get('score', 1000)}", 
                             font=("Arial", 9), bg=colors["frame_bg"], fg=colors["lookup_green_fg"])
        score_label.pack(side=tk.LEFT, padx=(10, 0))

        # Definitions - Enhanced display showing ALL parsed definitions
        defs_frame = ttk.Frame(parent_frame)
        defs_frame.pack(fill=tk.X, pady=(0, 10))

        definitions = entry.get('definitions', [])
        print(f"🔍 Main entry definitions for '{entry.get('kanji', 'N/A')}': {definitions}")

        if definitions:
            for i, definition in enumerate(definitions):  # Show ALL definitions, not just first 3
                # Parse definition if it's a string with structure like "💡 meaning"  
                def_text = str(definition) if definition else ""

                # Enhanced formatting for better readability
                if def_text.startswith('💡'):
                    # This is a glossary definition - format nicely
                    clean_text = def_text.replace('💡', '').strip()
                    def_label = tk.Label(defs_frame, text=f"▸ {clean_text}", 
                                       font=("Arial", 11, "normal"), 
                                       bg=colors["frame_bg"], fg=colors["lookup_main_fg"],
                                       wraplength=650, justify=tk.LEFT)
                elif def_text.startswith('📝'):
                    # This is an example - format with different style
                    clean_text = def_text.replace('📝', '').strip()
                    def_label = tk.Label(defs_frame, text=f"   📝 {clean_text}", 
                                       font=("Arial", 10, "italic"), 
                                       bg=colors["frame_bg"], fg=colors["lookup_blue_fg"],
                                       wraplength=650, justify=tk.LEFT)
                else:
                    # Standard definition
                    def_label = tk.Label(defs_frame, text=f"▸ {def_text}", 
                                       font=("Arial", 10), 
                                       bg=colors["frame_bg"], fg=colors["fg"],
                                       wraplength=650, justify=tk.LEFT)

                def_label.pack(anchor=tk.W, pady=(2, 1))
        else:
            # Show a message if no definitions found
            no_def_label = tk.Label(defs_frame, text="⚠️ No definitions parsed", 
                                  font=("Arial", 10, "italic"), 
                                  bg=colors["frame_bg"], fg=colors["lookup_gray_fg"],
                                  wraplength=650, justify=tk.LEFT)
            no_def_label.pack(anchor=tk.W, pady=1)

    def _display_related_results(self, parent_frame, related_results: List[Dict]):
        """Display related results with indentation"""
        if not related_results:
            return

        colors = self.theme_colors[self.current_theme]

        # Related results header
        related_header = ttk.Frame(parent_frame)
        related_header.pack(fill=tk.X, pady=(5, 5))

        header_label = tk.Label(related_header, text="📚 Related Results:", 
                               font=("Arial", 11, "bold"), bg=colors["frame_bg"], fg=colors["lookup_navy_fg"])
        header_label.pack(side=tk.LEFT)

        # Related results container with indentation
        related_container = ttk.Frame(parent_frame)
        related_container.pack(fill=tk.X, padx=(20, 0))  # Indent 20px

        for j, related in enumerate(related_results):
            # Create frame for each related entry
            related_frame = ttk.Frame(related_container)
            related_frame.pack(fill=tk.X, pady=2)

            # Tree connector (├── or └──)
            connector = "└──" if j == len(related_results) - 1 else "├──"

            # Related entry content with romaji and bold Japanese text
            word_text = f"{related['kanji']} ({related['kana']})"
            print(f"🔍 Processing related result: '{word_text}'")
            # Add romaji to kana in parentheses
            enhanced_word_text = self._add_romaji_to_kana(word_text)
            print(f"✅ Enhanced text for related result: '{enhanced_word_text}'")

            # Create row with connector
            row_frame = ttk.Frame(related_frame)
            row_frame.pack(fill=tk.X)

            connector_label = tk.Label(row_frame, text=connector, font=("Courier", 10), 
                                     bg=colors["frame_bg"], fg=colors["lookup_gray_fg"])
            connector_label.pack(side=tk.LEFT)

            # Make Japanese text bold
            print(f"🎨 Creating BOLD label with font: ('Arial', 11, 'bold')")
            japanese_label = tk.Label(row_frame, text=enhanced_word_text, font=("Arial", 11, "bold"), 
                                    bg=colors["frame_bg"], fg=colors["lookup_blue_fg"])
            japanese_label.pack(side=tk.LEFT, padx=(5, 10))

            # Score and match type
            score_label = tk.Label(row_frame, text=f"| Score: {related.get('score', 0)}", 
                                 font=("Arial", 9), bg=colors["frame_bg"], fg=colors["lookup_green_fg"])
            score_label.pack(side=tk.LEFT, padx=(5, 0))

            # All definitions (enhanced display like main entry)
            definitions = related.get('definitions', [])
            print(f"🔍 Related entry definitions for '{related.get('kanji', 'N/A')}': {definitions}")

            if definitions:
                def_frame = ttk.Frame(related_frame)
                def_frame.pack(fill=tk.X, padx=(15, 0))  # Extra indent for definition

                for definition in definitions:  # Show ALL definitions, not just first one
                    def_text = str(definition) if definition else ""

                    # Enhanced formatting consistent with main entry
                    if def_text.startswith('💡'):
                        # This is a glossary definition - format nicely
                        clean_text = def_text.replace('💡', '').strip()
                        definition_label = tk.Label(def_frame, text=f"   ▸ {clean_text}", 
                                                  font=("Arial", 10), 
                                                  bg=colors["frame_bg"], fg=colors["lookup_main_fg"], 
                                                  wraplength=580, justify=tk.LEFT)
                    elif def_text.startswith('📝'):
                        # This is an example - format with different style
                        clean_text = def_text.replace('📝', '').strip()
                        definition_label = tk.Label(def_frame, text=f"      📝 {clean_text}", 
                                                  font=("Arial", 9, "italic"), 
                                                  bg=colors["frame_bg"], fg=colors["lookup_blue_fg"], 
                                                  wraplength=580, justify=tk.LEFT)
                    else:
                        # Standard definition
                        definition_label = tk.Label(def_frame, text=f"   ▸ {def_text}", 
                                                  font=("Arial", 9), 
                                                  bg=colors["frame_bg"], fg=colors["lookup_gray_fg"], 
                                                  wraplength=580, justify=tk.LEFT)

                    definition_label.pack(anchor=tk.W, pady=(1, 1))
            else:
                # Show message if no definitions for related entry
                def_frame = ttk.Frame(related_frame)
                def_frame.pack(fill=tk.X, padx=(15, 0))

                no_def_label = tk.Label(def_frame, text="   ⚠️ No definitions parsed", 
                                      font=("Arial", 9, "italic"), 
                                      bg=colors["frame_bg"], fg=colors["lookup_gray_fg"],
                                      wraplength=580, justify=tk.LEFT)
                no_def_label.pack(anchor=tk.W, pady=1)

    def toggle_theme(self):
        """Chuyển đổi giữa dark mode và light mode"""
        if self.current_theme == "light":
            self.current_theme = "dark"
            self.theme_btn.config(text="☀️ Light Mode")
        else:
            self.current_theme = "light"
            self.theme_btn.config(text="🌙 Dark Mode")

        self.apply_theme()
        print(f"Đã chuyển sang {self.current_theme} mode")

    def apply_theme(self):
        """Áp dụng theme colors cho toàn bộ giao diện"""
        try:
            colors = self.theme_colors[self.current_theme]

            # Cấu hình style cho ttk widgets
            style = ttk.Style()

            # Configure main window and frames
            self.root.configure(bg=colors["bg"])

            # Configure ttk styles
            style.theme_use('clam')  # Use clam theme as base

            # Configure Frame style
            style.configure("TFrame", 
                          background=colors["frame_bg"],
                          borderwidth=0)

            # Configure Label style
            style.configure("TLabel",
                          background=colors["frame_bg"],
                          foreground=colors["fg"])

            # Configure Button style
            style.configure("TButton",
                          background=colors["button_bg"],
                          foreground=colors["button_fg"],
                          borderwidth=1,
                          focuscolor='none')

            style.map("TButton",
                     background=[('active', colors["button_bg"]),
                               ('pressed', colors["button_bg"])])

            # Configure Entry style
            style.configure("TEntry",
                          fieldbackground=colors["entry_bg"],
                          foreground=colors["entry_fg"],
                          borderwidth=1)

            # Configure LabelFrame style
            style.configure("TLabelframe",
                          background=colors["frame_bg"],
                          foreground=colors["fg"],
                          borderwidth=0,
                          relief="flat")

            style.configure("TLabelframe.Label",
                          background=colors["frame_bg"],
                          foreground=colors["fg"])
                          
            # Configure highlight style for opened card indication
            style.configure("Highlight.TLabelframe",
                          background="#ffeb99",  # Light yellow highlight
                          foreground=colors["fg"],
                          borderwidth=1,
                          relief="solid")
                          
            style.configure("Highlight.TLabelframe.Label",
                          background="#ffeb99",
                          foreground=colors["fg"])

            # Configure Notebook style
            style.configure("TNotebook",
                          background=colors["frame_bg"])

            style.configure("TNotebook.Tab",
                          background=colors["button_bg"],
                          foreground=colors["button_fg"])

            # Configure PanedWindow
            style.configure("TPanedwindow",
                          background=colors["frame_bg"])

            # Apply colors to Text widgets (tkinter widgets)
            self._update_text_widgets(colors)

            # Update Canvas widgets for video player
            self._update_canvas_widgets(colors)

            # Update form canvas background
            self._update_form_canvas(colors)

            # Update back canvas for scrollable flashcard back
            if hasattr(self, 'back_canvas'):
                self.back_canvas.configure(bg=colors["canvas_bg"])

            # Update segments canvas if exists
            self._update_segments_canvas(colors)

            # Update detailed romaji analysis canvas if exists
            self._update_detailed_romaji_canvas(colors)

            # Update floating widget if exists
            if hasattr(self, 'floating_widget') and self.floating_widget:
                self._update_floating_widget_theme(colors)

        except Exception as e:
            print(f"Lỗi khi áp dụng theme: {e}")
            import traceback
            traceback.print_exc()

    def _apply_theme_to_lookup_window(self, window):
        """Áp dụng theme cho JMdict lookup window"""
        try:
            colors = self.theme_colors[self.current_theme]

            # Configure window background
            window.configure(bg=colors["bg"])

            # Configure ttk style for this window
            style = ttk.Style()

            # Configure Frame style
            style.configure("Lookup.TFrame", 
                          background=colors["frame_bg"],
                          borderwidth=0)

            # Configure Label style  
            style.configure("Lookup.TLabel",
                          background=colors["frame_bg"],
                          foreground=colors["fg"])

            # Configure LabelFrame style - viền nổi mỏng cho lookup window
            style.configure("Lookup.TLabelframe",
                          background=colors["frame_bg"],
                          foreground=colors["fg"],
                          borderwidth=1,
                          relief="raised")

            style.configure("Lookup.TLabelframe.Label",
                          background=colors["frame_bg"],
                          foreground=colors["fg"])

            # Configure Button style
            style.configure("Lookup.TButton",
                          background=colors["button_bg"],
                          foreground=colors["button_fg"],
                          borderwidth=1,
                          focuscolor='none')

        except Exception as e:
            print(f"Lỗi khi áp dụng theme cho lookup window: {e}")

    def _update_text_widgets(self, colors):
        """Cập nhật màu sắc cho các Text widgets (tkinter)"""
        try:
            # Update notes text widget
            if hasattr(self, 'notes'):
                self.notes.configure(
                    bg=colors["text_bg"],
                    fg=colors["text_fg"],
                    insertbackground=colors["text_fg"]  # Cursor color
                )

            # Update selected segments text widget
            if hasattr(self, 'selected_segments_text'):
                self.selected_segments_text.configure(
                    bg=colors["text_bg"],
                    fg=colors["text_fg"],
                    insertbackground=colors["text_fg"]
                )

            # Update segment meaning entries if they exist
            if hasattr(self, 'segment_meaning_entries'):
                for entry in self.segment_meaning_entries.values():
                    if hasattr(entry, 'configure'):
                        entry.configure(
                            bg=colors["text_bg"],
                            fg=colors["text_fg"],
                            insertbackground=colors["text_fg"]
                        )

            # Update any other text widgets that might exist
            for widget_name in ['back_text', 'search_text']:
                if hasattr(self, widget_name):
                    widget = getattr(self, widget_name)
                    if hasattr(widget, 'configure'):
                        widget.configure(
                            bg=colors["text_bg"],
                            fg=colors["text_fg"],
                            insertbackground=colors["text_fg"]
                        )

            # Update flashcard back side labels with specific colors
            if hasattr(self, 'back_romaji'):
                # Romaji: green trong light mode, cyan trong dark mode (lookup_main_fg)
                romaji_color = colors["kanji_stats_fg"]  # green -> cyan
                self.back_romaji.configure(foreground=romaji_color)

            if hasattr(self, 'back_hanviet'):
                # Hán Việt: darkred trong light mode, cam trong dark mode (lookup_green_fg)
                hanviet_color = colors["lookup_green_fg"]  # darkred -> cam
                self.back_hanviet.configure(foreground=hanviet_color)

            # Update text analysis Han Viet widgets recursively
            self._update_text_analysis_widgets(colors)

            # Update front_text_widget (the Text used when front has selected segments)
            if hasattr(self, 'front_text_widget') and self.front_text_widget:
                try:
                    self.front_text_widget.configure(bg=colors.get("frame_bg", colors.get("bg")), fg=colors.get("fg"), insertbackground=colors.get("fg"))
                    # Update the 'normal' tag foreground to main fg
                    try:
                        self.front_text_widget.tag_configure('normal', foreground=colors.get('fg'))
                    except:
                        pass
                    # Update the 'selected' tag color depending on theme
                    try:
                        if self.current_theme == 'dark':
                            sel_col = colors.get('lookup_blue_fg', '#cdbf72')
                        else:
                            sel_col = colors.get('lookup_main_fg', 'darkred')
                        self.front_text_widget.tag_configure('selected', foreground=sel_col)
                    except:
                        pass
                except Exception:
                    pass

        except Exception as e:
            print(f"Lỗi khi cập nhật Text widgets: {e}")

    def _update_text_analysis_widgets(self, colors):
        """Cập nhật màu cho các widget trong text analysis"""
        try:
            # Function to recursively update widgets
            def update_widget_colors(widget):
                try:
                    # Update Han Viet Text widgets with yellow color
                    if isinstance(widget, tk.Text):
                        widget.configure(
                            bg=colors["text_bg"],
                            fg=colors["text_fg"],  # Vàng nhạt cho Hán Việt
                            insertbackground=colors["text_fg"]
                        )

                    # Update ttk labels (romaji) with white color
                    elif hasattr(widget, 'configure') and hasattr(widget, 'cget'):
                        try:
                            # Check if it's a ttk Label
                            if 'ttk' in str(type(widget)).lower() or 'Ttkwidgets' in str(type(widget)):
                                # Update foreground for romaji labels (white)
                                if hasattr(widget, 'configure'):
                                    widget.configure(foreground=colors["fg"])
                        except:
                            pass

                    # Recursively update children
                    try:
                        for child in widget.winfo_children():
                            update_widget_colors(child)
                    except:
                        pass

                except Exception as e:
                    pass  # Skip problematic widgets

            # Update analysis frames if they exist
            if hasattr(self, 'colored_romaji_frame') and self.colored_romaji_frame:
                update_widget_colors(self.colored_romaji_frame)
                # Cập nhật canvas trong colored_romaji_frame
                def find_and_update_romaji_canvas(widget):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Canvas):
                            child.configure(bg=colors["canvas_bg"])
                        # Đệ quy tìm trong các widget con
                        if hasattr(child, 'winfo_children'):
                            find_and_update_romaji_canvas(child)
                find_and_update_romaji_canvas(self.colored_romaji_frame)

            if hasattr(self, 'front_analyzed_frame') and self.front_analyzed_frame:
                update_widget_colors(self.front_analyzed_frame)

            if hasattr(self, 'back_detailed_romaji_frame') and self.back_detailed_romaji_frame:
                update_widget_colors(self.back_detailed_romaji_frame)

        except Exception as e:
            print(f"Lỗi khi cập nhật text analysis widgets: {e}")

    def _update_canvas_widgets(self, colors):
        """Cập nhật màu sắc cho các Canvas widgets (video player)"""
        try:
            # Update video canvas if exists
            if hasattr(self, 'video_canvas'):
                self.video_canvas.configure(
                    bg=colors["text_bg"],
                    highlightbackground=colors["frame_bg"]
                )

            # Update segments canvas if exists
            if hasattr(self, 'segments_canvas'):
                self.segments_canvas.configure(
                    bg=colors["canvas_bg"],
                    highlightbackground=colors["frame_bg"]
                )

            # Update form canvas if exists
            if hasattr(self, 'form_canvas'):
                self.form_canvas.configure(
                    bg=colors["bg"],
                    highlightbackground=colors["frame_bg"]
                )



            # Update any other canvas widgets
            for widget_name in ['canvas', 'scrollable_canvas']:
                if hasattr(self, widget_name):
                    widget = getattr(self, widget_name)
                    if hasattr(widget, 'configure'):
                        widget.configure(
                            bg=colors["bg"],
                            highlightbackground=colors["frame_bg"]
                        )

        except Exception as e:
            print(f"Lỗi khi cập nhật Canvas widgets: {e}")

    def _update_form_canvas(self, colors):
        """Cập nhật màu nền cho form canvas"""
        try:
            # Update form canvas background
            if hasattr(self, 'form_canvas'):
                self.form_canvas.configure(bg=colors["frame_bg"])

        except Exception as e:
            print(f"Lỗi khi cập nhật form canvas: {e}")

    def _update_segments_canvas(self, colors):
        """Cập nhật màu nền cho canvas trong segments và màu chữ của labels"""
        try:
            # Tìm và cập nhật canvas trong back_segments_frame
            if hasattr(self, 'back_segments_frame') and self.back_segments_frame:
                # Tìm tất cả canvas widget trong segments frame và cập nhật labels
                def find_and_update_widgets(widget):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Canvas):
                            child.configure(bg=colors["canvas_bg"])
                        elif isinstance(child, ttk.Label):
                            # Cập nhật màu cho các label segments
                            current_text = child.cget('text')
                            if current_text.startswith('- '):  # word_label
                                child.configure(foreground=colors["lookup_blue_fg"])
                            elif current_text.startswith('[') and current_text.endswith(']'):  # hanviet_label
                                child.configure(foreground=colors["lookup_green_fg"])
                            elif current_text.endswith(':'):  # romaji_label
                                child.configure(foreground=colors["kanji_stats_fg"])
                        elif isinstance(child, tk.Text):
                            # Cập nhật màu cho ô nhập nghĩa (tk.Text widgets)
                            child.configure(bg=colors["text_bg"], fg=colors["text_fg"])
                        # Đệ quy tìm trong các widget con
                        if hasattr(child, 'winfo_children'):
                            find_and_update_widgets(child)

                find_and_update_widgets(self.back_segments_frame)

        except Exception as e:
            print(f"Lỗi khi cập nhật segments canvas: {e}")

    def _update_detailed_romaji_canvas(self, colors):
        """Cập nhật màu nền cho canvas phân tích romaji chi tiết"""
        try:
            # Tìm và cập nhật canvas trong back_detailed_romaji_frame
            if hasattr(self, 'back_detailed_romaji_frame') and self.back_detailed_romaji_frame:
                # Tìm tất cả canvas widget trong detailed romaji frame
                def find_and_update_canvas(widget):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Canvas):
                            child.configure(bg=colors["canvas_bg"])
                        # Đệ quy tìm trong các widget con
                        if hasattr(child, 'winfo_children'):
                            find_and_update_canvas(child)

                find_and_update_canvas(self.back_detailed_romaji_frame)

        except Exception as e:
            print(f"Lỗi khi cập nhật detailed romaji canvas: {e}")

    def _update_floating_widget_theme(self, colors):
        """Cập nhật theme cho floating widget"""
        try:
            if self.floating_widget:
                self.floating_widget.configure(bg=colors["bg"])
                # Update all child widgets in floating widget
                for child in self.floating_widget.winfo_children():
                    if hasattr(child, 'configure'):
                        try:
                            child.configure(bg=colors["frame_bg"])
                        except:
                            pass
        except Exception as e:
            print(f"Lỗi khi cập nhật floating widget theme: {e}")

    def open_test_window(self):
        """Mở cửa sổ test mode"""
        try:
            # Kiểm tra có cards với segments không
            test_cards = self.get_cards_with_segments()
            if len(test_cards) < 2:
                messagebox.showwarning("Insufficient Data", 
                                     "Cần ít nhất 2 cards có text segments để tạo test.\n"
                                     f"Hiện tại chỉ có {len(test_cards)} cards phù hợp.")
                return

            # Đóng test window cũ nếu có
            if self.test_window and hasattr(self.test_window, 'window'):
                try:
                    self.test_window.window.destroy()
                except:
                    pass

            # Tạo test window mới
            self.test_window = FlashcardTestWindow(self)

        except Exception as e:
            messagebox.showerror("Error", f"Không thể mở test window: {str(e)}")
            print(f"Lỗi khi mở test window: {e}")
            import traceback
            traceback.print_exc()

    def get_cards_with_segments(self):
        """Lấy các cards có selected segments"""
        test_cards = []
        for card in self.flashcards:
            selected_segments_data = card.get("selectedSegments")
            if selected_segments_data:
                selected_text = selected_segments_data.get("selected_text", [])
                if len(selected_text) > 0:
                    test_cards.append(card)
        return test_cards


class FlashcardTestWindow:
    def __init__(self, parent_app):
        self.app = parent_app
        self.test_cards = self.app.get_cards_with_segments()
        self.current_question_index = 0
        self.score = 0
        self.total_questions = min(len(self.test_cards), 10)  # Tối đa 10 câu
        self.questions = []
        self.current_video_path = None
        self.video_player = None

        # Tạo cửa sổ
        self.create_window()

        # Tạo giao diện
        self.create_interface()

        # Tạo câu hỏi
        self.generate_questions()

        # Hiển thị câu hỏi đầu tiên
        self.show_current_question()

    def create_window(self):
        """Tạo cửa sổ test"""
        self.window = tk.Toplevel(self.app.root)
        self.window.title("Flashcard Test Mode")
        # Lấy chiều cao màn hình, trừ đi taskbar và window decorations (khoảng 80-100px)
        screen_height = self.window.winfo_screenheight() - 300
        self.window.geometry(f"800x{screen_height}")
        # Đặt cửa sổ ở vị trí trên cùng để đảm bảo không bị che
        self.window.geometry(f"800x{screen_height}+100+0")
        self.window.transient(self.app.root)
        self.window.grab_set()

        # Apply theme
        colors = self.app.theme_colors[self.app.current_theme]
        self.window.configure(bg=colors["bg"])
        # Bind window close (X) to ensure video stops and resources are released
        try:
            self.window.protocol("WM_DELETE_WINDOW", self._on_window_close)
        except Exception:
            pass

    def create_interface(self):
        """Tạo giao diện test"""
        colors = self.app.theme_colors[self.app.current_theme]

        # Header frame
        header_frame = tk.Frame(self.window, bg=colors["bg"])
        header_frame.pack(fill=tk.X, padx=10, pady=10)

        self.progress_label = tk.Label(header_frame, text="Question 1/10", 
                                     font=("Arial", 14, "bold"), 
                                     bg=colors["bg"], fg=colors["fg"])
        self.progress_label.pack(side=tk.LEFT)

        self.score_label = tk.Label(header_frame, text="Score: 0/0", 
                                  font=("Arial", 12), 
                                  bg=colors["bg"], fg=colors["fg"])
        self.score_label.pack(side=tk.RIGHT)

        # Question frame
        question_frame = tk.Frame(self.window, bg=colors["frame_bg"], relief=tk.RAISED, bd=2)
        question_frame.pack(fill=tk.X, padx=10, pady=10)

        instruction_label = tk.Label(question_frame, text="Fill in the blank:", 
                                   font=("Arial", 12, "bold"), 
                                   bg=colors["frame_bg"], fg=colors["fg"])
        instruction_label.pack(pady=10)

        self.question_text = tk.Label(question_frame, text="", 
                                    font=("Arial", 16), 
                                    bg=colors["frame_bg"], fg=colors["text_fg"],
                                    wraplength=750, justify=tk.CENTER)
        self.question_text.pack(pady=20)

        # Video frame - tăng height và cho phép expand
        self.video_frame = tk.Frame(self.window, bg=colors["bg"], height=300)
        self.video_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.video_frame.pack_propagate(False)

        self.video_label = tk.Label(self.video_frame, text="Video sẽ hiển thị ở đây", 
                                  bg=colors["frame_bg"], fg=colors["fg"],
                                  font=("Arial", 12))
        self.video_label.pack(expand=True, fill=tk.BOTH)

        # Answer frame
        answer_frame = tk.Frame(self.window, bg=colors["bg"])
        answer_frame.pack(fill=tk.X, padx=10, pady=20)

        answer_instruction = tk.Label(answer_frame, text="Choose the correct answer:", 
                                    font=("Arial", 12, "bold"), 
                                    bg=colors["bg"], fg=colors["fg"])
        answer_instruction.pack(pady=(0, 10))

        # Answer buttons container
        self.answer_buttons_frame = tk.Frame(answer_frame, bg=colors["bg"])
        self.answer_buttons_frame.pack()

        # Navigation frame
        nav_frame = tk.Frame(self.window, bg=colors["bg"])
        nav_frame.pack(fill=tk.X, padx=10, pady=10)

        self.next_btn = ttk.Button(nav_frame, text="Next Question", command=self.next_question)
        self.next_btn.pack(side=tk.RIGHT, padx=5)
        self.next_btn.config(state=tk.DISABLED)

        skip_btn = ttk.Button(nav_frame, text="Skip", command=self.skip_question)
        skip_btn.pack(side=tk.RIGHT, padx=5)

        exit_btn = ttk.Button(nav_frame, text="Exit Test", command=self.exit_test)
        exit_btn.pack(side=tk.LEFT)

        refresh_btn = ttk.Button(nav_frame, text="🔄 Refresh", command=self.refresh_test_data)
        refresh_btn.pack(side=tk.LEFT, padx=5)

    def generate_questions(self):
        """Tạo danh sách câu hỏi"""
        import random

        # Trộn cards và lấy số lượng cần thiết
        shuffled_cards = random.sample(self.test_cards, self.total_questions)

        for card in shuffled_cards:
            question = self.create_question_from_card(card)
            if question:
                self.questions.append(question)

    def create_question_from_card(self, card):
        """Tạo câu hỏi từ một card"""
        import random

        try:
            # Lấy segments data
            segments_data = card.get("selectedSegments", {})
            all_segments = segments_data.get("all_segments", [])
            selected_indices = segments_data.get("selected_indices", [])
            selected_text = segments_data.get("selected_text", [])

            if not selected_text:
                return None

            # Tìm số thứ tự card trong danh sách gốc
            card_index = self.get_card_index_in_original_list(card)

            # Chọn ngẫu nhiên một segment để ẩn
            hidden_segment = random.choice(selected_text)

            # Tạo text với lỗ trống sử dụng position-based approach
            display_text = self.create_text_with_blank(segments_data, hidden_segment)

            # Tạo đáp án - truyền segments của card hiện tại để có context tốt hơn
            answer_options, correct_index = self.generate_answer_options(hidden_segment, segments_data)

            # Tìm video path từ card - thử nhiều keys khác nhau
            video_path = ""
            for key in ["video_path", "gifUrl", "videoUrl"]:
                if card.get(key):
                    video_path = card.get(key)
                    break

            # Nếu không có video_path, thử lấy từ video_list
            if not video_path and card.get("video_list"):
                video_list = card.get("video_list", [])
                if video_list and len(video_list) > 0:
                    video_path = video_list[0]  # Lấy video đầu tiên

            return {
                "card": card,
                "card_index": card_index,
                "display_text": display_text,
                "correct_answer": hidden_segment,
                "answer_options": answer_options,
                "correct_index": correct_index,
                "video_path": video_path
            }

        except Exception as e:
            print(f"Lỗi khi tạo câu hỏi từ card: {e}")
            return None

    def create_text_with_blank(self, segments_data, hidden_segment):
        """Tạo text với lỗ trống thay thế segment được ẩn - sử dụng position-based approach"""
        # Lấy original text và selected segments với positions
        original_text = segments_data.get("original_text", "")
        selected_segments = segments_data.get("selected_segments", [])

        if not original_text or not selected_segments:
            # Fallback về method cũ nếu không có position data
            all_segments = segments_data.get("all_segments", [])
            selected_indices = segments_data.get("selected_indices", [])
            selected_text = segments_data.get("selected_text", [])
            return self.create_text_with_blank_old(all_segments, selected_indices, selected_text, hidden_segment)

        # Tìm segment position của hidden_segment
        hidden_segment_pos = None
        for segment in selected_segments:
            if segment["text"] == hidden_segment:
                hidden_segment_pos = segment
                break

        if not hidden_segment_pos:
            return original_text  # Không tìm thấy segment, trả về text gốc

        # Tạo text với lỗ trống tại đúng vị trí
        start = hidden_segment_pos["start"]
        end = hidden_segment_pos["end"]

        # Tạo underscores với độ dài bằng text gốc
        underscores = "_" * (end - start)

        # Thay thế đúng vị trí trong original text
        question_text = original_text[:start] + underscores + original_text[end:]

        # Debug logging
        print(f"DEBUG Position-based question generation:")
        print(f"  Original text: '{original_text}'")
        print(f"  Hidden segment: '{hidden_segment}' at position {start}-{end}")
        print(f"  Question text: '{question_text}'")

        return question_text

    def create_text_with_blank_old(self, all_segments, selected_indices, selected_text, hidden_segment):
        """Method cũ để backward compatibility"""
        try:
            hidden_text_index = selected_text.index(hidden_segment)
            hidden_segment_index = selected_indices[hidden_text_index]
        except (ValueError, IndexError):
            try:
                hidden_segment_index = all_segments.index(hidden_segment)
            except ValueError:
                hidden_segment_index = 0

        display_segments = all_segments.copy()
        display_segments[hidden_segment_index] = "_____"

        return "".join(display_segments)

    def get_card_index_in_original_list(self, target_card):
        """Tìm số thứ tự card trong danh sách gốc"""
        try:
            # Lấy text từ target card - thử nhiều keys khác nhau
            target_text = ""
            for key in ["original_text", "originalText", "original", "front"]:
                if target_card.get(key):
                    target_text = target_card.get(key)
                    break

            if not target_text:
                print("Không tìm thấy text trong target card")
                return 0

            print(f"Tìm kiếm card với text: '{target_text[:50]}...'")

            # Tìm trong danh sách gốc
            for i, card in enumerate(self.app.flashcards):
                # Thử nhiều keys khác nhau cho card gốc
                card_text = ""
                for key in ["original_text", "originalText", "original", "front"]:
                    if card.get(key):
                        card_text = card.get(key)
                        break

                if card_text == target_text:
                    print(f"Tìm thấy card tại index {i+1}")
                    return i + 1  # Trả về số thứ tự từ 1

            print("Không tìm thấy card trong danh sách gốc")
            return 0  # Không tìm thấy

        except Exception as e:
            print(f"Lỗi khi tìm card index: {e}")
            return 0

    def generate_answer_options(self, correct_answer, current_card_segments=None):
        """Tạo 4 đáp án (1 đúng + 3 sai) - ưu tiên segments từ card hiện tại"""
        import random

        # Thu thập segments từ card hiện tại trước
        current_wrong_answers = []
        if current_card_segments:
            current_segments = current_card_segments.get("selected_text", [])
            current_wrong_answers = [seg for seg in current_segments if seg != correct_answer]

        # Thu thập tất cả segments từ các cards khác nếu cần thêm
        all_segments = []
        for card in self.test_cards:
            segments_data = card.get("selectedSegments", {})
            selected_text = segments_data.get("selected_text", [])
            all_segments.extend(selected_text)

        # Loại bỏ đáp án đúng và lấy unique segments
        other_wrong_answers = list(set([seg for seg in all_segments if seg != correct_answer and seg not in current_wrong_answers]))

        # Ưu tiên đáp án sai từ card hiện tại, sau đó từ cards khác
        wrong_answers = current_wrong_answers + other_wrong_answers

        # Nếu không đủ đáp án sai, tạo thêm dummy answers
        if len(wrong_answers) < 3:
            dummy_answers = ["選択肢A", "選択肢B", "選択肢C", "選択肢D", "選択肢E"]
            for dummy in dummy_answers:
                if dummy != correct_answer and dummy not in wrong_answers:
                    wrong_answers.append(dummy)
                if len(wrong_answers) >= 3:
                    break

        # Chọn 3 đáp án sai
        selected_wrong = random.sample(wrong_answers, min(3, len(wrong_answers)))

        # Tạo danh sách 4 đáp án và trộn
        all_options = [correct_answer] + selected_wrong
        random.shuffle(all_options)

        # Tìm vị trí đáp án đúng
        correct_index = all_options.index(correct_answer)

        return all_options, correct_index

    def show_current_question(self):
        """Hiển thị câu hỏi hiện tại"""
        if self.current_question_index >= len(self.questions):
            self.show_final_result()
            return

        question = self.questions[self.current_question_index]

        # Cập nhật progress với số thứ tự card
        card_index = question.get("card_index", 0)
        if card_index > 0:
            progress_text = f"Question {self.current_question_index + 1}/{len(self.questions)} (Card #{card_index})"
        else:
            progress_text = f"Question {self.current_question_index + 1}/{len(self.questions)}"
        self.progress_label.config(text=progress_text)

        # Hiển thị câu hỏi
        self.question_text.config(text=question["display_text"])

        # Hiển thị video
        self.setup_video(question["video_path"])

        # Tạo answer buttons
        self.create_answer_buttons(question["answer_options"])

        # Reset next button
        self.next_btn.config(state=tk.DISABLED)

    def setup_video(self, video_path):
        """Setup video player tương tự như trong flashcard app"""
        # Clear current video
        for widget in self.video_frame.winfo_children():
            widget.destroy()

        colors = self.app.theme_colors[self.app.current_theme]

        if not video_path:
            # Không có video
            no_video = tk.Label(self.video_frame, text="No video available", 
                              bg=colors["frame_bg"], fg=colors["fg"],
                              font=("Arial", 12))
            no_video.pack(expand=True)
            return

        # Xử lý đường dẫn video - chuyển đổi path nếu cần
        resolved_video_path = self.resolve_video_path(video_path)

        if not resolved_video_path or not os.path.exists(resolved_video_path):
            # Video không tồn tại
            no_video = tk.Label(self.video_frame, 
                              text=f"Video not found: {os.path.basename(video_path)}", 
                              bg=colors["frame_bg"], fg=colors["fg"],
                              font=("Arial", 10))
            no_video.pack(expand=True)
            return

        # Lưu đường dẫn video hiện tại
        self.current_video_path = resolved_video_path

        # Sử dụng VLC để phát video như trong app chính
        try:
            self._setup_test_video_vlc(resolved_video_path)
        except Exception as e:
            print(f"Lỗi khi setup VLC video: {e}")
            # Fallback: hiển thị thông tin video
            video_info = tk.Label(self.video_frame, 
                                text=f"Video: {os.path.basename(resolved_video_path)}\n(Click to play externally)", 
                                bg=colors["frame_bg"], fg=colors["fg"],
                                font=("Arial", 10),
                                cursor="hand2")
            video_info.pack(expand=True)
            video_info.bind("<Button-1>", lambda e: self.open_external_video(resolved_video_path))

    def resolve_video_path(self, video_path):
        """Xử lý và tìm đường dẫn video thực tế"""
        if not video_path:
            return None

        # Nếu đã là đường dẫn tuyệt đối và tồn tại
        if os.path.isabs(video_path) and os.path.exists(video_path):
            return video_path

        # Thử đường dẫn tương đối từ thư mục script
        script_dir = os.path.dirname(os.path.realpath(__file__))
        relative_path = os.path.join(script_dir, video_path)
        if os.path.exists(relative_path):
            return relative_path

        # Thử trong thư mục videos
        videos_path = os.path.join(script_dir, "videos", os.path.basename(video_path))
        if os.path.exists(videos_path):
            return videos_path

        # Thử đường dẫn gốc
        if os.path.exists(video_path):
            return video_path

        print(f"Không tìm thấy video: {video_path}")
        return None

    def _setup_test_video_vlc(self, video_path):
        """Setup VLC video player cho test mode"""
        # Import VLC nếu có
        try:
            import vlc
            VLC_AVAILABLE = True
        except ImportError:
            VLC_AVAILABLE = False
            raise Exception("VLC not available")

        print(f"Setting up VLC for test video: {video_path}")

        # Tạo frame chứa controls video - đặt ở trên cùng
        self.video_controls_frame = ttk.Frame(self.video_frame)
        self.video_controls_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 5))

        # Frame cho các nút điều khiển - compact layout
        controls_btn_frame = ttk.Frame(self.video_controls_frame)
        controls_btn_frame.pack(side=tk.LEFT)

        # Nút play/pause video (nhỏ hơn cho test mode)
        self.test_play_pause_btn = ttk.Button(
            controls_btn_frame,
            text="▶️",
            command=self._toggle_test_vlc_play_pause,
            width=3
        )
        self.test_play_pause_btn.pack(side=tk.LEFT, padx=2)

        # Nút restart video
        restart_btn = ttk.Button(
            controls_btn_frame,
            text="🔄",
            command=self._restart_test_vlc_video,
            width=3
        )
        restart_btn.pack(side=tk.LEFT, padx=2)

        # Nút mở video trong trình phát bên ngoài
        open_external_btn = ttk.Button(
            controls_btn_frame,
            text="🔊",
            command=lambda: self.open_external_video(video_path),
            width=3
        )
        open_external_btn.pack(side=tk.LEFT, padx=2)

        # Tạo nhãn hiển thị thông tin video (bên phải)
        self.test_video_info = ttk.Label(
            self.video_controls_frame, 
            text=f"{os.path.basename(video_path)}", 
            font=("Arial", 8)
        )
        self.test_video_info.pack(side=tk.RIGHT, padx=5)

        # Tạo frame cho video VLC - responsive sizing
        self.test_vlc_frame = tk.Frame(self.video_frame, bg='black')
        self.test_vlc_frame.pack(expand=True, fill=tk.BOTH, padx=5, pady=5)

        # Bind resize event để cập nhật video size
        self.test_vlc_frame.bind("<Configure>", self._on_video_frame_resize)

        # Tạo VLC instance
        self.test_vlc_instance = vlc.Instance(['--no-video-title-show', '--quiet'])
        self.test_vlc_player = self.test_vlc_instance.media_player_new()

        # Load media
        media = self.test_vlc_instance.media_new(video_path)
        self.test_vlc_player.set_media(media)

        # Embed vào frame
        if platform.system() == 'Windows':
            self.test_vlc_player.set_hwnd(self.test_vlc_frame.winfo_id())
        elif platform.system() == 'Linux':
            self.test_vlc_player.set_xwindow(self.test_vlc_frame.winfo_id())
        elif platform.system() == 'Darwin':  # macOS
            self.test_vlc_player.set_nsobject(self.test_vlc_frame.winfo_id())

        # Set video to fit frame size
        self._resize_video_to_fit()

        # Auto play video
        self.test_vlc_player.play()
        self.test_is_video_playing = True

        print("VLC video setup completed for test mode")

    def _on_video_frame_resize(self, event):
        """Xử lý khi video frame thay đổi kích thước"""
        if hasattr(self, 'test_vlc_player') and self.test_vlc_player:
            # Delay resize để tránh nhiều calls liên tiếp
            self.window.after(100, self._resize_video_to_fit)

    def _resize_video_to_fit(self):
        """Resize video để vừa với frame"""
        try:
            if hasattr(self, 'test_vlc_frame') and self.test_vlc_frame:
                # Force update frame size
                self.test_vlc_frame.update_idletasks()

                # Get current frame dimensions
                frame_width = self.test_vlc_frame.winfo_width()
                frame_height = self.test_vlc_frame.winfo_height()

                print(f"Resizing video to fit frame: {frame_width}x{frame_height}")

                # Ensure minimum size
                if frame_width < 100:
                    frame_width = 400
                if frame_height < 100:
                    frame_height = 200

                # Update VLC player size nếu có thể
                if hasattr(self, 'test_vlc_player') and self.test_vlc_player:
                    # VLC sẽ tự động scale video để fit container
                    pass

        except Exception as e:
            print(f"Error resizing video: {e}")

    def _toggle_test_vlc_play_pause(self):
        """Toggle play/pause cho test video"""
        try:
            if hasattr(self, 'test_vlc_player') and self.test_vlc_player:
                if self.test_is_video_playing:
                    self.test_vlc_player.pause()
                    self.test_play_pause_btn.config(text="▶️")
                    self.test_is_video_playing = False
                else:
                    self.test_vlc_player.play()
                    self.test_play_pause_btn.config(text="⏸️")
                    self.test_is_video_playing = True
        except Exception as e:
            print(f"Error toggling test video: {e}")

    def _restart_test_vlc_video(self):
        """Restart test video từ đầu"""
        try:
            if hasattr(self, 'test_vlc_player') and self.test_vlc_player:
                self.test_vlc_player.stop()
                self.test_vlc_player.play()
                self.test_play_pause_btn.config(text="⏸️")
                self.test_is_video_playing = True
        except Exception as e:
            print(f"Error restarting test video: {e}")

    def _stop_test_video(self):
        """Dừng và giải phóng tài nguyên video của TestWindow (VLC hoặc fallback)."""
        try:
            # Stop and release VLC test player if present
            if hasattr(self, 'test_vlc_player') and self.test_vlc_player:
                try:
                    self.test_vlc_player.stop()
                except Exception:
                    pass
                try:
                    self.test_vlc_player.release()
                except Exception:
                    pass
                self.test_vlc_player = None

            if hasattr(self, 'test_vlc_instance') and self.test_vlc_instance:
                try:
                    self.test_vlc_instance.release()
                except Exception:
                    pass
                self.test_vlc_instance = None

            # Stop OpenCV capture fallback if used
            if hasattr(self, 'video_cap') and self.video_cap is not None:
                try:
                    self.video_cap.release()
                except Exception:
                    pass
                self.video_cap = None

            # Stop any thread updating test video frames (best-effort)
            if hasattr(self, 'test_video_thread') and getattr(self, 'test_video_thread') is not None:
                try:
                    self.test_video_thread = None
                except Exception:
                    pass

            # Stop any audio playback used in test mode
            try:
                if hasattr(self, 'test_audio_playing') and self.test_audio_playing:
                    try:
                        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                            pygame.mixer.music.stop()
                    except Exception:
                        pass
                    self.test_audio_playing = False
            except Exception:
                pass

            # Clear video UI frame
            try:
                if hasattr(self, 'test_vlc_frame') and self.test_vlc_frame:
                    for w in list(self.test_vlc_frame.winfo_children()):
                        try:
                            w.destroy()
                        except Exception:
                            pass
                # Also clear generic video_frame if used
                if hasattr(self, 'video_frame') and self.video_frame:
                    for w in list(self.video_frame.winfo_children()):
                        try:
                            w.destroy()
                        except Exception:
                            pass
            except Exception:
                pass

            # Reset flags
            self.test_is_video_playing = False

        except Exception as e:
            print(f"Error stopping test video: {e}")

    def open_external_video(self, video_path):
        """Mở video trong trình phát bên ngoài"""
        try:
            if platform.system() == 'Windows':
                os.startfile(video_path)
            elif platform.system() == 'Darwin':  # macOS
                os.system(f'open "{video_path}"')
            elif platform.system() == 'Linux':
                os.system(f'xdg-open "{video_path}"')
        except Exception as e:
            print(f"Cannot open external video: {e}")
            messagebox.showerror("Error", f"Cannot open video externally: {str(e)}")

    def create_answer_buttons(self, options):
        """Tạo các nút đáp án"""
        # Clear existing buttons
        for widget in self.answer_buttons_frame.winfo_children():
            widget.destroy()

        colors = self.app.theme_colors[self.app.current_theme]

        # Tạo 2 hàng x 2 cột
        for i, option in enumerate(options):
            row = i // 2
            col = i % 2

            btn_frame = tk.Frame(self.answer_buttons_frame, bg=colors["bg"])
            btn_frame.grid(row=row, column=col, padx=10, pady=5, sticky="ew")

            option_letter = chr(65 + i)  # A, B, C, D
            btn_text = f"[{option_letter}] {option}"

            btn = tk.Button(btn_frame, text=btn_text, 
                          font=("Arial", 12), width=25, height=2,
                          bg=colors["button_bg"], fg=colors["button_fg"],
                          command=lambda idx=i: self.select_answer(idx))
            btn.pack(fill=tk.X)

        # Configure grid weights
        self.answer_buttons_frame.grid_columnconfigure(0, weight=1)
        self.answer_buttons_frame.grid_columnconfigure(1, weight=1)

    def select_answer(self, selected_index):
        """Xử lý khi người dùng chọn đáp án"""
        question = self.questions[self.current_question_index]
        colors = self.app.theme_colors[self.app.current_theme]

        # Disable all buttons
        for i, widget in enumerate(self.answer_buttons_frame.winfo_children()):
            btn = widget.winfo_children()[0]  # Button inside frame
            btn.config(state=tk.DISABLED)

            if i == question["correct_index"]:
                # Đáp án đúng - màu xanh
                btn.config(bg="lightgreen")
            elif i == selected_index:
                # Đáp án sai được chọn - màu đỏ
                btn.config(bg="lightcoral")

        # Cập nhật điểm
        if selected_index == question["correct_index"]:
            self.score += 1

        self.score_label.config(text=f"Score: {self.score}/{self.current_question_index + 1}")

        # Hiển thị thông tin segment cho đáp án đúng và sai
        self.show_answer_explanations(question, selected_index)

        # Enable next button
        self.next_btn.config(state=tk.NORMAL)

    def show_answer_explanations(self, question, selected_index):
        """Hiển thị thông tin chi tiết về đáp án đúng và sai với hán việt, romaji, nghĩa"""
        try:
            colors = self.app.theme_colors[self.app.current_theme]

            # Tìm card gốc để lấy segment meanings
            original_card = question.get("card")
            if not original_card:
                return

            segment_meanings = original_card.get("segmentMeanings", {})
            edited_segments = original_card.get("editedSegments", {})

            # Tạo hoặc cập nhật explanation frame
            if hasattr(self, 'explanation_frame'):
                self.explanation_frame.destroy()

            self.explanation_frame = tk.Frame(self.window, bg=colors["bg"], relief=tk.SUNKEN, borderwidth=2)
            self.explanation_frame.pack(fill=tk.X, padx=10, pady=(10, 0))

            # Title
            title_label = tk.Label(self.explanation_frame, text="📖 Thông tin chi tiết:", 
                                 font=("Arial", 12, "bold"), bg=colors["bg"], fg=colors["fg"])
            title_label.pack(anchor=tk.W, padx=10, pady=(10, 5))

            # Đáp án đúng
            correct_answer = question["answer_options"][question["correct_index"]]
            self.create_segment_explanation(self.explanation_frame, correct_answer, "✅ ĐÁP ÁN ĐÚNG", 
                                          segment_meanings, edited_segments, "lightgreen", colors)

            # Đáp án đã chọn nếu sai
            if selected_index != question["correct_index"]:
                selected_answer = question["answer_options"][selected_index]
                self.create_segment_explanation(self.explanation_frame, selected_answer, "❌ ĐÁP ÁN ĐÃ CHỌN", 
                                              segment_meanings, edited_segments, "lightcoral", colors)

        except Exception as e:
            print(f"Lỗi khi hiển thị thông tin đáp án: {e}")
            import traceback
            traceback.print_exc()

    def create_segment_explanation(self, parent_frame, segment, title, segment_meanings, edited_segments, bg_color, colors):
        """Tạo thông tin chi tiết cho một segment"""
        try:
            # Container frame
            container = tk.Frame(parent_frame, bg=bg_color, relief=tk.RAISED, borderwidth=1)
            container.pack(fill=tk.X, padx=10, pady=5)

            # Title
            title_label = tk.Label(container, text=title, font=("Arial", 10, "bold"), 
                                 bg=bg_color, fg="black")
            title_label.pack(anchor=tk.W, padx=5, pady=(5, 0))

            # Segment text
            segment_label = tk.Label(container, text=f"Từ: {segment}", 
                                   font=("Arial", 11, "bold"), bg=bg_color, fg="darkblue")
            segment_label.pack(anchor=tk.W, padx=5)

            # Normalize segment để lấy thông tin
            normalized_segment = self.app._normalize_segment_for_display(segment)

            # Lấy thông tin đã chỉnh sửa hoặc tạo mới
            if normalized_segment in edited_segments:
                hanviet = edited_segments[normalized_segment]['hanviet']
                romaji = edited_segments[normalized_segment]['romaji']
                display_word = edited_segments[normalized_segment]['word']
            else:
                hanviet = self.app._get_hanviet_for_word(normalized_segment)
                romaji = self.app._get_romaji_for_word(normalized_segment)
                display_word = normalized_segment

            # Hiển thị hán việt
            if hanviet and hanviet != "N/A":
                hanviet_label = tk.Label(container, text=f"Hán Việt: [{hanviet}]", 
                                       font=("Arial", 10), bg=bg_color, fg="darkred")
                hanviet_label.pack(anchor=tk.W, padx=5)

            # Hiển thị romaji
            if romaji and romaji != display_word:
                romaji_label = tk.Label(container, text=f"Romaji: {romaji}", 
                                      font=("Arial", 10), bg=bg_color, fg="green")
                romaji_label.pack(anchor=tk.W, padx=5)

            # Hiển thị nghĩa nếu có
            meaning = segment_meanings.get(normalized_segment) or segment_meanings.get(segment)
            if meaning and meaning.strip() and meaning != "(có thể nhập liệu ở đây)":
                meaning_label = tk.Label(container, text=f"Nghĩa: {meaning}", 
                                       font=("Arial", 10), bg=bg_color, fg="black", 
                                       wraplength=400, justify=tk.LEFT)
                meaning_label.pack(anchor=tk.W, padx=5, pady=(0, 5))
            else:
                no_meaning_label = tk.Label(container, text="Nghĩa: (chưa có nghĩa được nhập)", 
                                          font=("Arial", 10), bg=bg_color, fg="gray")
                no_meaning_label.pack(anchor=tk.W, padx=5, pady=(0, 5))

        except Exception as e:
            print(f"Lỗi khi tạo thông tin segment '{segment}': {e}")

    def next_question(self):
        """Chuyển sang câu hỏi tiếp theo"""
        # Clear explanation frame if exists
        if hasattr(self, 'explanation_frame'):
            self.explanation_frame.destroy()

        # Ensure any playing test video is stopped before navigating
        try:
            if hasattr(self, '_stop_test_video'):
                self._stop_test_video()
        except Exception:
            pass

        self.current_question_index += 1
        self.show_current_question()

    def skip_question(self):
        """Bỏ qua câu hỏi hiện tại"""
        # Clear explanation frame if exists
        if hasattr(self, 'explanation_frame'):
            self.explanation_frame.destroy()

        # Stop current test video before skipping
        try:
            if hasattr(self, '_stop_test_video'):
                self._stop_test_video()
        except Exception:
            pass

        self.score_label.config(text=f"Score: {self.score}/{self.current_question_index + 1}")
        self.next_question()

    def show_final_result(self):
        """Hiển thị kết quả cuối cùng"""
        percentage = (self.score / len(self.questions)) * 100 if self.questions else 0

        result_msg = f"Test Completed!\n\n"
        result_msg += f"Score: {self.score}/{len(self.questions)}\n"
        result_msg += f"Percentage: {percentage:.1f}%\n\n"

        if percentage >= 80:
            result_msg += "Excellent! 🎉"
        elif percentage >= 60:
            result_msg += "Good job! 👍"
        else:
            result_msg += "Keep practicing! 📚"

        messagebox.showinfo("Test Results", result_msg)
        self.exit_test()

    def refresh_test_data(self):
        """Làm mới dữ liệu test với cards và segments mới"""
        try:
            # Lấy lại cards với segments từ app chính
            new_test_cards = self.app.get_cards_with_segments()

            if len(new_test_cards) < 2:
                messagebox.showwarning("Insufficient Data", 
                                     "Cần ít nhất 2 cards có text segments để tạo test.\n"
                                     f"Hiện tại chỉ có {len(new_test_cards)} cards phù hợp.")
                return

            # Cập nhật danh sách cards
            self.test_cards = new_test_cards

            # Reset các biến test
            self.current_question_index = 0
            self.score = 0
            self.total_questions = min(len(self.test_cards), 10)
            self.questions = []

            # Tạo lại câu hỏi
            self.generate_questions()

            # Hiển thị câu hỏi đầu tiên
            if self.questions:
                self.show_current_question()
                messagebox.showinfo("Refresh Complete", 
                                  f"Đã cập nhật dữ liệu test với {len(self.test_cards)} cards.\n"
                                  f"Tổng cộng {len(self.questions)} câu hỏi mới.")
            else:
                messagebox.showwarning("No Questions", "Không thể tạo câu hỏi từ dữ liệu hiện tại.")

        except Exception as e:
            messagebox.showerror("Refresh Error", f"Lỗi khi refresh dữ liệu: {str(e)}")
            print(f"Lỗi refresh: {e}")
            import traceback
            traceback.print_exc()

    def exit_test(self):
        """Thoát khỏi test"""
        # Use centralized stop helper to clean up video/audio resources
        try:
            if hasattr(self, '_stop_test_video'):
                self._stop_test_video()
        except Exception as e:
            print(f"Error cleaning up video on exit: {e}")

        try:
            self.window.destroy()
        except Exception:
            pass

    def _on_window_close(self):
        """Handler for window close (X) to ensure cleanup then close."""
        try:
            if hasattr(self, '_stop_test_video'):
                self._stop_test_video()
        except Exception as e:
            print(f"Error during window close cleanup: {e}")
        try:
            self.window.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    root = tk.Tk()
    app = FlashcardApp(root)
    root.mainloop()