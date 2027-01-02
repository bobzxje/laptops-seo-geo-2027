# Tự động hóa 100% Cloud (GitHub Actions) — LAPTOPS.VN SEO & GEO 2027

Hệ thống gồm **3 workflow chạy hoàn toàn trên server GitHub (0đ, không cần bật máy tính)**:

| Workflow | Lịch chạy (Giờ VN) | Chức năng | Secrets cần có |
|---|---|---|---|
| `content-crawl.yml` | Thứ 2 & Thứ 5 lúc `06:00` | Crawl blog + Internal Link `laptops.vn` + 5 đối thủ → cập nhật `public/content-cluster.json` & tự deploy | **Không cần secret (chạy ngay!)** |
| `daily-metrics.yml` | Hằng ngày lúc `08:30` | Quét tồn kho 250 từ khóa, lỗi 4xx/5xx, CWV Mobile → ghi Google Sheet Data & làm mới `report.json` | `GOOGLE_SERVICE_ACCOUNT_JSON` (+ tùy chọn `PAGESPEED_API_KEY`) |
| `fastgeo-sync.yml` | Hằng ngày lúc `08:45` | Đăng nhập FastGEO, xuất CSV 250 SEO + 250 AIO + 30 Prompt GEO → ghi Google Sheet Data & làm mới `report.json` | `GOOGLE_SERVICE_ACCOUNT_JSON` + (`FASTGEO_EMAIL` & `FASTGEO_PASSWORD`) |

---

## Hướng dẫn kích hoạt 2 luồng Google Sheet (chỉ làm 1 lần, mất ~2 phút)

### Bước 1: Tạo Google Service Account (miễn phí)
1. Vào [Google Cloud Console → IAM & Admin → Service Accounts](https://console.cloud.google.com/iam-admin/serviceaccounts) → chọn dự án bất kỳ (hoặc tạo mới `laptops-seo-bot`).
2. Bật **Google Sheets API** tại [APIs & Services → Library](https://console.cloud.google.com/apis/library/sheets.googleapis.com).
3. Tạo Service Account mới (ví dụ `laptops-dashboard-bot`) → vào tab **Keys → Add Key → Create new key → JSON** để tải file `.json`.
4. Mở Google Sheet Data (`1LwUpI3ac6WOmp0fuKonhb5T71XGbjGMRgZE4cLnr_MQ`) → bấm **Chia sẻ (Share)** → thêm địa chỉ email `client_email` của Service Account với quyền **Người chỉnh sửa (Editor)**.

### Bước 2: Nạp Secrets vào GitHub Repository
Vào **GitHub Repo → Settings → Secrets and variables → Actions → New repository secret** và thêm:
1. **`GOOGLE_SERVICE_ACCOUNT_JSON`**: dán toàn bộ nội dung file `.json` vừa tải ở Bước 1.
2. **`FASTGEO_EMAIL`**: email đăng nhập FastGEO (ví dụ `sukedz06@gmail.com`).
3. **`FASTGEO_PASSWORD`**: mật khẩu đăng nhập FastGEO (đặt tại `fastgeo.vn/app/account/security` nếu trước đó chỉ đăng nhập Google).
4. *(Tùy chọn)* **`PAGESPEED_API_KEY`**: khóa PageSpeed Insights API miễn phí để tự động đo Mobile CWV 10 Hub hằng ngày.

### Bước 3: Bấm chạy thử ngay
Vào tab **Actions** trên GitHub Repo → chọn từng workflow (`Auto Crawl Content & Internal Links`, `Auto Daily Stock & Technical Metrics`, `Auto Daily FastGEO Sync`) → bấm **Run workflow** để xác nhận chạy xanh 100%. Từ đó trở đi hệ thống tự chạy mỗi ngày kể cả khi tắt máy tính.
