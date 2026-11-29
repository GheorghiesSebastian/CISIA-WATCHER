import os, requests
from bs4 import BeautifulSoup

URL = "https://testcisia.it/calendario.php?tolc=cents&lingua=inglese"
TOPIC = os.environ["NTFY_TOPIC"]

r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
r.raise_for_status()
text = BeautifulSoup(r.text, "html.parser").get_text(" ")

count = text.count("07")
print(f"Found '07' {count} times")

# push only on manual runs, so the 5-minute schedule doesn't spam your phone
if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
    requests.post(f"https://ntfy.sh/{TOPIC}",
                  data=f"Found '07' {count} times".encode(),
                  headers={"Title": "07 count"}, timeout=15)
