import json
import os
from datetime import datetime, timedelta, timezone
import requests

ETFS = [
    "NIFTYBEES",
    "JUNIORBEES",
    "MIDCAPIETF",
    "HDFCSML250",
    "GROWWMOM50",
    "TATAGOLD",
    "LIQUIDCASE",
    "MON100",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/market-data/exchange-traded-funds-etf",
}

def send_telegram_alert(message):
    token = os.environ.get("TELEGRAM_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram credentials not set. Skipping alert.")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "HTML"}
    try:
        requests.post(url, data=payload, timeout=10)
    except Exception as e:
        print("Telegram Error:", e)

def parse_float(value):
    try:
        if value not in (None, "-", ""):
            return float(str(value).replace(",", ""))
    except ValueError:
        pass
    return None

def fetch_52w_low_yahoo(symbol):
    """Yahoo Finance API থেকে সরাসরি 52 Week Low নেয় (কোনো বাড়তি লাইব্রেরি লাগবে না)"""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}.NS?range=1y&interval=1d"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            meta = res.json().get("chart", {}).get("result", [{}])[0].get("meta", {})
            low = meta.get("fiftyTwoWeekLow")
            if low is not None:
                return round(float(low), 2)
    except Exception as e:
        print(f"Yahoo 52W Low Error for {symbol}:", e)
    return None

def fetch_nse_etfs():
    session = requests.Session()
    session.headers.update(HEADERS)
    try:
        session.get("https://www.nseindia.com", timeout=10)
        res = session.get("https://www.nseindia.com/api/etf", timeout=15)
        res.raise_for_status()
        raw_data = res.json().get("data", [])
    except Exception as e:
        print("NSE Fetch Error:", e)
        raw_data = []

    lookup = {row.get("symbol"): row for row in raw_data if row.get("symbol")}
    results = []
    alerts = []

    for sym in ETFS:
        row = lookup.get(sym, {})
        ltp_val = parse_float(row.get("ltP"))
        inav_val = parse_float(row.get("nav") or row.get("iNav"))

        # Yahoo Finance থেকে নিশ্চিতভাবে 52-Week Low সংগ্রহ করা
        low_52w = fetch_52w_low_yahoo(sym)

        diff_percent = None
        if ltp_val and inav_val and inav_val > 0:
            diff_percent = round(((ltp_val - inav_val) / inav_val) * 100, 2)
            # iNAV থেকে 1.5% বা তার বেশি নিচে নামলে Buy Signal
            if diff_percent <= -1.5:
                low_text = f"₹{low_52w}" if low_52w is not None else "N/A"
                alerts.append(
                    f"🚨 <b>BUY SIGNAL: {sym}</b>\n"
                    f"📉 ডিসকাউন্ট: <b>{diff_percent:.2f}%</b>\n"
                    f"💰 মার্কেট প্রাইস (LTP): ₹{ltp_val}\n"
                    f"📊 iNAV প্রাইস: ₹{inav_val}\n"
                    f"🔻 52-Week Low: {low_text}"
                )

        results.append({
            "symbol": sym,
            "ltp": ltp_val,
            "inav": inav_val,
            "low_52w": low_52w,
            "diff_percent": diff_percent,
        })

    if alerts:
        send_telegram_alert("\n\n".join(alerts))

    ist = timezone(timedelta(hours=5, minutes=30))
    now_str = datetime.now(ist).strftime("%d-%m-%Y %I:%M %p IST")

    output = {
        "updated_at": now_str,
        "etfs": results,
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Updated data.json at {now_str}")

if __name__ == "__main__":
    fetch_nse_etfs()
