import os
import json
import re
import shutil
import tkinter as tk
from tkinter import ttk, messagebox
import threading
from pathlib import Path

# Đường dẫn đến file dữ liệu flashcards
FLASHCARDS_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flashcards_data.json")

class WebmToMp4Updater:
    """
    Lớp để quét và cập nhật link video WebM sang MP4 trong flashcards
    """
    def __init__(self, flashcards_data_path):
        self.flashcards_data_path = flashcards_data_path
        self.flashcards_data = None
        self.webm_cards = []  # Danh sách các thẻ có chứa video WebM
        self.mp4_matches = []  # Danh sách các video WebM có MP4 tương ứng
    
    def load_flashcards(self):
        """Đọc dữ liệu flashcards từ file JSON"""
        try:
            with open(self.flashcards_data_path, 'r', encoding='utf-8') as f:
                self.flashcards_data = json.load(f)
            return True
        except Exception as e:
            print(f"Lỗi khi đọc file flashcards: {e}")
            return False
    
    def find_webm_videos_in_cards(self):
        """Tìm tất cả các thẻ chứa đường dẫn video WebM"""
        if not self.flashcards_data:
            return []
        
        cards = []
        if isinstance(self.flashcards_data, list):
            cards = self.flashcards_data
        elif isinstance(self.flashcards_data, dict) and 'cards' in self.flashcards_data:
            cards = self.flashcards_data['cards']
        
        self.webm_cards = []
        
        for idx, card in enumerate(cards):
            # Danh sách các đường dẫn WebM tìm thấy trong thẻ này
            webm_paths = []
            
            # Kiểm tra các trường video thông thường
            for field in ['video', 'gifUrl', 'videoPath']:
                if field in card and card[field] and str(card[field]).lower().endswith('.webm'):
                    if os.path.exists(card[field]):
                        webm_paths.append(card[field])
            
            # Tìm các đường dẫn WebM trong nội dung HTML của front và back
            for field in ['front', 'back']:
                if field in card and card[field]:
                    html_content = card[field]
                    webm_links = self.find_webm_links_in_html(html_content)
                    for link in webm_links:
                        if os.path.exists(link):
                            webm_paths.append(link)
            
            # Nếu tìm thấy WebM, thêm vào danh sách
            if webm_paths:
                self.webm_cards.append({
                    'index': idx,
                    'card': card,
                    'webm_paths': webm_paths
                })
        
        return self.webm_cards
    
    def find_webm_links_in_html(self, html_content):
        """Tìm tất cả các đường dẫn WebM trong nội dung HTML"""
        if not html_content:
            return []
        
        # Tìm tất cả các thẻ video và source có đường dẫn .webm
        webm_pattern = r'(?:src|href)=["\']([^"\']+\.webm)["\']'
        webm_links = re.findall(webm_pattern, html_content, re.IGNORECASE)
        
        return webm_links
    
    def find_matching_mp4_files(self):
        """Tìm file MP4 tương ứng cho mỗi file WebM"""
        self.mp4_matches = []
        
        for card_info in self.webm_cards:
            matches = []
            
            for webm_path in card_info['webm_paths']:
                # Tạo đường dẫn MP4 từ WebM
                mp4_path = self.get_mp4_path_from_webm(webm_path)
                
                # Kiểm tra xem file MP4 có tồn tại không
                if os.path.exists(mp4_path):
                    matches.append({
                        'webm_path': webm_path,
                        'mp4_path': mp4_path
                    })
            
            if matches:
                self.mp4_matches.append({
                    'card_index': card_info['index'],
                    'card': card_info['card'],
                    'matches': matches
                })
        
        return self.mp4_matches
    
    def get_mp4_path_from_webm(self, webm_path):
        """Chuyển đổi đường dẫn WebM thành đường dẫn MP4 tương ứng"""
        # Chuyển đổi đuôi file từ .webm sang .mp4
        base_path = os.path.splitext(webm_path)[0]
        mp4_path = base_path + '.mp4'
        
        # Kiểm tra cả trường hợp "_h264.mp4" (từ convert_with_vlc.py)
        h264_mp4_path = base_path + '_h264.mp4'
        if os.path.exists(h264_mp4_path):
            return h264_mp4_path
        
        return mp4_path
    
    def update_cards_with_mp4_links(self):
        """Cập nhật các thẻ thêm liên kết MP4"""
        if not self.mp4_matches:
            return 0
        
        cards = []
        if isinstance(self.flashcards_data, list):
            cards = self.flashcards_data
        elif isinstance(self.flashcards_data, dict) and 'cards' in self.flashcards_data:
            cards = self.flashcards_data['cards']
        
        updated_count = 0
        
        for match in self.mp4_matches:
            card_idx = match['card_index']
            card = cards[card_idx]
            
            for video_match in match['matches']:
                webm_path = video_match['webm_path']
                mp4_path = video_match['mp4_path']
                
                # Cập nhật front
                if 'front' in card and webm_path in card['front']:
                    # Tìm thẻ video/source chứa webm_path
                    old_video_tag = None
                    for line in card['front'].split('\n'):
                        if webm_path in line:
                            old_video_tag = line
                            break
                    
                    if old_video_tag:
                        # Tạo thẻ mới với đường dẫn MP4
                        new_video_tag = old_video_tag.replace(webm_path, mp4_path)
                        
                        # Kiểm tra xem đã tồn tại thẻ MP4 chưa
                        if mp4_path not in card['front']:
                            # Chèn thẻ mới ngay sau thẻ cũ
                            card['front'] = card['front'].replace(old_video_tag, old_video_tag + '\n' + new_video_tag)
                            updated_count += 1
                
                # Cập nhật back
                if 'back' in card and webm_path in card['back']:
                    # Tìm thẻ video/source chứa webm_path
                    old_video_tag = None
                    for line in card['back'].split('\n'):
                        if webm_path in line:
                            old_video_tag = line
                            break
                    
                    if old_video_tag:
                        # Tạo thẻ mới với đường dẫn MP4
                        new_video_tag = old_video_tag.replace(webm_path, mp4_path)
                        
                        # Kiểm tra xem đã tồn tại thẻ MP4 chưa
                        if mp4_path not in card['back']:
                            # Chèn thẻ mới ngay sau thẻ cũ
                            card['back'] = card['back'].replace(old_video_tag, old_video_tag + '\n' + new_video_tag)
                            updated_count += 1
                
                # Cập nhật các trường video khác
                for field, new_field in [
                    ('video', 'videoMP4'), 
                    ('gifUrl', 'gifUrlMP4'), 
                    ('videoPath', 'videoPathMP4')
                ]:
                    if field in card and card[field] == webm_path:
                        if new_field not in card or card[new_field] != mp4_path:
                            card[new_field] = mp4_path
                            updated_count += 1
        
        return updated_count
    
    def save_flashcards(self):
        """Lưu dữ liệu flashcards đã cập nhật"""
        try:
            # Tạo bản sao lưu trước khi lưu
            backup_path = f"{self.flashcards_data_path}.bak"
            shutil.copy2(self.flashcards_data_path, backup_path)
            
            # Lưu dữ liệu mới
            with open(self.flashcards_data_path, 'w', encoding='utf-8') as f:
                json.dump(self.flashcards_data, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"Lỗi khi lưu file flashcards: {e}")
            return False


class ProgressDialog:
    """Dialog hiển thị tiến trình thực hiện tác vụ"""
    def __init__(self, title="Tiến trình", max_value=100):
        self.title = title
        self.max_value = max_value
        self.root = None
        self.progress_var = None
        self.status_label = None
        self.detail_label = None
        self.is_running = True
    
    def create_ui(self):
        """Khởi tạo giao diện dialog"""
        self.root = tk.Toplevel()
        self.root.title(self.title)
        self.root.geometry("500x150")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)  # Không cho phép đóng cửa sổ
        
        # Đặt vị trí dialog ở giữa màn hình
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry('{}x{}+{}+{}'.format(width, height, x, y))
        
        # Đặt icon nếu có
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "cheemsmee.png")
            if os.path.exists(icon_path):
                self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
        except:
            pass
        
        # Frame chính
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Biến theo dõi tiến trình
        self.progress_var = tk.DoubleVar(value=0)
        
        # Label trạng thái
        self.status_label = ttk.Label(main_frame, text="Đang chuẩn bị...", font=("Arial", 10))
        self.status_label.pack(anchor=tk.W, pady=(0, 5))
        
        # Label chi tiết
        self.detail_label = ttk.Label(main_frame, text="", font=("Arial", 9))
        self.detail_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Thanh tiến trình
        progress_bar = ttk.Progressbar(
            main_frame, 
            variable=self.progress_var,
            maximum=self.max_value,
            mode="determinate",
            length=470
        )
        progress_bar.pack(fill=tk.X, pady=10)
        
        # Label phần trăm
        self.percent_label = ttk.Label(main_frame, text="0%", font=("Arial", 9))
        self.percent_label.pack(anchor=tk.E)
    
    def update(self, value, status=None, detail=None):
        """Cập nhật tiến trình và thông tin trạng thái"""
        if not self.root:
            return
            
        self.progress_var.set(value)
        
        # Cập nhật label phần trăm
        percent = int((value / self.max_value) * 100)
        self.percent_label.config(text=f"{percent}%")
        
        # Cập nhật thông tin trạng thái
        if status:
            self.status_label.config(text=status)
        
        # Cập nhật thông tin chi tiết
        if detail:
            self.detail_label.config(text=detail)
        
        # Cập nhật giao diện
        self.root.update()
    
    def show(self):
        """Hiển thị dialog và đợi cho đến khi hoàn thành"""
        self.create_ui()
        
        # Đợi cho đến khi hoàn thành
        while self.is_running:
            try:
                if self.root and self.root.winfo_exists():
                    self.root.update()
                else:
                    # Nếu cửa sổ đã bị đóng, thoát khỏi vòng lặp
                    break
                import time
                time.sleep(0.05)
            except:
                # Xử lý trường hợp cửa sổ bị đóng đột ngột
                break
    
    def close(self):
        """Đóng dialog"""
        self.is_running = False
        if self.root:
            self.root.destroy()


class WebmMp4UpdaterApp:
    """Giao diện ứng dụng cập nhật liên kết WebM sang MP4"""
    def __init__(self, root):
        self.root = root
        self.root.title("Cập nhật liên kết WebM sang MP4")
        self.root.geometry("900x600")
        self.root.minsize(850, 550)
        
        # Đặt icon nếu có
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "cheemsmee.png")
            if os.path.exists(icon_path):
                self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
        except:
            pass
        
        # Khởi tạo updater
        self.updater = WebmToMp4Updater(FLASHCARDS_DATA_PATH)
        
        # Biến lưu trữ trạng thái
        self.webm_cards = []
        self.mp4_matches = []
        self.check_vars = []
        
        # Tạo style
        style = ttk.Style()
        style.configure("TCheckbutton", font=("Arial", 10))
        style.configure("TButton", font=("Arial", 11))
        style.configure("Bold.TButton", font=("Arial", 11, "bold"))
        style.configure("Header.TLabel", font=("Arial", 12, "bold"))
        style.configure("Title.TLabel", font=("Arial", 14, "bold"))
        
        # Frame chính
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Label tiêu đề
        title_label = ttk.Label(
            main_frame, 
            text="Cập nhật liên kết video WebM sang MP4",
            style="Title.TLabel"
        )
        title_label.pack(pady=(0, 10))
        
        # Frame chứa thông tin
        info_frame = ttk.LabelFrame(main_frame, text="Thông tin", padding=10)
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        info_text = "Công cụ này sẽ tìm tất cả video WebM trong dữ liệu flashcards và kiểm tra xem có file MP4 tương ứng không.\n"
        info_text += "Nếu tìm thấy file MP4, liên kết đến file MP4 sẽ được thêm vào thẻ song song với liên kết WebM gốc."
        
        info_label = ttk.Label(info_frame, text=info_text)
        info_label.pack(anchor=tk.W)
        
        # Khung hiển thị trạng thái
        status_frame = ttk.Frame(info_frame)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.status_label = ttk.Label(status_frame, text="Đang khởi tạo...", foreground="blue")
        self.status_label.pack(side=tk.LEFT)
        
        # Nút quét video
        self.scan_button = ttk.Button(
            status_frame, 
            text="Quét video WebM", 
            style="Bold.TButton",
            command=self.start_scan
        )
        self.scan_button.pack(side=tk.RIGHT)
        
        # Frame cho danh sách video
        list_frame = ttk.LabelFrame(main_frame, text="Danh sách video WebM có file MP4 tương ứng", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Tạo scrollbar
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Tạo canvas cho scrollable content
        self.canvas = tk.Canvas(list_frame)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.configure(command=self.canvas.yview)
        
        # Frame trong canvas
        self.video_frame = ttk.Frame(self.canvas)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.video_frame, anchor=tk.NW)
        
        # Bind sự kiện để cập nhật kích thước canvas khi frame thay đổi
        self.video_frame.bind("<Configure>", self.on_frame_configure)
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # Frame cho các nút
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Thêm nút chọn/bỏ chọn tất cả
        self.select_all_var = tk.BooleanVar(value=True)
        
        def toggle_all():
            try:
                for var in self.check_vars:
                    var.set(self.select_all_var.get())
            except:
                pass
        
        self.select_all_chk = ttk.Checkbutton(
            button_frame, 
            text="Chọn tất cả", 
            variable=self.select_all_var, 
            command=toggle_all,
            style="TCheckbutton"
        )
        self.select_all_chk.pack(side=tk.LEFT)
        
        # Nút cập nhật và hủy
        self.update_button = ttk.Button(
            button_frame, 
            text="Cập nhật liên kết MP4", 
            style="Bold.TButton",
            command=self.start_update
        )
        self.update_button.pack(side=tk.RIGHT, padx=5)
        
        self.cancel_button = ttk.Button(
            button_frame, 
            text="Đóng", 
            command=self.root.destroy
        )
        self.cancel_button.pack(side=tk.RIGHT, padx=5)
        
        # Khởi tạo UI
        self.show_empty_list()
        
        # Bắt đầu quét video sau khi giao diện được tạo
        self.root.after(100, self.start_scan)
    
    def on_frame_configure(self, event=None):
        """Cập nhật scroll region khi kích thước frame thay đổi"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def on_canvas_configure(self, event=None):
        """Điều chỉnh kích thước cửa sổ khi canvas thay đổi"""
        if event:
            # Thay đổi độ rộng của cửa sổ trong canvas
            self.canvas.itemconfig(self.canvas_window, width=event.width)
    
    def show_empty_list(self):
        """Hiển thị thông báo khi danh sách trống"""
        # Xóa tất cả widget trong video_frame
        for widget in self.video_frame.winfo_children():
            widget.destroy()
        
        # Hiển thị thông báo
        empty_label = ttk.Label(
            self.video_frame, 
            text="Chưa có video nào được quét. Nhấn nút 'Quét video WebM' để bắt đầu.",
            font=("Arial", 11)
        )
        empty_label.pack(pady=50)
        
        # Disable các nút
        self.update_button.config(state=tk.DISABLED)
        self.select_all_chk.config(state=tk.DISABLED)
    
    def update_status(self, message, color="black"):
        """Cập nhật thông báo trạng thái"""
        self.status_label.config(text=message, foreground=color)
    
    def start_scan(self):
        """Bắt đầu quá trình quét video"""
        self.update_status("Đang quét video WebM...", "blue")
        self.scan_button.config(state=tk.DISABLED)
        
        # Chạy quá trình quét trong thread riêng
        threading.Thread(target=self.scan_videos, daemon=True).start()
    
    def scan_videos(self):
        """Quét tất cả video WebM trong flashcards và tìm MP4 tương ứng"""
        try:
            # Đọc dữ liệu flashcards
            if not self.updater.load_flashcards():
                self.root.after(0, lambda: self.update_status(f"Không thể đọc file dữ liệu: {FLASHCARDS_DATA_PATH}", "red"))
                self.root.after(0, lambda: self.scan_button.config(state=tk.NORMAL))
                return
            
            # Tìm các thẻ chứa video WebM
            self.webm_cards = self.updater.find_webm_videos_in_cards()
            
            if not self.webm_cards:
                self.root.after(0, lambda: self.update_status("Không tìm thấy thẻ nào chứa video WebM", "green"))
                self.root.after(0, lambda: self.scan_button.config(state=tk.NORMAL))
                self.root.after(0, self.show_empty_list)
                return
            
            # Hiển thị dialog tiến trình
            progress_dialog = ProgressDialog(
                title="Đang tìm kiếm file MP4 tương ứng",
                max_value=len(self.webm_cards)
            )
            
            def scan_thread():
                # Tìm các file MP4 tương ứng
                progress_dialog.update(0, "Đang tìm kiếm file MP4 tương ứng với WebM")
                
                for i, card_info in enumerate(self.webm_cards):
                    card_idx = card_info['index']
                    webm_paths = card_info['webm_paths']
                    
                    progress_dialog.update(
                        i + 1,
                        f"Đang kiểm tra thẻ {i+1}/{len(self.webm_cards)}",
                        f"Thẻ #{card_idx+1}: Kiểm tra {len(webm_paths)} video WebM"
                    )
                
                # Tìm file MP4 tương ứng
                self.mp4_matches = self.updater.find_matching_mp4_files()
                
                # Đóng dialog tiến trình
                progress_dialog.close()
                
                # Cập nhật giao diện trong main thread
                self.root.after(0, self.show_video_list)
                self.root.after(0, lambda: self.update_status(
                    f"Đã tìm thấy {len(self.mp4_matches)} thẻ có video WebM và MP4 tương ứng", 
                    "green"
                ))
                self.root.after(0, lambda: self.scan_button.config(state=tk.NORMAL))
            
            # Khởi chạy thread quét
            thread = threading.Thread(target=scan_thread, daemon=True)
            thread.start()
            
            # Hiển thị dialog và đợi thread hoàn thành
            progress_dialog.show()
            
        except Exception as e:
            self.update_status(f"Lỗi khi quét video: {str(e)}", "red")
            self.scan_button.config(state=tk.NORMAL)
    
    def show_video_list(self):
        """Hiển thị danh sách video WebM có MP4 tương ứng"""
        # Xóa tất cả widget trong video_frame
        for widget in self.video_frame.winfo_children():
            widget.destroy()
        
        # Nếu danh sách trống
        if not self.mp4_matches:
            empty_label = ttk.Label(
                self.video_frame, 
                text="Không tìm thấy thẻ nào có video WebM với file MP4 tương ứng.",
                font=("Arial", 11)
            )
            empty_label.pack(pady=50)
            
            # Disable các nút
            self.update_button.config(state=tk.DISABLED)
            self.select_all_chk.config(state=tk.DISABLED)
            return
        
        # Enable các nút
        self.update_button.config(state=tk.NORMAL)
        self.select_all_chk.config(state=tk.NORMAL)
        
        # Tạo header
        header_frame = ttk.Frame(self.video_frame)
        header_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(header_frame, text="Chọn", width=5, style="Header.TLabel").grid(row=0, column=0, padx=5)
        ttk.Label(header_frame, text="Thẻ", width=5, style="Header.TLabel").grid(row=0, column=1, padx=5)
        ttk.Label(header_frame, text="Số video", width=10, style="Header.TLabel").grid(row=0, column=2, padx=5)
        ttk.Label(header_frame, text="Chi tiết", style="Header.TLabel").grid(row=0, column=3, padx=5, sticky=tk.W)
        
        # Separator
        ttk.Separator(self.video_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        # Reset check_vars
        self.check_vars = []
        
        # Thêm các thẻ vào danh sách
        for i, match in enumerate(self.mp4_matches):
            var = tk.BooleanVar(value=True)  # Mặc định chọn tất cả
            self.check_vars.append(var)
            
            row_frame = ttk.Frame(self.video_frame)
            row_frame.pack(fill=tk.X, pady=2)
            
            # Checkbox
            chk = ttk.Checkbutton(row_frame, variable=var)
            chk.grid(row=0, column=0, padx=5)
            
            # Card index
            card_label = ttk.Label(row_frame, text=f"#{match['card_index']+1}")
            card_label.grid(row=0, column=1, padx=5)
            
            # Số lượng video
            video_count = len(match['matches'])
            count_label = ttk.Label(row_frame, text=f"{video_count}")
            count_label.grid(row=0, column=2, padx=5)
            
            # Chi tiết
            details = ""
            for j, video_match in enumerate(match['matches']):
                if j > 0:
                    details += "\n"
                webm_name = os.path.basename(video_match['webm_path'])
                mp4_name = os.path.basename(video_match['mp4_path'])
                details += f"{webm_name} → {mp4_name}"
            
            detail_label = ttk.Label(row_frame, text=details)
            detail_label.grid(row=0, column=3, padx=5, sticky=tk.W)
            
            # Cấu hình grid
            row_frame.grid_columnconfigure(3, weight=1)
            
            # Màu xen kẽ cho các hàng
            if i % 2 == 0:
                row_frame.configure(style="Even.TFrame")
            else:
                row_frame.configure(style="Odd.TFrame")
        
        # Cập nhật scroll region
        self.video_frame.update_idletasks()
        self.on_frame_configure()
    
    def start_update(self):
        """Bắt đầu quá trình cập nhật liên kết MP4"""
        # Kiểm tra xem có thẻ nào được chọn không
        selected = [i for i, var in enumerate(self.check_vars) if var.get()]
        
        if not selected:
            messagebox.showinfo("Thông báo", "Bạn chưa chọn thẻ nào để cập nhật.")
            return
        
        # Hiển thị xác nhận
        confirm = messagebox.askyesno(
            "Xác nhận", 
            f"Bạn có muốn cập nhật liên kết MP4 cho {len(selected)} thẻ đã chọn không?"
        )
        
        if not confirm:
            return
        
        # Lọc danh sách các thẻ đã chọn
        filtered_matches = [self.mp4_matches[i] for i in selected]
        self.updater.mp4_matches = filtered_matches
        
        # Disable các nút
        self.update_button.config(state=tk.DISABLED)
        self.scan_button.config(state=tk.DISABLED)
        
        # Cập nhật trạng thái
        self.update_status(f"Đang cập nhật liên kết MP4 cho {len(filtered_matches)} thẻ...", "blue")
        
        # Chạy quá trình cập nhật trong thread riêng
        threading.Thread(target=self.update_cards, daemon=True).start()
    
    def update_cards(self):
        """Cập nhật các thẻ với liên kết MP4"""
        try:
            # Cập nhật các thẻ
            updated_count = self.updater.update_cards_with_mp4_links()
            
            # Lưu dữ liệu flashcards
            if updated_count > 0:
                success = self.updater.save_flashcards()
                
                if success:
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Kết quả cập nhật", 
                        f"Đã cập nhật {updated_count} liên kết MP4 thành công.\n\nLiên kết WebM gốc vẫn được giữ nguyên."
                    ))
                    self.root.after(0, lambda: self.update_status(
                        f"Đã cập nhật {updated_count} liên kết MP4 thành công", 
                        "green"
                    ))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Lỗi", 
                        "Không thể lưu dữ liệu flashcards sau khi cập nhật."
                    ))
                    self.root.after(0, lambda: self.update_status(
                        "Lỗi khi lưu dữ liệu flashcards", 
                        "red"
                    ))
            else:
                self.root.after(0, lambda: messagebox.showinfo(
                    "Kết quả cập nhật", 
                    "Không có thẻ nào cần được cập nhật."
                ))
                self.root.after(0, lambda: self.update_status(
                    "Không có thẻ nào cần được cập nhật", 
                    "green"
                ))
            
            # Quét lại để cập nhật trạng thái
            self.root.after(0, self.start_scan)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Lỗi", f"Lỗi khi cập nhật thẻ: {str(e)}"))
            self.root.after(0, lambda: self.update_status(f"Lỗi: {str(e)}", "red"))
            self.root.after(0, lambda: self.update_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.scan_button.config(state=tk.NORMAL))


def main():
    # Tạo cửa sổ chính
    root = tk.Tk()
    app = WebmMp4UpdaterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
