#!/usr/bin/env python3
"""
Cloud Daily Metrics Collector for LAPTOPS.VN (GitHub Actions, Zero-CAPTCHA)
Crawls live laptops.vn target URLs + optional PageSpeed Insights CWV, then updates:
  - 'Tracking 250'!I4:I253 (Live Stock Status)
  - 'Daily Metrics Log' (daily history append)
  - 'Industry_GEO_Hub' (2027 month columns for 4xx/5xx/SKU P1 OOS/CWV/date)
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

from sheets_client import append_values, batch_update_values, get_access_token, read_range
from refresh_report_snapshot import refresh_snapshot

SPREADSHEET_ID = os.environ.get(
    "DATA_SHEET_ID", "1LwUpI3ac6WOmp0fuKonhb5T71XGbjGMRgZE4cLnr_MQ"
)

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


def main():
    token = get_access_token()
    print(f"[{TODAY_VN}] Reading Tracking 250!A4:I253 from Google Sheets...")
    t250 = read_range(SPREADSHEET_ID, "'Tracking 250'!A4:I253", token)
    if len(t250) != 250:
        raise RuntimeError(f"Expected 250 rows in Tracking 250!A4:I253, got {len(t250)}")

    unique_urls = sorted(
        {
            str(r[7]).strip()
            for r in t250
            if len(r) > 7
            and str(r[7]).strip().startswith("http")
            and "(chưa có trang)" not in str(r[7]).lower()
        }
    )
    print(f"Crawling {len(unique_urls)} unique target URLs on laptops.vn...")
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_url, u): u for u in unique_urls}
        for fut in concurrent.futures.as_completed(futs):
            u = futs[fut]
            results[u] = analyze_page(fut.result())

    err_4xx = [u for u, info in results.items() if 400 <= info["status"] < 500]
    err_5xx = [u for u, info in results.items() if info["status"] >= 500 or info["status"] == 0]

    stock_col = []
    sku_p1_oos = set()
    oos_count = 0
    missing_page_count = 0
    in_stock_count = 0
    for r in t250:
        is_p1 = (len(r) > 2 and str(r[2]).strip() == "Top 3") or (len(r) > 6 and str(r[6]).strip() == "Có")
        u = str(r[7]).strip() if len(r) > 7 else ""
        if "(chưa có trang)" in u.lower():
            st = "Chưa có trang"
            missing_page_count += 1
        elif not u or u.lower() == "n/a":
            st = ""
        elif u in results:
            st = results[u]["stock"]
        else:
            st = ""
        stock_col.append([st])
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
    cwv_pct = f"{(100.0 * cwv_passed / cwv_measured):.1f}%" if cwv_measured else "—"

    print(
        f"SUMMARY: URLs={len(unique_urls)} 4xx={len(err_4xx)} 5xx={len(err_5xx)} "
        f"InStock={in_stock_count}/250 OOS={oos_count} P1_OOS={len(sku_p1_oos)} "
        f"CWV={cwv_passed}/{cwv_measured} ({cwv_pct})"
    )

    updates = [{"range": "'Tracking 250'!I4:I253", "values": stock_col}]
    if NOW_VN.year == 2027:
        col_letter = chr(ord("C") + NOW_VN.month - 1)
        updates.extend(
            [
                {"range": f"Industry_GEO_Hub!{col_letter}78:{col_letter}79", "values": [[len(err_4xx)], [len(err_5xx)]]},
                {"range": f"Industry_GEO_Hub!{col_letter}83", "values": [[len(sku_p1_oos)]]},
                {
                    "range": f"Industry_GEO_Hub!{col_letter}100:{col_letter}101",
                    "values": [[TODAY_VN], ["Auto crawl laptops.vn (GitHub Actions)"]],
                },
            ]
        )
        if cwv_measured > 0:
            updates.append(
                {
                    "range": f"Industry_GEO_Hub!{col_letter}80:{col_letter}81",
                    "values": [[cwv_passed], [cwv_measured]],
                }
            )

    batch_update_values(SPREADSHEET_ID, updates, token)
    append_values(
        SPREADSHEET_ID,
        "'Daily Metrics Log'!A1:L1",
        [
            [
                TODAY_VN,
                len(unique_urls),
                len(err_4xx),
                len(err_5xx),
                in_stock_count,
                oos_count,
                len(sku_p1_oos),
                missing_page_count,
                "",
                cwv_passed if cwv_measured else "",
                cwv_measured if cwv_measured else "",
                cwv_pct,
            ]
        ],
        token,
    )
    print("Google Sheets updated successfully.")
    refresh_snapshot()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
