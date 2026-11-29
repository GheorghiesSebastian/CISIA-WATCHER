import os, requests
from bs4 import BeautifulSoup

URL = "https://testcisia.it/calendario.php?tolc=cents&lingua=inglese"
TOPIC = os.environ["NTFY_TOPIC"]

r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
r.raise_for_status()
soup = BeautifulSoup(r.text, "html.parser")

jan = []
for tr in soup.select("table tr"):
    td = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
    # columns: mode, uni, region, city, deadline, seats, status, test date
    if len(td) >= 8 and td[7].split("/")[1:2] == ["01"]:
        jan.append(td)

with_seats = [t for t in jan if "ESAURITI" not in t[6].upper()]
lines = [f"{t[7]} | {t[0]} | {t[1]} | {t[6]}" for t in jan]

print(f"January test dates: {len(jan)}, with seats: {len(with_seats)}")
print("\n".join(lines))

manual = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
if manual or with_seats:
    msg = f"{len(jan)} January test date(s), {len(with_seats)} with seats\n" + "\n".join(lines)
    requests.post(f"https://ntfy.sh/{TOPIC}", data=msg.encode(),
                  headers={"Title": "CEnT-S January", "Priority": "urgent" if with_seats else "default"},
                  timeout=15)
