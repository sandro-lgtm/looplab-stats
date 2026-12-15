#!/usr/bin/env python3
"""Loop-Lab-Stundenreporting: liest die öffentliche Kanalseite (@looplab.sounds/about), hängt eine Zeile an verlauf.csv,
baut data.json und pusht nach GitHub Pages. Läuft stündlich per launchd (com.sandro.looplab.stats)."""
import csv, datetime as dt, json, re, subprocess, sys, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo
B = Path(__file__).resolve().parent
BERLIN = ZoneInfo("Europe/Berlin")

def zahl(t):  # "1.017.272 Aufrufe" -> 1017272 ; "1,07 Tsd. Abonnenten" -> 1070
    m = re.match(r'([\d.,]+)\s*(Mio\.|Tsd\.)?', t.replace('\xa0', ' ').replace('\\u00a0', ' '))
    if not m: return None
    n = float(m.group(1).replace('.', '').replace(',', '.'))
    return int(round(n * {'Mio.': 1e6, 'Tsd.': 1e3}.get(m.group(2), 1)))

def holen():
    req = urllib.request.Request("https://www.youtube.com/@looplab.sounds/about",
        headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "de-DE", "Cookie": "CONSENT=YES+1; SOCS=CAI"})
    s = urllib.request.urlopen(req, timeout=30).read().decode('utf8', 'ignore')
    g = lambda k: (re.search(rf'"{k}":"([^"]*)"', s) or [None, ""])[1]
    v, a, n = zahl(g("viewCountText")), zahl(g("subscriberCountText")), zahl(g("videoCountText"))
    if v is None or a is None: raise RuntimeError("Kanalseite ohne Zahlen – Parser prüfen")
    return v, a, n

def bauen():
    zeilen = list(csv.DictReader(open(B / "verlauf.csv"), delimiter=";"))
    seed = json.load(open(B / "seed.json"))
    json.dump({"aktualisiert": zeilen[-1]["zeit"], "messungen": zeilen, "seed": seed},
              open(B / "data.json", "w"), ensure_ascii=False, separators=(",", ":"))

def main():
    jetzt = dt.datetime.now(BERLIN).strftime("%Y-%m-%dT%H:%M")
    v, a, n = holen()
    neu = not (B / "verlauf.csv").exists()
    with open(B / "verlauf.csv", "a", newline="") as f:
        w = csv.writer(f, delimiter=";")
        if neu: w.writerow(["zeit", "aufrufe", "abos", "videos"])
        w.writerow([jetzt, v, a, n])
    bauen()
    if "--ohne-push" in sys.argv: return print("ok", jetzt, v, a, n)
    subprocess.run(["git", "add", "verlauf.csv", "data.json"], cwd=B, check=True)
    subprocess.run(["git", "commit", "-qm", f"Stand {jetzt}"], cwd=B, check=True)
    subprocess.run(["git", "push", "-q"], cwd=B, check=True)
    print("ok", jetzt, v, a, n)

if __name__ == "__main__":
    assert zahl("1.017.272 Aufrufe") == 1017272 and zahl("1,07 Tsd. Abonnenten") == 1070 and zahl("1070 Abonnenten") == 1070
    main()
