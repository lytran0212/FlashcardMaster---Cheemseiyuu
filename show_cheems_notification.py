"""
Mô-đun hiển thị thông báo từ Cheemsmee - một biểu tượng động lực
"""
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os

def show_notification(parent):
    """Hiển thị thông báo Cheemsmee khi nhấn vào biểu tượng"""
    # Tạo cửa sổ thông báo mới
    cheems_window = tk.Toplevel(parent)
    cheems_window.title("BIẾN ƯỚC MƠ CỦA BẠN THÀNH SỰ THẬT CÙNG CHEEMSMEE")
    cheems_window.transient(parent)  # Làm cho cửa sổ này phụ thuộc vào cửa sổ chính
    
    # Thiết lập kích thước và vị trí
    window_width = 550
    window_height = 250
    x = parent.winfo_rootx() + (parent.winfo_width() - window_width) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - window_height) // 2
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

    content_label = ttk.Label(
        main_frame,
        text="【　実はこのノ-トは　作成された者に　応援する為に　作られました。】",
        font=("Arial", 11,"bold"),
        foreground="#FF5733",
        wraplength=500,
        justify="center"
    )
    content_label.pack(pady=(0, 20))



    
    # Nút đóng
    close_btn = ttk.Button(main_frame, text="Tiếp tục luyện tập!", command=cheems_window.destroy)
    close_btn.pack(pady=(10, 0))