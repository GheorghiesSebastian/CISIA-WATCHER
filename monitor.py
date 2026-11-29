import sys, json, os, requests
from bs4 import BeautifulSoup

URL = "https://testcisia.it/calendario.php?tolc=cents&lingua=inglese"
TOPIC = os.environ["NTFY_TOPIC"]
STATE = "state.json"

def notify(title, msg):
    requests.post(f"https://ntfy.sh/{TOPIC}", data=msg.encode("utf-8"),
                  headers={"Title": title, "Priority": "urgent", "Click": URL}, timeout=15)

def get_rows(html):
    rows = {}
    for tr in BeautifulSoup(html, "html.parser").select("table tr"):
        td = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
        if len(td) >= 8:  # mode, uni, region, city, deadline, seats, status, date
            rows[f"{td[0]} | {td[1]} | {td[7]}"] = f"{td[4]} | {td[5]} | {td[6]}"
    return rows

if "--test" in sys.argv:
    notify("CEnT-S monitor test", "Notifications work.")
    sys.exit()

if "--file" in sys.argv:  # local test page
    html = open(sys.argv[sys.argv.index("--file") + 1], encoding="utf-8").read()
else:
    r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    html = r.text

new = get_rows(html)
if not new:
    raise SystemExit("No table rows found - page layout may have changed")

old = json.load(open(STATE)) if os.path.exists(STATE) else None
if old is not None and old != new:
    lines = []
    for k, v in new.items():
        if k not in old: lines.append(f"NEW: {k} -> {v}")
        elif old[k] != v: lines.append(f"CHANGED: {k}\n  {old[k]} -> {v}")
    lines += [f"REMOVED: {k}" for k in old if k not in new]
    notify("CEnT-S calendar changed!", "\n".join(lines))
json.dump(new, open(STATE, "w"), indent=1, ensure_ascii=False)
