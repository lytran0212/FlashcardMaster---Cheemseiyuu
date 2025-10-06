"""
Script để tạo icon Cheems đơn giản cho dự án
"""

from PIL import Image, ImageDraw
import os

def create_cheems_icon(size=512):
    # Tạo hình ảnh vuông với nền trong suốt
    img = Image.new('RGBA', (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    
    # Màu vàng đặc trưng của Cheems
    cheems_yellow = (255, 205, 97)
    cheems_orange = (241, 142, 28)
    cheems_nose = (50, 50, 50)
    
    # Vẽ khuôn mặt Cheems (hình tròn vàng)
    padding = size // 8
    face_size = size - 2 * padding
    draw.ellipse([padding, padding, padding + face_size, padding + face_size], 
                 fill=cheems_yellow)
    
    # Vẽ mũi
    nose_size = size // 8
    nose_x = size // 2 - nose_size // 2
    nose_y = size // 2 + size // 16
    draw.ellipse([nose_x, nose_y, nose_x + nose_size, nose_y + nose_size], 
                 fill=cheems_nose)
    
    # Vẽ mắt
    eye_size = size // 10
    eye_padding = size // 6
    # Mắt trái
    draw.ellipse([size // 2 - eye_padding - eye_size, size // 2 - eye_size // 2,
                 size // 2 - eye_padding, size // 2 + eye_size // 2], 
                 fill=cheems_nose)
    # Mắt phải
    draw.ellipse([size // 2 + eye_padding, size // 2 - eye_size // 2,
                 size // 2 + eye_padding + eye_size, size // 2 + eye_size // 2], 
                 fill=cheems_nose)
    
    # Vẽ đường viền để tăng độ nổi bật
    outline_width = max(1, size // 100)
    draw.ellipse([padding, padding, padding + face_size, padding + face_size], 
                 outline=cheems_orange, width=outline_width)
    
    return img

def main():
    # Tạo icon
    icon = create_cheems_icon(512)
    
    # Lưu icon vào thư mục gốc
    icon_path = 'generated-icon.png'
    icon.save(icon_path)
    print(f"Icon đã được tạo và lưu tại: {os.path.abspath(icon_path)}")

if __name__ == '__main__':
    main()