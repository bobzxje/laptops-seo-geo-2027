#!/usr/bin/env python3
"""
LAPTOPS.VN Content Blog, Topic Cluster, Internal Link & Competitor Gap Crawler (v2)
-----------------------------------------------------------------------------------
Crawls live from laptops.vn (WP REST API + XML Sitemaps) AND 5 direct competitors'
public blog sitemaps (ThinkPro, Nhat Minh, Laptop365, LaptopAZ, OnlyLap) — zero CAPTCHA.

Outputs:
  1. public/content-cluster.json  -> streamlined data for Dashboard (#content Mindmap + Action)
  2. daily-reports/content-crawl-YYYY-MM-DD.md -> audit summary
"""

import concurrent.futures
import datetime
import html as html_mod
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUBLIC_JSON = os.path.join(REPO_DIR, "public", "content-cluster.json")
REPORT_DIR = os.environ.get("REPORT_DIR", "")
REPORT_JSON = os.path.join(REPO_DIR, "public", "report.json")

VN_TZ = datetime.timezone(datetime.timedelta(hours=7))
NOW_VN = datetime.datetime.now(VN_TZ)
TODAY_ISO = NOW_VN.strftime("%Y-%m-%d")
NOW_LABEL = NOW_VN.strftime("%d/%m/%Y %H:%M")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}

SITE_HOST = "laptops.vn"
IMG_EXT_RE = re.compile(r"\.(?:jpg|jpeg|png|gif|webp|svg|avif|bmp|ico|pdf)(?:\?.*)?$", re.I)

# Direct competitors with public accessible blog sitemaps
COMPETITORS = [
    {"id": "thinkpro", "name": "ThinkPro", "domain": "thinkpro.vn", "sitemap": "https://thinkpro.vn/__sitemap__/news.xml", "pureBlog": True},
    {"id": "nhatminh", "name": "Nhật Minh", "domain": "nhatminhlaptop.com", "sitemap": "https://nhatminhlaptop.com/sitemap.xml", "pureBlog": False},
    {"id": "laptop365", "name": "Laptop365", "domain": "laptop365.vn", "sitemap": "https://laptop365.vn/sitemap.xml", "pureBlog": False},
    {"id": "laptopaz", "name": "LaptopAZ", "domain": "laptopaz.vn", "sitemap": "https://laptopaz.vn/sitemap.xml", "pureBlog": False},
    {"id": "onlylap", "name": "OnlyLap", "domain": "onlylap.vn", "sitemap": "https://onlylap.vn/post-sitemap1.xml", "pureBlog": True},
]

SPEC_RE = re.compile(
    r"(core-i[3579]|i[3579]-\d{4,5}|ryzen-[3579]-\d|ram-\d+gb|\d+gb-\d+gb|\d+gb-ssd|rtx-\d{4}|gtx-\d{4}|fhd-ips|qhd|uhd|new-100|like-new-99|likenew-99)",
    re.I,
)
BLOG_RE = re.compile(
    r"(tin-tuc|review|danh-gia|so-sanh|top-\d|cach-|huong-dan|nen-mua|nen-chon|kinh-nghiem|tu-van|tim-hieu|co-nen|khac-nhau|su-khac-biet|la-gi|loi-|khac-phuc|mua-ban|dia-chi|cua-hang|co-tot-khong|doi-nao|duoi-\d+-trieu|cho-sinh-vien|cho-dan|tai-sao|ly-do|bi-quyet|meo-|luu-y|phan-biet|tong-hop|cap-nhat|ra-mat|sap-ra-mat|lo-dien|ces-202|2025|2026)",
    re.I,
)

# Strategic Topic Clusters aligned with LAPTOPS.VN 2027 SEO & GEO Plan + curated gap ideas
CLUSTERS = [
    {
        "id": "thinkpad",
        "name": "ThinkPad (X1, T, E, P)",
        "short": "ThinkPad",
        "group": "ThinkPad",
        "priority": "P0",
        "targetPosts": 25,
        "pillarHub": "https://laptops.vn/thinkpad/",
        "hubs": [
            "https://laptops.vn/thinkpad/",
            "https://laptops.vn/lenovo-thinkpad-x1-carbon/",
            "https://laptops.vn/thinkpad-x-series/",
            "https://laptops.vn/thinkpad-t-series/",
            "https://laptops.vn/thinkpad-e-series/",
            "https://laptops.vn/thinkpad-p-series/",
        ],
        "patterns": [r"\bthinkpad\b", r"\bx1[\s-]*carbon\b", r"\bthinkpad[\s-]*[txep]\d+", r"\blenovo[\s-]*thinkpad\b"],
        "kpiNote": "KPI 10-13: Đẩy 'thinkpad' (SV 27.100) vào Top 3, bơm link nội bộ về /thinkpad/, T/E/P & sửa link 301 cũ",
        "ideas": [
            {"title": "So sánh ThinkPad T14 Gen 6 vs E14 Gen 7: Văn phòng nên chọn dòng nào 2027?", "hub": "/thinkpad-t-series/", "prio": "P0", "reason": "Hỗ trợ key KPI ưu tiên ThinkPad T14 Gen 6 & E14 Gen 7, gắn link về cả /thinkpad-t-series/ & /thinkpad-e-series/"},
            {"title": "ThinkPad X1 Carbon Gen 12, Gen 13 và Gen 14 khác gì? Bảng giá & tư vấn chọn đời", "hub": "/lenovo-thinkpad-x1-carbon/", "prio": "P0", "reason": "Bơm internal link thủ công về danh mục /lenovo-thinkpad-x1-carbon/ để xử lý cannibalization & ăn Prompt GEO #17"},
            {"title": "ThinkPad P1 vs P16 vs Dell Precision: Chọn máy trạm nào cho AutoCAD, SolidWorks?", "hub": "/thinkpad-p-series/", "prio": "P0", "reason": "Hub /thinkpad-p-series/ hiện nhận ít link — bài so sánh kéo cả ThinkPad P & Workstation + GEO #19"},
            {"title": "Hướng dẫn chọn ThinkPad E Series cho sinh viên & nhân viên văn phòng dưới 20 triệu", "hub": "/thinkpad-e-series/", "prio": "P1", "reason": "Hub /thinkpad-e-series/ đang thiếu bài vệ tinh chuyên biệt (phục vụ mùa Back to School)"},
        ],
    },
    {
        "id": "chinh-hang",
        "name": "Hàng chính hãng & Thương hiệu",
        "short": "Chính hãng",
        "group": "Chính hãng",
        "priority": "P0",
        "targetPosts": 8,
        "pillarHub": "https://laptops.vn/laptop-chinh-hang/",
        "hubs": ["https://laptops.vn/laptop-chinh-hang/", "https://laptops.vn/gioi-thieu/"],
        "patterns": [r"chinh[\s-]*hang", r"tra[\s-]*serial", r"bao[\s-]*hanh[\s-]*hang", r"laptops\.vn[\s-]*co[\s-]*uy[\s-]*tin", r"xuat[\s-]*hoa[\s-]*don", r"phan[\s-]*biet[\s-]*.*xach[\s-]*tay"],
        "kpiNote": "KPI 26-33: Đang 0 bài! Dịch chuyển Entity từ 'xách tay' sang 'Laptop chính hãng có VAT & bảo hành hãng'",
        "ideas": [
            {"title": "Laptop chính hãng là gì? Cách phân biệt laptop chính hãng và hàng xách tay chuẩn nhất", "hub": "/laptop-chinh-hang/", "prio": "P0", "reason": "Cụm đang 0 bài — bài trụ cột ăn trực tiếp Prompt GEO #1 & đẩy hub /laptop-chinh-hang/"},
            {"title": "Hướng dẫn tra serial, check bảo hành hãng Dell, Lenovo ThinkPad, HP chính hãng 2027", "hub": "/laptop-chinh-hang/", "prio": "P0", "reason": "Trả lời thẳng fan-out query AI ('cách kiểm tra bảo hành hãng') và xây tín hiệu tin cậy"},
            {"title": "Mua laptop chính hãng xuất hóa đơn VAT cho doanh nghiệp ở đâu uy tín tại TP.HCM?", "hub": "/laptop-chinh-hang/", "prio": "P0", "reason": "Đánh thẳng tệp B2B/doanh nghiệp + Prompt GEO #1 & #4"},
            {"title": "LaptopS.vn có uy tín không? Quy trình kiểm định 15 bước & chính sách bảo hành chính hãng", "hub": "/gioi-thieu/", "prio": "P0", "reason": "Ăn thẳng Prompt GEO thương hiệu #5 ('LaptopS.vn có uy tín không?')"},
        ],
    },
    {
        "id": "dell-pro-2026",
        "name": "Dell Pro & Dell 2026",
        "short": "Dell Pro 2026",
        "group": "Dell",
        "priority": "P0",
        "targetPosts": 10,
        "pillarHub": "https://laptops.vn/dell-pro/",
        "hubs": [
            "https://laptops.vn/dell-pro/",
            "https://laptops.vn/dell-pro-14/",
            "https://laptops.vn/dell-pro-16/",
            "https://laptops.vn/dell-pro-max/",
            "https://laptops.vn/dell-pro-precision/",
        ],
        "patterns": [r"\bdell[\s-]*pro\b", r"\bdell[\s-]*pro[\s-]*max\b", r"\bdell[\s-]*202[56]\b", r"\bdell[\s-]*1[46][\s-]*plus\b", r"doi[\s-]*ten.*dell"],
        "kpiNote": "KPI 16: Mới có 2 bài (Laptop365 đã 14 bài, Nhật Minh 8 bài). Cần phủ gấp trước mùa tháng 3!",
        "ideas": [
            {"title": "Bảng đổi tên Dell 2025 → 2026: Dell Pro, Dell Pro Max, Dell Pro Plus thay dòng nào?", "hub": "/dell-pro/", "prio": "P0", "reason": "Mới có 2 bài trong khi đối thủ đã viết 8-14 bài; ăn trực tiếp Prompt GEO #28 & KPI 16"},
            {"title": "So sánh Dell Pro 14 vs Dell Latitude 5450/7450: Có nên lên đời năm 2027?", "hub": "/dell-pro-14/", "prio": "P0", "reason": "Hub /dell-pro-14/ chưa có bài vệ tinh riêng — kéo traffic từ người dùng Latitude cũ"},
            {"title": "Dell Pro Max 14/16 & Dell Pro Precision 5/7: Khác gì Dell Precision truyền thống?", "hub": "/dell-pro-max/", "prio": "P0", "reason": "Hub /dell-pro-max/ & /dell-pro-precision/ đang yếu link nội bộ, khớp KPI ưu tiên"},
            {"title": "Đánh giá Dell Pro 16 & Dell Pro Plus: Màn hình lớn cho dân tài chính, doanh nghiệp", "hub": "/dell-pro-16/", "prio": "P1", "reason": "Phủ đầy đủ 3 tầng Base / Plus / Premium theo đúng cấu trúc dòng Dell mới"},
        ],
    },
    {
        "id": "dell-latitude",
        "name": "Dell Latitude",
        "short": "Latitude",
        "group": "Dell",
        "priority": "P0",
        "targetPosts": 14,
        "pillarHub": "https://laptops.vn/dell-latitude/",
        "hubs": ["https://laptops.vn/dell-latitude/"],
        "patterns": [r"\blatitude\b"],
        "kpiNote": "KPI 15: Đang có 8 bài (ThinkPro 37 bài). Cần tăng bài so sánh đời 5000/7000/9000 đẩy Top 3 90%",
        "ideas": [
            {"title": "So sánh Dell Latitude 5000, 7000 và 9000 Series: Nên chọn phân khúc nào 2027?", "hub": "/dell-latitude/", "prio": "P0", "reason": "Trả lời thẳng fan-out query Prompt GEO #12 và kéo SOV Top 3 cụm Latitude lên 90%"},
            {"title": "Top 7 Dell Latitude cũ bền bỉ nhất dưới 15 triệu cho dân văn phòng & kế toán", "hub": "/dell-latitude/", "prio": "P1", "reason": "Bắt nhóm key có ý định mua cao và gắn link sản phẩm đang còn hàng trong kho"},
            {"title": "Dell Latitude 7430 vs 7440 vs 7450: Đời nào đáng mua nhất hiện nay?", "hub": "/dell-latitude/", "prio": "P1", "reason": "Bắt nhóm truy vấn so sánh đời máy cụ thể đang có volume cao trong bộ 250 key"},
        ],
    },
    {
        "id": "dell-precision",
        "name": "Dell Precision",
        "short": "Precision",
        "group": "Dell",
        "priority": "P0",
        "targetPosts": 12,
        "pillarHub": "https://laptops.vn/dell-precision/",
        "hubs": ["https://laptops.vn/dell-precision/"],
        "patterns": [r"\bprecision\b"],
        "kpiNote": "Mới có 5 bài (ThinkPro 55 bài, Nhật Minh 9 bài). Giữ Top 3 90% (SV 69.318) bằng bài so sánh 5000/7000",
        "ideas": [
            {"title": "So sánh Dell Precision 5000 (mỏng nhẹ) vs 7000 Series (hiệu năng nặng): Chọn dòng nào?", "hub": "/dell-precision/", "prio": "P0", "reason": "Cụm SV lớn nhất (69.318) nhưng mới chỉ có 5 bài — đáp ứng trực tiếp Prompt GEO #11"},
            {"title": "Dell Precision 5550 vs 5560 vs 5570: Khác biệt RTX & CPU cho dân đồ họa, kiến trúc", "hub": "/dell-precision/", "prio": "P0", "reason": "Bơm internal link về đúng 3 SKU volume khủng (5550/5560 SV 8.100/tháng) + hub /dell-precision/"},
            {"title": "Kinh nghiệm kiểm tra card rời Quadro/RTX khi mua máy trạm Dell Precision cũ", "hub": "/dell-precision/", "prio": "P1", "reason": "Tăng độ tin cậy thực chiến (E-E-A-T), giảm tỷ lệ thoát cho khách mua máy trạm cũ"},
        ],
    },
    {
        "id": "dell-xps",
        "name": "Dell XPS",
        "short": "Dell XPS",
        "group": "Dell",
        "priority": "P0",
        "targetPosts": 35,
        "pillarHub": "https://laptops.vn/dell-xps/",
        "hubs": [
            "https://laptops.vn/dell-xps/",
            "https://laptops.vn/dell-xps-13/",
            "https://laptops.vn/dell-xps-14/",
            "https://laptops.vn/dell-xps-15/",
            "https://laptops.vn/dell-xps-16/",
        ],
        "patterns": [r"\bdell[\s-]*xps\b", r"\bxps[\s-]*1[34567]\b", r"\bxps[\s-]*9\d{3}\b"],
        "kpiNote": "Đã mạnh về số bài (34 bài) nhưng mới 3/34 bài có FAQ GEO! Cần bổ sung bài Dell XPS 2026 & gắn FAQ",
        "ideas": [
            {"title": "Dell XPS 2026 (XPS 13, 14, 16) có gì mới? Bảng giá & đánh giá có nên nâng cấp?", "hub": "/dell-xps/", "prio": "P0", "reason": "Đáp ứng key KPI ưu tiên 'dell xps 2026' + Prompt GEO #27"},
            {"title": "Cập nhật block FAQ GEO cho Top 10 bài Dell XPS đang nhiều traffic nhất", "hub": "/dell-xps/", "prio": "P1", "reason": "Hiện chỉ 3/34 bài XPS có FAQ — nâng tỷ lệ trích dẫn AI Overviews / ChatGPT"},
        ],
    },
    {
        "id": "van-phong-sv",
        "name": "Văn phòng, Doanh nhân & Sinh viên",
        "short": "VP & SV",
        "group": "Nhu cầu",
        "priority": "P1",
        "targetPosts": 16,
        "pillarHub": "https://laptops.vn/van-phong/",
        "hubs": ["https://laptops.vn/van-phong/", "https://laptops.vn/laptop-sinh-vien/", "https://laptops.vn/laptop-mong-nhe/"],
        "patterns": [r"sinh[\s-]*vien", r"van[\s-]*phong", r"doanh[\s-]*nhan", r"mong[\s-]*nhe", r"pin[\s-]*trau", r"ke[\s-]*toan", r"lap[\s-]*trinh", r"cam[\s-]*ung"],
        "kpiNote": "Mới 7 bài (ThinkPro 175, LaptopAZ 30, Nhật Minh 27) + 3 bài thiếu link Hub. Chuẩn bị gấp cho Back to School!",
        "ideas": [
            {"title": "Top 10 laptop cho sinh viên dưới 10–15 triệu bền bỉ, đáng mua mùa Back to School 2027", "hub": "/laptop-sinh-vien/", "prio": "P0", "reason": "Hub /laptop-sinh-vien/ (SV 10.000) hiện nhận rất ít internal link — chuẩn bị trước 30/06"},
            {"title": "Sinh viên nên mua laptop mới chính hãng hay laptop doanh nhân like new? Bảng so sánh chi tiết", "hub": "/laptop-sinh-vien/", "prio": "P0", "reason": "Khớp đúng Prompt GEO #21 & chiến lược bán song song mới chính hãng + like new"},
            {"title": "Top laptop cho sinh viên IT, Kế toán, Marketing theo từng ngành học 2027", "hub": "/laptop-sinh-vien/", "prio": "P1", "reason": "Đánh phủ nhóm bài phân ngành mà LaptopAZ & Nhật Minh đang khai thác mạnh"},
            {"title": "Laptop văn phòng mỏng nhẹ pin trâu dưới 15 triệu: Chọn ThinkPad hay Dell Latitude?", "hub": "/van-phong/", "prio": "P1", "reason": "Đẩy hub /van-phong/ (SV 14.820) và sửa link 301 cũ /laptop-van-phong/"},
        ],
    },
    {
        "id": "workstation",
        "name": "Workstation & Đồ họa",
        "short": "Workstation",
        "group": "Nhu cầu",
        "priority": "P1",
        "targetPosts": 12,
        "pillarHub": "https://laptops.vn/workstation/",
        "hubs": ["https://laptops.vn/workstation/", "https://laptops.vn/laptop-do-hoa/"],
        "patterns": [r"workstation", r"may[\s-]*tram", r"do[\s-]*hoa", r"autocad", r"solidworks", r"kien[\s-]*truc", r"render", r"ky[\s-]*thuat"],
        "kpiNote": "Mới 6 bài (ThinkPro 106, Laptop365 13) và 3/6 bài chưa trỏ về /workstation/ hoặc /laptop-do-hoa/!",
        "ideas": [
            {"title": "Top laptop workstation đồ họa tốt nhất cho AutoCAD, Revit, SolidWorks, 3Ds Max 2027", "hub": "/workstation/", "prio": "P0", "reason": "Ăn thẳng Prompt GEO #22 và bơm link sang cả Dell Precision & ThinkPad P"},
            {"title": "So sánh HP ZBook vs Dell Precision vs ThinkPad P: Máy trạm nào bền & tản nhiệt tốt hơn?", "hub": "/workstation/", "prio": "P1", "reason": "Ăn trực tiếp Prompt GEO #30 và kéo traffic so sánh đa hãng"},
            {"title": "Card NVIDIA RTX Ada / Quadro khác gì GeForce RTX Gaming khi làm đồ họa 3D?", "hub": "/laptop-do-hoa/", "prio": "P1", "reason": "Chủ đề chuyên sâu thu hút dân kỹ thuật & bổ trợ độ uy tín chủ đề (Topical Authority)"},
        ],
    },
    {
        "id": "laptop-cu",
        "name": "Laptop cũ & Kinh nghiệm mua",
        "short": "Laptop cũ",
        "group": "Nhu cầu",
        "priority": "P0",
        "targetPosts": 22,
        "pillarHub": "https://laptops.vn/laptop-cu-gia-re/",
        "hubs": ["https://laptops.vn/laptop-cu-gia-re/"],
        "patterns": [r"laptop[\s-]*cu", r"like[\s-]*new", r"test[\s-]*laptop", r"kiem[\s-]*tra[\s-]*laptop", r"mua[\s-]*laptop.*uy[\s-]*tin", r"laptop[\s-]*gia[\s-]*re", r"duoi[\s-]*\d+[\s-]*trieu"],
        "kpiNote": "Có 19 bài (Nhật Minh 74, ThinkPro 79), mới 1/19 bài có FAQ! Giữ Top 3 cụm Laptop cũ (SV 36.894)",
        "ideas": [
            {"title": "Checklist 15 bước test laptop cũ chuẩn kỹ thuật trước khi xuống tiền (Cập nhật 2027)", "hub": "/laptop-cu-gia-re/", "prio": "P0", "reason": "Hỗ trợ Prompt GEO #2 & #3 ('có cho test máy không', 'quy trình kiểm tra 15 bước')"},
            {"title": "Laptop cũ dưới 10 triệu nên mua mẫu nào bền, không giật lag năm 2027?", "hub": "/laptop-cu-gia-re/", "prio": "P1", "reason": "Đánh thẳng fan-out query AI ('dưới 10 triệu mua máy gì') & đối chiếu OnlyLap/Nhật Minh"},
        ],
    },
    {
        "id": "hp",
        "name": "HP (EliteBook, ZBook, Victus)",
        "short": "HP",
        "group": "HP",
        "priority": "P1",
        "targetPosts": 20,
        "pillarHub": "https://laptops.vn/hp-elitebook/",
        "hubs": [
            "https://laptops.vn/hp-elitebook/",
            "https://laptops.vn/hp/",
            "https://laptops.vn/hp-omnibook/",
            "https://laptops.vn/hp-zbook/",
            "https://laptops.vn/hp-spectre/",
            "https://laptops.vn/laptop-hp-cu-gia-re/",
        ],
        "patterns": [r"\belitebook\b", r"\bzbook\b", r"\bspectre\b", r"\bvictus\b", r"\bomnibook\b", r"\bprobook\b", r"\benvy\b", r"\blaptop[\s-]*hp\b", r"\bhp[\s-]+\w+"],
        "kpiNote": "Có 19 bài, 15/19 có FAQ tốt. Thiếu hẳn nội dung cho dòng mới HP OmniBook / HP AI & ZBook!",
        "ideas": [
            {"title": "HP OmniBook & HP EliteBook Ultra AI 2026–2027 có gì mới? Có đáng mua?", "hub": "/hp-omnibook/", "prio": "P1", "reason": "Hub /hp-omnibook/ hiện 0 link nội bộ — bắt sớm nhóm HP AI theo kế hoạch 2027"},
            {"title": "HP EliteBook 840 G8, G9, G10, G11 khác gì? Nên chọn đời nào tiết kiệm nhất?", "hub": "/hp-elitebook/", "prio": "P1", "reason": "Khớp trực tiếp fan-out query Prompt GEO #20"},
        ],
    },
    {
        "id": "dell-general",
        "name": "Dell Chung & Alienware",
        "short": "Dell Chung",
        "group": "Dell",
        "priority": "P1",
        "targetPosts": 20,
        "pillarHub": "https://laptops.vn/dell/",
        "hubs": ["https://laptops.vn/dell/", "https://laptops.vn/dell-alienware/", "https://laptops.vn/laptop-dell-cu-gia-re/"],
        "patterns": [r"\balienware\b", r"\bdell[\s-]*inspiron\b", r"\bdell[\s-]*vostro\b", r"\bdell[\s-]*g1[56]\b", r"\blaptop[\s-]*dell\b", r"\bdell\b"],
        "kpiNote": "Đang có 24 bài (100% đã trỏ Hub). Bổ sung bài Dell Alienware 2026 & Dell chính hãng",
        "ideas": [
            {"title": "Đánh giá Dell Alienware 16 Aurora & M16 R2: Bảng giá mới nhất & nơi mua chính hãng", "hub": "/dell-alienware/", "prio": "P1", "reason": "Khớp Prompt GEO #14 & hỗ trợ giữ Top 3 95% cụm Alienware"},
        ],
    },
    {
        "id": "gaming-other",
        "name": "Gaming & Hãng khác (Legion, ASUS, Mac)",
        "short": "Gaming/Khác",
        "group": "Mở rộng 10%",
        "priority": "P2",
        "targetPosts": 18,
        "pillarHub": "https://laptops.vn/gaming/",
        "hubs": [
            "https://laptops.vn/gaming/",
            "https://laptops.vn/lenovo-legion-5/",
            "https://laptops.vn/lenovo-ideapad-slim-5/",
            "https://laptops.vn/lenovo-ideapad-slim-3/",
            "https://laptops.vn/laptop-asus/",
            "https://laptops.vn/macbook/",
        ],
        "patterns": [r"\bgaming\b", r"\blegion\b", r"\bideapad\b", r"\bloq\b", r"\basus\b", r"\bmacbook\b", r"\bacer\b", r"\bmsi\b", r"\bsurface\b", r"\blenovo\b"],
        "kpiNote": "Nhóm mở rộng 10% (Q3 thử LOQ, Legion, ASUS). Có 8/17 bài chưa trỏ link về Hub cụm!",
        "ideas": [
            {"title": "So sánh Lenovo Legion 5 vs Lenovo LOQ chính hãng: Nên chọn máy gaming nào 2027?", "hub": "/lenovo-legion-5/", "prio": "P2", "reason": "Chuẩn bị thử nghiệm 10% Q3 cho key volume lớn 'lenovo legion 5' (SV 12.100)"},
            {"title": "Laptop gaming cũ dưới 15 triệu tại TP.HCM: Cấu hình nào đủ chơi game mượt?", "hub": "/gaming/", "prio": "P2", "reason": "Khớp trực tiếp Prompt GEO #7"},
        ],
    },
    {
        "id": "tech-tips",
        "name": "Mẹo kỹ thuật, Phần cứng & Entity",
        "short": "Mẹo/Entity",
        "group": "Hỗ trợ / Entity",
        "priority": "P2",
        "targetPosts": 0,
        "pillarHub": "https://laptops.vn/laptop/",
        "hubs": ["https://laptops.vn/laptop/"],
        "patterns": [],
        "kpiNote": "28 bài bổ trợ kỹ thuật & Entity phần cứng. Nên gắn CTA tự nhiên về các Hub bán hàng phù hợp",
        "ideas": [
            {"title": "Intel Core Ultra Series 2 vs AMD Ryzen AI 300: Chọn chip AI nào trên laptop 2027?", "hub": "/laptop/", "prio": "P2", "reason": "Bổ trợ Entity phần cứng AI PC 2026-2027, trỏ link về Dell Pro, ThinkPad Gen 6 & HP OmniBook"},
        ],
    },
]

ALL_STRATEGIC_HUBS = {}
for c in CLUSTERS:
    for h in c["hubs"]:
        ALL_STRATEGIC_HUBS[h.rstrip("/") + "/"] = c["id"]


def strip_accents(s):
    s = str(s or "").lower()
    table = str.maketrans(
        "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ",
        "aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyyd",
    )
    return s.translate(table)


def normalize_url(href, base_url="https://laptops.vn/"):
    if not href:
        return None
    href = html_mod.unescape(href).strip()
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    full = urllib.parse.urljoin(base_url, href)
    p = urllib.parse.urlsplit(full)
    host = p.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if host != SITE_HOST:
        return None
    path = p.path or "/"
    if "/wp-content/" in path.lower() or "/wp-includes/" in path.lower() or IMG_EXT_RE.search(path):
        return None
    if not path.endswith("/"):
        path += "/"
    return f"https://{SITE_HOST}{path}"


def fetch_text(url, timeout=22):
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore"), dict(r.headers)


def fetch_all_posts():
    posts = []
    page = 1
    while True:
        url = (
            f"https://laptops.vn/wp-json/wp/v2/posts?per_page=100&page={page}"
            "&_fields=id,date,modified,slug,link,title,categories,content"
        )
        try:
            body, hdrs = fetch_text(url)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                break
            raise
        batch = json.loads(body)
        if not batch:
            break
        posts.extend(batch)
        total_pages = int(hdrs.get("X-WP-TotalPages") or hdrs.get("x-wp-totalpages") or 1)
        if page >= total_pages:
            break
        page += 1
    return posts


def fetch_categories():
    body, _ = fetch_text("https://laptops.vn/wp-json/wp/v2/categories?per_page=100&_fields=id,name,slug,count")
    return {c["id"]: c for c in json.loads(body)}


def fetch_sitemap_sets():
    sitemaps = {
        "posts": "https://laptops.vn/post-sitemap.xml",
        "pages": "https://laptops.vn/page-sitemap.xml",
        "cats": "https://laptops.vn/product_cat-sitemap.xml",
        "prod1": "https://laptops.vn/product-sitemap1.xml",
        "prod2": "https://laptops.vn/product-sitemap2.xml",
        "prod3": "https://laptops.vn/product-sitemap3.xml",
    }
    res = {}
    for k, u in sitemaps.items():
        try:
            xml, _ = fetch_text(u, timeout=20)
            locs = [normalize_url(x) for x in re.findall(r"<loc>(.*?)</loc>", xml)]
            res[k] = set(x for x in locs if x)
        except Exception:
            res[k] = set()
    return res


def check_url_status(url):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect())
    req = urllib.request.Request(url, headers=HEADERS, method="HEAD")
    try:
        with opener.open(req, timeout=12) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "") if e.headers else ""
        if e.code == 405:
            req2 = urllib.request.Request(url, headers=HEADERS, method="GET")
            try:
                with opener.open(req2, timeout=12) as r2:
                    return r2.status, ""
            except urllib.error.HTTPError as e2:
                return e2.code, (e2.headers.get("Location", "") if e2.headers else "")
            except Exception:
                return 0, ""
        return e.code, loc
    except Exception:
        return 0, ""


def strip_html_text(raw_html):
    txt = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw_html, flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html_mod.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def detect_faq(raw_html, clean_text):
    low_html = raw_html.lower()
    low_txt = strip_accents(clean_text)
    if "rank-math-faq" in low_html or "faqpage" in low_html or "wp-block-yoast-faq" in low_html:
        return True
    if re.search(r"<h[23][^>]*>[^<]*(cau hoi thuong gap|faq|giai dap thac mac)", strip_accents(raw_html)):
        return True
    if "cau hoi thuong gap" in low_txt:
        return True
    return False


def classify_text_cluster(hay):
    for cl in CLUSTERS:
        if not cl["patterns"]:
            continue
        for pat in cl["patterns"]:
            if re.search(pat, hay, re.I):
                return cl["id"]
    return None


def classify_cluster(title, slug, internal_links):
    hay = strip_accents(f"{title} {slug.replace('-', ' ')}")
    cid = classify_text_cluster(hay)
    if cid:
        return cid
    hub_hits = Counter()
    for ln in internal_links:
        hc = ALL_STRATEGIC_HUBS.get(ln["to"])
        if hc and hc != "tech-tips":
            hub_hits[hc] += 1
    if hub_hits:
        return hub_hits.most_common(1)[0][0]
    return "tech-tips"


def classify_target_type(to_url, post_url, sitemap_sets):
    if to_url == post_url:
        return "self"
    if to_url == f"https://{SITE_HOST}/":
        return "home"
    if to_url in ALL_STRATEGIC_HUBS:
        return "hub"
    if to_url in sitemap_sets["cats"]:
        return "category"
    if "/san-pham/" in to_url or to_url in sitemap_sets["prod1"] or to_url in sitemap_sets["prod2"] or to_url in sitemap_sets["prod3"]:
        return "product"
    if any(seg in to_url for seg in ("/tin-tuc/", "/meo-tips/", "/review/", "/entity/")) or to_url in sitemap_sets["posts"]:
        return "blog"
    return "other"


def slug_to_readable(url):
    slug = url.rstrip("/").split("/")[-1]
    slug = re.sub(r"\.(html?|php)$", "", slug, flags=re.I)
    slug = re.sub(r"-\d{2,5}$", "", slug)
    return slug.replace("-", " ").strip().capitalize()


def crawl_one_competitor(comp):
    """Fetch public blog sitemap for one competitor and bucket articles into our Topic Clusters."""
    cid_counts = Counter()
    cid_samples = defaultdict(list)
    total = 0
    ok = True
    try:
        xml, _ = fetch_text(comp["sitemap"], timeout=22)
        locs = re.findall(r"<loc>(.*?)</loc>", xml)
        root_clean = f"https://{comp['domain']}"
        blogs = []
        for u in locs:
            u = html_mod.unescape(u).strip()
            if not u or u.rstrip("/") == root_clean:
                continue
            if comp["pureBlog"]:
                blogs.append(u)
            else:
                slug = u.rstrip("/").split("/")[-1]
                slug_clean = re.sub(r"\.(html?|php)$", "", slug, flags=re.I)
                if len(slug_clean) < 10:
                    continue
                if BLOG_RE.search(slug_clean) and not SPEC_RE.search(slug_clean):
                    blogs.append(u)
        total = len(blogs)
        # Prefer fresher / year-tagged / comparison slugs as samples first
        fresh_re = re.compile(r"(2025|2026|2027|so-sanh|top-|nen-chon|nen-mua|danh-gia|chinh-hang|pro-max|gen-1[234])", re.I)
        for u in blogs:
            slug = u.rstrip("/").split("/")[-1]
            slug_clean = re.sub(r"\.(html?|php)$", "", slug, flags=re.I).replace("-", " ")
            cl_id = classify_text_cluster(slug_clean) or "tech-tips"
            cid_counts[cl_id] += 1
            if len(cid_samples[cl_id]) < 12:
                score = 2 if fresh_re.search(u) else 1
                cid_samples[cl_id].append((score, u, slug_to_readable(u)))
    except Exception:
        ok = False
    # Sort samples by freshness score desc
    sorted_samples = {}
    for k, arr in cid_samples.items():
        arr.sort(key=lambda x: -x[0])
        sorted_samples[k] = [{"comp": comp["name"], "url": u, "label": lb} for _, u, lb in arr[:4]]
    return {
        "id": comp["id"],
        "name": comp["name"],
        "domain": comp["domain"],
        "ok": ok,
        "totalBlogs": total,
        "byCluster": dict(cid_counts),
        "samples": sorted_samples,
    }


def load_250_hub_metrics():
    if not os.path.exists(REPORT_JSON):
        return {}
    try:
        rep = json.load(open(REPORT_JSON, encoding="utf-8"))
        by_url = defaultdict(lambda: {"keys": 0, "sv": 0, "top3": 0, "top10": 0})
        for r in rep.get("rank", []):
            u = normalize_url(r[7] or "")
            if not u:
                continue
            sv = int(str(r[1] or "0").replace(",", "").strip() or 0)
            rk_raw = str(r[91] if len(r) > 91 else "").strip()
            rk = int(rk_raw) if rk_raw.isdigit() else 999
            by_url[u]["keys"] += 1
            by_url[u]["sv"] += sv
            if rk <= 3:
                by_url[u]["top3"] += 1
            if rk <= 10:
                by_url[u]["top10"] += 1
        return by_url
    except Exception:
        return {}


def main():
    print("[1/6] Fetching laptops.vn categories & XML sitemaps...")
    cats = fetch_categories()
    sitemaps = fetch_sitemap_sets()
    all_known_urls = set().union(*sitemaps.values()) | {f"https://{SITE_HOST}/"}

    print("[2/6] Fetching all published blog posts via WP REST API...")
    raw_posts = fetch_all_posts()
    print(f"      Fetched {len(raw_posts)} published posts.")

    print("[3/6] Crawling 5 competitors' public blog sitemaps in parallel...")
    comp_results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        for res in ex.map(crawl_one_competitor, COMPETITORS):
            comp_results.append(res)
            print(f"      {res['name']:10s}: {res['totalBlogs']} blog posts (ok={res['ok']})")

    print("[4/6] Extracting laptops.vn content metrics & in-body internal links...")
    parsed_posts = []
    unknown_targets = set()

    for p in raw_posts:
        post_url = normalize_url(p.get("link")) or p.get("link", "")
        title = html_mod.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))).strip()
        body_html = (p.get("content") or {}).get("rendered", "") or ""
        clean_text = strip_html_text(body_html)
        words = len(clean_text.split()) if clean_text else 0
        h2_cnt = len(re.findall(r"<h2\b", body_html, re.I))
        h3_cnt = len(re.findall(r"<h3\b", body_html, re.I))
        img_cnt = len(re.findall(r"<img\b", body_html, re.I))
        has_faq = detect_faq(body_html, clean_text)
        cat_ids = p.get("categories") or []
        cat_obj = cats.get(cat_ids[0], {}) if cat_ids else {}
        cat_name = html_mod.unescape(cat_obj.get("name", "Khác"))
        pub_date = (p.get("date") or "")[:10]
        mod_date = (p.get("modified") or "")[:10]
        in_sitemap = post_url in sitemaps["posts"]

        raw_anchors = re.findall(r'(<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>)(.*?)</a>', body_html, re.I | re.S)
        post_links = []
        seen_pairs = set()
        for open_tag, href, inner in raw_anchors:
            to_url = normalize_url(href, post_url)
            if not to_url:
                continue
            anchor = html_mod.unescape(re.sub(r"<[^>]+>", " ", inner))
            anchor = re.sub(r"\s+", " ", anchor).strip()
            if not anchor and "<img" in inner.lower():
                alt_m = re.search(r'alt=["\']([^"\']*)["\']', inner, re.I)
                anchor = f"[Ảnh] {html_mod.unescape(alt_m.group(1)).strip()}" if alt_m and alt_m.group(1).strip() else "[Ảnh]"
            is_auto = ("wpil_keyword_link" in open_tag.lower()) or ("data-wpil-keyword-link" in open_tag.lower())
            key = (to_url, anchor.lower(), is_auto)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            t_type = classify_target_type(to_url, post_url, sitemaps)
            if to_url not in all_known_urls:
                unknown_targets.add(to_url)
            post_links.append({
                "to": to_url,
                "anchor": anchor[:100] or "(Trống)",
                "type": t_type,
                "toCluster": ALL_STRATEGIC_HUBS.get(to_url, ""),
                "auto": is_auto,
            })

        cluster_id = classify_cluster(title, p.get("slug", ""), post_links)
        parsed_posts.append({
            "id": p.get("id"),
            "url": post_url,
            "slug": p.get("slug", ""),
            "title": title,
            "cat": cat_name,
            "cluster": cluster_id,
            "pub": pub_date,
            "mod": mod_date,
            "words": words,
            "h2": h2_cnt,
            "h3": h3_cnt,
            "imgs": img_cnt,
            "faq": has_faq,
            "inSitemap": in_sitemap,
            "links": post_links,
        })

    print(f"[5/6] Verifying HTTP status for {len(unknown_targets)} non-sitemap internal URLs...")
    status_map = {}
    if unknown_targets:
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            futs = {ex.submit(check_url_status, u): u for u in sorted(unknown_targets)}
            for fut in concurrent.futures.as_completed(futs):
                u = futs[fut]
                status_map[u] = fut.result()

    broken_urls = {u for u, (c, _) in status_map.items() if c == 0 or c >= 400}
    redirect_urls = {u for u, (c, _) in status_map.items() if 300 <= c < 400}

    # Inbound count across blog posts
    inbound_count = Counter()
    inbound_hub_posts = defaultdict(set)
    cluster_by_id = {c["id"]: c for c in CLUSTERS}

    for post in parsed_posts:
        for ln in post["links"]:
            if ln["type"] != "self":
                inbound_count[ln["to"]] += 1
            if ln["type"] == "hub":
                inbound_hub_posts[ln["to"]].add(post["url"])

    parsed_posts.sort(key=lambda x: (x["mod"] or x["pub"] or ""), reverse=True)

    compact_posts = []
    flat_links = []
    compact_links = []
    cluster_post_map = defaultdict(list)
    actions = []
    act_seq = 1

    for post_idx, post in enumerate(parsed_posts):
        cl = cluster_by_id[post["cluster"]]
        cl_hubs = set(cl["hubs"])
        links_to_own_hub = [ln for ln in post["links"] if ln["to"] in cl_hubs]
        links_to_any_hub = [ln for ln in post["links"] if ln["type"] == "hub"]
        links_to_home = [ln for ln in post["links"] if ln["type"] == "home"]
        links_self = [ln for ln in post["links"] if ln["type"] == "self"]
        links_prod = [ln for ln in post["links"] if ln["type"] == "product"]
        links_blog = [ln for ln in post["links"] if ln["type"] == "blog"]
        links_auto = [ln for ln in post["links"] if ln.get("auto")]

        broken_cnt = 0
        redir_cnt = 0
        for ln in post["links"]:
            code, loc = status_map.get(ln["to"], (200, ""))
            if ln["to"] in broken_urls:
                ln["http"] = code or 404
                ln["issue"] = "broken"
                broken_cnt += 1
            elif ln["to"] in redirect_urls:
                ln["http"] = code
                ln["redir"] = loc
                ln["issue"] = "redirect"
                redir_cnt += 1
            elif ln["type"] == "self":
                ln["http"] = 200
                ln["issue"] = "self"
            elif ln["type"] == "home" and post["cluster"] != "tech-tips" and not links_to_own_hub:
                ln["http"] = 200
                ln["issue"] = "home_instead_hub"
            else:
                ln["http"] = 200
                ln["issue"] = ""

            to_path = ln["to"].replace(f"https://{SITE_HOST}", "") or "/"
            redir_path = (ln.get("redir", "") or "").replace(f"https://{SITE_HOST}", "")

            if ln["issue"] in ("broken", "redirect"):
                actions.append({
                    "id": f"A{act_seq:03d}",
                    "prio": "P0",
                    "type": "broken_link" if ln["issue"] == "broken" else "redirect_301",
                    "typeLabel": "Lỗi link 404" if ln["issue"] == "broken" else "Sửa link 301",
                    "cluster": post["cluster"],
                    "postIdx": post_idx,
                    "title": post["title"],
                    "url": post["url"],
                    "issue": f"Anchor \"{ln['anchor']}\" đang trỏ URL cũ {to_path} (HTTP {ln['http']})",
                    "after": f"Đổi link trực tiếp về {redir_path or cl['pillarHub'].replace('https://laptops.vn','')} (bỏ bước 301)",
                    "owner": "Đức Anh",
                })
                act_seq += 1

            flat_links.append({
                "fromUrl": post["url"],
                "fromCluster": post["cluster"],
                "toUrl": ln["to"],
                "anchor": ln["anchor"],
                "type": ln["type"],
                "toCluster": ln["toCluster"],
                "toOwnHub": ln["to"] in cl_hubs,
                "auto": bool(ln.get("auto")),
                "http": ln["http"],
                "issue": ln["issue"],
                "redir": ln.get("redir", ""),
            })
            compact_links.append([
                post_idx, to_path, ln["anchor"], ln["type"], ln["toCluster"],
                1 if ln["to"] in cl_hubs else 0, 1 if ln.get("auto") else 0,
                ln["http"], ln["issue"], redir_path,
            ])

        inb = inbound_count.get(post["url"], 0)
        flags = []
        if post["cluster"] != "tech-tips" and not links_to_own_hub:
            flags.append("missing_hub_link")
            actions.append({
                "id": f"A{act_seq:03d}",
                "prio": "P0" if cl["priority"] == "P0" else "P1",
                "type": "missing_hub",
                "typeLabel": "Gắn link về Hub",
                "cluster": post["cluster"],
                "postIdx": post_idx,
                "title": post["title"],
                "url": post["url"],
                "issue": "Chỉ trỏ Trang chủ, chưa có link về Hub cụm" if links_to_home else "Bài viết chưa trỏ internal link nào về Hub của cụm",
                "after": f"Thêm 1–2 link ngữ cảnh tự nhiên về {cl['pillarHub'].replace('https://laptops.vn','')} trong 300 từ đầu hoặc đoạn kết",
                "owner": "Đức Anh",
            })
            act_seq += 1
        if post["cluster"] != "tech-tips" and links_to_home and not links_to_own_hub:
            flags.append("home_only")
        if broken_cnt:
            flags.append("broken_link")
        if redir_cnt:
            flags.append("redirect_link")
        if links_self:
            flags.append("self_link")
        if inb == 0:
            flags.append("orphan")
        if post["words"] < 600:
            flags.append("thin")
        if post["mod"] and post["mod"] < "2026-01-01":
            flags.append("stale")
        if not post["faq"]:
            flags.append("no_faq")

        # Post status: ok / warn / error
        if broken_cnt or redir_cnt or "missing_hub_link" in flags:
            p_status = "error"
        elif "thin" in flags or "self_link" in flags or "orphan" in flags:
            p_status = "warn"
        else:
            p_status = "ok"

        score = 100
        if "missing_hub_link" in flags:
            score -= 30
        if "broken_link" in flags:
            score -= 25
        if "redirect_link" in flags:
            score -= 10
        if "self_link" in flags:
            score -= 5
        if "orphan" in flags:
            score -= 10
        if "thin" in flags:
            score -= 15
        if "no_faq" in flags:
            score -= 10
        score = max(0, score)

        item = {
            "id": post["id"],
            "url": post["url"],
            "path": post["url"].replace(f"https://{SITE_HOST}", ""),
            "title": post["title"],
            "cat": post["cat"],
            "cluster": post["cluster"],
            "pub": post["pub"],
            "mod": post["mod"],
            "words": post["words"],
            "h2": post["h2"],
            "imgs": post["imgs"],
            "faq": post["faq"],
            "inSitemap": post["inSitemap"],
            "outTotal": len(post["links"]),
            "outOwnHub": len(links_to_own_hub),
            "outAnyHub": len(links_to_any_hub),
            "outProd": len(links_prod),
            "outBlog": len(links_blog),
            "outHome": len(links_to_home),
            "outSelf": len(links_self),
            "outAuto": len(links_auto),
            "brokenCnt": broken_cnt,
            "redirCnt": redir_cnt,
            "inbound": inb,
            "flags": flags,
            "status": p_status,
            "score": score,
            "hubTargets": sorted({ln["to"].replace(f"https://{SITE_HOST}", "") for ln in links_to_any_hub}),
        }
        compact_posts.append(item)
        cluster_post_map[post["cluster"]].append(item)

    # Build Cluster rows with live Competitor comparison, status (ok / warn / critical), and concrete suggestions
    hub_seo_metrics = load_250_hub_metrics()
    cluster_rows = []
    hub_anchors = defaultdict(Counter)
    for l in flat_links:
        if l["type"] == "hub":
            hub_anchors[l["toUrl"]][l["anchor"]] += 1

    for cl in CLUSTERS:
        plist = cluster_post_map.get(cl["id"], [])
        hub_set = set(cl["hubs"])
        linked_own = sum(1 for p in plist if p["outOwnHub"] > 0)
        missing_hub = sum(1 for p in plist if "missing_hub_link" in p["flags"])
        with_faq = sum(1 for p in plist if p["faq"])
        redir_posts = sum(1 for p in plist if p["redirCnt"] > 0)
        broken_posts = sum(1 for p in plist if p["brokenCnt"] > 0)
        avg_words = round(sum(p["words"] for p in plist) / len(plist)) if plist else 0
        inbound_to_hubs = sum(inbound_count.get(h, 0) for h in hub_set)
        unique_spokes = len(set().union(*(inbound_hub_posts.get(h, set()) for h in hub_set)))
        k_cnt = sum(hub_seo_metrics.get(h, {}).get("keys", 0) for h in hub_set)
        k_sv = sum(hub_seo_metrics.get(h, {}).get("sv", 0) for h in hub_set)
        k_t3 = sum(hub_seo_metrics.get(h, {}).get("top3", 0) for h in hub_set)

        # Competitor post counts for this cluster
        comp_counts = {}
        comp_samples = []
        for cr in comp_results:
            cnt = cr["byCluster"].get(cl["id"], 0)
            comp_counts[cr["id"]] = cnt
            for sm in cr["samples"].get(cl["id"], []):
                if len(comp_samples) < 6:
                    comp_samples.append(sm)

        # Direct store peers average (exclude ThinkPro mega-blog from peer avg, show ThinkPro separately as leader)
        peer_vals = [comp_counts.get(k, 0) for k in ("nhatminh", "laptop365", "laptopaz", "onlylap")]
        peer_avg = round(sum(peer_vals) / len(peer_vals)) if peer_vals else 0
        leader_name, leader_cnt = max(((cr["name"], comp_counts.get(cr["id"], 0)) for cr in comp_results), key=lambda x: x[1])
        all_comp_max = leader_cnt

        # Hub breakdown & zero-link hub actions
        hub_breakdown = []
        zero_hubs = 0
        for h in cl["hubs"]:
            h_inb = inbound_count.get(h, 0)
            h_posts = len(inbound_hub_posts.get(h, set()))
            h_path = h.replace(f"https://{SITE_HOST}", "")
            h_exists = (h in all_known_urls) or (status_map.get(h, (200, ""))[0] == 200)
            if h_inb == 0:
                zero_hubs += 1
                if cl["priority"] in ("P0", "P1"):
                    actions.append({
                        "id": f"A{act_seq:03d}",
                        "prio": cl["priority"],
                        "type": "zero_hub",
                        "typeLabel": "Hub 0 link",
                        "cluster": cl["id"],
                        "postIdx": None,
                        "title": f"Hub {h_path} chưa có bài blog nào trỏ về",
                        "url": h,
                        "issue": f"Thuộc cụm {cl['name']} ({cl['priority']}) nhưng hiện 0 bài blog trỏ internal link tới",
                        "after": f"Gắn 3–5 internal link từ các bài cùng cụm {cl['short']} trỏ về {h_path}",
                        "owner": "Đức Anh",
                    })
                    act_seq += 1
            hub_breakdown.append({
                "url": h,
                "path": h_path,
                "inboundLinks": h_inb,
                "referringPosts": h_posts,
                "live": h_exists,
                "topAnchors": [{"text": a, "count": cnt} for a, cnt in hub_anchors[h].most_common(5)],
            })

        # Determine clear Cluster Status: critical (Thiếu nặng/Lỗi) | warn (Cảnh báo) | ok (OK)
        gap_needed = max(0, cl["targetPosts"] - len(plist)) if cl["targetPosts"] else 0
        reasons = []
        if len(plist) == 0:
            reasons.append("Chưa có bài viết nào (0 bài)")
        elif cl["targetPosts"] and len(plist) < cl["targetPosts"] * 0.5:
            reasons.append(f"Thiếu bài mạnh ({len(plist)}/{cl['targetPosts']} bài)")
        elif gap_needed > 0:
            reasons.append(f"Nên viết thêm ~{gap_needed} bài")
        if missing_hub > 0:
            reasons.append(f"{missing_hub} bài thiếu link Hub")
        if redir_posts > 0 or broken_posts > 0:
            reasons.append(f"{redir_posts + broken_posts} bài có link 301/404")
        if zero_hubs > 0 and cl["priority"] in ("P0", "P1"):
            reasons.append(f"{zero_hubs} Hub chưa có link trỏ về")
        if len(plist) >= 5 and with_faq / len(plist) < 0.25 and cl["priority"] == "P0":
            reasons.append(f"Ít FAQ GEO ({with_faq}/{len(plist)} bài)")

        if len(plist) == 0 or (cl["priority"] == "P0" and cl["targetPosts"] and len(plist) < cl["targetPosts"] * 0.45):
            cl_status, cl_status_label = "critical", "Thiếu nặng"
            actions.append({
                "id": f"A{act_seq:03d}",
                "prio": "P0",
                "type": "content_gap",
                "typeLabel": "Viết bổ sung gấp",
                "cluster": cl["id"],
                "postIdx": None,
                "title": f"Cụm {cl['name']}: mới có {len(plist)}/{cl['targetPosts']} bài (ĐT dẫn đầu: {leader_name} {leader_cnt} bài)",
                "url": cl["pillarHub"],
                "issue": " ; ".join(reasons) or "Thiếu bài vệ tinh nghiêm trọng so với đối thủ & mục tiêu 2027",
                "after": f"Triển khai ngay {min(gap_needed, len(cl['ideas']))} bài ưu tiên P0 và trỏ link về {cl['pillarHub'].replace('https://laptops.vn','')}",
                "owner": "Đức Anh",
            })
            act_seq += 1
        elif missing_hub > 0 or redir_posts > 0 or broken_posts > 0 or (zero_hubs > 0 and cl["priority"] in ("P0", "P1")) or gap_needed >= 5:
            cl_status, cl_status_label = "warn", "Cảnh báo"
        else:
            cl_status, cl_status_label = "ok", "OK"

        cluster_rows.append({
            "id": cl["id"],
            "name": cl["name"],
            "short": cl["short"],
            "group": cl["group"],
            "priority": cl["priority"],
            "status": cl_status,
            "statusLabel": cl_status_label,
            "reasons": reasons,
            "pillarHub": cl["pillarHub"],
            "pillarPath": cl["pillarHub"].replace(f"https://{SITE_HOST}", ""),
            "targetPosts": cl["targetPosts"],
            "gapNeeded": gap_needed,
            "livePosts": len(plist),
            "linkedOwnHub": linked_own,
            "missingHub": missing_hub,
            "redirPosts": redir_posts,
            "zeroHubs": zero_hubs,
            "faqPosts": with_faq,
            "avgWords": avg_words,
            "inboundToHubs": inbound_to_hubs,
            "referringPostsTotal": unique_spokes,
            "hubKeys": k_cnt,
            "hubSv": k_sv,
            "hubTop3": k_t3,
            "kpiNote": cl["kpiNote"],
            "compCounts": comp_counts,
            "peerAvg": peer_avg,
            "leaderName": leader_name,
            "leaderCount": all_comp_max,
            "ideas": cl["ideas"],
            "compSamples": comp_samples,
            "hubs": hub_breakdown,
        })

    # Sort actions: P0 first, then type urgency (broken -> redirect -> content_gap -> missing_hub -> zero_hub)
    prio_rank = {"P0": 0, "P1": 1, "P2": 2}
    type_rank = {"broken_link": 0, "redirect_301": 1, "content_gap": 2, "missing_hub": 3, "zero_hub": 4}
    actions.sort(key=lambda a: (prio_rank.get(a["prio"], 9), type_rank.get(a["type"], 9), a["id"]))

    strategic_posts = [p for p in compact_posts if p["cluster"] != "tech-tips"]
    total_ideas = sum(len(c["ideas"]) for c in cluster_rows)
    summary = {
        "totalPosts": len(compact_posts),
        "strategicPosts": len(strategic_posts),
        "clustersOk": sum(1 for c in cluster_rows if c["status"] == "ok"),
        "clustersWarn": sum(1 for c in cluster_rows if c["status"] == "warn"),
        "clustersCritical": sum(1 for c in cluster_rows if c["status"] == "critical"),
        "totalActions": len(actions),
        "p0Actions": sum(1 for a in actions if a["prio"] == "P0"),
        "totalIdeas": total_ideas,
        "totalInternalLinks": len(flat_links),
        "linksToHubs": sum(1 for l in flat_links if l["type"] == "hub"),
        "linksToProducts": sum(1 for l in flat_links if l["type"] == "product"),
        "linksToBlogs": sum(1 for l in flat_links if l["type"] == "blog"),
        "linksToHome": sum(1 for l in flat_links if l["type"] == "home"),
        "autoLinks": sum(1 for l in flat_links if l["auto"]),
        "manualLinks": sum(1 for l in flat_links if not l["auto"]),
        "selfLinks": sum(1 for l in flat_links if l["type"] == "self"),
        "brokenLinks": sum(1 for l in flat_links if l["issue"] == "broken"),
        "redirectLinks": sum(1 for l in flat_links if l["issue"] == "redirect"),
        "postsLinkedOwnHub": sum(1 for p in strategic_posts if p["outOwnHub"] > 0),
        "postsMissingHub": sum(1 for p in strategic_posts if "missing_hub_link" in p["flags"]),
        "postsHomeOnly": sum(1 for p in strategic_posts if "home_only" in p["flags"]),
        "orphanPosts": sum(1 for p in compact_posts if "orphan" in p["flags"]),
        "faqPosts": sum(1 for p in compact_posts if p["faq"]),
        "avgWords": round(sum(p["words"] for p in compact_posts) / len(compact_posts)) if compact_posts else 0,
        "categories": [{"name": html_mod.unescape(c["name"]), "slug": c["slug"], "count": c["count"]} for c in cats.values() if c["count"] > 0],
    }

    top_hubs = []
    for cl in cluster_rows:
        for hb in cl["hubs"]:
            top_hubs.append({
                "clusterId": cl["id"],
                "clusterName": cl["name"],
                "priority": cl["priority"],
                "url": hb["url"],
                "path": hb["path"],
                "inboundLinks": hb["inboundLinks"],
                "referringPosts": hb["referringPosts"],
                "topAnchors": hb["topAnchors"],
            })
    top_hubs.sort(key=lambda x: (-x["inboundLinks"], x["path"]))

    output = {
        "generatedAt": NOW_VN.isoformat(),
        "generatedLabel": NOW_LABEL,
        "source": "Tự crawl live laptops.vn (WP API + Sitemap) & 5 đối thủ (ThinkPro, Nhật Minh, Laptop365, LaptopAZ, OnlyLap)",
        "competitors": [{"id": c["id"], "name": c["name"], "domain": c["domain"], "totalBlogs": c["totalBlogs"], "ok": c["ok"]} for c in comp_results],
        "summary": summary,
        "clusters": cluster_rows,
        "actions": actions,
        "hubAudit": top_hubs,
        "posts": compact_posts,
        "links": compact_links,
    }

    os.makedirs(os.path.dirname(PUBLIC_JSON), exist_ok=True)
    with open(PUBLIC_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(PUBLIC_JSON) / 1024
    print(f"[6/6] Saved {PUBLIC_JSON} ({size_kb:.1f} KB) | Actions={len(actions)} (P0={summary['p0Actions']}) | Clusters: OK={summary['clustersOk']}, Warn={summary['clustersWarn']}, Critical={summary['clustersCritical']}")

    # Markdown summary (optional in cloud mode)
    if not REPORT_DIR:
        return
    os.makedirs(REPORT_DIR, exist_ok=True)
    md_path = os.path.join(REPORT_DIR, f"content-crawl-{TODAY_ISO}.md")
    lines = [
        f"# LAPTOPS.VN Content, Cluster, Internal Link & Competitor Benchmark — {NOW_LABEL}",
        "",
        f"- **Trạng thái 13 Cluster:** {summary['clustersOk']} OK · {summary['clustersWarn']} Cảnh báo · {summary['clustersCritical']} Thiếu nặng",
        f"- **Tổng bài Blog live:** {summary['totalPosts']} (đối thủ: " + ", ".join(f"{c['name']} {c['totalBlogs']}" for c in comp_results) + ")",
        f"- **Action & Lỗi cần xử lý:** {summary['totalActions']} việc ({summary['p0Actions']} P0) · 7 link 301 · {summary['postsMissingHub']} bài thiếu link Hub",
        "",
        "| Cluster | Trạng thái | Mình | ThinkPro | Nhật Minh | Laptop365 | LaptopAZ | OnlyLap | Gợi ý viết |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cl in cluster_rows:
        cc = cl["compCounts"]
        lines.append(
            f"| {cl['name']} | {cl['statusLabel']} | {cl['livePosts']} | {cc.get('thinkpro',0)} | {cc.get('nhatminh',0)} | {cc.get('laptop365',0)} | {cc.get('laptopaz',0)} | {cc.get('onlylap',0)} | +{len(cl['ideas'])} bài |"
        )
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"      Saved report: {md_path}")


if __name__ == "__main__":
    main()
