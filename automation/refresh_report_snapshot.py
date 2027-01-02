#!/usr/bin/env python3
"""Fetch live Apps Script ?v=250 JSON and update public/report.json snapshot."""

import json
import os
import sys
import urllib.request

API_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbx5hNRyPqXePedg__ogRtRgvsxwoU5IU_YDYVWP-zpU0zJ9CNtH4TU9NpeR0RR4EKk/exec?v=250"
)
REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_PATH = os.path.join(REPO_DIR, "public", "report.json")


def refresh_snapshot(out_path=OUT_PATH):
    req = urllib.request.Request(API_URL, headers={"User-Agent": "LAPTOPS-Dashboard-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if (
        not isinstance(data, dict)
        or data.get("version") != 250
        or len(data.get("rank") or []) != 250
        or len(data.get("prompts") or []) != 30
        or len(data.get("steps") or []) != 25
    ):
        raise RuntimeError("Invalid API payload structure; refusing to overwrite report.json")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(
        f"Updated {out_path} | scanDay={data.get('scanDay')} | "
        f"stepsSource={data.get('stepsSource')} | at={data.get('at')}"
    )
    return data


if __name__ == "__main__":
    try:
        refresh_snapshot()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
