### ⚡ 1. Khởi chạy đồng thời cả 3 dịch vụ (Khuyên dùng):
  
    make run-local
  
  • Cách hoạt động: Lệnh này sẽ tự động khởi động đồng thời ComfyUI (cổng 8188), FastAPI Backend (cổng
  8000), và Streamlit Web UI (cổng 8501) chạy song song.
  • Tắt nhanh: Khi muốn tắt toàn bộ dự án, bạn chỉ cần nhấn tổ hợp phím  Ctrl + C , lệnh sẽ tự động   
  thu hồi và tắt sạch sẽ cả 3 tiến trình ngầm cùng lúc để giải phóng tài nguyên CPU/GPU cho máy tính  
  của bạn.
  ──────
  ### 🔍 2. Khởi chạy riêng lẻ từng dịch vụ:
  
  Nếu muốn chạy riêng biệt từng cái trên các cửa sổ Terminal khác nhau, bạn dùng các lệnh sau:        
  
  • Chạy riêng ComfyUI:
    make run-comfy
  
  • Chạy riêng FastAPI Backend:
    make run-local-api
  
  • Chạy riêng giao diện Streamlit UI:
    make run-local-ui
  