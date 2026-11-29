"""Holt die täglichen Netto-Flows der US-Spot-Bitcoin-ETFs von SoSoValue
und schreibt sie nach etf.json (neuester Tag zuerst).

Läuft in der GitHub Action .github/workflows/etf.yml. Der API-Key kommt aus
dem Repository-Secret SOSO_API_KEY und landet nie im öffentlichen Code.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

URL = ("https://openapi.sosovalue.com/openapi/v1/etfs/summary-history"
       "?symbol=BTC&country_code=US&limit=30")


def rows_from(payload):
    """Akzeptiert die dokumentierte Hülle {code, message, data} und Varianten."""
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    if isinstance(data, dict):
        data = data.get("list", [])
    return data if isinstance(data, list) else []


def main():
    key = os.environ.get("SOSO_API_KEY", "").strip()
    if not key:
        sys.exit("SOSO_API_KEY fehlt (Repository-Secret anlegen).")
    req = urllib.request.Request(URL, headers={"x-soso-api-key": key,
                                               "User-Agent": "btc-ampel"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if isinstance(payload, dict) and payload.get("code") not in (0, "0", None):
        sys.exit(f"SoSoValue-Fehler: {payload.get('code')} {payload.get('message')}")

    days = []
    for row in rows_from(payload):
        flow = row.get("total_net_inflow")
        if flow is None:  # Tageswert noch nicht abgerechnet (T+1)
            continue
        days.append({"date": row["date"], "flow": round(float(flow))})
    days.sort(key=lambda d: d["date"], reverse=True)
    if not days:
        sys.exit("Keine ETF-Daten erhalten, etf.json bleibt unverändert.")

    out = {"source": "SoSoValue", "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "days": days}
    with open("etf.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{len(days)} Tage, neuester {days[0]['date']}: {days[0]['flow'] / 1e6:+.1f} Mio. $")


if __name__ == "__main__":
    main()
