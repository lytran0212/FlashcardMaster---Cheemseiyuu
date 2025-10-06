import json
import os
import sqlite3
import genanki
import random
import shutil
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sys
import re
import uuid

# Kiểm tra và cài đặt các thư viện cần thiết
try:
    import genanki
except ImportError:
    print("Đang cài đặt thư viện genanki...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "genanki"])
    import genanki

# Tạo ID ngẫu nhiên cho Model và Deck
def generate_random_id():
    return random.randrange(1 << 30, 1 << 31)

def sanitize_filename(filename):
    """Làm sạch tên file để tương thích với Anki"""
    # Thay thế ký tự đặc biệt bằng dấu gạch dưới
    filename = re.sub(r'[\\/*?:"<>|]', '_', filename)
    # Giới hạn độ dài
    if len(filename) > 100:
        name, ext = os.path.splitext(filename)
        filename = name[:96] + ext if len(ext) <= 4 else name[:100]
    return filename

def load_flashcards_from_json(json_path):
    """Tải dữ liệu thẻ từ file JSON"""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"Lỗi khi đọc file JSON: {e}")
        return None

def extract_data_from_flashcards_json(json_data):
    """Trích xuất dữ liệu từ JSON của FlashCard Master"""
    cards = []
    
    if isinstance(json_data, list):
        # Trường hợp dữ liệu là danh sách các thẻ
        for card in json_data:
            processed_card = process_single_card(card)
            if processed_card:
                cards.append(processed_card)
    elif isinstance(json_data, dict):
        # Trường hợp dữ liệu là object với thuộc tính cards
        if 'cards' in json_data and isinstance(json_data['cards'], list):
            for card in json_data['cards']:
                processed_card = process_single_card(card)
                if processed_card:
                    cards.append(processed_card)
    
    return cards

def process_single_card(card):
    """Xử lý một thẻ từ JSON"""
    if not isinstance(card, dict):
        return None
    
    # Xác định các trường dữ liệu
    processed_card = {
        'front_text': card.get('front', card.get('frontText', card.get('original_text', ''))),
        'back_text': card.get('back', card.get('backText', card.get('romaji', ''))),
        'segments': [],
        'romaji': card.get('romaji', ''),
        'hanviet': card.get('hanviet', card.get('han_viet', '')),
        'meaning': card.get('meaning', ''),
        'notes': card.get('notes', ''),
        'media_paths': [],
        'tags': card.get('tags', []),
    }
    
    # Xử lý video
    video_path = card.get('video', card.get('gifUrl', card.get('videoPath', '')))
    if video_path and os.path.exists(video_path):
        processed_card['media_paths'].append(video_path)
        processed_card['video'] = video_path
    
    # Xử lý âm thanh
    audio_path = card.get('audio', card.get('audioPath', ''))
    if audio_path and os.path.exists(audio_path):
        processed_card['media_paths'].append(audio_path)
        processed_card['audio'] = audio_path
    
    # Xử lý segments
    if 'selectedSegments' in card:
        sel = card['selectedSegments']
        if isinstance(sel, dict):
            # Case 1: Segments in 'selected_text' field
            if 'selected_text' in sel and isinstance(sel['selected_text'], list):
                processed_card['segments'] = sel['selected_text']
                
                # Add segment meanings if available
                if 'selected_meanings' in sel and isinstance(sel['selected_meanings'], list):
                    processed_card['segment_meanings'] = sel['selected_meanings']
                elif 'segmentMeanings' in card and isinstance(card['segmentMeanings'], dict):
                    processed_card['segment_meanings'] = card['segmentMeanings']
        elif isinstance(sel, list):
            # Case 2: Direct list of segments
            processed_card['segments'] = sel
    elif 'segments' in card and isinstance(card['segments'], list):
        processed_card['segments'] = card['segments']
    
    return processed_card

def create_anki_package_with_media(cards, output_path, deck_name="FlashCard Master"):
    """Tạo gói Anki từ danh sách thẻ kèm media"""
    print("Đang chuẩn bị tạo Anki package...")
    
    # Tạo thư mục tạm cho media
    temp_media_dir = os.path.join(os.path.dirname(output_path), f"temp_anki_media_{uuid.uuid4().hex}")
    os.makedirs(temp_media_dir, exist_ok=True)
    
    # Tạo model Anki
    model_id = generate_random_id()
    my_model = genanki.Model(
        model_id,
        'FlashCard Master Model',
        fields=[
            {'name': 'Front'},
            {'name': 'Back'},
            {'name': 'Segments'},
            {'name': 'Romaji'},
            {'name': 'HanViet'},
            {'name': 'Meaning'},
            {'name': 'Notes'},
            {'name': 'Media'}
        ],
        templates=[
            {
                'name': 'Card 1',
                'qfmt': '''
                <div class="front">{{Front}}</div>
                ''',
                'afmt': '''
                {{FrontSide}}
                <hr id="answer">
                <div class="back">{{Back}}</div>
                <div class="segments"><b>Segments:</b> {{Segments}}</div>
                <div class="romaji"><b>Romaji:</b> {{Romaji}}</div>
                <div class="hanviet"><b>Hán Việt:</b> {{HanViet}}</div>
                <div class="meaning"><b>Meaning:</b> {{Meaning}}</div>
                <div class="notes">{{Notes}}</div>
                <div class="media">{{Media}}</div>
                ''',
            },
        ],
        css='''
        .card {
            font-family: Arial, sans-serif;
            font-size: 18px;
            text-align: center;
            color: black;
            background-color: white;
            padding: 20px;
        }
        .front {
            font-size: 24px;
            font-weight: bold;
            margin-bottom: 15px;
        }
        .back {
            font-size: 22px;
            margin: 15px 0;
        }
        .segments, .romaji, .hanviet, .meaning {
            text-align: left;
            margin-top: 8px;
        }
        .notes {
            margin-top: 15px;
            font-style: italic;
        }
        .media {
            margin-top: 20px;
        }
        '''
    )
    
    # Tạo deck
    deck_id = generate_random_id()
    my_deck = genanki.Deck(deck_id, deck_name)
    
    # Danh sách file media cần copy
    media_files = []
    
    # Thêm các thẻ vào deck
    print(f"Đang xử lý {len(cards)} thẻ...")
    for i, card in enumerate(cards):
        print(f"Xử lý thẻ {i+1}/{len(cards)}")
        
        # Chuẩn bị các trường
        front = card.get('front_text', '')
        back = card.get('back_text', '')
        
        # Xử lý segments
        segments = card.get('segments', [])
        if isinstance(segments, list):
            segments_str = "<br>".join(segments) if segments else ""
        else:
            segments_str = str(segments)
        
        romaji = card.get('romaji', '')
        hanviet = card.get('hanviet', '')
        meaning = card.get('meaning', '')
        notes = card.get('notes', '')
        
        # Xử lý media (âm thanh và video)
        media_html = ""
        
        # Xử lý các file media
        for media_path in card.get('media_paths', []):
            if os.path.exists(media_path):
                # Tạo tên file duy nhất để tránh trùng lặp
                file_ext = os.path.splitext(media_path)[1].lower()
                media_filename = f"media_{uuid.uuid4().hex}{file_ext}"
                media_filename = sanitize_filename(media_filename)
                
                # Copy file media vào thư mục tạm
                dest_path = os.path.join(temp_media_dir, media_filename)
                shutil.copy2(media_path, dest_path)
                
                # Thêm vào danh sách media
                media_files.append((dest_path, media_filename))
                
                # Thêm HTML tương ứng theo loại file
                if file_ext in ['.jpg', '.jpeg', '.png', '.gif']:
                    media_html += f'<div><img src="{media_filename}" style="max-width:100%;"></div>'
                elif file_ext in ['.mp3', '.wav', '.ogg']:
                    media_html += f'<div>[sound:{media_filename}]</div>'
                elif file_ext in ['.mp4', '.webm', '.mov']:
                    # Anki không hỗ trợ trực tiếp video, sử dụng âm thanh và hình ảnh thay thế
                    media_html += f'<div><b>Video:</b> [sound:{media_filename}]</div>'
                    media_html += f'<div><i>Lưu ý: Để xem video, vui lòng mở trong ứng dụng gốc</i></div>'
        
        # Tạo note Anki
        my_note = genanki.Note(
            model=my_model,
            fields=[
                front, back, segments_str, romaji, hanviet, meaning, notes, media_html
            ]
        )
        
        my_deck.add_note(my_note)
    
    # Tạo package
    print("Đang đóng gói Anki package...")
    package = genanki.Package(my_deck)
    
    # Thêm tất cả media files vào package
    for src_path, filename in media_files:
        package.media_files.append(src_path)
    
    # Ghi ra file
    package.write_to_file(output_path)
    
    # Dọn dẹp thư mục tạm
    print("Dọn dẹp tài nguyên tạm...")
    try:
        shutil.rmtree(temp_media_dir)
    except Exception as e:
        print(f"Lỗi khi xóa thư mục tạm: {e}")
    
    return True

def select_json_file():
    """Mở hộp thoại để chọn file JSON"""
    root = tk.Tk()
    root.withdraw()  # Ẩn cửa sổ gốc
    
    file_path = filedialog.askopenfilename(
        title="Chọn file JSON của FlashCard Master",
        filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
    )
    
    return file_path

def select_output_file():
    """Mở hộp thoại để chọn nơi lưu file Anki"""
    root = tk.Tk()
    root.withdraw()  # Ẩn cửa sổ gốc
    
    current_date = datetime.now().strftime("%Y%m%d")
    default_filename = f"flashcards_export_{current_date}.apkg"
    
    file_path = filedialog.asksaveasfilename(
        title="Lưu file Anki package",
        defaultextension=".apkg",
        filetypes=[("Anki package", "*.apkg")],
        initialfile=default_filename
    )
    
    return file_path

def create_gui():
    """Tạo giao diện người dùng đồ họa"""
    root = tk.Tk()
    root.title("FlashCard Master - Xuất sang Anki")
    root.geometry("600x450")
    root.resizable(True, True)
    
    # Áp dụng style cơ bản
    style = ttk.Style()
    style.configure("TFrame", background="#f0f0f0")
    style.configure("TButton", padding=6, relief="flat")
    style.configure("TLabel", background="#f0f0f0", font=("Arial", 10))
    style.configure("Header.TLabel", font=("Arial", 12, "bold"))
    
    main_frame = ttk.Frame(root, padding="20")
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    # Header
    header_frame = ttk.Frame(main_frame)
    header_frame.pack(fill=tk.X, pady=(0, 15))
    
    ttk.Label(header_frame, text="Xuất FlashCard Master sang Anki", style="Header.TLabel").pack(side=tk.LEFT)
    
    # Đường dẫn file JSON
    ttk.Label(main_frame, text="File JSON của FlashCard Master:").pack(anchor=tk.W, pady=(5, 0))
    json_frame = ttk.Frame(main_frame)
    json_frame.pack(fill=tk.X, pady=(0, 10))
    
    json_path_var = tk.StringVar()
    json_entry = ttk.Entry(json_frame, textvariable=json_path_var, width=50)
    json_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    
    def browse_json():
        path = select_json_file()
        if path:
            json_path_var.set(path)
            update_status(f"Đã chọn file: {path}")
    
    ttk.Button(json_frame, text="Duyệt...", command=browse_json).pack(side=tk.RIGHT)
    
    # Tên deck
    ttk.Label(main_frame, text="Tên Anki Deck:").pack(anchor=tk.W, pady=(10, 0))
    deck_name_var = tk.StringVar(value="FlashCard Master")
    ttk.Entry(main_frame, textvariable=deck_name_var, width=50).pack(fill=tk.X, pady=(0, 10))
    
    # Đường dẫn output
    ttk.Label(main_frame, text="Lưu file Anki package tại:").pack(anchor=tk.W, pady=(10, 0))
    output_frame = ttk.Frame(main_frame)
    output_frame.pack(fill=tk.X, pady=(0, 10))
    
    output_path_var = tk.StringVar()
    output_entry = ttk.Entry(output_frame, textvariable=output_path_var, width=50)
    output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
    
    def browse_output():
        path = select_output_file()
        if path:
            output_path_var.set(path)
    
    ttk.Button(output_frame, text="Duyệt...", command=browse_output).pack(side=tk.RIGHT)
    
    # Tùy chọn
    options_frame = ttk.LabelFrame(main_frame, text="Tùy chọn")
    options_frame.pack(fill=tk.X, pady=10)
    
    include_media_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(options_frame, text="Bao gồm âm thanh và video", variable=include_media_var).pack(anchor=tk.W, padx=10, pady=5)
    
    # Khu vực log
    ttk.Label(main_frame, text="Trạng thái:").pack(anchor=tk.W, pady=(10, 0))
    
    log_frame = ttk.Frame(main_frame)
    log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
    
    log_text = tk.Text(log_frame, height=10, wrap=tk.WORD)
    log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=log_text.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    log_text['yscrollcommand'] = scrollbar.set
    
    log_text.insert(tk.END, "Sẵn sàng xuất dữ liệu sang Anki.\n")
    log_text.insert(tk.END, "Vui lòng chọn file JSON của FlashCard Master để bắt đầu.\n")
    
    def update_status(message):
        log_text.insert(tk.END, f"{message}\n")
        log_text.see(tk.END)
        root.update()
    
    # Nút xuất
    buttons_frame = ttk.Frame(main_frame)
    buttons_frame.pack(fill=tk.X, pady=10)
    
    def start_export():
        # Lấy thông tin đầu vào
        json_path = json_path_var.get()
        deck_name = deck_name_var.get()
        output_path = output_path_var.get()
        include_media = include_media_var.get()
        
        # Kiểm tra đầu vào
        if not json_path or not os.path.exists(json_path):
            update_status("Lỗi: Vui lòng chọn file JSON hợp lệ!")
            messagebox.showerror("Lỗi", "Vui lòng chọn file JSON hợp lệ!")
            return
        
        if not output_path:
            update_status("Lỗi: Vui lòng chọn vị trí lưu file Anki package!")
            messagebox.showerror("Lỗi", "Vui lòng chọn vị trí lưu file Anki package!")
            return
        
        # Xử lý chính
        try:
            update_status(f"Đang đọc dữ liệu từ {json_path}...")
            json_data = load_flashcards_from_json(json_path)
            
            if not json_data:
                update_status("Lỗi: Không đọc được dữ liệu từ file JSON!")
                messagebox.showerror("Lỗi", "Không đọc được dữ liệu từ file JSON!")
                return
            
            update_status("Đang xử lý dữ liệu thẻ...")
            cards = extract_data_from_flashcards_json(json_data)
            
            if not cards:
                update_status("Lỗi: Không tìm thấy thẻ nào trong dữ liệu!")
                messagebox.showerror("Lỗi", "Không tìm thấy thẻ nào trong dữ liệu!")
                return
            
            update_status(f"Đã tìm thấy {len(cards)} thẻ. Đang tạo Anki package...")
            
            # Tạo Anki package
            if create_anki_package_with_media(cards, output_path, deck_name):
                update_status(f"Xuất thành công! Đã tạo file: {output_path}")
                messagebox.showinfo("Thành công", f"Đã xuất {len(cards)} thẻ sang Anki!\nFile được lưu tại:\n{output_path}")
            else:
                update_status("Có lỗi xảy ra khi tạo Anki package!")
                messagebox.showerror("Lỗi", "Có lỗi xảy ra khi tạo Anki package!")
        
        except Exception as e:
            update_status(f"Lỗi không mong đợi: {str(e)}")
            messagebox.showerror("Lỗi", f"Lỗi không mong đợi: {str(e)}")
    
    ttk.Button(buttons_frame, text="Xuất sang Anki", command=start_export).pack(side=tk.RIGHT, padx=5)
    ttk.Button(buttons_frame, text="Đóng", command=root.destroy).pack(side=tk.RIGHT)
    
    # Tự động tìm file JSON trong thư mục hiện tại
    default_json = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flashcards_data.json")
    if os.path.exists(default_json):
        json_path_var.set(default_json)
        update_status(f"Tự động tìm thấy file: {default_json}")
    
    # Thiết lập đường dẫn xuất mặc định
    default_output = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"flashcards_export_{datetime.now().strftime('%Y%m%d')}.apkg")
    output_path_var.set(default_output)
    
    # Chạy ứng dụng
    root.mainloop()

def main():
    """Hàm chính"""
    create_gui()

if __name__ == "__main__":
    main()
