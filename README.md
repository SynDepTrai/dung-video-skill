# dung-video-skill

Một skill dùng chung cho Antigravity và Codex. Nhập một dòng chủ đề, trợ lý viết kịch bản, chia cảnh, tạo phụ đề và dựng video. Mặc định: tiếng Việt, khung dọc 9:16, khoảng 25–40 giây.

## Cách gọi

Mở thư mục repo trong Antigravity hoặc Codex. Nếu đã cài skill cho tài khoản Windows, có thể gọi từ dự án khác.

| Nơi dùng | Ví dụ |
| --- | --- |
| Antigravity | `/dung-video Vì sao Wi-Fi phòng trọ yếu?` |
| Codex | `$dung-video Vì sao Wi-Fi phòng trọ yếu?` |
| Chat với Travis | `Dựng video: Vì sao Wi-Fi phòng trọ yếu?` |

Trong ChatGPT thường, nếu tài khoản hỗ trợ Skills, dùng gói cài riêng `dung-video.zip` (không dùng ZIP toàn repo): Plugins → Skills → Add → Upload from your computer. Sau đó chọn skill bằng @ khi có trong danh sách. Cài local không đồng nghĩa với cài vào tài khoản ChatGPT.

## Chạy thử phần dựng offline

Cần Python 3, FFmpeg và FFprobe trên PATH. Mở PowerShell tại thư mục repo:

```powershell
python .agents/skills/dung-video/scripts/render.py .agents/skills/dung-video/example.json outputs/demo-wifi
```

Dùng thư mục đầu ra mới cho mỗi lần chạy. Bản mẫu tạo MP4 xem trước, MP4 sạch, bốn đoạn rời, timeline CSV và phụ đề SRT. Bản dựng mẫu có chữ, không có giọng đọc.

Nếu có CapCut Desktop, mở một project mới, nhập các đoạn rời theo thứ tự trong timeline CSV và nhập SRT thành track phụ đề. Chỉ gọi đầu ra là project CapCut nếu đã mở lại và kiểm tra được timeline chỉnh sửa. Mặc định không tải clip cá nhân lên dịch vụ, không ghi đè nguồn và không đăng video.

## Cấu trúc

- `.agents/skills/dung-video/SKILL.md`: quy trình và quy tắc chọn cách dựng.
- `.agents/skills/dung-video/example.json`: chủ đề, lời thoại và cảnh mẫu.
- `.agents/skills/dung-video/scripts/render.py`: dựng bản mẫu từ kế hoạch JSON.

## Cắt clip thật

Đặt bản sao clip gốc cạnh file kế hoạch JSON. Một cảnh có thể thêm "source": "clip.mp4", "start": 1.5 và "keep_audio": true. Mốc tính theo giây; "seconds" là thời lượng đoạn muốn giữ. Bản dựng giữ tiếng nguồn nếu có và đệm im lặng ở cảnh chữ. Đặt "keep_audio": false để tắt tiếng cảnh đó. File nguồn không bị sửa. Khung 9:16 đệm viền để không bị cắt mất nội dung, và xuất MP4 đã bỏ metadata nguồn.

Chạy kiểm thử tích hợp bằng: python -m unittest discover -s tests -v
