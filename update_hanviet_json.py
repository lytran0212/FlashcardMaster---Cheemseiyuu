#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Công cụ trích xuất chữ Hán và âm Hán-Việt từ danh sách 2000 chữ kanji và cập nhật vào hanviet.json
"""

import os
import re
import json
import codecs
from pathlib import Path

# Các đường dẫn file
KANJI_LIST_PATH = "attached_assets/663112756-Danh-sach-2000-chữ-kanji.txt"

# Xử lý vấn đề ký tự Unicode trong tên file
def get_safe_path(path):
    # Kiểm tra đường dẫn chính xác
    try:
        if os.path.exists(path):
            return path
    except Exception:
        pass
        
    # Nếu đường dẫn không tồn tại, thử tìm file trong thư mục
    try:
        dir_path = os.path.dirname(path)
        base_name = os.path.basename(path)
        
        # Kiểm tra từng file trong thư mục có chứa 'Danh-sach' và 'kanji'
        for filename in os.listdir(dir_path):
            if 'Danh-sach' in filename and 'kanji' in filename:
                full_path = os.path.join(dir_path, filename)
                print(f"Sử dụng đường dẫn thay thế: {full_path}")
                return full_path
                
        # Nếu không tìm thấy, thử tìm tất cả các file .txt
        for filename in os.listdir(dir_path):
            if filename.endswith('.txt'):
                full_path = os.path.join(dir_path, filename)
                print(f"Sử dụng file .txt đầu tiên: {full_path}")
                return full_path
    except Exception as e:
        print(f"Lỗi khi tìm file thay thế: {e}")
    
    # Trả về đường dẫn gốc nếu không tìm thấy gì
    return path

def load_hanviet_json():
    """Tải file hanviet.json hiện tại"""
    hanviet_paths = [
        "FlashCardMaster/hanviet.json",
        "attached_assets/hanviet.json",
        "hanviet.json"
    ]
    
    for path in hanviet_paths:
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    print(f"Đã tải {path} thành công, có {len(data)} mục")
                    return data, path
        except Exception as e:
            print(f"Lỗi khi tải {path}: {e}")
    
    # Tạo mới nếu không tìm thấy file nào
    return {}, "FlashCardMaster/hanviet.json"

def extract_kanji_hanviet():
    """Trích xuất cặp kanji-hanviet từ file danh sách"""
    kanji_hanviet_pairs = {}
    kanji_path = get_safe_path(KANJI_LIST_PATH)
    
    try:
        # Thử mở với nhiều encoding khác nhau
        encodings = ['utf-8', 'utf-8-sig', 'cp1252', 'latin-1']
        content = None
        
        for encoding in encodings:
            try:
                print(f"Thử mở file với encoding {encoding}...")
                with codecs.open(kanji_path, 'r', encoding=encoding) as f:
                    content = f.read()
                if content:
                    print(f"Đã mở file thành công với encoding {encoding}")
                    break
            except UnicodeDecodeError:
                print(f"Không thể đọc file với encoding {encoding}")
                continue
        
        if not content:
            print(f"Không thể đọc file {kanji_path} với bất kỳ encoding nào")
            return {}
            
        # In ra nội dung đầu file để kiểm tra
        print(f"Nội dung đầu file:\n{content[:500]}...")
        
        # Tìm các cặp chữ Hán và âm Hán Việt
        # Dạng file: 1    日    nhật      mặt trời, ngày, nhật thực, nhật báo              nichi, jitsu
        # Cần lấy cặp chữ Hán (日) và âm Hán-Việt (NHẬT) - cột 3
        
        # Dùng biểu thức mới phù hợp với dạng file
        pattern = r'\d+\s+([\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff])\s+([a-z\u00e0-\u1ef9]+)\s+'
        
        matches = re.findall(pattern, content)
        print(f"Tìm thấy {len(matches)} cặp kanji-hanviet")
        
        for kanji, hanviet in matches:
            # Chuyển đổi âm hán việt viết thường thành in hoa
            hanviet = hanviet.strip().upper()
            kanji_hanviet_pairs[kanji] = hanviet
            print(f"Tìm thấy: {kanji} -> {hanviet}")
            
        # Nếu không tìm thấy gì, thử với một pattern khác
        if not kanji_hanviet_pairs:
            print("Thử với pattern thứ hai...")
            pattern2 = r'([\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff])\s+([a-z\u00e0-\u1ef9]+)'
            matches = re.findall(pattern2, content)
            print(f"Tìm thấy {len(matches)} cặp kanji-hanviet với pattern thứ hai")
            
            for kanji, hanviet in matches:
                hanviet = hanviet.strip().upper()
                kanji_hanviet_pairs[kanji] = hanviet
                print(f"Tìm thấy: {kanji} -> {hanviet}")
            
        # Nếu vẫn chưa tìm thấy, thử một cách khác - tách theo từng dòng
        if not kanji_hanviet_pairs:
            print("Phân tích theo từng dòng...")
            lines = content.strip().split('\n')
            for line in lines:
                # Bỏ qua các dòng rỗng hoặc dòng quá ngắn
                if len(line) < 5:
                    continue
                    
                # Tách các thành phần trong dòng
                parts = [p.strip() for p in re.split(r'\s{2,}', line) if p.strip()]
                if len(parts) >= 3:
                    # Phần đầu tiên là STT, tiếp theo là kanji, sau đó là âm Hán Việt
                    try:
                        if parts[0].isdigit() and len(parts[1]) == 1 and '\u4e00' <= parts[1] <= '\u9fff':
                            kanji = parts[1]
                            hanviet = parts[2].upper()  # Đổi thành chữ hoa
                            kanji_hanviet_pairs[kanji] = hanviet
                            print(f"Tìm thấy từ dòng: {kanji} -> {hanviet}")
                    except Exception as e:
                        print(f"Lỗi khi xử lý dòng '{line}': {e}")
            
            print(f"Tổng cộng tìm thấy {len(kanji_hanviet_pairs)} cặp kanji-hanviet sau khi phân tích dòng")
    
    except Exception as e:
        print(f"Lỗi khi trích xuất kanji-hanviet: {e}")
    
    return kanji_hanviet_pairs

def update_hanviet_json():
    """Cập nhật file hanviet.json với các cặp kanji-hanviet mới"""
    try:
        # Tải file hanviet.json hiện tại
        hanviet_data, hanviet_path = load_hanviet_json()
        initial_count = len(hanviet_data)
        print(f"Số lượng kanji ban đầu: {initial_count}")
        
        # Trích xuất cặp kanji-hanviet từ danh sách 2000 chữ
        new_pairs = extract_kanji_hanviet()
        print(f"Số lượng kanji mới trích xuất: {len(new_pairs)}")
        
        # Cập nhật vào dữ liệu hiện tại
        hanviet_data.update(new_pairs)
        print(f"Số lượng kanji sau khi cập nhật: {len(hanviet_data)}")
        
        # Lưu lại vào file
        with open(hanviet_path, 'w', encoding='utf-8') as f:
            json.dump(hanviet_data, f, ensure_ascii=False, indent=2)
        print(f"Đã lưu dữ liệu vào {hanviet_path}")
        
        # Sao chép vào FlashCardMaster nếu đường dẫn khác
        if hanviet_path != "FlashCardMaster/hanviet.json" and os.path.exists("FlashCardMaster"):
            with open("FlashCardMaster/hanviet.json", 'w', encoding='utf-8') as f:
                json.dump(hanviet_data, f, ensure_ascii=False, indent=2)
            print("Đã sao chép dữ liệu vào FlashCardMaster/hanviet.json")
        
        print(f"Hoàn thành cập nhật! Thêm mới {len(hanviet_data) - initial_count} mục.")
        
    except Exception as e:
        print(f"Lỗi khi cập nhật hanviet.json: {e}")

if __name__ == "__main__":
    update_hanviet_json()
