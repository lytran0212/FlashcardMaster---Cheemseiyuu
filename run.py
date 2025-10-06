#!/usr/bin/env python3
# Tệp khởi động ứng dụng flashcard

import os
import sys
import tkinter as tk
from tkinter import messagebox

# Biến toàn cục để lưu trạng thái pygame
PYGAME_AVAILABLE = False
PYGAME_MIXER_AVAILABLE = False

# Thử nhập khẩu pygame và tùy chỉnh cho âm thanh
try:
    import pygame
    pygame.init()
    PYGAME_AVAILABLE = True
    print("Pygame initialized successfully")
    
    try:
        pygame.mixer.init()
        PYGAME_MIXER_AVAILABLE = True
        print("Pygame mixer initialized successfully - audio playback available")
    except Exception as mixer_error:
        print(f"Pygame mixer initialization failed: {mixer_error}")
        print("Audio playback will be limited to external players")
        
except ImportError:
    print("Pygame not available - will use alternative methods for audio playback")
except Exception as e:
    print(f"Failed to initialize pygame: {e}")

if __name__ == "__main__":
    # Chạy ứng dụng
    try:
        from flashcard_app import FlashcardApp, PYGAME_AVAILABLE, PYGAME_MIXER_AVAILABLE
        # Đặt biến toàn cục cho flashcard_app
        import flashcard_app
        flashcard_app.PYGAME_AVAILABLE = PYGAME_AVAILABLE
        flashcard_app.PYGAME_MIXER_AVAILABLE = PYGAME_MIXER_AVAILABLE
        
        root = tk.Tk()
        app = FlashcardApp(root)
        root.mainloop()
    except Exception as e:
        # Hiển thị thông báo lỗi
        try:
            # Tạo cửa sổ Tk mới nếu cần
            error_root = tk.Tk()
            error_root.withdraw()
            messagebox.showerror("Error", f"Failed to start application: {str(e)}")
            error_root.destroy()
        except:
            # Hiển thị lỗi trong console nếu không thể tạo cửa sổ thông báo
            pass
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)