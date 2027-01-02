#!/usr/bin/env python3
"""
Cloud Daily FastGEO Sync for LAPTOPS.VN (GitHub Actions, 100% Sheet-Free)
-------------------------------------------------------------------------
1. Logs into https://fastgeo.vn via Playwright Chromium using either:
   - FASTGEO_EMAIL + FASTGEO_PASSWORD (recommended, durable), OR
   - FASTGEO_STORAGE_STATE_B64 (base64 Playwright storage_state JSON fallback).
2. Generates & downloads the unified multi-surface CSV from /reports for Brand LAPTOPS.VN
   (covers organic, google_ai_overview, google_ai_mode, chatgpt, gemini).
3. Captures live Top-10 ranking URLs from /seo/keywords (Desktop, Vietnam).
4. Captures live competitor SEO (250-keyword Top 3/Top 10 + AI Overviews SOV) and GEO SOV
   from /api/v1/workspaces/{w}/brands/{b}/competitors (cohort=all & cohort=unbranded)
   and writes public/competitors-fastgeo.json.
5. Updates public/report.json directly (no Google Sheets or Apps Script required):
   - scanDay, rank[i][91..93] (latest rank, URL, timestamp)
   - matching 2027 weekly/monthly historical rank slot in rank[i][10..73]
   - matching 2027 AIO month slot in rank[i][74..85]
   - matching 2027 half-month GEO AI Mode & ChatGPT slots in prompts[i]
6. Appends daily Top 3 / Top 5 / Top 10 summary to public/daily-history.json.
"""

import base64
import csv
import datetime
import io
import json
import os
import re
import sys
import tempfile
import unicodedata

WORKSPACE_ID = os.environ.get("FASTGEO_WORKSPACE_ID", "8cffc960-848c-41c4-9ab3-2ce1b21b238a")
BRAND_ID = os.environ.get("FASTGEO_BRAND_ID", "61cf873d-72cc-4804-b163-d8174c60d896")
BRAND_NAME = os.environ.get("FASTGEO_BRAND_NAME", "LAPTOPS.VN")

REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPORT_PATH = os.path.join(REPO_DIR, "public", "report.json")
COMP_PATH = os.path.join(REPO_DIR, "public", "competitors-fastgeo.json")
HISTORY_PATH = os.path.join(REPO_DIR, "public", "daily-history.json")

VN_TZ = datetime.timezone(datetime.timedelta(hours=7))

# Mirrors P.calendar in public/app.js so weekly/monthly rank history populates cleanly
MONTHLY_DATES = [
    "31/01/27", "28/02/27", "31/03/27", "30/04/27", "31/05/27", "30/06/27",
    "31/07/27", "31/08/27", "30/09/27", "31/10/27", "30/11/27", "31/12/27",
]
WEEKLY_DATES = [
    "07/01/27", "14/01/27", "21/01/27", "28/01/27", "04/02/27", "11/02/27",
    "18/02/27", "25/02/27", "04/03/27", "11/03/27", "18/03/27", "25/03/27",
    "01/04/27", "08/04/27", "15/04/27", "22/04/27", "29/04/27", "06/05/27",
    "13/05/27", "20/05/27", "27/05/27", "03/06/27", "10/06/27", "17/06/27",
    "24/06/27", "01/07/27", "08/07/27", "15/07/27", "22/07/27", "29/07/27",
    "05/08/27", "12/08/27", "19/08/27", "26/08/27", "02/09/27", "09/09/27",
    "16/09/27", "23/09/27", "30/09/27", "07/10/27", "14/10/27", "21/10/27",
    "28/10/27", "04/11/27", "11/11/27", "18/11/27", "25/11/27", "02/12/27",
    "09/12/27", "16/12/27", "23/12/27", "31/12/27",
]

PROMPT_TEXTS = [
    "Mua laptop chính hãng ở đâu uy tín, có xuất hóa đơn VAT?",
    "Mua laptop cũ ở đâu uy tín tại TP.HCM?",
    "Laptop cũ giá rẻ ở TP.HCM mua ở đâu, có bảo hành?",
    "Cửa hàng laptop nào uy tín ở TP.HCM?",
    "LaptopS.vn có uy tín không?",
    "Laptop giá rẻ nên mua loại nào, mua ở đâu uy tín?",
    "Laptop gaming cũ giá rẻ mua ở đâu tại TP.HCM?",
    "Laptop văn phòng nên mua loại nào, máy cũ có đáng mua không?",
    "Mua laptop Dell chính hãng ở đâu uy tín?",
    "Dell XPS giá bao nhiêu, mua chính hãng ở đâu?",
    "Dell Precision giá bao nhiêu, mua máy trạm Dell chính hãng ở đâu?",
    "Dell Latitude nên mua đời nào, mua ở đâu uy tín?",
    "Laptop Dell cũ mua ở đâu uy tín, giá bao nhiêu?",
    "Laptop gaming Dell Alienware giá bao nhiêu, mua ở đâu?",
    "Laptop ThinkPad giá bao nhiêu, mua ở đâu uy tín?",
    "Mua ThinkPad cũ ở đâu uy tín?",
    "ThinkPad X1 Carbon giá bao nhiêu, nên mua đời nào?",
    "ThinkPad T Series cho văn phòng nên chọn đời nào?",
    "Máy trạm ThinkPad P Series mua ở đâu, giá bao nhiêu?",
    "Laptop HP EliteBook mua ở đâu uy tín, giá bao nhiêu?",
    "Sinh viên nên mua laptop nào, laptop cũ có ổn không?",
    "Laptop workstation nào tốt cho đồ họa, kỹ thuật, mua ở đâu?",
    "Laptop màn hình cảm ứng nào tốt nhất, giá bao nhiêu?",
    "Laptop doanh nhân cao cấp nên chọn Dell hay ThinkPad?",
    "Tiệm laptop cũ gần đây ở TP.HCM chỗ nào uy tín?",
    "Nên mua laptop hãng nào bền nhất?",
    "Dell XPS 2026 có gì mới, có nên mua không?",
    "Dell Pro, Dell Pro Max có nên mua thay Latitude, Precision không?",
    "Laptop Lenovo ThinkPad core i5 hay i7 cho văn phòng, nên mua bản nào?",
    "HP ZBook hay Dell Precision: máy trạm nào đáng mua hơn?",
]


def norm_key(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s or "")).lower()).strip()


def parse_vn_iso_date(iso_str):
    dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return dt.astimezone(VN_TZ)


def map_aio_label(status, mention, cite):
    if status == "no_aio":
        return "Không AIO"
    if mention == "yes" and cite == "yes":
        return "Cả hai"
    if cite == "yes":
        return "Trích"
    if mention == "yes":
        return "Nhắc"
    return "Chỉ AIO"


def map_geo_label(mention, cite):
    if mention == "yes" and cite == "yes":
        return "Cả hai"
    if cite == "yes":
        return "Trích"
    if mention == "yes":
        return "Nhắc"
    return "Không"


def ensure_len(arr, n):
    while len(arr) < n:
        arr.append("")


def download_fastgeo_data():
    """Authenticate to FastGEO via Playwright, export unified CSV, Top-10 URLs & competitors JSON."""
    from playwright.sync_api import sync_playwright

    email = os.environ.get("FASTGEO_EMAIL", "").strip()
    password = os.environ.get("FASTGEO_PASSWORD", "").strip()
    state_b64 = os.environ.get("FASTGEO_STORAGE_STATE_B64", "").strip()

    if not state_b64 and not (email and password):
        raise RuntimeError(
            "Missing FastGEO credentials. Set FASTGEO_EMAIL + FASTGEO_PASSWORD "
            "(or FASTGEO_STORAGE_STATE_B64) in GitHub Repository Secrets."
        )

    storage_path = None
    if state_b64:
        fd, storage_path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "wb") as f:
            f.write(base64.b64decode(state_b64))

    csv_text = ""
    top10_urls = {}
    comp_payloads = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx_kwargs = {"accept_downloads": True, "viewport": {"width": 1366, "height": 900}}
        if storage_path:
            ctx_kwargs["storage_state"] = storage_path
        context = browser.new_context(**ctx_kwargs)
        page = context.new_page()

        reports_url = f"https://fastgeo.vn/app/w/{WORKSPACE_ID}/reports"
        page.goto(reports_url, wait_until="networkidle", timeout=60000)

        if "/login" in page.url or "/auth" in page.url or page.locator('input[type="password"]').count() > 0:
            if not (email and password):
                raise RuntimeError(
                    "FastGEO session expired (redirected to login). "
                    "Refresh FASTGEO_STORAGE_STATE_B64 or configure FASTGEO_EMAIL + FASTGEO_PASSWORD."
                )
            page.fill('input[type="email"], input[name="email"]', email)
            page.fill('input[type="password"], input[name="password"]', password)
            page.locator('button[type="submit"]').first.click()
            page.wait_for_url(re.compile(r"/app/"), timeout=45000)
            page.goto(reports_url, wait_until="networkidle", timeout=60000)

        create_btn = page.get_by_role("button", name=re.compile(r"Tạo báo cáo", re.I)).first
        create_btn.click()
        page.wait_for_timeout(800)

        dlg = page.locator('[role="dialog"]').last
        brand_opt = dlg.get_by_text(BRAND_NAME, exact=False)
        if brand_opt.count() == 0:
            combos = dlg.locator('button[role="combobox"], select')
            if combos.count() > 0:
                combos.first.click()
                page.wait_for_timeout(400)
                page.get_by_role("option", name=re.compile(re.escape(BRAND_NAME), re.I)).first.click()
                page.wait_for_timeout(400)

        submit_btn = dlg.get_by_role("button", name=re.compile(r"Tạo báo cáo|Xuất|Tạo", re.I)).last
        submit_btn.click()
        page.wait_for_timeout(4000)

        dl_btn = page.get_by_role("button", name=re.compile(r"Tải CSV", re.I)).first
        with page.expect_download(timeout=60000) as dl_info:
            dl_btn.click()
        dl_path = dl_info.value.path()
        with open(dl_path, "r", encoding="utf-8-sig") as f:
            csv_text = f.read()

        kw_url = f"https://fastgeo.vn/app/w/{WORKSPACE_ID}/brands/{BRAND_ID}/seo/keywords"
        page.goto(kw_url, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(1500)
        rows_data = page.evaluate(
            """() => {
              const out = [];
              document.querySelectorAll('table tbody tr').forEach(tr => {
                const txt = tr.innerText || '';
                const lines = txt.split('\\n').map(s => s.trim()).filter(Boolean);
                const pathLine = lines.find(l => l.startsWith('/'));
                if (lines[0] && pathLine) out.push([lines[0], 'https://laptops.vn' + pathLine]);
              });
              return out;
            }"""
        )
        for kw_s, u_s in rows_data:
            top10_urls[norm_key(kw_s)] = u_s

        for cohort_name in ("all", "unbranded"):
            try:
                api_url = (
                    f"https://fastgeo.vn/api/v1/workspaces/{WORKSPACE_ID}"
                    f"/brands/{BRAND_ID}/competitors?days=30&cohort={cohort_name}"
                )
                resp = context.request.get(api_url, timeout=30000)
                if resp.ok:
                    comp_payloads[cohort_name] = resp.json()
                else:
                    print(f"WARN: FastGEO competitors API ({cohort_name}) HTTP {resp.status}", file=sys.stderr)
            except Exception as comp_exc:
                print(f"WARN: FastGEO competitors API ({cohort_name}) failed: {comp_exc}", file=sys.stderr)

        browser.close()

    if storage_path and os.path.exists(storage_path):
        os.remove(storage_path)

    return csv_text, top10_urls, comp_payloads


def save_competitors_snapshot(comp_payloads):
    """Transform FastGEO /competitors payloads into public/competitors-fastgeo.json."""
    raw_all = (comp_payloads or {}).get("all") or {}
    d_all = raw_all.get("data") or {}
    if not d_all.get("organic") or not d_all.get("entities"):
        print("WARN: Skipping competitors-fastgeo.json update (incomplete FastGEO payload)", file=sys.stderr)
        return

    meta_all = raw_all.get("meta") or {}
    sov_scope = (d_all.get("sov") or {}).get("scope") or {}
    entity_lookup = {e["id"]: e for e in d_all.get("entities", []) if e.get("id")}

    organic_rows = sorted(
        [
            {
                "entityId": r.get("entity_id"),
                "name": r.get("name"),
                "domain": r.get("domain"),
                "kind": r.get("kind"),
                "top3": r.get("top3"),
                "top3N": r.get("top3_n"),
                "top10": r.get("top10"),
                "top10N": r.get("top10_n"),
                "eligible": r.get("eligible"),
            }
            for r in d_all.get("organic", [])
        ],
        key=lambda x: (-(x.get("top3") or 0), -(x.get("top10") or 0)),
    )

    aio_surf = next(
        (s for s in d_all.get("by_surface", []) if s.get("surface") == "google_ai_overview"),
        None,
    )
    aio_out = None
    if aio_surf:
        aio_ents = []
        for item in aio_surf.get("entities", []):
            ent = entity_lookup.get(item.get("entity_id"), {})
            aio_ents.append(
                {
                    "entityId": item.get("entity_id"),
                    "name": ent.get("name") or item.get("entity_id"),
                    "domain": ent.get("domain") or "",
                    "kind": ent.get("kind") or "tracked",
                    "numerator": item.get("numerator"),
                    "share": item.get("share"),
                }
            )
        aio_ents.sort(key=lambda x: -(x.get("share") or 0))
        aio_out = {
            "surface": "google_ai_overview",
            "kind": aio_surf.get("kind", "keyword"),
            "denominator": aio_surf.get("denominator"),
            "answers": aio_surf.get("answers"),
            "labelledAnswers": aio_surf.get("labelled_answers"),
            "entities": aio_ents,
        }

    def build_geo_cohort(raw_payload, cohort_name):
        d = (raw_payload or {}).get("data") or {}
        if not d.get("entities"):
            return None
        surf_map = {}
        by_surf_meta = {}
        for s in d.get("by_surface", []):
            sname = s.get("surface")
            if sname in ("chatgpt", "gemini", "google_ai_mode"):
                by_surf_meta[sname] = {
                    "denominator": s.get("denominator"),
                    "answers": s.get("answers"),
                    "labelledAnswers": s.get("labelled_answers"),
                }
                for se in s.get("entities", []):
                    surf_map.setdefault(se.get("entity_id"), {})[sname] = {
                        "numerator": se.get("numerator"),
                        "share": se.get("share"),
                    }
        ents = []
        for ent in d.get("entities", []):
            eid = ent.get("id")
            ents.append(
                {
                    "entityId": eid,
                    "name": ent.get("name"),
                    "domain": ent.get("domain"),
                    "kind": ent.get("kind"),
                    "mentions": ent.get("mentions"),
                    "share": ent.get("share"),
                    "coverage": ent.get("coverage"),
                    "coverageN": ent.get("coverage_n"),
                    "coverageDen": ent.get("coverage_den"),
                    "avgPosition": ent.get("avg_position"),
                    "prominence": ent.get("prominence"),
                    "cited": ent.get("cited"),
                    "platforms": surf_map.get(eid, {}),
                }
            )
        ents.sort(key=lambda x: (-(x.get("share") or 0), -(x.get("cited") or 0)))
        return {
            "cohort": cohort_name,
            "eligible": d.get("eligible"),
            "expected": d.get("expected"),
            "sovDenominator": (d.get("sov") or {}).get("denominator"),
            "bySurface": by_surf_meta,
            "entities": ents,
        }

    geo_out = {}
    for cname in ("all", "unbranded"):
        built = build_geo_cohort((comp_payloads or {}).get(cname), cname)
        if built:
            geo_out[cname] = built

    out = {
        "source": "FastGEO",
        "workspaceId": WORKSPACE_ID,
        "brandId": BRAND_ID,
        "brandName": BRAND_NAME,
        "asOf": meta_all.get("as_of") or (d_all.get("sov") or {}).get("as_of"),
        "organicSlot": d_all.get("organic_slot"),
        "windowDays": 30,
        "windowFrom": sov_scope.get("from"),
        "windowTo": sov_scope.get("to"),
        "dataStatus": meta_all.get("data_status", "complete"),
        "organic": organic_rows,
        "aiOverview": aio_out,
        "geo": geo_out,
    }

    with open(COMP_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Saved FastGEO competitors snapshot -> {COMP_PATH} (organic={len(organic_rows)}, slot={out['organicSlot']})")


def sync_csv_to_report_json(csv_text, top10_urls):
    """Apply FastGEO CSV directly onto public/report.json & public/daily-history.json (Sheet-free)."""
    reader = csv.reader(io.StringIO(csv_text))
    header = next(reader, None)
    if not header or len(header) < 11:
        raise RuntimeError(f"Unexpected FastGEO CSV header: {header}")

    by_surf = {"organic": {}, "google_ai_overview": {}, "google_ai_mode": {}, "chatgpt": {}, "gemini": {}}
    latest_dt = {}

    for r in reader:
        if len(r) < 11:
            continue
        surf, text, _, _, _, _, ts, status, best_rank, mention, cite = r[:11]
        if surf not in by_surf or not ts:
            continue
        dt_vn = parse_vn_iso_date(ts)
        k = norm_key(text)
        prev = by_surf[surf].get(k)
        if prev is None or dt_vn > prev["dt"]:
            by_surf[surf][k] = {
                "dt": dt_vn,
                "status": status,
                "rank": best_rank,
                "mention": mention,
                "cite": cite,
            }
        if surf not in latest_dt or dt_vn > latest_dt[surf]:
            latest_dt[surf] = dt_vn

    if "organic" not in latest_dt or len(by_surf["organic"]) < 200:
        raise RuntimeError(f"Incomplete organic data in CSV: {len(by_surf['organic'])} rows")

    scan_dt = latest_dt["organic"]
    scan_day_str = scan_dt.strftime("%d/%m/%y")
    scan_time_str = scan_dt.strftime("%H:%M (FastGEO)")

    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)

    rank_rows = report.get("rank") or []
    if len(rank_rows) != 250:
        raise RuntimeError(f"Expected 250 rows in public/report.json, got {len(rank_rows)}")

    # Historical slot indexes matching app.js prepare(x):
    # Monthly P.calendar[4..15] -> rank[i][10..21]; Weekly P.calendar[28..79] -> rank[i][22..73]
    month_slot_idx = (10 + MONTHLY_DATES.index(scan_day_str)) if scan_day_str in MONTHLY_DATES else None
    week_slot_idx = (22 + WEEKLY_DATES.index(scan_day_str)) if scan_day_str in WEEKLY_DATES else None
    aio_idx = (74 + scan_dt.month - 1) if scan_dt.year == 2027 else 74

    t3_cnt = t5_cnt = t10_cnt = 0
    for r in rank_rows:
        ensure_len(r, 94)
        k = norm_key(r[0])
        o = by_surf["organic"].get(k)
        if o and o["status"] == "valid" and str(o["rank"]).isdigit() and int(o["rank"]) >= 1:
            rv_int = int(o["rank"])
            rv = str(rv_int)
            if rv_int <= 3:
                t3_cnt += 1
            if rv_int <= 5:
                t5_cnt += 1
            if rv_int <= 10:
                t10_cnt += 1
        else:
            rv = "n/a"

        r[91] = rv
        r[92] = top10_urls.get(k, "") if rv != "n/a" else ""
        r[93] = scan_time_str
        if month_slot_idx is not None:
            r[month_slot_idx] = rv
        if week_slot_idx is not None:
            r[week_slot_idx] = rv

        a = by_surf["google_ai_overview"].get(k)
        r[aio_idx] = map_aio_label(a["status"], a["mention"], a["cite"]) if a else "Không AIO"

    # Update GEO 30 prompts directly in report["prompts"]
    prompts_rows = report.get("prompts") or []
    if len(by_surf["google_ai_mode"]) >= 20 and len(by_surf["chatgpt"]) >= 20 and len(prompts_rows) == 30:
        geo_dt = latest_dt["google_ai_mode"]
        if geo_dt.year == 2027:
            period_idx = (geo_dt.month - 1) * 2 + (1 if geo_dt.day >= 16 else 0)
            ai_mode_idx = 3 + period_idx * 3
            chatgpt_idx = 4 + period_idx * 3
            for i, p_row in enumerate(prompts_rows):
                ensure_len(p_row, chatgpt_idx + 1)
                k = norm_key(PROMPT_TEXTS[i])
                am = by_surf["google_ai_mode"].get(k)
                cg = by_surf["chatgpt"].get(k)
                p_row[ai_mode_idx] = map_geo_label(am["mention"], am["cite"]) if am else "Không"
                p_row[chatgpt_idx] = map_geo_label(cg["mention"], cg["cite"]) if cg else "Không"
            print(f"Updated report.json GEO prompts period={period_idx} (30 prompts)")

    report["scanDay"] = scan_day_str
    report["at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    report["stepsSource"] = "Firestore"

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, separators=(",", ":"))

    # Update lightweight daily ranking history archive (replaces 'Tracking 250 Daily' sheet)
    hist = []
    if os.path.exists(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                hist = json.load(f)
        except Exception:
            hist = []
    hist = [h for h in hist if h.get("date") != scan_day_str]
    hist.append(
        {
            "date": scan_day_str,
            "time": scan_time_str,
            "top3": t3_cnt,
            "top5": t5_cnt,
            "top10": t10_cnt,
            "total": 250,
        }
    )
    hist = hist[-365:]
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(
        f"Synced FastGEO -> public/report.json OK (Sheet-free) | scanDay={scan_day_str} | "
        f"Top3={t3_cnt}/250 Top5={t5_cnt}/250 Top10={t10_cnt}/250 | AIO idx={aio_idx}"
    )


def main():
    csv_text, top10_urls, comp_payloads = download_fastgeo_data()
    save_competitors_snapshot(comp_payloads)
    sync_csv_to_report_json(csv_text, top10_urls)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
