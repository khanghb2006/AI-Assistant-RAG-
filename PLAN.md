# PLAN – OptiBot Mini-Clone (8 giờ)

Mục tiêu: **đạt ≥ 70đ** (25 scrape + 20 upload + 15 deploy + 10 code/README) rồi mới làm bonus. Quyết định chính: **OpenAI + Vector Store + file_search**, không fine-tune.

## 0. Phân bổ thời gian

| Giờ | Việc | Điểm |
|---|---|---|
| 0.5 | Warm-up: thử OptiBot, tạo key OpenAI, khởi tạo repo | – |
| 2.0 | Scraper → Markdown sạch (Zendesk API) | 25 |
| 1.5 | Uploader + vector store + assistant + screenshot | 20 |
| 1.5 | `main.py` delta + Dockerfile | 15 |
| 1.5 | Deploy cloud + schedule + log | 15 |
| 0.5 | README + dọn code + test cơ bản | 10 (+5) |
| 0.5 | Đệm | – |

Nếu trễ: **cắt frontend, cắt bonus**, ghi rõ trong README.

---

## 1. Cách tổ chức thư mục

Đặt tên repo "khó đoán", ví dụ `quiet-lantern-7f3`.

```
quiet-lantern-7f3/
├── main.py                 # entrypoint: scrape → diff → upload → log → exit 0
├── Dockerfile
├── .env.sample             # OPENAI_API_KEY=, VECTOR_STORE_ID=, ...
├── .gitignore              # .env, data/, state/
├── requirements.txt
├── README.md               # ≤ 1 trang
├── PLAN.md / statement.md  # (có thể bỏ khỏi repo khi nộp)
├── optibot/
│   ├── config.py           # đọc env, hằng số
│   ├── scraper.py          # gọi Zendesk API, phân trang
│   ├── cleaner.py          # HTML → Markdown sạch
│   ├── store.py            # state: hash từng bài (manifest.json)
│   ├── uploader.py         # OpenAI: upload file, gắn vào vector store, xóa bản cũ
│   ├── assistant.py        # tạo/cập nhật assistant (system prompt verbatim)
│   └── logging_setup.py    # log JSON gọn: added/updated/skipped
├── api/                    # (bonus) FastAPI backend chat
│   └── server.py
├── web/                    # (bonus) frontend chat nhỏ
├── tests/                  # (+5đ) pytest
│   ├── test_cleaner.py
│   ├── test_delta.py
│   └── fixtures/
├── data/articles/*.md      # output scrape (gitignore hoặc commit mẫu ~30 file)
└── docs/screenshot.png     # ảnh trả lời "How do I add a YouTube video?"
```

Nguyên tắc: mỗi file một việc, `main.py` mỏng (chỉ ghép các bước). Dễ đọc → ăn điểm "code clarity".

**Quy ước file Markdown** (`<slug>.md`):

```markdown
---
id: 123456
title: How to add a YouTube video
url: https://support.optisigns.com/hc/en-us/articles/123456-...
updated_at: 2025-01-01T00:00:00Z
---
# How to add a YouTube video
Article URL: https://support.optisigns.com/hc/en-us/articles/123456-...

...nội dung...
```

Dòng `Article URL:` nằm ngay đầu mỗi file để chunk nào cũng có thể được trích dẫn (xem mục 4 về cách đảm bảo chunk nào cũng mang URL).

---

## 2. Thiết kế API

### 2.1. API ngoài mình gọi (bắt buộc)

**Zendesk Help Center (công khai, không cần key):**
- `GET https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100&page=N`
- Trả về `id, title, body (HTML), html_url, updated_at, edited_at, draft, section_id`. Dùng `next_page` để phân trang.
- Lọc: bỏ `draft=true`; lấy toàn bộ (dư ≥ 30).
- Tôn trọng rate limit: retry với backoff khi 429.

**OpenAI:**
- `client.files.create(file=..., purpose="assistants")` → upload.
- `client.vector_stores.create(name=..., chunking_strategy=...)` (lần đầu).
- `client.vector_stores.files.create(vector_store_id, file_id, chunking_strategy=...)` hoặc `file_batches.upload_and_poll` cho batch.
- Xóa bản cũ khi bài update: `vector_stores.files.delete` + `files.delete`.
- Assistant: tạo bằng UI theo đề (hoặc script `assistant.py` để tái lập), bật tool `file_search`, gắn vector store.

### 2.2. API mình cung cấp (bonus, nếu làm frontend)

| Method | Path | Mô tả |
|---|---|---|
| `POST` | `/api/chat` | body `{message, thread_id?}` → stream SSE câu trả lời + citations |
| `GET` | `/api/health` | health check |
| `GET` | `/api/sync/status` | số file đã index, lần sync gần nhất, added/updated/skipped |
| `POST` | `/api/sync` | (bảo vệ bằng token) kích hoạt sync thủ công |

Response chat: `{answer, citations:[{title,url}], thread_id}`. Giới hạn tối đa 3 citation đúng theo system prompt.

---

## 3. Thiết kế backend / frontend

### 3.1. Backend lõi (bắt buộc): pipeline một lần chạy

```
main.py
 ├─ 1. fetch_articles()          # Zendesk API, phân trang
 ├─ 2. clean(article) → md       # HTML → Markdown
 ├─ 3. hash = sha256(md)         # so với manifest.json
 ├─ 4. diff → added/updated/skipped
 ├─ 5. upload delta → vector store (xóa file cũ nếu updated)
 ├─ 6. lưu manifest mới
 └─ 7. log tổng kết, exit 0
```

**Làm sạch HTML (chiếm 25đ, làm kỹ):**
- Dùng `body` từ Zendesk API (đã sạch nav/ads, khác với scrape cả trang).
- Chuyển bằng `markdownify` hoặc `html2text`; kiểm tra: heading `#`, code block ``` ```, danh sách, bảng.
- Link tương đối (`/hc/en-us/articles/...`) → **giữ nguyên** theo đề (hoặc thêm bản tuyệt đối cạnh bên). Ảnh: giữ `![alt](url)`.
- Bỏ: thẻ `script/style`, iframe lạ, khoảng trắng thừa, ký tự `&nbsp;`.
- Slug: từ `html_url` hoặc `slugify(title)`, thêm `id` để tránh trùng.
- Tự kiểm tra thủ công ~5 bài ngẫu nhiên so với trang gốc.

**Phát hiện delta:**
- Lưu `state/manifest.json`: `{article_id: {hash, updated_at, file_id}}`.
- So `hash(markdown)` (đáng tin hơn `updated_at`). Khác → `updated`; chưa có → `added`; giống → `skipped`.
- Vấn đề deploy: container chạy theo lịch mất file local → **manifest phải nằm ở nơi bền** (xem mục 6). Phương án đơn giản nhất: lưu hash trong **metadata/attributes của file trong vector store** hoặc đặt tên file = `<id>-<hash8>.md` rồi **liệt kê vector store files** để đối chiếu (không cần DB).

**Log:**
```
INFO scraped=42 added=3 updated=1 skipped=38 files_uploaded=4 chunks_est=27 duration=18s
```

### 3.2. Triển khai daily job

- `Dockerfile`: `python:3.12-slim`, copy code, `pip install -r requirements.txt`, `CMD ["python","main.py"]`.
- Chạy 1 lần rồi thoát exit 0 (nếu lỗi thật thì exit ≠ 0 để platform báo lỗi).
- Lịch: **DigitalOcean App Platform → Job (scheduled)**, hoặc **Railway Cron / Render Cron Job**. Chọn nền tảng nào có **log công khai dễ chia sẻ** (Render/Railway). Phương án dự phòng miễn phí: **GitHub Actions cron** + upload log làm artifact (vẫn tính "public hosting", nhưng ghi rõ trong README; ưu tiên deploy Docker thật nếu có thời gian).
- Secrets đặt qua env của platform, không commit.

### 3.3. Frontend (bonus, KHÔNG bắt buộc)

Đề không yêu cầu UI. Chỉ làm khi còn ≥ 1.5h:
- Trang chat đơn giản (Vite + React hoặc HTML thuần): ô nhập, danh sách tin nhắn, hiển thị citation dạng link, trạng thái "đang gõ" (streaming SSE).
- Gọi `/api/chat`. Không để API key ở client.
- Hiển thị panel "Last sync: added/updated/skipped" từ `/api/sync/status`.

---

## 4. Chọn mô hình RAG & có nên fine-tune?

### 4.1. Chọn: **OpenAI managed RAG (Vector Store + `file_search`)**

| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| **OpenAI Vector Store + file_search** | Đúng đề, ít code, có citation, tự chunk/embed/retrieve | Ít kiểm soát, khó debug retrieval | ✅ |
| Gemini File Search | Tương đương | Ít tài liệu hơn | Dự phòng |
| Tự dựng (pgvector/Chroma + embeddings) | Kiểm soát hoàn toàn | Tốn giờ, đề yêu cầu vector store của nhà cung cấp | ❌ (bonus nghiên cứu) |

Lý do: ngân sách 8 giờ, đề nói rõ "upload to OpenAI Vector Store", và điểm nằm ở scrape + upload + deploy, không ở việc tự dựng retrieval.

Model gợi ý: `gpt-4o-mini` hoặc `gpt-4.1-mini` (rẻ, đủ cho FAQ). Đặt `temperature` thấp (0–0.2) để bám tài liệu.

### 4.2. Chiến lược chunking (phải giải thích trong README)

- **Mặc định của OpenAI:** `auto` = 800 token/chunk, overlap 400.
- **Đề xuất dùng `static`**: `max_chunk_size_tokens=800`, `chunk_overlap_tokens=200` (bài support thường ngắn, overlap 400 là lãng phí và làm trùng lặp kết quả).
- Lý do: bài hướng dẫn chia theo bước/heading; 800 token đủ chứa 1 mục hoàn chỉnh, overlap 200 tránh cắt giữa các bước.
- **Cải tiến chất lượng:** mỗi file giữ `title` + `Article URL:` ở đầu; với bài dài, cân nhắc tự chia theo heading `##` rồi lặp lại header (title+URL) ở đầu mỗi phần để **chunk nào cũng trích dẫn được URL**.
- **Đếm chunk để log:** API không trả số chunk. Cách làm: dùng `tiktoken` ước lượng `ceil((tokens - overlap) / (max - overlap))` mỗi file, hoặc tự chunk trước (nếu tự chunk theo heading thì đếm chính xác). Ghi rõ trong log là "estimated" nếu dùng ước lượng. Cũng log `usage_bytes` và `file_counts` từ `vector_stores.retrieve`.

### 4.3. Có nên fine-tune không? → **Không**

- Bài toán là **trả lời dựa trên tài liệu thay đổi thường xuyên** → RAG phù hợp; fine-tune "đóng băng" kiến thức, mỗi lần docs đổi lại phải train lại.
- Đề ràng buộc "chỉ trả lời từ docs đã upload" → fine-tune không đảm bảo, còn dễ làm tăng ảo giác (hallucination) và mất khả năng trích dẫn.
- Tốn dữ liệu, tiền, thời gian; không nằm trong tiêu chí chấm.
- Khi nào mới cân nhắc: muốn **ép giọng điệu/định dạng** ổn định (đã giải quyết bằng system prompt), hoặc rất nhiều câu hỏi cần reasoning đặc thù → lúc đó fine-tune nhỏ cho format, vẫn giữ RAG cho kiến thức. Ghi vào README mục "Cân nhắc nhưng không làm".

### 4.4. Kiểm thử trả lời
- Câu bắt buộc: "How do I add a YouTube video?" → phải ra các bước + `Article URL:` đúng bài.
- Thêm ~5–10 câu hỏi khác (câu ngoài phạm vi, câu mơ hồ) để kiểm tra hành vi từ chối đúng.

---

## 5. Danh sách việc (checklist theo điểm)

**Scrape & clean (25đ)**
- [ ] Gọi Zendesk API, phân trang, lấy ≥ 30 bài (dư, ví dụ toàn bộ)
- [ ] HTML → Markdown, giữ heading/code/link, bỏ nav/ads
- [ ] File `<slug>.md` có front-matter + `Article URL:`
- [ ] Kiểm tra mẫu thủ công 5 bài

**Upload vector store (20đ)**
- [ ] Script Python upload qua API (không UI)
- [ ] Chunking static + giải thích
- [ ] Log số file + số chunk
- [ ] Tạo assistant với system prompt **verbatim**
- [ ] Test "How do I add a YouTube video?" + screenshot có citation

**Daily job (15đ)**
- [ ] `main.py` chạy end-to-end, exit 0
- [ ] Delta bằng hash; log added/updated/skipped
- [ ] Dockerfile chạy được với `docker run -e OPENAI_API_KEY=...`
- [ ] Deploy + lịch 1 lần/ngày
- [ ] Link log lần chạy gần nhất

**Code + README (10đ)**
- [ ] `.env.sample`, không lộ key, repo tên khó đoán
- [ ] README ≤ 1 trang: setup, chạy local, link log, screenshot
- [ ] Commit rõ ràng, nhỏ, theo bước

**Bonus (+5đ)** – xem mục 7.

---

## 6. Hướng tối ưu & điểm còn yếu

### 6.1. Có thể tối ưu

- **Chất lượng retrieval:** chunk theo heading; lặp title+URL ở đầu chunk; tăng `max_num_results`; thử `ranking_options` (score threshold) của file_search.
- **Chi phí/tốc độ:** chỉ upload delta (đã có); upload song song bằng `file_batches.upload_and_poll`; dùng model mini; cache câu hỏi phổ biến.
- **Độ tin cậy job:** retry + backoff cho Zendesk/OpenAI; timeout; exit code khác 0 khi lỗi; log có cấu trúc JSON.
- **Xóa bài đã gỡ:** bài biến mất/draft → gỡ khỏi vector store (log thêm `removed`).
- **Metadata/attributes:** gắn `article_id`, `hash`, `url` vào file attributes của vector store để đối chiếu mà không cần DB.
- **Rerank/hybrid:** (nâng cao) thêm BM25 + rerank nếu tự dựng retrieval.
- **Đánh giá:** bộ ~20 câu hỏi vàng + script chấm tự động (có trích đúng URL không, có bịa không).

### 6.2. Điểm chưa tốt / rủi ro cần ghi trung thực trong README

- **Trạng thái delta (manifest) mất khi container chạy theo lịch** nếu không lưu nơi bền → phải dùng attributes của vector store / volume / object storage. Nếu chưa xử lý: ghi rõ.
- **Số chunk chỉ ước lượng** vì API không trả (nếu không tự chunk).
- **Chỉ tiếng Anh (`en-us`)**, bỏ qua locale khác.
- **Ảnh/video** trong bài chỉ giữ link, không hiểu nội dung ảnh.
- **Bài lỗi thời/thay đổi cấu trúc HTML** có thể làm cleaner sai; cần test fixture.
- **Không có đánh giá tự động** (nếu bỏ qua bonus) → chất lượng trả lời chỉ kiểm tay.
- **Không xử lý prompt injection** từ nội dung docs/người dùng; không có rate limit nếu làm API công khai.
- **Chi phí OpenAI** phụ thuộc lưu trữ vector store (tính theo GB/ngày) – nhỏ với ~vài chục bài.
- Phụ thuộc OpenAI managed RAG: khó tinh chỉnh retrieval.

---

## 7. Bonus nếu còn thời gian (xếp theo giá trị/giờ)

1. **Unit test (+5đ chắc chắn nhất):** `pytest` cho cleaner (fixture HTML → MD), hàm hash/delta (added/updated/skipped), parser phân trang. ~30–40 phút.
2. **GitHub Actions CI:** chạy pytest + build Docker mỗi push.
3. **Gỡ bài đã xóa** khỏi vector store + log `removed`.
4. **Bộ eval nhỏ:** 15–20 câu hỏi, kiểm tra citation URL tồn tại trong tập bài.
5. **API chat + frontend** (mục 2.2, 3.3): FastAPI + SSE + UI đơn giản.
6. **Trang trạng thái job:** hiển thị lần chạy cuối + số liệu.
7. **Cảnh báo lỗi:** gửi webhook Slack/email khi job fail.
8. **Retry/backoff + log JSON** chuẩn.
9. **So sánh Gemini vs OpenAI** (ghi chú ngắn trong README).

---

## 8. Nội dung README (≤ 1 trang) – khung

1. **Giới thiệu** 2 dòng.
2. **Setup:** `cp .env.sample .env`, điền key; `pip install -r requirements.txt`.
3. **Chạy local:** `python main.py`; hoặc `docker build -t x . && docker run --env-file .env x`.
4. **Chunking:** 800 token / overlap 200, lý do.
5. **Daily job:** nền tảng, lịch, **link log**, ví dụ dòng log `added/updated/skipped`.
6. **Screenshot** câu trả lời "How do I add a YouTube video?".
7. **Đã cắt / chưa làm** (trung thực).
