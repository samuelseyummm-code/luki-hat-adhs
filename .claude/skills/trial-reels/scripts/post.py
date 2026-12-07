"""Post one video to Instagram as a Trial Reel from the Android phone connect.py set up.

    python3 post.py <video.mp4> --caption "text"        (or --caption-file caption.txt)
    options: --cover-ms 1500   take the cover from this moment of the video (default: Instagram's own)
             --check           stop on the share sheet with everything set, post nothing

Settings it sets on every post (the optimal trial settings):
  Trial on · "Share to everyone automatically" off (the trial only goes to non-followers until you decide)
  Your story off · Facebook off for this reel · More options: upload at highest quality on, translation switches
  on that page on, every other switch off.
It reads every switch back and posts only when all of them are right. It prints a CHECK report, then one of
POSTED, CHECK_OK (with --check), UNSURE, or a line starting "FAILED at <step>" (followed by a dump of what is on
screen; screenshots in ~/.trial-reels/evidence/).
Labels are matched in English and Spanish; another phone language needs the agent to read the screen (show()).
"""
import argparse, hashlib, json, os, pathlib, re, struct, subprocess, sys, time, xml.etree.ElementTree as ET

HOME = pathlib.Path(os.environ.get("TRIAL_REELS_HOME", pathlib.Path.home() / ".trial-reels"))
PY = HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
try:
    import uiautomator2 as u2
except ImportError:  # re-run inside the environment connect.py made
    if PY.exists() and pathlib.Path(sys.prefix).resolve() != (HOME / "venv").resolve():  # venv python is a symlink
        sys.exit(subprocess.run([str(PY), __file__, *sys.argv[1:]]).returncode)  # not execv: Windows detaches it
    sys.exit("FAILED at setup - run connect.py first")

STATE = json.loads((HOME / "device.json").read_text()) if (HOME / "device.json").exists() else {}
ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--caption", default="")
ap.add_argument("--caption-file")
ap.add_argument("--cover-ms", type=int)
ap.add_argument("--check", action="store_true", help="set everything, stop before Share")
ap.add_argument("--serial", default=STATE.get("serial"))
A = ap.parse_args()
if not A.serial:
    sys.exit("FAILED at setup - no phone saved: run connect.py")
ADB = STATE.get("adb") or "adb"
os.environ["ADBUTILS_ADB_PATH"] = ADB  # one adb server for both, or they keep killing each other
VIDEO = pathlib.Path(A.video).expanduser().resolve()
CAP = pathlib.Path(A.caption_file).read_text().strip() if A.caption_file else A.caption
OUT = HOME / "evidence"
OUT.mkdir(parents=True, exist_ok=True)
I = "com.instagram.android:id/"
PKG = "com.instagram.android"
OK = "(?i)aceptar|ok"
# label: (Spanish, English)
L = {"auto": ("Comparte reels con todos automáticamente", "Share to everyone automatically"),
     "story": ("Tu historia", "Your story"), "trial": ("Prueba", "Trial"), "more": ("Más opciones", "More options"),
     "gotit": ("De acuerdo", "Got it"), "close": ("Cerrar", "Close"), "done": ("Listo", "Done"),
     "nonfol": ("Al principio, solo", "only be shown to non-followers"), "onemore": ("reel de prueba m", "more trial reel"),
     "also": ("También compartir en…", "Also share on…"), "nofb": ("No compartir este reel", "Don't share this reel"),
     "trials": ("Reels de prueba", "Trial reels"), "create": ("Crear reel de prueba", "Create trial reel"),
     "drafts": ("Borradores y reels de prueba", "Drafts and trial reels")}
rx = lambda k: "|".join(re.escape(s) for s in L[k])
rxc = lambda k: "(?i).*(" + rx(k) + ").*"

online = lambda: subprocess.run([ADB, "-s", A.serial, "get-state"], capture_output=True, text=True).stdout.strip() == "device"
if not online():  # reconnect first: the phone's IP or port may have moved since connect.py ran
    try:
        subprocess.run([ADB, "connect", A.serial], capture_output=True, timeout=15)
    except subprocess.TimeoutExpired:
        pass
    if not online():
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("connect.py"))], capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or ["FAILED: connect.py printed nothing"])[-1]
        if not last.startswith("READY"):
            sys.exit(f"FAILED at connect - the phone isn't reachable ({last})")
        A.serial = last.split()[-1]
d = u2.connect(A.serial)


def sh(*a):
    return subprocess.run([ADB, "-s", A.serial, "shell", *a], capture_output=True, text=True).stdout


def snap(label):
    p = OUT / f"{time.strftime('%Y%m%d-%H%M%S')}-{label}"
    p.with_suffix(".xml").write_text(d.dump_hierarchy())
    d.screenshot(str(p.with_suffix(".png")))
    return p.with_suffix(".png")


def show():
    """What is on screen: read this when a step fails."""
    for n in ET.fromstring(d.dump_hierarchy()).iter("node"):
        a = n.attrib
        if a.get("text") or a.get("content-desc"):
            print({"text": a.get("text"), "desc": a.get("content-desc"), "id": a.get("resource-id", "").split("/")[-1],
                   "bounds": a.get("bounds"), "checked": a.get("checked")})


def center(bounds):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", bounds))
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap(timeout=10, **sel):
    end = time.time() + timeout
    while time.time() < end:
        try:
            o = d(**sel)
            if o.exists(timeout=2):
                o.click()
                return True
            if d(textMatches=".*(Vuelve a intentarlo|[Tt]ry again).*").exists and d(textMatches=OK).exists:
                d(textMatches=OK).click()  # Instagram's "try again later" notice covers the screen
                time.sleep(1.5)
        except Exception:
            time.sleep(1)
    raise TimeoutError(f"not found: {sel}")


def wait(timeout=20, **sel):
    if not d(**sel).wait(timeout=timeout):
        raise TimeoutError(f"never appeared: {sel}")


def toggle_for(label):
    """The switch on the settings row titled `label`: the checkable node level with it that shares its deepest parent."""
    root = ET.fromstring(d.dump_hierarchy())
    box = lambda n: tuple(map(int, re.findall(r"\d+", n.get("bounds"))))
    hits = [n for n in root.iter("node") if n.get("text") == label and n.get("package") == PKG
            and n.get("resource-id", "").endswith(("id/title", "id/toggle_title"))] or \
           [n for n in root.iter("node") if n.get("text") == label and n.get("package") == PKG]
    assert len(hits) == 1, (label, len(hits))
    x0, y0, x1, y1 = box(hits[0])
    cy = (y0 + y1) // 2
    ts = [t for t in root.iter("node") if t.get("checkable") == "true" and t.get("package") == PKG and box(t)[1] <= cy <= box(t)[3]]
    ts = [t for t in ts if t.get("resource-id", "").endswith(":id/toggle")] or ts
    if not ts:
        raise LookupError("no switch for " + label)
    parents = {c: p for p in root.iter() for c in p}

    def chain(n):
        out = []
        while n in parents:
            n = parents[n]
            out.append(n)
        return out
    lab = chain(hits[0])
    return min(ts, key=lambda t: next((i for i, a in enumerate(lab) if a in chain(t)), 99))


def on(label):
    return toggle_for(label).get("checked") == "true"


def set_toggle(label, value, guard=False):
    """guard: the main share sheet, where the Share bar covers the bottom: never tap down there."""
    t = toggle_for(label)
    if (t.get("checked") == "true") != value:
        x, y = center(t.get("bounds"))
        if guard:
            assert H * 0.11 < y < H * 0.82, f"{label} switch at y {y}: off the safe part of the sheet"
        d.click(x, y)
        time.sleep(1.5)
    assert on(label) == value, f"{label} is not {value}"


def text_of(k):
    """The label as this phone shows it (English or Spanish)."""
    o = d(textMatches=rx(k))
    return o.get_text() if o.exists(timeout=1) else None


H = None  # screen height, set at start


def scroll_to(**sel):
    for _ in range(8):
        if d(**sel).exists(timeout=1):
            break
        d.swipe(0.5, 0.75, 0.5, 0.42, 0.3)
    wait(timeout=2, **sel)
    # the Share bar covers the bottom of the sheet: a tap meant for a switch under it can post early
    for _ in range(4):
        b = d(**sel).info["bounds"]
        if b["bottom"] > H * 0.82:
            d.swipe(0.5, 0.62, 0.5, 0.46, 0.4)
        elif b["top"] < H * 0.12:
            d.swipe(0.5, 0.46, 0.5, 0.62, 0.4)
        else:
            break
        time.sleep(1)


def wake():
    d.screen_on()
    if "isKeyguardShowing=true" in sh("dumpsys", "window"):
        d.swipe(0.5, 0.85, 0.5, 0.25, 0.2)
        time.sleep(1.5)
        if "isKeyguardShowing=true" in sh("dumpsys", "window"):
            raise RuntimeError("the phone is locked with a PIN: unlock it (or turn on Developer options → Stay awake and keep it charging)")


def mp4_seconds(path):
    """Duration from the mp4's mvhd box (no ffprobe needed)."""
    with open(path, "rb") as f:
        data = f.read()
    i = data.find(b"mvhd")
    if i < 0:
        return None
    v = data[i + 4]
    if v == 1:
        scale, dur = struct.unpack(">IQ", data[i + 24:i + 36])
    else:
        scale, dur = struct.unpack(">II", data[i + 16:i + 24])
    return dur / scale if scale else None


def keyboard_down():
    for _ in range(3):
        if "mInputShown=true" not in sh("dumpsys", "input_method"):
            return
        d.press("back")
        time.sleep(1)


step = "start"
report = {"video": str(VIDEO)}
try:
    step = "wake"
    H = d.window_size()[1]
    wake()

    step = "push"
    name = re.sub(r"[^A-Za-z0-9._-]", "_", VIDEO.name)
    dest = f"/sdcard/Movies/TrialReels/{name}"
    sh("rm", "-rf", "/sdcard/Movies/TrialReels")
    subprocess.run([ADB, "-s", A.serial, "push", str(VIDEO), dest], check=True, capture_output=True)
    remote = sh("sha256sum", dest).split()
    if not remote or remote[0] != hashlib.sha256(VIDEO.read_bytes()).hexdigest():
        raise RuntimeError("the copy on the phone doesn't match the video (sha256)")
    sh("am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE", "-d", "file://" + dest)

    step = "new reel"
    d.app_start(PKG, stop=True)
    time.sleep(3)
    row = ""
    for _ in range(15):
        row = sh("content", "query", "--uri", "content://media/external/video/media", "--projection", "_id",
                 "--where", f"_data\\ like\\ \\'%/TrialReels/{name}\\'")
        if "_id=" in row:
            break
        time.sleep(1)
    if "_id=" not in row:
        raise RuntimeError("the phone's gallery never listed the video")
    uri = "content://media/external/video/media/" + row.split("_id=")[1].split()[0]
    wake()  # the phone can lock again during the push
    sh("am", "start", "-a", "android.intent.action.SEND", "-t", "video/mp4", "--eu", "android.intent.extra.STREAM", uri,
       "--grant-read-uri-permission", "-n", f"{PKG}/com.instagram.share.handleractivity.ShareHandlerActivity")
    if d(textMatches=OK).exists(timeout=6):
        d(textMatches=OK).click()  # "videos now post as reels"
    tap(timeout=25, resourceId=I + "clips_right_action_button")  # Next, out of the editor

    step = "share sheet"
    wait(timeout=120, resourceId=I + "caption_input_text_view")  # can sit on "Processing…" for a while
    for _ in range(3):
        d.swipe(0.5, 0.3, 0.5, 0.8, 0.2)

    if A.cover_ms is not None:
        step = "cover"
        lab = d(resourceId=I + "clip_thumbnail_text")
        if not lab.exists(timeout=5):
            lab = d(textMatches="Edit cover|Editar portada")
        for _ in range(5):
            lab.click()
            if d(resourceId=I + "seekbar").exists(timeout=4):
                break
        dur = mp4_seconds(VIDEO)
        if not dur:
            raise RuntimeError("can't read the video's length to place the cover: post without --cover-ms")
        s = d(resourceId=I + "seekbar")
        for _ in range(6):
            b = s.info["bounds"]
            y = (b["top"] + b["bottom"]) // 2
            cur = float(s.info["text"] or 0)
            if abs(cur - A.cover_ms) <= 150:
                break
            travel = (b["right"] - b["left"]) - 144
            x = lambda ms: b["left"] + 72 + int(ms / (dur * 1000) * travel)
            d.swipe(x(cur), y, x(A.cover_ms), y, 0.6)
            time.sleep(2)
        else:
            raise RuntimeError(f"the cover slider stopped at {s.info['text']} ms, not {A.cover_ms}")
        tap(descriptionMatches=rx("done"))

    step = "caption"
    capf = lambda: d(resourceId=I + "caption_input_text_view")
    if CAP:
        capf().wait(timeout=10)
        capf().set_text(CAP)
        time.sleep(1)
        if d(textMatches=OK).exists(timeout=4):
            d(textMatches=OK).click()
    keyboard_down()  # a swipe that starts on the keyboard types into the caption
    for _ in range(3):
        d.swipe(0.5, 0.3, 0.5, 0.8, 0.2)

    step = "trial"
    scroll_to(textMatches=rx("story") + "|" + rx("also"))
    sub = not d(textMatches=rx("story")).exists(timeout=1)  # newer app: Story and Facebook sit on an "Also share on…" page
    def trialrow():
        """The Trial switch row: the label itself was the checkable node; since 2026-11 it's a child of a checkable
        row with the same bounds (seen 23 Nov), so take the checkable node that covers the label."""
        label = d(descriptionMatches=rx("trial"))
        if label.info.get("checkable"):
            return label
        lb = label.info["bounds"]
        for row in d(checkable=True, packageName=PKG):
            rb = row.info["bounds"]
            if rb["top"] <= lb["top"] and rb["bottom"] >= lb["bottom"] and rb["left"] <= lb["left"] + 5:
                return row
        raise RuntimeError("no Trial switch on screen")
    try:
        scroll_to(descriptionMatches=rx("trial"))
    except TimeoutError:
        # seen 2026-11-23: on an account that had posted its trials for the day the share sheet had no Trial row at
        # all (Audience, Facebook, Your story, More options only)
        raise RuntimeError("no Trial switch on the share screen: the account has most likely used today's trial "
                           "reels (Instagram hides the switch until the limit resets), or Trial Reels aren't on for "
                           "this account. Nothing was posted; try again tomorrow")
    if not trialrow().info["checked"]:
        b = trialrow().info["bounds"]
        d.click(b["right"] - 116, (b["top"] + b["bottom"]) // 2)  # the switch at the row's right end
        time.sleep(2)
        if d(textMatches=rx("close")).exists(timeout=4):
            d(textMatches=rx("close")).click()
        if d(textMatches=rxc("onemore")).exists(timeout=2):  # "you can share one more trial reel today"
            max(d(textMatches=OK), key=lambda e: e.info["bounds"]["top"]).click()
            time.sleep(1)
    alert = d(resourceId=I + "igds_alert_dialog_primary_button")  # "trial reels are also shared on Facebook…" (any language)
    if alert.exists(timeout=3) and not d(textMatches=rx("nofb")).exists:
        alert.click()
        time.sleep(1)
    scroll_to(textMatches=rxc("nonfol"))
    d(textMatches=rxc("nonfol")).click(offset=(0.15, 0.93))  # the "trial settings" link ends that line
    wait(textMatches=rx("auto"))
    auto = text_of("auto")
    if on(auto):
        set_toggle(auto, False)
    report["share_to_everyone_automatically"] = on(auto)
    tap(textMatches=rx("gotit"))
    time.sleep(1)
    report["trial"] = trialrow().info["checked"]

    step = "story and facebook"
    if sub:
        scroll_to(textMatches=rx("also"))
        d(textMatches=rx("also")).click()
        wait(timeout=8, textMatches=rx("story"))
    else:
        scroll_to(textMatches=rx("story"))
    story = text_of("story")
    if on(story):
        set_toggle(story, False, guard=not sub)
    report["your_story"] = on(story)
    report["facebook"] = None  # None only when there is no Facebook row at all (no page linked)
    try:
        scroll_to(textContains="Facebook")  # also lifts the row clear of the Share bar
        fbrow = True
    except TimeoutError:
        fbrow = False
    if fbrow:
        report["facebook"] = "unknown"
        try:
            fbl = d(textContains="Facebook").get_text()
            if on(fbl):
                x, y = center(toggle_for(fbl).get("bounds"))
                assert sub or H * 0.11 < y < H * 0.82, f"Facebook switch at y {y}: off the safe part of the sheet"
                d.click(x, y)
                if d(textMatches=rx("nofb")).exists(timeout=4):  # off for this reel, never "stop sharing all reels"
                    d(textMatches=rx("nofb")).click()
                time.sleep(1.5)
                if d(textMatches=rx("nofb")).exists(timeout=1):
                    raise AssertionError("the Facebook dialog is still open")
            report["facebook"] = on(fbl)
        except (LookupError, AssertionError) as e:
            print("· Facebook switch:", e)  # stays "unknown": the check below refuses to post
    if sub:
        d.press("back")
        wait(timeout=10, resourceId=I + "share_button")

    step = "more options"
    scroll_to(textMatches=rx("more"))
    tap(textMatches=rx("more"))
    time.sleep(1.5)
    adv = {}
    for _ in range(4):
        seen = set()
        for n in ET.fromstring(d.dump_hierarchy()).iter("node"):
            lab = n.get("text", "")
            if not lab or n.get("package") != PKG:
                continue
            try:
                t = toggle_for(lab)
            except (LookupError, AssertionError):
                continue
            if t.get("bounds") in seen:  # a row's subtitle maps to its title's switch
                continue
            seen.add(t.get("bounds"))
            if lab in adv:
                continue
            if t.get("enabled") == "false":
                adv[lab] = "unavailable"
                continue
            want = bool(re.search(r"(?i)calidad|tradu|quality|translat", lab))
            if (t.get("checked") == "true") != want:
                set_toggle(lab, want)
            adv[lab] = on(lab)
        before = d.dump_hierarchy()
        d.swipe(0.5, 0.75, 0.5, 0.42, 0.3)
        if d.dump_hierarchy() == before:
            break
    report["more_options"] = adv
    report["highest_quality"] = next((v for k, v in adv.items() if re.search(r"(?i)calidad|quality", k)), None)
    if not d(resourceId=I + "share_button").exists(timeout=1):
        d.press("back")
    wait(resourceId=I + "share_button")

    step = "check"
    for _ in range(6):
        if capf().exists(timeout=1):
            break
        d.swipe(0.5, 0.25, 0.5, 0.67, 0.3)
    report["caption_on_phone"] = capf().get_text() if capf().exists(timeout=2) else None
    report["screenshot"] = str(snap("check"))
    want = {"trial": True, "share_to_everyone_automatically": False, "your_story": False}
    bad = [k for k, v in want.items() if report.get(k) != v] + (["facebook"] if report["facebook"] not in (None, False) else [])
    if CAP and (report["caption_on_phone"] or "").strip() != CAP.strip():
        bad.append("caption")
    print("CHECK", json.dumps(report, ensure_ascii=False, indent=1))
    if bad:
        raise RuntimeError("not posting, wrong on the phone: " + ", ".join(bad))
    if A.check:
        print("CHECK_OK: everything is set, the reel is waiting on the share screen (nothing posted)")
        sys.exit(0)

    step = "share"
    tap(resourceId=I + "share_button")
    if d(resourceId=I + "clips_original_audio_nux_sheet_share_button").exists(timeout=5):
        tap(resourceId=I + "clips_original_audio_nux_sheet_share_button")
    step = "confirm"
    if not d(textMatches=rx("trials")).wait(timeout=60):
        if d(textMatches=OK).exists(timeout=2):
            d(textMatches=OK).click()
        tap(timeout=20, resourceId=I + "profile_tab")
        if not d(description="Reels", resourceId=I + "profile_tab_icon_view").exists(timeout=8):
            d.swipe(0.5, 0.7, 0.5, 0.37, 0.4)
        tap(description="Reels", resourceId=I + "profile_tab_icon_view")
        if d(textMatches=rxc("drafts")).exists(timeout=20):
            tap(textMatches=rxc("drafts"))
            if d(textMatches=rx("trials")).exists(timeout=4) and not d(textMatches=rx("create")).exists:
                tap(textMatches=rx("trials"))
    if d(textMatches=rx("create")).exists(timeout=10) or d(textMatches=rx("trials")).exists(timeout=2):
        print("POSTED", VIDEO.name, "as a trial reel - newest in Profile → Reels → Trial reels:", snap("posted"))
    else:
        print("UNSURE: shared, but the trial list didn't open; check Profile → Reels → Trial reels before posting again:",
              snap("unsure"))
        sys.exit(1)
except SystemExit:
    raise
except Exception as e:
    print("FAILED at", step, "-", repr(e), "- screenshot:", snap(f"fail-{step.replace(' ', '-')}"))
    show()
    sys.exit(1)
