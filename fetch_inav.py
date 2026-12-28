import requests
import json
from datetime import datetime, timezone, timedelta

SYMBOLS = [
    "NIFTYBEES", "JUNIORBEES", "MIDCAPIETF", "HDFCSML250",
    "GROWWMOM50", "TATAGOLD", "LIQUIDCASE", "MON100"
]

def get_nse_session():
    session = requests.Session()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/"
    }
    session.headers.update(headers)
    # কুকি পাওয়ার জন্য হোমপেজে একবার হিট
    session.get("https://www.nseindia.com", timeout=10)
    return session

def fetch_etf_data():
    session = get_nse_session()
    results = []
    for sym in SYMBOLS:
        try:
            url = f"https://www.nseindia.com/api/quote-equity?symbol={sym}"
            res = session.get(url, timeout=10)
            data = res.json()
            price_info = data.get("priceInfo", {})
            ltp = price_info.get("lastPrice", 0)
            # NSE-এর iNAV ফিল্ড সাধারণত 'iNavValue' নামে থাকে
            inav = price_info.get("iNavValue") or data.get("metadata", {}).get("iNavValue") or ltp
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
