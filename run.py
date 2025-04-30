#!/usr/bin/env python3
# Tệp khởi động ứng dụng flashcard

import os
import sys
import subprocess
import importlib.util
import tkinter as tk
from tkinter import messagebox

# Kiểm tra các gói cần thiết
required_packages = [
    'pillow',
    'numpy',
    'pyautogui',
    'imageio',
    'pyscreenrec',
    'pyaudio'
]

def check_package_installed(package_name):
    """Kiểm tra xem gói đã được cài đặt chưa"""
    spec = importlib.util.find_spec(package_name.replace('-', '_').split('>=')[0].split('==')[0])
    return spec is not None

def install_missing_packages():
    """Cài đặt các gói còn thiếu"""
    missing_packages = []
    for package in required_packages:
        if not check_package_installed(package):
            missing_packages.append(package)
    
    if missing_packages:
        print(f"Installing missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing_packages)
            return True
        except Exception as e:
            print(f"Error installing packages: {e}")
            return False
    return True

if __name__ == "__main__":
    # Kiểm tra và cài đặt các gói còn thiếu
    if not install_missing_packages():
        if tk._default_root is None:
            root = tk.Tk()
            root.withdraw()
        messagebox.showerror("Error", "Failed to install required packages. Please install manually: pip install pillow numpy pyautogui imageio pyscreenrec pyaudio")
        sys.exit(1)
    
    # Chạy ứng dụng
    try:
        from flashcard_app import FlashcardApp
        root = tk.Tk()
        app = FlashcardApp(root)
        root.mainloop()
    except Exception as e:
        if tk._default_root is None:
            root = tk.Tk()
            root.withdraw()
        messagebox.showerror("Error", f"Failed to start application: {str(e)}")
        print(f"Error: {e}")
        sys.exit(1)