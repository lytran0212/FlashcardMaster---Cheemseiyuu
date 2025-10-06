"""
Các sửa đổi sau cần được áp dụng vào file flashcard_app.py
để giải quyết vấn đề phát âm thanh từ video khi sử dụng VBCable
"""

# Thay đổi 1: Cải thiện hàm extract_audio_from_video để thêm phương pháp trích xuất thay thế
"""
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
"""

# Thay đổi 2: Cải thiện hàm _update_video_frame để phát âm thanh tốt hơn
"""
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
                        # Phát lại từ đầu
                        pygame.mixer.music.play()
                        print("Đã khởi động lại âm thanh khi video lặp lại")
                except Exception as audio_err:
                    print(f"Lỗi khi khởi động lại âm thanh: {audio_err}")
            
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
            
            # Vẽ frame vào canvas
            self.video_canvas.create_image(x_position, y_position, anchor="nw", image=img_tk)
            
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
                            pygame.mixer.music.play()
                            print("Phát âm thanh lần đầu cùng với video")
                            self.audio_started = True
                        except Exception as play_err:
                            print(f"Lỗi khi phát âm thanh: {play_err}")
                            # Thử phương pháp thay thế với Sound thay vì music
                            if hasattr(self, 'temp_audio_file') and os.path.exists(self.temp_audio_file):
                                try:
                                    sound = pygame.mixer.Sound(self.temp_audio_file)
                                    sound.play()
                                    print("Đã thử phát âm thanh bằng Sound")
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
"""

# Thay đổi 3: Cải thiện phần khởi tạo pygame ở đầu file
"""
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
"""

# Phần hướng dẫn:
print("""
Để cải thiện khả năng phát âm thanh từ video trong ứng dụng FlashCardMaster khi sử dụng VBCable:

1. Thay thế hàm `extract_audio_from_video` trong file flashcard_app.py với phiên bản cải tiến ở trên
2. Thay thế hàm `_update_video_frame` với phiên bản mới ở trên
3. Thay thế phần khởi tạo pygame ở đầu file với phiên bản cải tiến

Các thay đổi trên sẽ:
* Thêm phương pháp trích xuất âm thanh thay thế khi phương pháp đầu tiên thất bại
* Cải thiện quá trình khởi tạo pygame mixer với nhiều tham số hơn
* Thêm xử lý lỗi và debugging chi tiết hơn
* Lưu trữ đường dẫn đến file âm thanh tạm thời để sử dụng ở nhiều nơi

Đối với hệ thống của bạn, cần đảm bảo:
1. FFmpeg đã được cài đặt và có trong PATH
2. VBCable đã được cài đặt và đặt làm thiết bị phát/ghi mặc định
3. Các thư viện Python cần thiết: pygame, opencv-python, pillow đã được cài đặt

Nếu các vấn đề vẫn tiếp tục, hãy thử:
* Kiểm tra đường dẫn FFMPEG_PATH trong code (thường ở đầu file)
* Kiểm tra quyền truy cập vào thư mục tạm thời
* Đảm bảo rằng Windows có quyền truy cập vào thiết bị âm thanh
""")