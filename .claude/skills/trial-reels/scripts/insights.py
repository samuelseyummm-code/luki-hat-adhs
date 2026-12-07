"""Read every reel's numbers, trial reels included, from the Edits app on the Android phone connect.py set up.

    python3 insights.py                 every reel in Edits → Insights → Reels (set to All)
    python3 insights.py --out reels.csv also write them to a CSV

Read-only: it opens Instagram's Edits app, taps Insights and scrolls the Reels list. Instagram's public grid leaves
trial reels out; Edits lists them with a Trial mark. One JSON line per reel, newest first:
{"code", "url", "posted_at", "trial", "views", "likes", "comments"}. From 1K up Edits rounds (1.9K), so views move
in steps of 100. Last line: DONE <count>, or a line starting "FAILED".
"""
import argparse, csv, datetime as dt, json, os, pathlib, re, subprocess, sys, time
import xml.etree.ElementTree as ET

HOME = pathlib.Path(os.environ.get("TRIAL_REELS_HOME", pathlib.Path.home() / ".trial-reels"))
PY = HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
try:
    import uiautomator2 as u2
except ImportError:  # re-run inside the environment connect.py made
    if PY.exists() and pathlib.Path(sys.prefix).resolve() != (HOME / "venv").resolve():
        sys.exit(subprocess.run([str(PY), __file__, *sys.argv[1:]]).returncode)
    sys.exit("FAILED at setup - run connect.py first")

APP = "com.instagram.basel"  # Edits
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
COUNTS = {"Likes": "likes", "Comments": "comments", "Reposts": "reposts", "Shares": "shares"}


def shortcode(pk):
    """The reel's code in instagram.com/reel/<code>/ is its media id written in base 64."""
    code = ""
    while pk:
        pk, digit = divmod(pk, 64)
        code = ALPHABET[digit] + code
    return code


def number(text):
    """'115' → 115, '1.9K' → 1900, '1.2M' → 1200000; None when the text is not a count."""
    m = re.fullmatch(r"([\d.,]+)([KM]?)", text)
    return round(float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6}[m.group(2)]) if m else None


def rows(xml):
    """The reel rows in one screen dump: {media id: row}; 'h' is how much of the row the screen showed."""
    found = {}
    for item in ET.fromstring(xml).iter("node"):
        m = re.fullmatch(r"insights_reel_item_(\d+)", item.get("resource-id", ""))
        if not m:
            continue
        pk, row, label = int(m.group(1)), {"trial": False}, None
        for node in item.iter("node"):
            text, desc = node.get("text", "").strip(), node.get("content-desc", "")
            if desc == "Trial":
                row["trial"] = True
            if desc in COUNTS:
                label = COUNTS[desc]  # the count comes right after its icon
            elif text and number(text) is not None:
                row[label or "views"] = number(text)
                label = None
        box = [int(n) for n in re.findall(r"\d+", item.get("bounds", ""))] or [0, 0, 0, 0]
        if "views" in row:
            code = shortcode(pk)
            posted = dt.datetime.fromtimestamp(((pk >> 23) + 1314220021721) // 1000)  # the id carries its upload time
            found[pk] = {"code": code, "url": f"https://www.instagram.com/reel/{code}/",
                         "posted_at": posted.isoformat(timespec="minutes"), "trial": row["trial"],
                         "views": row["views"], "likes": row.get("likes", 0), "comments": row.get("comments", 0),
                         "h": box[3] - box[1]}
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    state = json.loads((HOME / "device.json").read_text()) if (HOME / "device.json").exists() else {}
    ap.add_argument("--serial", default=state.get("serial"))
    a = ap.parse_args()
    if not a.serial:
        sys.exit("FAILED at setup - no phone saved: run connect.py")
    adb = state.get("adb") or "adb"
    os.environ["ADBUTILS_ADB_PATH"] = adb
    online = lambda: subprocess.run([adb, "-s", a.serial, "get-state"], capture_output=True, text=True).stdout.strip() == "device"
    if not online():
        subprocess.run([adb, "connect", a.serial], capture_output=True, timeout=15)
        if not online():
            r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("connect.py"))], capture_output=True, text=True)
            last = (r.stdout.strip().splitlines() or ["connect.py printed nothing"])[-1]
            if not last.startswith("READY"):
                sys.exit(f"FAILED at connect - the phone isn't reachable ({last})")
            a.serial = last.split()[-1]
    d = u2.connect(a.serial)
    if APP not in d.app_list():
        sys.exit("FAILED at setup - the Edits app isn't installed: install Edits (by Instagram) and log in")
    d.screen_on()
    if "isKeyguardShowing=true" in d.shell("dumpsys window").output:
        sys.exit("FAILED at unlock - the phone is locked: unlock it and run again")
    found, quiet = {}, 0
    try:
        d.app_start(APP, stop=True)
        if not d(description="Insights").click_exists(timeout=30):
            sys.exit("FAILED at insights - no Insights tab in Edits (log in to the Instagram account first)")
        if not d(resourceIdMatches="insights_reel_item_.*").wait(timeout=30):
            sys.exit("FAILED at insights - Edits → Insights shows no reels list")
        span = d(resourceId="insights_reels_timeframe")
        if span.exists and span.get_text() != "All":
            sys.exit(f"FAILED at insights - the Reels list is set to '{span.get_text()}': tap it and pick All, then run again")
        w, h = d.window_size()
        while quiet < 4:  # four swipes with nothing new = the end of the list
            new = rows(d.dump_hierarchy())
            quiet = 0 if new.keys() - found.keys() else quiet + 1
            for pk, row in new.items():  # a row half off screen loses its counts: the fullest sight wins
                seen = found.get(pk, {"h": 0, "trial": False})
                found[pk] = (row if row["h"] >= seen["h"] else seen) | {"trial": row["trial"] or seen["trial"]}
            d.swipe(w // 2, int(h * 0.8), w // 2, int(h * 0.3), 0.25)
            time.sleep(0.7 if not quiet else 1.5)
    finally:
        d.press("home")
    out = [{k: v for k, v in r.items() if k != "h"} for r in sorted(found.values(), key=lambda r: r["posted_at"], reverse=True)]
    for r in out:
        print(json.dumps(r))
    if a.out and out:
        with open(a.out, "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(out[0]))
            wr.writeheader()
            wr.writerows(out)
    print(f"DONE {len(out)}")


if __name__ == "__main__":
    main()
