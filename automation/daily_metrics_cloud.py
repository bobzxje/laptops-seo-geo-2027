#!/usr/bin/env python3
"""
Cloud Daily Metrics Collector for LAPTOPS.VN (GitHub Actions, 100% Sheet-Free)
Crawls live laptops.vn target URLs from public/report.json + optional PageSpeed Insights CWV,
then updates public/report.json directly:
  - rank[i][8] (Live Stock Status for all 250 keywords)
  - geo[25] (4xx errors), geo[26] (5xx errors), geo[27..29] (CWV), geo[30] (SKU P1 OOS), geo[47] (date)
  - at (ISO timestamp)
"""

import concurrent.futures
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORT_PATH = os.path.join(REPO_DIR, "public", "report.json")
DAILY_LOG_PATH = os.path.join(REPO_DIR, "public", "daily-metrics-log.json")

VN_TZ = datetime.timezone(datetime.timedelta(hours=7))
NOW_VN = datetime.datetime.now(VN_TZ)
TODAY_VN = NOW_VN.strftime("%d/%m/%Y")

CORE_CWV_URLS = [
    "https://laptops.vn/",
    "https://laptops.vn/thinkpad/",
    "https://laptops.vn/lenovo-thinkpad-x1-carbon/",
    "https://laptops.vn/dell-xps/",
    "https://laptops.vn/dell-latitude/",
    "https://laptops.vn/dell-precision/",
    "https://laptops.vn/dell-pro/",
    "https://laptops.vn/laptop-cu-gia-re/",
    "https://laptops.vn/hp-elitebook/",
    "https://laptops.vn/laptop-sinh-vien/",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}


def fetch_url(url):
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return {
                "url": url,
                "status": resp.getcode(),
                "final_url": resp.geturl(),
                "html": resp.read().decode("utf-8", errors="ignore"),
            }
    except urllib.error.HTTPError as e:
        return {"url": url, "status": e.code, "final_url": url, "html": ""}
    except Exception:
        return {"url": url, "status": 0, "final_url": url, "html": ""}


def analyze_page(res):
    url, status, html = res["url"], res["status"], res["html"]
    if status >= 500 or status == 0:
        return {"status": status, "stock": "Lỗi 5xx" if status >= 500 else "Lỗi kết nối", "faq": "Chưa"}
    if status >= 400:
        return {"status": status, "stock": f"Lỗi {status}", "faq": "Chưa"}

    low = html.lower()
    has_faq = (
        "faqpage" in low
        or bool(re.search(r"<h[2-4][^>]*>[^<]*(câu hỏi thường gặp|faq|hỏi đáp)[^<]*</h[2-4]>", low))
        or bool(re.search(r'class="[^"]*(faq|accordion-faq|rank-math-faq)[^"]*"', low))
    )
    if "/san-pham/" in url:
        has_out_schema = bool(re.search(r"schema\.org/outofstock", low))
        has_in_schema = bool(re.search(r"schema\.org/instock", low))
        has_out_text = bool(
            re.search(r'(class="[^"]*out-of-stock[^"]*"|tạm hết hàng|hết hàng|ngừng kinh doanh|liên hệ đặt hàng)', low)
        )
        has_add_cart = bool(re.search(r"(single_add_to_cart_button|mua ngay|thêm vào giỏ)", low))
        if has_out_schema or (has_out_text and not has_in_schema and not has_add_cart):
            stock = "Hết hàng"
        elif has_in_schema or has_add_cart:
            stock = "Còn hàng"
        else:
            stock = "Cần kiểm tra"
    elif "/review/" in url or url.rstrip("/") == "https://laptops.vn":
        stock = "Trang thông tin"
    else:
        prod_cards = len(re.findall(r'class="[^"]*\bproduct\b[^"]*\btype-product\b', low))
        if prod_cards == 0:
            prod_cards = len(re.findall(r'class="[^"]*product-small[^"]*"', low))
        no_prod = "không tìm thấy sản phẩm" in low or "no products were found" in low
        if no_prod or prod_cards == 0:
            stock = "Thiếu hàng"
        elif prod_cards <= 2:
            stock = f"Ít hàng ({prod_cards})"
        else:
            stock = "Còn hàng"

    return {"status": status, "stock": stock, "faq": "Có" if has_faq else "Chưa"}


def check_cwv_mobile(url, psi_key):
    api = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + urllib.parse.urlencode(
        {"url": url, "strategy": "mobile", "category": "performance", "key": psi_key}
    )
    req = urllib.request.Request(api, headers={"User-Agent": HEADERS["User-Agent"]})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        overall = (data.get("loadingExperience") or {}).get("overall_category")
        if overall in ("FAST", "AVERAGE", "SLOW"):
            return {"url": url, "ok": True, "passed": overall == "FAST", "source": f"CrUX:{overall}"}
        score = (((data.get("lighthouseResult") or {}).get("categories") or {}).get("performance") or {}).get("score")
        if score is not None:
            return {"url": url, "ok": True, "passed": score >= 0.75, "source": f"Lab:{int(score*100)}"}
        return {"url": url, "ok": False, "passed": False, "source": "no_metric"}
    except Exception as e:
        return {"url": url, "ok": False, "passed": False, "source": f"err:{str(e)[:60]}"}


def ensure_len(arr, n):
    while len(arr) < n:
        arr.append("")


def main():
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)

    t250 = report.get("rank") or []
    if len(t250) != 250:
        raise RuntimeError(f"Expected 250 rows in public/report.json rank, got {len(t250)}")

    unique_urls = sorted(
        {
            str(r[7]).strip()
            for r in t250
            if len(r) > 7
            and str(r[7]).strip().startswith("http")
            and "(chưa có trang)" not in str(r[7]).lower()
        }
    )
    print(f"[{TODAY_VN}] Crawling {len(unique_urls)} unique target URLs on laptops.vn...")
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_url, u): u for u in unique_urls}
        for fut in concurrent.futures.as_completed(futs):
            u = futs[fut]
            results[u] = analyze_page(fut.result())

    err_4xx = [u for u, info in results.items() if 400 <= info["status"] < 500]
    err_5xx = [u for u, info in results.items() if info["status"] >= 500 or info["status"] == 0]

    sku_p1_oos = set()
    oos_count = 0
    missing_page_count = 0
    in_stock_count = 0
    for r in t250:
        ensure_len(r, 94)
        is_p1 = str(r[2]).strip() == "Top 3" or str(r[6]).strip() == "Có"
        u = str(r[7]).strip()
        if "(chưa có trang)" in u.lower():
            st = "Chưa có trang"
            missing_page_count += 1
        elif not u or u.lower() == "n/a":
            st = ""
        elif u in results:
            st = results[u]["stock"]
        else:
            st = ""
        r[8] = st
        if st == "Còn hàng":
            in_stock_count += 1
        if st in ("Hết hàng", "Thiếu hàng") or st.startswith("Lỗi "):
            oos_count += 1
            if is_p1 and u:
                sku_p1_oos.add(u)

    psi_key = os.environ.get("PAGESPEED_API_KEY", "").strip()
    cwv_res = []
    if psi_key:
        print(f"Checking Mobile CWV ({len(CORE_CWV_URLS)} core hubs)...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            cwv_res = list(ex.map(lambda u: check_cwv_mobile(u, psi_key), CORE_CWV_URLS))
    cwv_measured = sum(1 for x in cwv_res if x["ok"])
    cwv_passed = sum(1 for x in cwv_res if x["ok"] and x["passed"])
    cwv_pct = f"{(100.0 * cwv_passed / cwv_measured):.1f}%" if cwv_measured else ""

    geo = report.get("geo") or []
    if NOW_VN.year == 2027 and len(geo) >= 48:
        col_idx = NOW_VN.month + 1  # T01 -> index 2 .. T12 -> index 13
        for idx, val in (
            (25, str(len(err_4xx))),
            (26, str(len(err_5xx))),
            (30, str(len(sku_p1_oos))),
            (47, TODAY_VN),
        ):
            ensure_len(geo[idx], col_idx + 1)
            geo[idx][col_idx] = val
        if cwv_measured > 0:
            for idx, val in ((27, str(cwv_passed)), (28, str(cwv_measured)), (29, cwv_pct)):
                ensure_len(geo[idx], col_idx + 1)
                geo[idx][col_idx] = val

    report["at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    report["stepsSource"] = "Firestore"

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, separators=(",", ":"))

    # Append/update compact daily log JSON (replaces Google Sheet 'Daily Metrics Log')
    log_entries = []
    if os.path.exists(DAILY_LOG_PATH):
        try:
            with open(DAILY_LOG_PATH, "r", encoding="utf-8") as f:
                log_entries = json.load(f)
        except Exception:
            log_entries = []
    entry = {
        "date": TODAY_VN,
        "urls": len(unique_urls),
        "err4xx": len(err_4xx),
        "err5xx": len(err_5xx),
        "inStock": in_stock_count,
        "oos": oos_count,
        "p1Oos": len(sku_p1_oos),
        "missingPage": missing_page_count,
        "cwvPassed": cwv_passed if cwv_measured else None,
        "cwvMeasured": cwv_measured if cwv_measured else None,
        "cwvPct": cwv_pct or None,
    }
    log_entries = [e for e in log_entries if e.get("date") != TODAY_VN]
    log_entries.append(entry)
    log_entries = log_entries[-365:]
    with open(DAILY_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(log_entries, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(
        f"Updated public/report.json directly (Sheet-free) | URLs={len(unique_urls)} "
        f"4xx={len(err_4xx)} 5xx={len(err_5xx)} InStock={in_stock_count}/250 "
        f"OOS={oos_count} P1_OOS={len(sku_p1_oos)} CWV={cwv_passed}/{cwv_measured}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
