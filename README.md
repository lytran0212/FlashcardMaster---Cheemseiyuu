# Ứng dụng Flashcard Học Ngôn ngữ

Ứng dụng flashcard với khả năng ghi màn hình và tạo GIF, được thiết kế đặc biệt cho việc học ngôn ngữ.

## Tính năng chính

- Tạo và quản lý các flashcard với thông tin chi tiết:
  - Nguyên văn câu (mặt trước của thẻ)
  - Romaji
  - Nghĩa câu
  - Ghi chú bổ sung
- Ghi màn hình và âm thanh trong nền
- Tự động chuyển đổi bản ghi thành GIF và đính kèm vào thẻ flashcard hiện tại
- Lật thẻ để xem thông tin chi tiết
- Lưu/tải bộ thẻ flashcard vào/từ file

## Cài đặt và chạy

1. Đảm bảo đã cài đặt Python 3.6 trở lên
2. Chạy file `run.py` để khởi động ứng dụng:
   ```
   python run.py
   ```
   
   Ứng dụng sẽ tự động cài đặt các thư viện cần thiết nếu chưa có.

## Cách sử dụng

### Tạo thẻ mới

1. Điền thông tin vào các trường trong form bên trái:
   - Nguyên văn câu (bắt buộc)
   - Romaji
   - Nghĩa câu
   - Ghi chú
2. Nhấn "Add Flashcard" để thêm thẻ mới vào bộ sưu tập

### Xem và lật thẻ

1. Sử dụng các nút "Previous" và "Next" để di chuyển giữa các thẻ
2. Nhấp vào thẻ để lật sang mặt sau (hoặc mặt trước)

### Ghi màn hình và tạo GIF

1. Lật thẻ sang mặt sau
2. Nhấn "Start Recording Screen & Audio"
3. Thực hiện các thao tác trên màn hình bạn muốn ghi lại
4. Nhấn "Stop Recording" khi hoàn tất
5. Đợi trong khi ứng dụng chuyển đổi video sang GIF
6. GIF sẽ tự động được đính kèm vào thẻ và hiển thị trên mặt trước của thẻ

### Lưu và tải bộ thẻ

- Nhấn "Save Deck" để lưu bộ thẻ hiện tại vào file JSON
- Nhấn "Load Deck" để tải bộ thẻ từ file JSON
- Nhấn "New Deck" để tạo bộ thẻ mới (xóa tất cả thẻ hiện tại)

## Yêu cầu hệ thống

- Python 3.6 trở lên
- Các thư viện: tkinter, pillow, numpy, pyautogui, imageio, pyscreenrec, pyaudio
- Hỗ trợ các hệ điều hành: Windows, macOS, Linux