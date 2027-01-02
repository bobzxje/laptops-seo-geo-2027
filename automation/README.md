# Tự động hóa 100% Cloud (Không Google Sheets) — LAPTOPS.VN SEO & GEO 2027

Hệ thống vận hành hoàn toàn trên **GitHub Actions + Cloud Firestore (miễn phí, không cần Google Sheets, không cần bật máy tính)**:

| Thành phần | Lịch chạy (Giờ VN) | Chức năng | Secrets cần có |
|---|---|---|---|
| `content-crawl.yml` | Thứ 2 & Thứ 5 lúc `06:00` | Crawl blog + Internal Link `laptops.vn` + 5 đối thủ → cập nhật `public/content-cluster.json` | **Không cần secret (chạy ngay!)** |
| `daily-metrics.yml` | Hằng ngày lúc `08:30` | Quét tồn kho 250 từ khóa, lỗi 4xx/5xx, CWV Mobile → ghi thẳng `public/report.json` | **Không cần secret** *(tùy chọn `PAGESPEED_API_KEY`)* |
| `fastgeo-sync.yml` | Hằng ngày lúc `08:45` | Đăng nhập FastGEO → ghi thẳng 250 SEO, 250 AIO, 30 Prompt GEO & 6 đối thủ vào `public/report.json` và `public/competitors-fastgeo.json` | `FASTGEO_EMAIL` & `FASTGEO_PASSWORD` |
| **Cloud Firestore** (`laptops-seo-geo-2027`) | Realtime 24/7 | Lưu toàn bộ trạng thái công việc, Plan SEO tháng, Action Plan, Tổng kết tháng, số Kinh doanh cho cả team | Cấu hình sẵn trong Dashboard (Google Sign-In cho editor) |

---

## Kích hoạt luồng FastGEO tự động (chỉ cần 2 Secret — mất 30 giây)
Vào **GitHub Repo → Settings → Secrets and variables → Actions → New repository secret**:
1. **`FASTGEO_EMAIL`**: email đăng nhập FastGEO (`sukedz06@gmail.com`).
2. **`FASTGEO_PASSWORD`**: mật khẩu đăng nhập FastGEO.
3. *(Tùy chọn)* **`PAGESPEED_API_KEY`**: khóa PageSpeed Insights API miễn phí để tự động đo Mobile CWV 10 Hub hằng ngày.

*(2 workflow `content-crawl.yml` và `daily-metrics.yml` chạy ngay không cần bất kỳ secret nào.)*
