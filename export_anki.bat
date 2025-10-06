@echo off
REM Batch file để chạy công cụ xuất dữ liệu sang Anki
REM Tạo bởi GitHub Copilot - Ngày 1/9/2025

echo ===== CÔNG CỤ XUẤT DỮ LIỆU SANG ANKI =====
echo Đang khởi chạy...
echo.

python "%~dp0export_to_anki.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Có lỗi xảy ra khi chạy script. Vui lòng kiểm tra lại.
    echo Nhấn phím bất kỳ để thoát...
    pause > nul
)
