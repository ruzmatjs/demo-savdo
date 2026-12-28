"""Binance ochiq API'sidan 4 soatlik narxlarni yuklaydi (hisob va API kalit kerak emas)."""
import csv, json, time, urllib.request

URL = "https://data-api.binance.vision/api/v3/klines?symbol={}&interval=4h&limit=1000&startTime={}"

def fetch(symbol, start=0):
    rows = []
    while True:
        with urllib.request.urlopen(URL.format(symbol, start), timeout=30) as r:
            part = json.load(r)
        if not part:
            break
        rows += part
        start = part[-1][0] + 1
        if len(part) < 1000:
            break
        time.sleep(0.1)
    now = time.time() * 1000
    return [r for r in rows if r[6] < now]  # faqat yopilgan shamlar

if __name__ == "__main__":
    for s in ("BTCUSDT", "ETHUSDT"):
        rows = fetch(s)
        with open(f"data/{s}_4h.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time", "open", "high", "low", "close", "volume"])
            w.writerows(r[:6] for r in rows)
        print(s, len(rows))
