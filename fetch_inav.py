import json
import yfinance as yf
from datetime import datetime, timezone, timedelta

SYMBOLS = [
    "NIFTYBEES", "JUNIORBEES", "MIDCAPIETF", "HDFCSML250",
    "GROWWMOM50", "TATAGOLD", "LIQUIDCASE", "MON100"
]

def fetch_etf_data():
    results = []
    for sym in SYMBOLS:
        ticker_sym = f"{sym}.NS"
        try:
            t = yf.Ticker(ticker_sym)
            # লাইভ বাজারদর (LTP) নেওয়া
            fast = t.fast_info
            ltp = fast.get("lastPrice") or fast.get("previousClose") or 0
            # Yahoo Finance-এ ETF-এর navPrice (যদি না থাকে তবে previousClose)
            info = t.info or {}
            inav = info.get("navPrice") or info.get("previousClose") or ltp

            results.append({
                "symbol": sym,
                "ltp": round(float(ltp), 2),
                "inav": round(float(inav), 2)
            })
        except Exception as e:
            print(f"Error fetching {sym}: {e}")
            results.append({"symbol": sym, "ltp": 0, "inav": 0})

    ist = timezone(timedelta(hours=5, minutes=30))
    output = {
        "updated_at": datetime.now(ist).strftime("%d-%m-%Y %I:%M %p IST"),
        "data": results
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

if __name__ == "__main__":
    fetch_etf_data()
