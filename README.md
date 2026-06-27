# Email Draft Generation Service

Hệ thống quản lý email mẫu (Templates) và sinh bản nháp email tự động (Email Draft Generation) sử dụng Jinja2 hoặc Trí tuệ nhân tạo (AI - qua MiniMax API) với đầy đủ giao diện người dùng (UI Streamlit) và bộ kiểm thử (pytest).

---

## 📂 Cấu trúc dự án

Dự án được phân chia thành hai phần chính: **FastAPI Backend** (xử lý logic & database) và **Streamlit Frontend** (giao diện tương tác người dùng).

```text
email_gen/
├── .gitignore                   # Cấu hình bỏ qua các file nhạy cảm khi push lên GitHub
├── plan.md                      # Kế hoạch phát triển ban đầu của dự án
├── README.md                    # Tài liệu hướng dẫn này
└── email_draft_service/         # Thư mục chứa mã nguồn chính của dịch vụ
    ├── .env                     # File lưu trữ biến môi trường (Database URL, API key)
    ├── .streamlit/
    │   └── config.toml          # Cấu hình Streamlit (chạy headless, tắt thu thập dữ liệu)
    ├── requirements.txt         # Các thư viện Python phụ thuộc
    ├── streamlit_app.py         # 🖥️ Giao diện người dùng Streamlit
    ├── test_email_gen.db        # Cơ sở dữ liệu SQLite dùng cho test
    ├── email_gen.db             # Cơ sở dữ liệu SQLite chạy thực tế của ứng dụng
    ├── app/                     # 🚀 FastAPI Backend
    │   ├── __init__.py
    │   ├── main.py              # File khởi chạy chính (FastAPI, seeding dữ liệu mẫu)
    │   ├── api/                 # Các API Router
    │   │   ├── templates.py     # Quản lý CRUD mẫu email
    │   │   └── drafts.py        # Xử lý sinh bản nháp, sửa bản nháp, ghi nhận phản hồi
    │   ├── core/
    │   │   ├── config.py        # Load cấu hình dự án từ .env qua Pydantic-Settings
    │   │   └── security.py      # Middleware bảo mật (dành cho các giai đoạn tiếp theo)
    │   ├── db/
    │   │   └── session.py       # Cấu hình kết nối SQLAlchemy (SQLite/PostgreSQL)
    │   ├── engines/             # Các công cụ sinh email
    │   │   ├── template_engine.py # Render mẫu email Jinja2 & kiểm tra biến bắt buộc
    │   │   └── ai_engine.py     # Gọi API sinh email từ mô tả (MiniMax qua api.xah.io)
    │   ├── models/
    │   │   └── models.py        # Các bảng CSDL (EmailTemplate, EmailDraft, EmailFeedback)
    │   └── schemas/
    │       ├── template.py      # Pydantic schemas của Templates (có validation Jinja2)
    │       └── draft.py         # Pydantic schemas của Drafts & Feedbacks
    └── tests/                   # 🧪 Bộ kiểm thử tự động (Pytest)
        ├── conftest.py          # Setup cơ sở dữ liệu ảo biệt lập cho mỗi lần test
        ├── test_templates.py    # Kiểm tra CRUD và cú pháp Template
        └── test_drafts.py       # Kiểm tra sinh nháp (Template/AI), sửa và feedback
```

---

## 🔄 Luồng hoạt động (Workflow)

### 1. Luồng Sinh Email mẫu (Template Mode)
```mermaid
graph TD
    Client[Người dùng/UI] -->|Chọn Template & Điền Biến| API[POST /api/v1/drafts/]
    API -->|Truy vấn DB| DB[(Database SQLite)]
    DB -->|Trả về Template| Engine[Jinja2 Template Engine]
    Engine -->|Xác thực biến truyền vào| Render[Render tiêu đề & nội dung]
    Render -->|Thành công| Save[Lưu EmailDraft vào DB]
    Save -->|Trả kết quả| Client
    Engine -->|Thiếu biến| Err[Lỗi HTTP 422 - Unprocessable]
```

### 2. Luồng Sinh Email bằng AI (AI Generation Mode)
```mermaid
graph TD
    Client[Người dùng/UI] -->|Nhập brief, tone, context| API[POST /api/v1/drafts/]
    API -->|Đóng gói System Prompt| AIEngine[AI Engine]
    AIEngine -->|Gửi POST chat/completions| CustomAPI[Endpoint: api.xah.io]
    CustomAPI -->|Trả kết quả JSON| AIEngine
    AIEngine -->|Trích xuất & Parse JSON| Save[Lưu EmailDraft vào DB]
    Save -->|Trả kết quả| Client
```

### 3. Luồng Thu Thập Phản Hồi (Feedback Loop)
* Sau khi sinh email nháp, người dùng có thể tương tác trực tiếp trên giao diện:
  * **Chấp nhận (Accept):** Gọi `POST /drafts/{id}/feedback` ghi nhận trạng thái `accepted`.
  * **Từ chối (Reject):** Gọi `POST /drafts/{id}/feedback` ghi nhận trạng thái `rejected`.
  * **Sửa thủ công (Save Manual Edit):** Gọi `PATCH /drafts/{id}` để cập nhật nội dung mới trong DB, sau đó gọi `POST /drafts/{id}/feedback` ghi nhận trạng thái `edited` kèm nội dung đã sửa đổi.

---

## 🛠️ Hướng dẫn cài đặt và khởi chạy

### Bước 1: Chuẩn bị môi trường
1. Clone dự án về máy.
2. Di chuyển vào thư mục dịch vụ:
   ```powershell
   cd email_draft_service
   ```
3. Tạo môi trường ảo và cài đặt các thư viện (đã cài đặt sẵn trong môi trường của bạn):
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

### Bước 2: Cấu hình biến môi trường
Mở file `.env` nằm trong thư mục `email_draft_service/` để cấu hình API Key và Model ID:
```env
DATABASE_URL=sqlite:///./email_gen.db
AI_API_URL=https://api.xah.io/v1/chat/completions
AI_API_KEY=sk-d57b39a5c3fc5126e98b162333376bd37c500e8c63cb0178ba38216a17ed70ad
AI_MODEL=nhatnam201104/MiniMax-M2.7
```

### Bước 3: Chạy ứng dụng

#### 1. Khởi chạy FastAPI Backend
Chạy lệnh sau tại thư mục `email_draft_service`:
```powershell
python -m uvicorn app.main:app --reload
```
* **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) (để kiểm tra thủ công các endpoint).
* **Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).

#### 2. Khởi chạy Streamlit Frontend
Mở một terminal mới tại thư mục `email_draft_service` và chạy:
```powershell
.venv\Scripts\streamlit run streamlit_app.py
```
* Giao diện web sẽ tự động mở hoặc truy cập tại: **[http://localhost:8501](http://localhost:8501)**.

---

## 🧪 Kiểm thử tự động (Testing)

Để chạy 12 test cases tự động bằng pytest (sử dụng database ảo SQLite hoàn toàn độc lập và an toàn):
```powershell
.venv\Scripts\python -m pytest -v
```
