import os
import sys
import json
import re
import time
import shutil
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.font import Font
import threading
import vlc
from pathlib import Path

# Đường dẫn đến file dữ liệu flashcards
FLASHCARDS_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flashcards_data.json")

class VLCMediaInfo:
    """
    Lớp để kiểm tra và lấy thông tin từ file media sử dụng VLC Python bindings
    """
    def __init__(self):
        # Khởi tạo VLC instance
        self.instance = vlc.Instance('--no-video', '--quiet')
    
    def get_media_info(self, file_path):
        """
        Lấy thông tin từ file media
        
        Args:
            file_path: Đường dẫn đến file media cần kiểm tra
            
        Returns:
            Dictionary chứa thông tin về video và audio codec
        """
        if not os.path.exists(file_path):
            return {'error': 'File không tồn tại'}
        
        try:
            # Tạo media object
            media = self.instance.media_new(file_path)
            # Parse thông tin
            media.parse()
            # Đợi cho quá trình parse hoàn tất
            time.sleep(0.5)
            
            # Lấy thông tin về codec
            info = {}
            
            # Lấy thông tin từ VLC Media
            info['duration'] = media.get_duration()  # Thời lượng tính bằng ms
            
            # Sử dụng mediatracks API để lấy thông tin chi tiết về tracks
            tracks = media.tracks_get()
            
            if tracks:
                # Tìm video và audio track
                for track in tracks:
                    if track.type == vlc.MediaTrack.Type.video:
                        info['video_codec'] = track.codec_name
                        info['video_codec_fourcc'] = track.codec
                        info['width'] = track.video.width
                        info['height'] = track.video.height
                        info['frame_rate'] = f"{track.video.frame_rate_num}/{track.video.frame_rate_den}"
                    elif track.type == vlc.MediaTrack.Type.audio:
                        info['audio_codec'] = track.codec_name
                        info['audio_codec_fourcc'] = track.codec
                        info['sample_rate'] = track.audio.rate
                        info['channels'] = track.audio.channels
                        
                # Giải phóng tracks
                media.tracks_release(tracks)
            
            return info
        except Exception as e:
            return {'error': str(e)}
        
    def is_h264_mp3(self, file_path):
        """
        Kiểm tra xem file có phải định dạng H.264 + MP3 không
        
        Args:
            file_path: Đường dẫn đến file cần kiểm tra
            
        Returns:
            True nếu file là H.264 + MP3, False nếu không phải
        """
        info = self.get_media_info(file_path)
        
        if 'error' in info:
            return False
        
        # Kiểm tra video codec (H.264 còn được gọi là avc1 hoặc h264)
        video_is_h264 = False
        if 'video_codec' in info:
            video_codec = info['video_codec'].lower() if info['video_codec'] else ''
            video_is_h264 = 'h264' in video_codec or 'avc' in video_codec
        
        # Kiểm tra audio codec (MP3 còn được gọi là mpga hoặc mp3)
        audio_is_mp3 = False
        if 'audio_codec' in info:
            audio_codec = info['audio_codec'].lower() if info['audio_codec'] else ''
            audio_is_mp3 = 'mp3' in audio_codec or 'mpga' in audio_codec
        
        return video_is_h264 and audio_is_mp3


def find_video_links(html_content):
    """
    Tìm tất cả các đường dẫn video trong nội dung HTML
    
    Args:
        html_content: Nội dung HTML cần tìm đường dẫn video
        
    Returns:
        Danh sách các đường dẫn video tìm thấy
    """
    if not html_content:
        return []
    
    # Tìm tất cả các thẻ video và src của chúng
    video_pattern = r'<video[^>]*src=["\']([^"\']+)["\'][^>]*>'
    video_links = re.findall(video_pattern, html_content)
    
    # Tìm tất cả các thẻ source trong video và src của chúng
    source_pattern = r'<source[^>]*src=["\']([^"\']+)["\'][^>]*>'
    source_links = re.findall(source_pattern, html_content)
    
    # Kết hợp các kết quả
    all_links = video_links + source_links
    
    # Lọc ra các liên kết hợp lệ (có đuôi file video)
    video_extensions = ['.mp4', '.webm', '.ogg', '.mov', '.avi', '.wmv', '.flv', '.mkv']
    filtered_links = []
    
    for link in all_links:
        # Kiểm tra xem đường dẫn có phải là file local không
        if os.path.exists(link):
            filtered_links.append(link)
        # Kiểm tra xem có phải là URL video không
        elif any(link.lower().endswith(ext) for ext in video_extensions):
            filtered_links.append(link)
    
    return filtered_links


def check_ffmpeg_installed():
    """
    Kiểm tra xem FFmpeg đã được cài đặt hay chưa
    """
    try:
        result = subprocess.run(["ffmpeg", "-version"], 
                              stdout=subprocess.PIPE, 
                              stderr=subprocess.PIPE, 
                              text=True, 
                              creationflags=subprocess.CREATE_NO_WINDOW)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def download_ffmpeg():
    """
    Tải xuống FFmpeg portable cho Windows
    Trả về đường dẫn đến thư mục chứa ffmpeg.exe
    """
    try:
        # Tạo thư mục để lưu FFmpeg nếu chưa có
        app_dir = os.path.dirname(os.path.abspath(__file__))
        ffmpeg_dir = os.path.join(app_dir, "ffmpeg_portable")
        os.makedirs(ffmpeg_dir, exist_ok=True)
        
        # Kiểm tra xem đã tải FFmpeg trước đó chưa
        ffmpeg_exe = os.path.join(ffmpeg_dir, "ffmpeg.exe")
        if os.path.exists(ffmpeg_exe):
            return ffmpeg_dir
        
        # Hiển thị thông báo
        print("Đang tải xuống FFmpeg portable...")
        
        # Đường dẫn FFmpeg portable cho Windows
        url = "https://github.com/GyanD/codexffmpeg/releases/download/5.1.3/ffmpeg-5.1.3-essentials_build.zip"
        
        # Tải file zip
        import requests
        import zipfile
        import tempfile
        
        temp_zip = os.path.join(tempfile.gettempdir(), "ffmpeg_temp.zip")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        # Lưu file zip
        with open(temp_zip, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        # Giải nén file zip
        with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
            zip_ref.extractall(ffmpeg_dir)
        
        # Tìm thư mục chứa ffmpeg.exe
        for root, dirs, files in os.walk(ffmpeg_dir):
            if "ffmpeg.exe" in files:
                # Copy ffmpeg.exe ra thư mục gốc để dễ sử dụng
                shutil.copy2(os.path.join(root, "ffmpeg.exe"), ffmpeg_exe)
                break
        
        # Xóa file zip tạm
        os.remove(temp_zip)
        
        print("Đã tải xuống FFmpeg portable thành công!")
        return ffmpeg_dir
    
    except Exception as e:
        print(f"Lỗi khi tải xuống FFmpeg: {e}")
        return None


def get_ffmpeg_path():
    """
    Lấy đường dẫn đến ffmpeg.exe, tải xuống nếu chưa có
    """
    if check_ffmpeg_installed():
        return "ffmpeg"  # Sử dụng ffmpeg từ PATH hệ thống
    else:
        # Tải FFmpeg portable và trả về đường dẫn
        ffmpeg_dir = download_ffmpeg()
        if ffmpeg_dir:
            return os.path.join(ffmpeg_dir, "ffmpeg.exe")
        return None


def convert_to_h264_mp3(input_file, quality="high", framerate=None, bitrate=None):
    """
    Chuyển đổi video sang định dạng H.264 + MP3
    
    Args:
        input_file: Đường dẫn đến file video cần chuyển đổi
        quality: Chất lượng video output ("high", "medium", "low")
        framerate: Số khung hình/giây cho video (None = giữ nguyên)
        bitrate: Bitrate cho video (ví dụ: "5M")
    
    Returns:
        Đường dẫn đến file đã chuyển đổi hoặc None nếu thất bại
    """
    if not os.path.exists(input_file):
        print(f"File không tồn tại: {input_file}")
        return None
    
    # Lấy đường dẫn FFmpeg
    ffmpeg_path = get_ffmpeg_path()
    if not ffmpeg_path:
        print("Không tìm thấy FFmpeg. Không thể chuyển đổi video.")
        return None
    
    # Tạo tên file đầu ra
    output_folder = os.path.dirname(input_file)
    file_name = os.path.basename(input_file)
    name_without_ext = os.path.splitext(file_name)[0]
    output_file = os.path.join(output_folder, f"{name_without_ext}_h264.mp4")
    
    # Nếu file đầu ra đã tồn tại, trả về luôn
    if os.path.exists(output_file):
        print(f"File H264+MP3 đã tồn tại: {output_file}")
        return output_file
    
    # Xác định cài đặt chất lượng
    quality_settings = {
        "high": {
            "crf": "18",
            "preset": "slow",
            "audio_bitrate": "192k"
        },
        "medium": {
            "crf": "22",
            "preset": "medium",
            "audio_bitrate": "128k"
        },
        "low": {
            "crf": "28",
            "preset": "fast",
            "audio_bitrate": "96k"
        }
    }
    
    # Lấy cài đặt chất lượng
    quality_setting = quality_settings.get(quality, quality_settings["high"])
    
    # Chuẩn bị lệnh chuyển đổi cơ bản
    command = [
        ffmpeg_path,
        "-i", input_file,
        "-c:v", "libx264",     # Video codec H.264
        "-crf", quality_setting["crf"],  # Chất lượng video
        "-preset", quality_setting["preset"],  # Preset encoding
        "-pix_fmt", "yuv420p", # Format pixel phổ biến nhất
        "-c:a", "libmp3lame",  # Audio codec MP3
        "-b:a", quality_setting["audio_bitrate"],  # Bitrate audio
        "-movflags", "+faststart",  # Cho phép phát ngay khi tải
        "-profile:v", "high",  # Profile H.264
        "-level", "4.1",       # Level H.264 tương thích tốt
    ]
    
    # Thêm tham số về framerate nếu được chỉ định
    if framerate:
        command.extend(["-r", str(framerate)])
    
    # Thêm bitrate video nếu được chỉ định
    if bitrate:
        command.extend(["-b:v", bitrate])
    
    # Thêm đường dẫn file đầu ra và cờ ghi đè
    command.extend(["-y", output_file])
    
    print(f"Đang chuyển đổi: {input_file} sang H264+MP3: {output_file}")
    
    # Chạy lệnh chuyển đổi
    process = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW
    )
    
    # Kiểm tra kết quả
    if process.returncode != 0:
        print(f"Lỗi khi chuyển đổi video: {process.stderr}")
        return None
    
    # Kiểm tra file đầu ra có tồn tại không
    if os.path.exists(output_file):
        # So sánh kích thước file đầu vào và đầu ra
        input_size = os.path.getsize(input_file) / (1024 * 1024)  # MB
        output_size = os.path.getsize(output_file) / (1024 * 1024)  # MB
        
        print(f"Đã chuyển đổi thành công: {output_file}")
        print(f"  - Kích thước gốc: {input_size:.2f} MB")
        print(f"  - Kích thước H264+MP3: {output_size:.2f} MB")
        
        return output_file
    else:
        print("Chuyển đổi thất bại: Không tìm thấy file đầu ra")
        return None


class ProgressDialog:
    """
    Dialog hiển thị tiến trình chuyển đổi video
    """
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
                time.sleep(0.05)
            except:
                # Xử lý trường hợp cửa sổ bị đóng đột ngột
                break
    
    def close(self):
        """Đóng dialog"""
        self.is_running = False
        if self.root:
            self.root.destroy()


class VideoSelectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chuyển đổi video sang H264 + MP3")
        self.root.geometry("950x650")
        self.root.minsize(900, 600)
        
        # Đặt icon nếu có
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "cheemsmee.png")
            if os.path.exists(icon_path):
                self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
        except:
            pass
        
        # Tạo style
        style = ttk.Style()
        style.configure("TCheckbutton", font=("Arial", 10))
        style.configure("TButton", font=("Arial", 11))
        style.configure("Bold.TButton", font=("Arial", 11, "bold"))
        style.configure("Header.TLabel", font=("Arial", 12, "bold"))
        style.configure("Title.TLabel", font=("Arial", 14, "bold"))
        
        # Khởi tạo VLCMediaInfo
        self.vlc_info = VLCMediaInfo()
        
        # Biến lưu trữ
        self.non_h264_videos = []  # Danh sách video cần chuyển đổi
        self.selected_videos = []  # Danh sách video đã chọn để chuyển đổi
        self.flashcards_data = []  # Dữ liệu flashcards
        self.check_vars = []       # Biến cho các checkbox
        self.converted_videos = {} # Video đã chuyển đổi
        
        # Frame chính
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Label tiêu đề
        title_label = ttk.Label(
            main_frame, 
            text="Chuyển đổi video sang định dạng H264 + MP3",
            style="Title.TLabel"
        )
        title_label.pack(pady=(0, 10))
        
        # Frame chứa thông tin
        info_frame = ttk.LabelFrame(main_frame, text="Thông tin", padding=10)
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        info_text = "Công cụ này sẽ tìm tất cả video không phải định dạng H264 + MP3 trong dữ liệu flashcards,\n"
        info_text += "chuyển đổi chúng sang định dạng H264 + MP3 và cập nhật đường dẫn trong thẻ.\n"
        info_text += "Các file mới sẽ được lưu trong cùng thư mục với file video gốc với hậu tố '_h264.mp4'."
        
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
            text="Quét video", 
            style="Bold.TButton",
            command=self.start_scan_videos
        )
        self.scan_button.pack(side=tk.RIGHT)
        
        # Frame cho danh sách video
        list_frame = ttk.LabelFrame(main_frame, text="Danh sách video", padding=10)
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
        
        # Frame cho các tùy chọn
        options_frame = ttk.LabelFrame(main_frame, text="Tùy chọn chuyển đổi", padding=10)
        options_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Tạo các tùy chọn chất lượng
        quality_frame = ttk.Frame(options_frame)
        quality_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(quality_frame, text="Chất lượng video:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.quality_var = tk.StringVar(value="high")
        
        ttk.Radiobutton(
            quality_frame,
            text="Cao",
            value="high",
            variable=self.quality_var
        ).pack(side=tk.LEFT, padx=10)
        
        ttk.Radiobutton(
            quality_frame,
            text="Trung bình",
            value="medium",
            variable=self.quality_var
        ).pack(side=tk.LEFT, padx=10)
        
        ttk.Radiobutton(
            quality_frame,
            text="Thấp",
            value="low",
            variable=self.quality_var
        ).pack(side=tk.LEFT, padx=10)
        
        # Tùy chọn nâng cao
        adv_frame = ttk.Frame(options_frame)
        adv_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(adv_frame, text="Framerate (fps):").pack(side=tk.LEFT, padx=(0, 10))
        self.framerate_var = tk.StringVar(value="")
        ttk.Entry(adv_frame, textvariable=self.framerate_var, width=10).pack(side=tk.LEFT)
        ttk.Label(adv_frame, text="(Để trống để giữ nguyên)").pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Label(adv_frame, text="Bitrate video:").pack(side=tk.LEFT, padx=(0, 10))
        self.bitrate_var = tk.StringVar(value="")
        ttk.Entry(adv_frame, textvariable=self.bitrate_var, width=10).pack(side=tk.LEFT)
        ttk.Label(adv_frame, text="(Ví dụ: 5M, để trống để tự động)").pack(side=tk.LEFT, padx=(5, 0))
        
        # Tùy chọn xử lý liên kết
        link_frame = ttk.Frame(options_frame)
        link_frame.pack(fill=tk.X, pady=5)
        
        self.keep_old_links_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            link_frame,
            text="Giữ lại liên kết video cũ (thêm liên kết mới thay vì thay thế)",
            variable=self.keep_old_links_var
        ).pack(anchor=tk.W)
        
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
        
        # Nút chuyển đổi và hủy
        self.convert_button = ttk.Button(
            button_frame, 
            text="Chuyển đổi video đã chọn", 
            style="Bold.TButton",
            command=self.start_convert_videos
        )
        self.convert_button.pack(side=tk.RIGHT, padx=5)
        
        self.cancel_button = ttk.Button(
            button_frame, 
            text="Đóng", 
            command=self.root.destroy
        )
        self.cancel_button.pack(side=tk.RIGHT, padx=5)
        
        # Khởi tạo UI
        self.show_empty_list()
        
        # Bắt đầu quét video sau khi giao diện được tạo
        self.root.after(100, self.start_scan_videos)
    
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
            text="Chưa có video nào được quét. Nhấn nút 'Quét video' để bắt đầu.",
            font=("Arial", 11)
        )
        empty_label.pack(pady=50)
        
        # Disable các nút
        self.convert_button.config(state=tk.DISABLED)
        self.select_all_chk.config(state=tk.DISABLED)
    
    def show_video_list(self):
        """Hiển thị danh sách video cần chuyển đổi"""
        # Xóa tất cả widget trong video_frame
        for widget in self.video_frame.winfo_children():
            widget.destroy()
        
        # Nếu danh sách trống
        if not self.non_h264_videos:
            empty_label = ttk.Label(
                self.video_frame, 
                text="Không tìm thấy video nào cần chuyển đổi sang định dạng H264 + MP3.",
                font=("Arial", 11)
            )
            empty_label.pack(pady=50)
            
            # Disable các nút
            self.convert_button.config(state=tk.DISABLED)
            self.select_all_chk.config(state=tk.DISABLED)
            return
        
        # Enable các nút
        self.convert_button.config(state=tk.NORMAL)
        self.select_all_chk.config(state=tk.NORMAL)
        
        # Tạo header
        header_frame = ttk.Frame(self.video_frame)
        header_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(header_frame, text="Chọn", width=5, style="Header.TLabel").grid(row=0, column=0, padx=5)
        ttk.Label(header_frame, text="Thẻ", width=5, style="Header.TLabel").grid(row=0, column=1, padx=5)
        ttk.Label(header_frame, text="Codec hiện tại", width=20, style="Header.TLabel").grid(row=0, column=2, padx=5)
        ttk.Label(header_frame, text="Đường dẫn", style="Header.TLabel").grid(row=0, column=3, padx=5, sticky=tk.W)
        
        # Separator
        ttk.Separator(self.video_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        # Reset check_vars
        self.check_vars = []
        
        # Thêm các video vào danh sách
        for i, (card_idx, video_path, video_info) in enumerate(self.non_h264_videos):
            var = tk.BooleanVar(value=True)  # Mặc định chọn tất cả
            self.check_vars.append(var)
            
            row_frame = ttk.Frame(self.video_frame)
            row_frame.pack(fill=tk.X, pady=2)
            
            # Checkbox
            chk = ttk.Checkbutton(row_frame, variable=var)
            chk.grid(row=0, column=0, padx=5)
            
            # Card index
            card_label = ttk.Label(row_frame, text=f"#{card_idx+1}")
            card_label.grid(row=0, column=1, padx=5)
            
            # Video codec
            codec_text = "Không xác định"
            if 'video_codec' in video_info and 'audio_codec' in video_info:
                codec_text = f"{video_info['video_codec']} + {video_info['audio_codec']}"
            
            codec_label = ttk.Label(row_frame, text=codec_text)
            codec_label.grid(row=0, column=2, padx=5)
            
            # Video path (shortened if too long)
            short_path = video_path
            if len(short_path) > 60:
                short_path = "..." + short_path[-57:]
            
            path_label = ttk.Label(row_frame, text=short_path)
            path_label.grid(row=0, column=3, padx=5, sticky=tk.W)
            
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
    
    def start_scan_videos(self):
        """Bắt đầu quá trình quét video"""
        self.status_label.config(text="Đang quét video...", foreground="blue")
        self.scan_button.config(state=tk.DISABLED)
        
        # Chạy quá trình quét trong thread riêng
        threading.Thread(target=self.scan_videos, daemon=True).start()
    
    def scan_videos(self):
        """Quét tất cả video trong flashcards"""
        try:
            # Kiểm tra file dữ liệu flashcards
            if not os.path.exists(FLASHCARDS_DATA_PATH):
                self.update_status(f"Không tìm thấy file dữ liệu flashcards: {FLASHCARDS_DATA_PATH}", "red")
                return
            
            # Đọc dữ liệu flashcards
            with open(FLASHCARDS_DATA_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Kiểm tra cấu trúc dữ liệu
            cards = []
            if isinstance(data, list):
                cards = data
            elif isinstance(data, dict) and 'cards' in data:
                cards = data['cards']
            else:
                self.update_status("Cấu trúc dữ liệu flashcards không được hỗ trợ", "red")
                return
            
            # Lưu dữ liệu flashcards
            self.flashcards_data = data
            
            # Hiển thị dialog tiến trình
            progress_dialog = ProgressDialog(
                title="Đang quét video",
                max_value=len(cards)
            )
            
            # Tìm tất cả video không phải định dạng H264 + MP3
            self.non_h264_videos = []
            
            def scan_thread():
                for i, card in enumerate(cards):
                    # Cập nhật tiến trình
                    progress_dialog.update(
                        i + 1,
                        f"Đang quét thẻ {i+1}/{len(cards)}",
                        f"Đang phân tích video trong thẻ #{i+1}"
                    )
                    
                    # Tìm video trong các trường thông thường
                    video_path = card.get('video', card.get('gifUrl', card.get('videoPath', '')))
                    if video_path and os.path.exists(video_path):
                        # Kiểm tra định dạng video
                        if not self.vlc_info.is_h264_mp3(video_path):
                            # Lấy thông tin video
                            video_info = self.vlc_info.get_media_info(video_path)
                            self.non_h264_videos.append((i, video_path, video_info))
                    
                    # Tìm video trong nội dung HTML của front và back
                    front_html = card.get('front', '')
                    front_videos = find_video_links(front_html)
                    for video_path in front_videos:
                        if os.path.exists(video_path):
                            # Kiểm tra định dạng video
                            if not self.vlc_info.is_h264_mp3(video_path):
                                # Lấy thông tin video
                                video_info = self.vlc_info.get_media_info(video_path)
                                self.non_h264_videos.append((i, video_path, video_info))
                    
                    back_html = card.get('back', '')
                    back_videos = find_video_links(back_html)
                    for video_path in back_videos:
                        if os.path.exists(video_path):
                            # Kiểm tra định dạng video
                            if not self.vlc_info.is_h264_mp3(video_path):
                                # Lấy thông tin video
                                video_info = self.vlc_info.get_media_info(video_path)
                                self.non_h264_videos.append((i, video_path, video_info))
                
                # Loại bỏ các video trùng lặp
                unique_videos = []
                seen = set()
                for item in self.non_h264_videos:
                    # Sử dụng path làm key để kiểm tra trùng lặp
                    if item[1] not in seen:
                        unique_videos.append(item)
                        seen.add(item[1])
                
                self.non_h264_videos = unique_videos
                
                # Đóng dialog tiến trình
                progress_dialog.close()
                
                # Cập nhật giao diện trong main thread
                self.root.after(0, self.finish_scan)
            
            # Khởi chạy thread quét
            thread = threading.Thread(target=scan_thread, daemon=True)
            thread.start()
            
            # Hiển thị dialog và đợi thread hoàn thành
            progress_dialog.show()
            
        except Exception as e:
            self.update_status(f"Lỗi khi quét video: {str(e)}", "red")
            self.scan_button.config(state=tk.NORMAL)
    
    def finish_scan(self):
        """Hoàn thành quá trình quét video"""
        # Hiển thị danh sách video
        self.show_video_list()
        
        # Cập nhật trạng thái
        count = len(self.non_h264_videos)
        if count > 0:
            self.update_status(f"Đã tìm thấy {count} video cần chuyển đổi sang H264 + MP3", "green")
        else:
            self.update_status("Không tìm thấy video nào cần chuyển đổi", "green")
        
        self.scan_button.config(state=tk.NORMAL)
    
    def update_status(self, message, color="black"):
        """Cập nhật thông báo trạng thái"""
        self.status_label.config(text=message, foreground=color)
    
    def start_convert_videos(self):
        """Bắt đầu quá trình chuyển đổi video"""
        # Lấy danh sách video đã chọn
        self.selected_videos = []
        for i, var in enumerate(self.check_vars):
            if var.get():
                self.selected_videos.append(self.non_h264_videos[i])
        
        # Kiểm tra xem có video nào được chọn không
        if not self.selected_videos:
            messagebox.showinfo("Thông báo", "Bạn chưa chọn video nào để chuyển đổi.")
            return
        
        # Hiển thị xác nhận
        confirm = messagebox.askyesno(
            "Xác nhận", 
            f"Bạn có muốn chuyển đổi {len(self.selected_videos)} video đã chọn sang định dạng H264 + MP3 không?"
        )
        
        if not confirm:
            return
        
        # Disable các nút
        self.convert_button.config(state=tk.DISABLED)
        self.scan_button.config(state=tk.DISABLED)
        
        # Cập nhật trạng thái
        self.update_status(f"Đang chuyển đổi {len(self.selected_videos)} video...", "blue")
        
        # Chạy quá trình chuyển đổi trong thread riêng
        threading.Thread(target=self.convert_videos, daemon=True).start()
    
    def convert_videos(self):
        """Chuyển đổi các video đã chọn"""
        try:
            # Lấy các tùy chọn
            quality = self.quality_var.get()
            framerate = None
            if self.framerate_var.get() and self.framerate_var.get().isdigit():
                framerate = int(self.framerate_var.get())
            
            bitrate = self.bitrate_var.get() if self.bitrate_var.get() else None
            
            # Kiểm tra FFmpeg
            ffmpeg_path = get_ffmpeg_path()
            if not ffmpeg_path:
                self.root.after(0, lambda: messagebox.showerror(
                    "Lỗi", 
                    "Không thể tìm thấy hoặc tải xuống FFmpeg. Không thể chuyển đổi video."
                ))
                self.root.after(0, lambda: self.update_status("Không tìm thấy FFmpeg", "red"))
                self.root.after(0, lambda: self.convert_button.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.scan_button.config(state=tk.NORMAL))
                return
            
            # Hiển thị dialog tiến trình
            progress_dialog = ProgressDialog(
                title="Tiến trình chuyển đổi video",
                max_value=len(self.selected_videos)
            )
            
            # Reset danh sách video đã chuyển đổi
            self.converted_videos = {}
            
            def convert_thread():
                for i, (card_idx, video_path, _) in enumerate(self.selected_videos):
                    # Cập nhật tiến trình
                    progress_dialog.update(
                        i + 1,
                        f"Đang chuyển đổi video {i+1}/{len(self.selected_videos)}",
                        f"Thẻ #{card_idx+1}: {os.path.basename(video_path)}"
                    )
                    
                    # Chuyển đổi video
                    h264_path = convert_to_h264_mp3(
                        video_path,
                        quality=quality,
                        framerate=framerate,
                        bitrate=bitrate
                    )
                    
                    if h264_path:
                        # Lưu đường dẫn vào danh sách video đã chuyển đổi
                        if card_idx not in self.converted_videos:
                            self.converted_videos[card_idx] = []
                        
                        self.converted_videos[card_idx].append({
                            'old_path': video_path,
                            'new_path': h264_path
                        })
                
                # Đóng dialog tiến trình
                progress_dialog.close()
                
                # Cập nhật các thẻ trong main thread
                self.root.after(0, self.update_flashcards)
            
            # Khởi chạy thread chuyển đổi
            thread = threading.Thread(target=convert_thread, daemon=True)
            thread.start()
            
            # Hiển thị dialog và đợi thread hoàn thành
            progress_dialog.show()
            
        except Exception as e:
            self.update_status(f"Lỗi khi chuyển đổi video: {str(e)}", "red")
            self.convert_button.config(state=tk.NORMAL)
            self.scan_button.config(state=tk.NORMAL)
    
    def update_flashcards(self):
        """Cập nhật liên kết video trong flashcards"""
        try:
            # Kiểm tra xem có video nào được chuyển đổi không
            if not self.converted_videos:
                self.update_status("Không có video nào được chuyển đổi", "red")
                self.convert_button.config(state=tk.NORMAL)
                self.scan_button.config(state=tk.NORMAL)
                return
            
            # Lấy danh sách thẻ
            cards = []
            if isinstance(self.flashcards_data, list):
                cards = self.flashcards_data
            elif isinstance(self.flashcards_data, dict) and 'cards' in self.flashcards_data:
                cards = self.flashcards_data['cards']
            
            # Kiểm tra xem có giữ lại liên kết cũ không
            keep_old_links = self.keep_old_links_var.get()
            
            # Cập nhật các thẻ
            updated_count = 0
            
            for card_idx, video_list in self.converted_videos.items():
                for video_info in video_list:
                    old_path = video_info['old_path']
                    new_path = video_info['new_path']
                    
                    # Xử lý front
                    if 'front' in cards[card_idx]:
                        front = cards[card_idx]['front']
                        if old_path in front:
                            if keep_old_links:
                                # Tìm thẻ video chứa old_path
                                old_video_tag = None
                                for line in front.split('\n'):
                                    if '<video' in line and old_path in line:
                                        old_video_tag = line
                                        break
                                
                                if old_video_tag:
                                    # Tạo thẻ video mới với đường dẫn mới
                                    new_video_tag = old_video_tag.replace(old_path, new_path)
                                    # Chèn thẻ mới ngay sau thẻ cũ
                                    front = front.replace(old_video_tag, old_video_tag + '\n' + new_video_tag)
                                    cards[card_idx]['front'] = front
                            else:
                                # Thay thế đường dẫn cũ bằng đường dẫn mới
                                front = front.replace(old_path, new_path)
                                cards[card_idx]['front'] = front
                    
                    # Xử lý back
                    if 'back' in cards[card_idx]:
                        back = cards[card_idx]['back']
                        if old_path in back:
                            if keep_old_links:
                                # Tìm thẻ video chứa old_path
                                old_video_tag = None
                                for line in back.split('\n'):
                                    if '<video' in line and old_path in line:
                                        old_video_tag = line
                                        break
                                
                                if old_video_tag:
                                    # Tạo thẻ video mới với đường dẫn mới
                                    new_video_tag = old_video_tag.replace(old_path, new_path)
                                    # Chèn thẻ mới ngay sau thẻ cũ
                                    back = back.replace(old_video_tag, old_video_tag + '\n' + new_video_tag)
                                    cards[card_idx]['back'] = back
                            else:
                                # Thay thế đường dẫn cũ bằng đường dẫn mới
                                back = back.replace(old_path, new_path)
                                cards[card_idx]['back'] = back
                    
                    # Cập nhật các trường video khác
                    if 'video' in cards[card_idx] and cards[card_idx]['video'] == old_path:
                        if keep_old_links:
                            cards[card_idx]['videoH264'] = new_path
                        else:
                            cards[card_idx]['video'] = new_path
                    
                    if 'gifUrl' in cards[card_idx] and cards[card_idx]['gifUrl'] == old_path:
                        if keep_old_links:
                            cards[card_idx]['gifUrlH264'] = new_path
                        else:
                            cards[card_idx]['gifUrl'] = new_path
                    
                    if 'videoPath' in cards[card_idx] and cards[card_idx]['videoPath'] == old_path:
                        if keep_old_links:
                            cards[card_idx]['videoPathH264'] = new_path
                        else:
                            cards[card_idx]['videoPath'] = new_path
                
                updated_count += 1
            
            # Tạo bản sao lưu
            backup_path = f"{FLASHCARDS_DATA_PATH}.bak"
            shutil.copy2(FLASHCARDS_DATA_PATH, backup_path)
            
            # Lưu dữ liệu mới
            if isinstance(self.flashcards_data, list):
                with open(FLASHCARDS_DATA_PATH, 'w', encoding='utf-8') as f:
                    json.dump(cards, f, ensure_ascii=False, indent=2)
            else:  # dict với thuộc tính 'cards'
                self.flashcards_data['cards'] = cards
                with open(FLASHCARDS_DATA_PATH, 'w', encoding='utf-8') as f:
                    json.dump(self.flashcards_data, f, ensure_ascii=False, indent=2)
            
            # Hiển thị thông báo kết quả
            total_videos = sum(len(videos) for videos in self.converted_videos.values())
            
            result_message = (
                f"Đã chuyển đổi thành công {total_videos} video sang định dạng H264 + MP3.\n\n"
                f"Số thẻ đã cập nhật: {updated_count}\n\n"
            )
            
            if keep_old_links:
                result_message += "Các video gốc vẫn được giữ lại trong thẻ.\n"
                result_message += "Các video H264 + MP3 mới đã được thêm song song với video gốc."
            else:
                result_message += "Các liên kết video gốc đã được thay thế bằng liên kết video H264 + MP3 mới."
            
            # Hiển thị thông báo
            messagebox.showinfo("Kết quả chuyển đổi", result_message)
            
            # Cập nhật trạng thái
            self.update_status(f"Đã chuyển đổi thành công {total_videos} video và cập nhật {updated_count} thẻ", "green")
            
            # Quét lại video
            self.start_scan_videos()
            
        except Exception as e:
            self.update_status(f"Lỗi khi cập nhật flashcards: {str(e)}", "red")
            self.convert_button.config(state=tk.NORMAL)
            self.scan_button.config(state=tk.NORMAL)


def main():
    # Tạo cửa sổ chính
    root = tk.Tk()
    app = VideoSelectionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
