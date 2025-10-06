"""
Script để chạy phiên bản đơn giản của Cheemsme với icon tùy chỉnh (thay thế feather icon)
Phiên bản này chỉ hiển thị giao diện đơn giản nhưng có icon mới.
"""

import os
import sys
import json
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

class SimpleCheemsmeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cheemsme Learning App")
        self.root.geometry("800x600")
        self.root.minsize(800, 600)
        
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
        
        # Tạo các thành phần giao diện
        self.create_ui()
        
        # Tải dữ liệu
        self.load_dictionary()
    
    def create_ui(self):
        """Tạo giao diện người dùng đơn giản"""
        # Frame chính
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Tiêu đề
        title_label = ttk.Label(
            main_frame, 
            text="CHEEMSME LEARNING APP - DEMO MODE", 
            font=("Arial", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Thêm hình ảnh Cheems
        try:
            script_dir = os.path.dirname(os.path.realpath(__file__))
            cheems_img_path = os.path.join(script_dir, 'images', 'cheemsmee.png')
            
            if os.path.exists(cheems_img_path):
                # Tải hình ảnh
                cheems_img = Image.open(cheems_img_path)
                cheems_img = cheems_img.resize((150, 150), Image.LANCZOS)
                self.cheems_photo = ImageTk.PhotoImage(cheems_img)
                
                # Hiển thị hình ảnh
                cheems_label = ttk.Label(main_frame, image=self.cheems_photo)
                cheems_label.pack(pady=10)
            else:
                print(f"Không tìm thấy hình ảnh tại: {cheems_img_path}")
        except Exception as e:
            print(f"Lỗi khi tải hình ảnh: {e}")
        
        # Thông tin chào mừng
        welcome_text = "Chào mừng đến với Cheemsme Learning App!\n"
        welcome_text += "Đây là phiên bản demo chạy trong môi trường Replit."
        welcome_label = ttk.Label(main_frame, text=welcome_text, font=("Arial", 12))
        welcome_label.pack(pady=10)
        
        # Khung hiển thị thông tin từ điển
        dict_frame = ttk.LabelFrame(main_frame, text="Từ điển Hán-Việt", padding="10")
        dict_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Tạo vùng hiển thị có thanh cuộn
        self.dict_text = tk.Text(dict_frame, height=10, width=50, font=("Arial", 12))
        self.dict_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(dict_frame, command=self.dict_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.dict_text.config(yscrollcommand=scrollbar.set)
        
        # Các tính năng chính
        features_frame = ttk.LabelFrame(main_frame, text="Tính năng chính", padding="10")
        features_frame.pack(fill=tk.X, pady=10)
        
        features_text = """1. Hỗ trợ học từ vựng tiếng Nhật qua flashcard
2. Hiển thị phiên âm Romaji có màu theo loại từ
3. Hiển thị âm Hán-Việt cho Kanji
4. Quay màn hình/ghi âm để học ngoại ngữ hiệu quả
5. Tùy chỉnh vùng quay màn hình (10 vùng định sẵn + vùng tùy chọn)"""
        
        features_label = ttk.Label(features_frame, text=features_text, font=("Arial", 11))
        features_label.pack(anchor=tk.W, padx=10, pady=5)
        
        # Lưu ý
        note_text = "Lưu ý: Phiên bản đầy đủ cần chạy trên môi trường desktop có X server\n"
        note_text += "Vui lòng tải về và chạy trên máy cục bộ để sử dụng đầy đủ các tính năng."
        note_label = ttk.Label(main_frame, text=note_text, font=("Arial", 10, "italic"))
        note_label.pack(pady=10)
        
        # Nút thoát
        exit_button = ttk.Button(main_frame, text="Thoát", command=self.root.destroy)
        exit_button.pack(pady=10)
    
    def load_dictionary(self):
        """Tải từ điển Hán-Việt và hiển thị thông tin"""
        try:
            script_dir = os.path.dirname(os.path.realpath(__file__))
            hanviet_path = os.path.join(script_dir, 'hanviet.json')
            
            if os.path.exists(hanviet_path):
                with open(hanviet_path, 'r', encoding='utf-8') as f:
                    dictionary = json.load(f)
                    
                # Hiển thị thông tin từ điển
                entry_count = len(dictionary)
                self.dict_text.insert(tk.END, f"Đã tải {entry_count} ký tự Hán-Việt.\n\n")
                
                # Hiển thị mẫu
                self.dict_text.insert(tk.END, f"Mẫu 10 ký tự đầu tiên trong từ điển:\n")
                
                items = list(dictionary.items())
                for i, (kanji, hanviet) in enumerate(items[:10]):
                    self.dict_text.insert(tk.END, f"{i+1}. {kanji}: {hanviet}\n")
                
                self.dict_text.config(state=tk.DISABLED)  # Chỉ đọc
            else:
                self.dict_text.insert(tk.END, f"Không tìm thấy file từ điển Hán-Việt")
                print(f"Không tìm thấy file từ điển Hán-Việt tại: {hanviet_path}")
        except Exception as e:
            self.dict_text.insert(tk.END, f"Lỗi khi tải từ điển Hán-Việt: {e}")
            print(f"Lỗi khi tải từ điển Hán-Việt: {e}")

def main():
    try:
        # Khởi tạo Tkinter
        root = tk.Tk()
        app = SimpleCheemsmeApp(root)
        
        # Chạy ứng dụng
        root.mainloop()
    except Exception as e:
        print(f"Lỗi khởi động ứng dụng: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()