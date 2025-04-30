import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import threading
import time
from PIL import Image, ImageTk
import imageio
import numpy as np
import pyautogui
import pyscreenrec
import datetime

class FlashcardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Flashcard Learning App")
        self.root.geometry("1000x700")
        self.root.minsize(900, 600)
        
        # Thiết lập biến
        self.flashcards = []
        self.current_index = 0
        self.is_recording = False
        self.recorder = None
        self.recording_thread = None
        self.temp_video_path = ""
        self.temp_gif_path = ""
        
        # Tạo frame chính
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Tạo giao diện
        self.create_flashcard_form()
        self.create_flashcard_display()
        self.create_toolbar()
        
        # Định kỳ cập nhật hiển thị GIF
        self.update_gif()
        
        # Tải dữ liệu nếu có
        self.load_flashcards()
        
    def create_toolbar(self):
        """Tạo thanh công cụ với các nút chức năng"""
        toolbar = ttk.Frame(self.main_frame)
        toolbar.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))
        
        ttk.Button(toolbar, text="New Deck", command=self.new_deck).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Save Deck", command=self.save_deck).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Load Deck", command=self.load_deck).pack(side=tk.LEFT, padx=5)
        
        # Thêm điều khiển chuyển card
        navigation = ttk.Frame(toolbar)
        navigation.pack(side=tk.RIGHT)
        
        self.prev_btn = ttk.Button(navigation, text="Previous", command=self.prev_card)
        self.prev_btn.pack(side=tk.LEFT, padx=5)
        
        self.card_counter = ttk.Label(navigation, text="0/0")
        self.card_counter.pack(side=tk.LEFT, padx=10)
        
        self.next_btn = ttk.Button(navigation, text="Next", command=self.next_card)
        self.next_btn.pack(side=tk.LEFT, padx=5)
        
        self.update_navigation_state()
    
    def create_flashcard_form(self):
        """Tạo form nhập thẻ flashcard mới"""
        form_frame = ttk.LabelFrame(self.main_frame, text="Create New Flashcard", padding="10")
        form_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Original Text (front of card)
        ttk.Label(form_frame, text="Original Text *").pack(anchor=tk.W, pady=(5, 0))
        self.original_text = ttk.Entry(form_frame, width=30)
        self.original_text.pack(fill=tk.X, pady=(0, 10))
        
        # Romaji
        ttk.Label(form_frame, text="Romaji").pack(anchor=tk.W, pady=(5, 0))
        self.romaji = ttk.Entry(form_frame, width=30)
        self.romaji.pack(fill=tk.X, pady=(0, 10))
        
        # Meaning
        ttk.Label(form_frame, text="Meaning").pack(anchor=tk.W, pady=(5, 0))
        self.meaning = ttk.Entry(form_frame, width=30)
        self.meaning.pack(fill=tk.X, pady=(0, 10))
        
        # Notes
        ttk.Label(form_frame, text="Notes").pack(anchor=tk.W, pady=(5, 0))
        self.notes = tk.Text(form_frame, width=30, height=5)
        self.notes.pack(fill=tk.X, pady=(0, 10))
        
        # Thêm nút chức năng
        ttk.Button(form_frame, text="Add Flashcard", command=self.add_flashcard).pack(fill=tk.X, pady=10)
    
    def create_flashcard_display(self):
        """Tạo khu vực hiển thị flashcard"""
        self.display_frame = ttk.LabelFrame(self.main_frame, text="Flashcard", padding="10")
        self.display_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Tạo hiệu ứng lật thẻ
        self.card_frame = ttk.Frame(self.display_frame)
        self.card_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Mặt trước (front)
        self.front_frame = ttk.Frame(self.card_frame, padding="20")
        self.front_frame.pack(fill=tk.BOTH, expand=True)
        
        # Container cho GIF
        self.gif_container = ttk.Label(self.front_frame)
        self.gif_container.pack(pady=(0, 20))
        
        # Text chính
        self.front_text = ttk.Label(self.front_frame, font=("Arial", 24), wraplength=400)
        self.front_text.pack(pady=20)
        
        ttk.Label(self.front_frame, text="Click to flip").pack(side=tk.BOTTOM, pady=10)
        
        # Mặt sau (back)
        self.back_frame = ttk.Frame(self.card_frame, padding="20")
        
        # Nội dung mặt sau
        self.back_content = ttk.Frame(self.back_frame)
        self.back_content.pack(fill=tk.BOTH, expand=True)
        
        # Original text
        ttk.Label(self.back_content, text="Original Text:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(10, 0))
        self.back_original = ttk.Label(self.back_content, font=("Arial", 12), wraplength=400)
        self.back_original.pack(anchor=tk.W, pady=(0, 10))
        
        # Romaji
        ttk.Label(self.back_content, text="Romaji:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(10, 0))
        self.back_romaji = ttk.Label(self.back_content, font=("Arial", 12), wraplength=400)
        self.back_romaji.pack(anchor=tk.W, pady=(0, 10))
        
        # Meaning
        ttk.Label(self.back_content, text="Meaning:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(10, 0))
        self.back_meaning = ttk.Label(self.back_content, font=("Arial", 12), wraplength=400)
        self.back_meaning.pack(anchor=tk.W, pady=(0, 10))
        
        # Notes
        ttk.Label(self.back_content, text="Notes:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(10, 0))
        self.back_notes = ttk.Label(self.back_content, font=("Arial", 12), wraplength=400)
        self.back_notes.pack(anchor=tk.W, pady=(0, 10))
        
        # Recording control frame
        recording_frame = ttk.LabelFrame(self.back_frame, text="Screen Recording")
        recording_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=10)
        
        self.record_btn = ttk.Button(recording_frame, text="Start Recording Screen & Audio", command=self.toggle_recording)
        self.record_btn.pack(pady=10)
        
        # Thêm sự kiện lật thẻ
        self.front_frame.bind("<Button-1>", lambda e: self.flip_card("back"))
        self.back_frame.bind("<Button-1>", lambda e: self.flip_card("front"))
        
        # Mặc định hiển thị mặt trước
        self.current_side = "front"
    
    def flip_card(self, side):
        """Lật thẻ flashcard"""
        if side == "back" and self.current_side == "front":
            self.front_frame.pack_forget()
            self.back_frame.pack(fill=tk.BOTH, expand=True)
            self.current_side = "back"
        elif side == "front" and self.current_side == "back":
            self.back_frame.pack_forget()
            self.front_frame.pack(fill=tk.BOTH, expand=True)
            self.current_side = "front"
    
    def add_flashcard(self):
        """Thêm một flashcard mới vào danh sách"""
        original = self.original_text.get().strip()
        if not original:
            messagebox.showerror("Error", "Original text is required")
            return
        
        new_card = {
            "originalText": original,
            "romaji": self.romaji.get().strip(),
            "meaning": self.meaning.get().strip(),
            "notes": self.notes.get("1.0", tk.END).strip(),
            "gifUrl": None
        }
        
        self.flashcards.append(new_card)
        
        # Reset form
        self.original_text.delete(0, tk.END)
        self.romaji.delete(0, tk.END)
        self.meaning.delete(0, tk.END)
        self.notes.delete("1.0", tk.END)
        
        # Hiển thị thẻ mới nếu chưa có thẻ nào
        if len(self.flashcards) == 1:
            self.current_index = 0
            self.display_current_card()
        
        # Lưu flashcards
        self.save_flashcards()
        self.update_navigation_state()
        
        messagebox.showinfo("Success", "Flashcard added successfully")
    
    def toggle_recording(self):
        """Bật/tắt ghi màn hình"""
        if not self.is_recording:
            self.start_recording()
        else:
            self.stop_recording()
    
    def start_recording(self):
        """Bắt đầu ghi màn hình và âm thanh"""
        try:
            self.is_recording = True
            self.record_btn.config(text="Stop Recording")
            
            # Tạo tên file tạm thời
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.temp_video_path = f"recording_{timestamp}.mp4"
            
            # Bắt đầu ghi màn hình trên một thread riêng
            self.recorder = pyscreenrec.ScreenRecorder()
            self.recording_thread = threading.Thread(
                target=self.recorder.record_screen,
                args=(self.temp_video_path, 10),  # Record at 10 FPS
                kwargs={"timestamp": False}
            )
            self.recording_thread.daemon = True
            self.recording_thread.start()
            
            messagebox.showinfo("Recording", "Screen recording started. Press 'Stop Recording' when finished.")
        
        except Exception as e:
            self.is_recording = False
            messagebox.showerror("Error", f"Failed to start recording: {str(e)}")
            self.record_btn.config(text="Start Recording Screen & Audio")
    
    def stop_recording(self):
        """Dừng ghi màn hình và chuyển đổi sang GIF"""
        try:
            if self.recorder:
                self.recorder.stop()
                self.is_recording = False
                self.record_btn.config(text="Start Recording Screen & Audio")
                
                # Đợi xử lý kết thúc
                if self.recording_thread:
                    self.recording_thread.join(timeout=2.0)
                
                # Chuyển đổi sang GIF
                self.convert_to_gif()
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop recording: {str(e)}")
            self.is_recording = False
            self.record_btn.config(text="Start Recording Screen & Audio")
    
    def convert_to_gif(self):
        """Chuyển đổi video thành GIF và đính kèm vào thẻ hiện tại"""
        try:
            if not os.path.exists(self.temp_video_path):
                messagebox.showerror("Error", "Recording file not found")
                return
            
            # Thông báo chuyển đổi
            messagebox.showinfo("Processing", "Converting video to GIF. This may take a moment...")
            
            # Tạo tên file GIF
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.temp_gif_path = f"flashcard_gif_{timestamp}.gif"
            
            # Tiến hành chuyển đổi - Đọc video
            video = imageio.get_reader(self.temp_video_path)
            
            # Lấy FPS
            fps = 10  # Default to 10 FPS
            
            # Lấy tất cả các frame
            frames = []
            for frame in video:
                frames.append(frame)
            
            # Giảm kích thước và FPS để giảm dung lượng file
            resized_frames = []
            for i, frame in enumerate(frames):
                if i % 2 == 0:  # Lấy mỗi frame thứ 2 để giảm FPS
                    # Giảm kích thước xuống 50%
                    h, w, _ = frame.shape
                    new_h, new_w = h // 2, w // 2
                    resized = Image.fromarray(frame).resize((new_w, new_h), Image.LANCZOS)
                    resized_frames.append(np.array(resized))
            
            # Lưu thành GIF
            imageio.mimsave(self.temp_gif_path, resized_frames, fps=5)  # Giảm FPS xuống 5
            
            # Cập nhật flashcard hiện tại với đường dẫn GIF
            if self.flashcards and 0 <= self.current_index < len(self.flashcards):
                self.flashcards[self.current_index]["gifUrl"] = os.path.abspath(self.temp_gif_path)
                
                # Hiển thị GIF mới
                self.load_gif(self.flashcards[self.current_index]["gifUrl"])
                
                # Lưu flashcards
                self.save_flashcards()
                
                messagebox.showinfo("Success", "GIF created and attached to flashcard")
            
            # Xóa file video tạm thời
            if os.path.exists(self.temp_video_path):
                os.remove(self.temp_video_path)
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to convert video to GIF: {str(e)}")
    
    def display_current_card(self):
        """Hiển thị flashcard hiện tại"""
        if not self.flashcards or self.current_index >= len(self.flashcards):
            # Xóa hiển thị
            self.front_text.config(text="")
            self.back_original.config(text="")
            self.back_romaji.config(text="")
            self.back_meaning.config(text="")
            self.back_notes.config(text="")
            # Xóa GIF
            self.load_gif(None)
            return
        
        card = self.flashcards[self.current_index]
        
        # Cập nhật mặt trước
        self.front_text.config(text=card.get("originalText", ""))
        
        # Cập nhật mặt sau
        self.back_original.config(text=card.get("originalText", ""))
        self.back_romaji.config(text=card.get("romaji", ""))
        self.back_meaning.config(text=card.get("meaning", ""))
        self.back_notes.config(text=card.get("notes", ""))
        
        # Tải GIF nếu có
        self.load_gif(card.get("gifUrl"))
        
        # Luôn hiển thị mặt trước khi chuyển card
        self.flip_card("front")
        
        # Cập nhật thông tin số thẻ
        self.card_counter.config(text=f"{self.current_index + 1}/{len(self.flashcards)}")
    
    def load_gif(self, gif_path):
        """Tải và hiển thị GIF"""
        if gif_path and os.path.exists(gif_path):
            try:
                # Đọc GIF và lưu các frame
                self.gif_frames = []
                gif = Image.open(gif_path)
                
                # Lưu các frame của GIF
                try:
                    while True:
                        self.gif_frames.append(ImageTk.PhotoImage(gif.copy()))
                        gif.seek(gif.tell() + 1)
                except EOFError:
                    pass
                
                # Hiển thị frame đầu tiên
                if self.gif_frames:
                    self.current_gif_frame = 0
                    self.gif_container.config(image=self.gif_frames[0])
                    self.gif_container.image = self.gif_frames[0]
            except Exception as e:
                print(f"Error loading GIF: {e}")
        else:
            # Xóa GIF hiện tại
            self.gif_frames = []
            self.gif_container.config(image="")
    
    def update_gif(self):
        """Cập nhật hiển thị GIF để tạo animation"""
        if hasattr(self, 'gif_frames') and self.gif_frames:
            self.current_gif_frame = (self.current_gif_frame + 1) % len(self.gif_frames)
            self.gif_container.config(image=self.gif_frames[self.current_gif_frame])
            self.gif_container.image = self.gif_frames[self.current_gif_frame]
        
        # Đặt lịch gọi lại hàm này
        self.root.after(100, self.update_gif)  # 100ms cho mỗi frame
    
    def next_card(self):
        """Chuyển đến thẻ tiếp theo"""
        if self.flashcards and self.current_index < len(self.flashcards) - 1:
            self.current_index += 1
            self.display_current_card()
            self.update_navigation_state()
    
    def prev_card(self):
        """Chuyển đến thẻ trước đó"""
        if self.flashcards and self.current_index > 0:
            self.current_index -= 1
            self.display_current_card()
            self.update_navigation_state()
    
    def update_navigation_state(self):
        """Cập nhật trạng thái các nút điều hướng"""
        if not self.flashcards:
            self.prev_btn.config(state=tk.DISABLED)
            self.next_btn.config(state=tk.DISABLED)
            self.card_counter.config(text="0/0")
            return
        
        self.prev_btn.config(state=tk.NORMAL if self.current_index > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_index < len(self.flashcards) - 1 else tk.DISABLED)
        self.card_counter.config(text=f"{self.current_index + 1}/{len(self.flashcards)}")
    
    def new_deck(self):
        """Tạo bộ thẻ mới"""
        if self.flashcards:
            confirm = messagebox.askyesno("Confirm", "Are you sure you want to create a new deck? All unsaved changes will be lost.")
            if not confirm:
                return
        
        self.flashcards = []
        self.current_index = 0
        self.display_current_card()
        self.update_navigation_state()
        self.save_flashcards()
    
    def save_deck(self):
        """Lưu bộ thẻ vào một file"""
        if not self.flashcards:
            messagebox.showinfo("Info", "No flashcards to save")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Save Flashcard Deck"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.flashcards, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Success", f"Deck saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save deck: {str(e)}")
    
    def load_deck(self):
        """Tải bộ thẻ từ file"""
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Open Flashcard Deck"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if isinstance(data, list):
                    self.flashcards = data
                    self.current_index = 0 if self.flashcards else -1
                    self.display_current_card()
                    self.update_navigation_state()
                    self.save_flashcards()
                    messagebox.showinfo("Success", "Deck loaded successfully")
                else:
                    messagebox.showerror("Error", "Invalid deck format")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load deck: {str(e)}")
    
    def save_flashcards(self):
        """Lưu flashcards vào file cục bộ để tự động tải lại sau này"""
        try:
            with open("flashcards_data.json", 'w', encoding='utf-8') as f:
                json.dump(self.flashcards, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving flashcards: {e}")
    
    def load_flashcards(self):
        """Tải flashcards từ file cục bộ nếu có"""
        try:
            if os.path.exists("flashcards_data.json"):
                with open("flashcards_data.json", 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if isinstance(data, list):
                    self.flashcards = data
                    self.current_index = 0 if self.flashcards else -1
                    self.display_current_card()
                    self.update_navigation_state()
        except Exception as e:
            print(f"Error loading flashcards: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FlashcardApp(root)
    root.mainloop()