#!/usr/bin/env python3
"""
Cloud Daily FastGEO Sync for LAPTOPS.VN (GitHub Actions, Zero-PC)
-----------------------------------------------------------------
1. Logs into https://fastgeo.vn via Playwright Chromium using either:
   - FASTGEO_EMAIL + FASTGEO_PASSWORD (recommended, durable), OR
   - FASTGEO_STORAGE_STATE_B64 (base64 Playwright storage_state JSON fallback).
2. Generates & downloads the unified multi-surface CSV from /reports for Brand LAPTOPS.VN
   (covers organic, google_ai_overview, google_ai_mode, chatgpt, gemini).
3. Captures live Top-10 ranking URLs from /seo/keywords (Desktop, Vietnam).
4. Captures live competitor SEO (250-keyword Top 3/Top 10 + AI Overviews SOV) and GEO SOV
   from /api/v1/workspaces/{w}/brands/{b}/competitors (cohort=all & cohort=unbranded)
   and writes public/competitors-fastgeo.json.
5. Updates Google Sheet Data:
   - 'Tracking 250'!CN3:CP253 (latest scanDay, Organic ranks, Top-10 URLs, timestamp)
   - 'Tracking 250'!BW4:BW253 (or matching 2027 AIO month column BW..CH)
   - 'Tracking 250 Daily' (appends/updates today's column with COUNTIF Top 3 formula)
   - 'GEO 2027' (updates current half-month AI Mode & ChatGPT columns for all 30 prompts)
6. Refreshes public/report.json from live Apps Script ?v=250 API.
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

from sheets_client import batch_update_values, get_access_token, read_range
from refresh_report_snapshot import refresh_snapshot

SPREADSHEET_ID = os.environ.get(
    "DATA_SHEET_ID", "1LwUpI3ac6WOmp0fuKonhb5T71XGbjGMRgZE4cLnr_MQ"
)
WORKSPACE_ID = os.environ.get("FASTGEO_WORKSPACE_ID", "8cffc960-848c-41c4-9ab3-2ce1b21b238a")
BRAND_ID = os.environ.get("FASTGEO_BRAND_ID", "61cf873d-72cc-4804-b163-d8174c60d896")
BRAND_NAME = os.environ.get("FASTGEO_BRAND_NAME", "LAPTOPS.VN")

VN_TZ = datetime.timezone(datetime.timedelta(hours=7))


def norm_key(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s or "")).lower()).strip()


def col_letter(idx_1based):
    out = ""
    n = idx_1based
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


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


def download_fastgeo_data():
    """Authenticate to FastGEO via Playwright, export unified CSV, and capture Top-10 URLs."""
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

        # If redirected to login, sign in with email + password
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

        # Click "Tạo báo cáo" -> select LAPTOPS.VN -> generate -> download CSV
        create_btn = page.get_by_role("button", name=re.compile(r"Tạo báo cáo", re.I)).first
        create_btn.click()
        page.wait_for_timeout(800)

        dlg = page.locator('[role="dialog"]').last
        # Select Brand LAPTOPS.VN if a combobox/select is shown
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

        # Download the latest CSV row for LAPTOPS.VN
        dl_btn = page.get_by_role("button", name=re.compile(r"Tải CSV", re.I)).first
        with page.expect_download(timeout=60000) as dl_info:
            dl_btn.click()
        dl_path = dl_info.value.path()
        with open(dl_path, "r", encoding="utf-8-sig") as f:
            csv_text = f.read()

        # Also visit /seo/keywords to extract Top-10 live ranking URLs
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

        # Fetch competitor SEO + AIO + GEO SOV JSON (cohort=all & cohort=unbranded) using active session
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

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(repo_root, "public", "competitors-fastgeo.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Saved FastGEO competitors snapshot -> {out_path} (organic={len(organic_rows)}, slot={out['organicSlot']})")


def sync_csv_to_sheets(csv_text, top10_urls):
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

    token = get_access_token()
    t250_kws = [r[0] if r else "" for r in read_range(SPREADSHEET_ID, "'Tracking 250'!A4:A253", token)]
    geo27_rows = read_range(SPREADSHEET_ID, "'GEO 2027'!A4:C33", token)
    daily_header = read_range(SPREADSHEET_ID, "'Tracking 250 Daily'!A3:ZZ3", token)
    daily_h_row = daily_header[0] if daily_header else []

    if len(t250_kws) != 250:
        raise RuntimeError(f"Expected 250 keywords in Tracking 250!A4:A253, got {len(t250_kws)}")

    cn_cp_rows = []
    aio_rows = []
    daily_rank_col = []
    t3_cnt = 0

    for kw in t250_kws:
        k = norm_key(kw)
        o = by_surf["organic"].get(k)
        if o and o["status"] == "valid" and str(o["rank"]).isdigit() and int(o["rank"]) >= 1:
            rv = str(int(o["rank"]))
            if int(rv) <= 3:
                t3_cnt += 1
        else:
            rv = "n/a"
        u = top10_urls.get(k, "") if rv != "n/a" else ""
        cn_cp_rows.append([rv, u, scan_time_str])
        daily_rank_col.append([rv])

        a = by_surf["google_ai_overview"].get(k)
        aio_rows.append([map_aio_label(a["status"], a["mention"], a["cite"]) if a else "Không AIO"])

    # Determine AIO month column (BW = col 75 = T01 .. CH = col 86 = T12)
    aio_col = col_letter(74 + scan_dt.month) if scan_dt.year == 2027 else "BW"

    # Determine column in 'Tracking 250 Daily' (reuse existing date col or append next col)
    if scan_day_str in daily_h_row:
        daily_col_idx = daily_h_row.index(scan_day_str) + 1
    else:
        daily_col_idx = max(7, len(daily_h_row) + 1)
    dcol = col_letter(daily_col_idx)

    # Batch updates (split RAW for date/text labels vs USER_ENTERED for numbers & formulas)
    batch_update_values(
        SPREADSHEET_ID,
        [
            {"range": "'Tracking 250'!CN3:CP3", "values": [[scan_day_str, "URL xếp hạng", "Giờ đo (VN)"]]},
            {"range": f"'Tracking 250'!{aio_col}4:{aio_col}253", "values": aio_rows},
            {"range": f"'Tracking 250 Daily'!{dcol}3", "values": [[scan_day_str]]},
        ],
        token,
        value_input="RAW",
    )
    batch_update_values(
        SPREADSHEET_ID,
        [
            {"range": "'Tracking 250'!CN4:CP253", "values": cn_cp_rows},
            {"range": f"'Tracking 250 Daily'!{dcol}2", "values": [[f'=COUNTIF({dcol}4:{dcol}253,"<=3")']]},
            {"range": f"'Tracking 250 Daily'!{dcol}4:{dcol}253", "values": daily_rank_col},
        ],
        token,
        value_input="USER_ENTERED",
    )

    # Update GEO 2027 (AI Mode + ChatGPT for current half-month slot when 30 prompts exist)
    if len(by_surf["google_ai_mode"]) >= 20 and len(by_surf["chatgpt"]) >= 20 and len(geo27_rows) == 30:
        geo_dt = latest_dt["google_ai_mode"]
        if geo_dt.year == 2027:
            period_idx = (geo_dt.month - 1) * 2 + (1 if geo_dt.day >= 16 else 0)
            # D=4 (AIO), E=5 (AI Mode), F=6 (ChatGPT) for period 0
            ai_mode_col = col_letter(5 + period_idx * 3)
            chatgpt_col = col_letter(6 + period_idx * 3)
            geo_ef = []
            for r in geo27_rows:
                k = norm_key(r[1] if len(r) > 1 else "")
                am = by_surf["google_ai_mode"].get(k)
                cg = by_surf["chatgpt"].get(k)
                geo_ef.append(
                    [
                        map_geo_label(am["mention"], am["cite"]) if am else "Không",
                        map_geo_label(cg["mention"], cg["cite"]) if cg else "Không",
                    ]
                )
            batch_update_values(
                SPREADSHEET_ID,
                [{"range": f"'GEO 2027'!{ai_mode_col}4:{chatgpt_col}33", "values": geo_ef}],
                token,
                value_input="RAW",
            )
            print(f"Updated GEO 2027 {ai_mode_col}4:{chatgpt_col}33 (30 prompts)")

    print(
        f"Synced FastGEO -> Google Sheets OK | scanDay={scan_day_str} | "
        f"Top3={t3_cnt}/250 | AIO col={aio_col} | Daily col={dcol}"
    )
    refresh_snapshot()


def main():
    csv_text, top10_urls, comp_payloads = download_fastgeo_data()
    save_competitors_snapshot(comp_payloads)
    sync_csv_to_sheets(csv_text, top10_urls)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
