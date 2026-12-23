<div align="center">

# 🎬 dung-video-skill — Skill Dựng Video Ngắn Tiếng Việt Cho AI Agent

**Biến một dòng chủ đề hoặc clip có sẵn thành video ngắn dọc `9:16` (`720×1280`, 30 fps) hoàn chỉnh: viết kịch bản, chia cảnh, cắt ghép clip thật, tạo phụ đề `.srt` và xuất bộ nguồn chỉnh sửa được trên CapCut Desktop hoặc render offline bằng FFmpeg.**

![Python 3](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-720x1280%20%7C%2030fps-007808?logo=ffmpeg&logoColor=white)
![Platforms](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Codex%20%7C%20ChatGPT-111827)
![Output](https://img.shields.io/badge/Format-9%3A16%20Vertical%20Short-F59E0B)
![Privacy](https://img.shields.io/badge/Local%20First-No%20Auto%20Upload-2EA44F)

[Cách gọi skill](#-cách-gọi-skill) · [Luồng xử lý](#-luồng-xử-lý) · [Chạy thử offline](#-chạy-thử-phần-dựng-offline) · [Cắt clip thật](#-cắt-ghép-clip-thật-mixed-timeline) · [Cấu trúc dự án](#-cấu-trúc-dự-án)

</div>

---

## ✨ Điểm nổi bật

| Khả năng | Chi tiết |
| :--- | :--- |
| **Một dòng chủ đề → Video hoàn chỉnh** | Mặc định tiếng Việt, khung dọc **`9:16` (`25–40 giây`)**, tự viết kịch bản, mở đầu có hook, chia cảnh và đồng bộ phụ đề. |
| **Đa nền tảng Agent** | Dùng chung một nguồn duy nhất cho **Antigravity**, **Codex**, chat tự nhiên và gói **ChatGPT Skills**. |
| **Ưu tiên timeline chỉnh sửa được** | Tự động ưu tiên dựng trên **CapCut Desktop** nếu máy có cài và kiểm chứng được; dự phòng render offline 100% bằng **FFmpeg**. |
| **Hỗ trợ trộn clip thật & thẻ chữ** | Cắt theo mốc `start`/`seconds`, giữ hoặc tắt tiếng gốc (`keep_audio`), tự đệm im lặng ở cảnh chữ và đệm viền khung `9:16` để không cắt mất khung hình. |
| **An toàn & Local-first** | Không tải clip cá nhân lên dịch vụ ngoài, không ghi đè file gốc, không tự đăng video, xoá metadata nguồn trên MP4 xuất ra và chặn đường dẫn ra ngoài thư mục manifest. |

---

## 🔄 Luồng xử lý

```mermaid
flowchart LR
  IN["1 dòng chủ đề<br/>hoặc clip nguồn"] --> PLAN["Agent viết kịch bản<br/>& tạo plan.json"]
  PLAN --> ROUTE{"Có CapCut Desktop<br/>trên máy?"}
  ROUTE -->|"Có (xác minh mở lại được)"| CAP["Project CapCut<br/>+ MP4 chỉnh sửa độc lập"]
  ROUTE -->|"Không / chạy offline"| FF["scripts/render.py<br/>(FFmpeg + FFprobe)"]
  FF --> OUT["shots/shot-XX.mp4 (đoạn rời)<br/>clean.mp4 · preview.mp4<br/>captions.srt · timeline.csv"]
  OUT -.->|"Tuỳ chọn nhập tay"| CAP
```

---

## 🚀 Cách gọi skill

Mở thư mục repo trong **Antigravity** hoặc **Codex** (nếu đã cài skill ở cấp người dùng Windows, có thể gọi trực tiếp từ bất kỳ dự án nào):

| Nền tảng | Lệnh / Cách gọi |
| :--- | :--- |
| **Antigravity** | `/dung-video Vì sao Wi-Fi phòng trọ yếu?` |
| **Codex** | `$dung-video Vì sao Wi-Fi phòng trọ yếu?` |
| **Chat tự nhiên** | `Dựng video: Vì sao Wi-Fi phòng trọ yếu?` |
| **ChatGPT Skills** | Cài gói riêng `dung-video.zip` *(không dùng ZIP toàn repo)* qua **Plugins → Skills → Add → Upload from your computer**, sau đó chọn bằng `@`. |

> **Lưu ý:** Cài skill ở máy local không tự đồng bộ lên tài khoản ChatGPT web.

---

## ⚡ Chạy thử phần dựng offline

### Yêu cầu môi trường
- **Python 3** (`3.10+`)
- **FFmpeg** và **FFprobe** đã có trên `PATH`

### Chạy với kịch bản mẫu (`example.json`)

Mở PowerShell / Terminal tại thư mục gốc của repo:

```powershell
python .agents/skills/dung-video/scripts/render.py .agents/skills/dung-video/example.json outputs/demo-wifi
```

> Mỗi lần chạy cần dùng **một thư mục đầu ra mới** (`render.py` từ chối ghi đè thư mục đã tồn tại để bảo vệ bản dựng trước).

### Đầu ra nhận được trong `outputs/demo-wifi/`

| Tệp / Thư mục | Mô tả |
| :--- | :--- |
| `preview.mp4` | Video dọc `720×1280` H.264, `30 fps`, đã burn sẵn tiêu đề & phụ đề tiếng Việt có dấu *(bản mẫu chỉ có chữ, chưa có giọng đọc)*. |
| `clean.mp4` | Video sạch có tiêu đề cảnh nhưng **không gắn cứng phụ đề**, thuận tiện dựng lại. |
| `shots/shot-01.mp4` … | Các đoạn video rời tương ứng từng cảnh trong `plan.json`. |
| `captions.srt` | Phụ đề chuẩn UTF-8 đồng bộ theo từng cảnh. |
| `timeline.csv` | Bảng mốc thời gian (`clip, start_ms, end_ms, title`) để nhập đúng thứ tự vào CapCut Desktop. |
| `plan.json` | Bản sao kịch bản đầu vào phục vụ tái dựng. |

> **Nhập vào CapCut Desktop:** Tạo project mới → nhập các file `shots/shot-XX.mp4` theo đúng thứ tự trong `timeline.csv` → nhập `captions.srt` thành track phụ đề riêng. Chỉ gọi đầu ra là *project CapCut* sau khi đã mở lại và xác nhận các clip/phụ đề chỉnh sửa độc lập được.

---

## ✂️ Cắt ghép clip thật (Mixed Timeline)

Bạn có thể trộn lẫn **clip quay thật** (`.mp4`, `.mov`, `.mkv`, `.webm`, `.m4v`) và **thẻ chữ motion-graphic** trong cùng một file `plan.json`:

1. Đặt **bản sao** clip nguồn nằm cùng thư mục với `plan.json` *(file gốc không bao giờ bị sửa)*.
2. Thêm `source`, `start` (mốc bắt đầu tính bằng giây) và tuỳ chọn `keep_audio` vào cảnh muốn cắt:

```json
{
  "topic": "Hướng dẫn test tốc độ Wi-Fi",
  "scenes": [
    {
      "source": "clip.mp4",
      "start": 1.5,
      "seconds": 5,
      "keep_audio": true,
      "title": "Đo trực tiếp cạnh router",
      "caption": "Ghi lại tốc độ thực tế ngay sát bộ phát."
    },
    {
      "seconds": 4,
      "color": "17324D",
      "title": "So sánh kết quả",
      "caption": "Nếu chỉ chậm ở xa, hãy dời router lên vị trí thoáng hơn."
    }
  ]
}
```

<details>
<summary>📋 Quy tắc kiểm tra đầu vào của <code>render.py</code></summary>

- **Số cảnh:** từ `1` đến `12` cảnh; thời lượng mỗi cảnh là số nguyên từ `2` đến `20` giây.
- **Độ dài chữ:** `title` tối đa `70` ký tự, `caption` tối đa `190` ký tự (không chứa `< > { } \`).
- **Màu nền (`color`):** mã hex 6 ký tự (ví dụ `17324D`), bỏ trống sẽ dùng bảng 5 màu mặc định.
- **Đường dẫn an toàn:** `source` bắt buộc là đường dẫn tương đối nằm trong thư mục chứa `plan.json` (chặn `..` và đường dẫn tuyệt đối).
- **Âm thanh & khung hình:** giữ tiếng gốc của clip khi `keep_audio: true` (mặc định), tự chèn im lặng stereo `48 kHz` ở cảnh chữ, tự scale + pad vừa khung `720×1280` để không crop nội dung, và xoá toàn bộ metadata nguồn trên MP4 xuất ra.

</details>

---

## 📂 Cấu trúc dự án

```text
dung-video-skill/
├── .agents/
│   └── skills/
│       └── dung-video/
│           ├── SKILL.md            # Quy trình agent, nguyên tắc chọn CapCut/FFmpeg & bảo mật
│           ├── example.json        # Kịch bản mẫu 4 cảnh tiếng Việt
│           └── scripts/
│               └── render.py       # Bộ render offline FFmpeg + kiểm chứng FFprobe
├── tests/
│   └── test_render.py              # Kiểm thử tích hợp cắt clip, âm thanh, phụ đề & bảo mật path
└── README.md
```

---

## 🧪 Kiểm thử tích hợp

```powershell
python -m unittest discover -s tests -v
```

Bộ test tự động tạo clip tổng hợp bằng FFmpeg để xác minh:
- Trộn clip thật + cảnh chữ vẫn giữ nguyên audio gốc và đúng tổng số frame (`30 fps`).
- Phụ đề `.srt` tiếng Việt có dấu khớp mốc thời gian.
- Không sửa đổi file nguồn và từ chối ghi đè thư mục đầu ra đã tồn tại.
- Chặn đường dẫn truy cập file ngoài thư mục manifest (`../outside.mp4`).
