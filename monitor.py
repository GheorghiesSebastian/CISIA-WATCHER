import os, json, time, requests
from bs4 import BeautifulSoup

URL = "https://testcisia.it/calendario.php?tolc=cents&lingua=inglese"
TOPIC = os.environ["NTFY_TOPIC"]
STATE = "state.json"
MANUAL = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
INTERVAL = 30       # seconds between checks
RUN_SECONDS = 570   # how long one run keeps checking
FAIL_LIMIT = 5      # consecutive failures before an error alert


def push(title, msg, prio="default"):
    try:
        requests.post(f"https://ntfy.sh/{TOPIC}", data=msg.encode("utf-8"),
                      headers={"Title": title, "Priority": prio, "Click": URL}, timeout=15)
    except Exception as e:
        print("ntfy failed:", e)


def fetch_january():
    r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    rows, table_rows = {}, 0
    for tr in BeautifulSoup(r.text, "html.parser").select("table tr"):
        td = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
        if len(td) >= 8:  # mode, uni, region, city, deadline, seats, status, date
            table_rows += 1
            if td[7].split("/")[1:2] == ["01"]:
                rows[f"{td[0]} | {td[1]} | {td[7]}"] = f"deadline {td[4]} | seats {td[5]} | {td[6]}"
    if table_rows == 0:
        raise RuntimeError("table not found (page layout changed or blocked)")
    return rows


def load():
    try:
        s = json.load(open(STATE))
        if "rows" in s and "down" in s:
            return s
    except Exception:
        pass
    return {"rows": None, "down": False}


def diff(old, new):
    out = []
    for k, v in new.items():
        if k not in old:
            out.append(f"NEW: {k} -> {v}")
        elif old[k] != v:
            out.append(f"CHANGED: {k}\n  {old[k]} -> {v}")
    out += [f"REMOVED: {k}" for k in old if k not in new]
    return out


state = load()
fails = 0
end = time.time() + RUN_SECONDS
while True:
    try:
        new = fetch_january()
        fails = 0
        if state["down"]:
            push("CEnT-S monitor: site reachable again", "The page loads normally again.")
            state["down"] = False
        if state["rows"] is not None:
            changes = diff(state["rows"], new)
            if changes:
                push("CEnT-S January changed!", "\n".join(changes), "urgent")
        state["rows"] = new
        print(time.strftime("%H:%M:%S"), "ok,", len(new), "January rows")
        if MANUAL:
            lines = [f"{k} | {v}" for k, v in new.items()]
            push("CEnT-S monitor test", f"{len(lines)} January test date(s)\n" + "\n".join(lines))
    except Exception as e:
        fails += 1
        print("check failed:", e)
        if MANUAL:
            push("CEnT-S monitor: check failed", str(e), "high")
        elif fails >= FAIL_LIMIT and not state["down"]:
            push("CEnT-S monitor: cannot read the site",
                 f"{fails} failed checks in a row. Last error: {e}", "high")
            state["down"] = True
    if MANUAL or time.time() >= end:
        break
    time.sleep(INTERVAL)

json.dump(state, open(STATE, "w"), indent=1, ensure_ascii=False)
