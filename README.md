# LAPTOPS.VN — SEO & GEO 2027 Dashboard

Dashboard theo dõi kế hoạch SEO & GEO 2027 cho **LAPTOPS.VN** (250 từ khóa, 46 KPI ưu tiên, 30 prompt GEO, 25 nhóm công việc đồng bộ trực tiếp từ Google Sheets `Action Plan` qua Apps Script `?v=250`).

- **Live Dashboard (GitHub Pages):** https://bobzxje.github.io/laptops-seo-geo-2027/

## Cấu trúc thư mục

- `public/` — Static assets được tự động deploy lên GitHub Pages khi push lên `main`:
  - `index.html`, `app.js`, `app.css`, `report.json`, `logo.png`, `robots.txt`, `.nojekyll`
- `.github/workflows/deploy-pages.yml` — GitHub Actions tự động deploy `public/` lên GitHub Pages.

## Quy trình cập nhật (Antigravity & Codex)

1. `git pull --rebase origin main` trước khi chỉnh sửa.
2. Cập nhật file trong `public/` (nhớ tăng query `?v=<rev>` cho `app.js` và `app.css` trong `public/index.html` để tránh cache trình duyệt).
3. Kiểm tra cú pháp: `node --check public/app.js`.
4. Commit & `git push origin main` — GitHub Actions tự động xuất bản trong ~20 giây.
