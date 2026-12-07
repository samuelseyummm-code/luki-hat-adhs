"""Connect this computer to an Android phone over Wi-Fi and install everything the posting script needs.

First time (phone: Developer options → Wireless debugging → Pair device with pairing code):
    python3 connect.py --pair 192.168.1.3:38273 --code 111755
Every later time (reconnects to the saved phone):
    python3 connect.py

It downloads Google's adb if the computer has none, pairs, finds the phone's connection port, pins the connection
to port 5555, creates a Python environment with uiautomator2 and checks it can see the screen and Instagram.
Everything lives in ~/.trial-reels/ (TRIAL_REELS_HOME overrides). Last line: READY <model> <serial>, or one of
NEED_PAIR / NEED_CONNECT_PORT / FAILED with what to ask the user for.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, time, urllib.request, zipfile, pathlib

HOME = pathlib.Path(os.environ.get("TRIAL_REELS_HOME", pathlib.Path.home() / ".trial-reels"))
STATE = HOME / "device.json"
VENV = HOME / "venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
IP_RE = r"(\d{1,3}(?:\.\d{1,3}){3})"


def say(*a):
    print("·", *a, flush=True)


def stop(tag, msg):
    print(f"{tag}: {msg}", flush=True)
    sys.exit(1)


def adb_ok(path):
    """Wireless pairing ('adb pair') needs adb 31 or newer; older distro packages lack it."""
    try:
        out = subprocess.run([path, "version"], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    m = re.search(r"Version (\d+)\.", out)
    return bool(m and int(m.group(1)) >= 31)


def find_adb():
    """adb on PATH if it is new enough, else Google's platform-tools in ~/.trial-reels (downloaded once)."""
    if shutil.which("adb") and adb_ok(shutil.which("adb")):
        return shutil.which("adb")
    local = HOME / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
    if not local.exists():
        osname = {"Darwin": "darwin", "Linux": "linux", "Windows": "windows"}[platform.system()]
        url = f"https://dl.google.com/android/repository/platform-tools-latest-{osname}.zip"
        say("downloading Android platform-tools from", url)
        HOME.mkdir(parents=True, exist_ok=True)
        z = HOME / "platform-tools.zip"
        urllib.request.urlretrieve(url, z)
        with zipfile.ZipFile(z) as f:
            f.extractall(HOME)
        z.unlink()
        if os.name != "nt":
            local.chmod(0o755)  # zipfile drops the executable bit
    return str(local)


ADB = None


def adb(*a, timeout=30):
    try:
        r = subprocess.run([ADB, *a], capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return "timeout"


def online(serial):
    return adb("-s", serial, "get-state", timeout=10) == "device"


def connect(serial):
    adb("connect", serial, timeout=15)
    for _ in range(5):
        if online(serial):
            return True
        time.sleep(1)
    return False


def find_connect_port(ip=None, sn=None):
    """This phone's Wireless debugging connection address (not the pairing one), from mDNS. Only the phone with this
    IP or serial number (its mDNS name is adb-<serial>-…): other phones paired with this computer may be on the Wi-Fi."""
    mine = lambda name, addr: bool(sn and f"adb-{sn}-" in name) or bool(ip and addr == ip)
    for _ in range(5):
        for line in adb("mdns", "services").splitlines():
            m = re.search(IP_RE + r":(\d+)", line)
            if "_adb-tls-connect" in line and m and mine(line, m.group(1)):
                return f"{m.group(1)}:{m.group(2)}"
        time.sleep(2)
    if shutil.which("avahi-browse"):  # Linux: adb's own mDNS often sees nothing where avahi does
        try:
            out = subprocess.run(["avahi-browse", "-rpt", "_adb-tls-connect._tcp"], capture_output=True, text=True,
                                 timeout=20).stdout
        except subprocess.TimeoutExpired:
            out = ""
        for line in out.splitlines():
            p = line.split(";")
            if p[0] == "=" and len(p) > 8 and re.fullmatch(IP_RE, p[7]) and mine(p[3], p[7]):
                return f"{p[7]}:{p[8]}"
    return None


def pin_5555(serial):
    """Wireless debugging picks a new port every time it restarts; classic adb on 5555 stays put until a reboot."""
    ip = serial.split(":")[0]
    if serial.endswith(":5555"):
        return serial
    adb("-s", serial, "tcpip", "5555")
    time.sleep(3)
    if connect(f"{ip}:5555"):
        adb("disconnect", serial)
        return f"{ip}:5555"
    say("port 5555 refused; staying on", serial)
    return serial if connect(serial) else None


def ensure_venv():
    ok = lambda: PY.exists() and subprocess.run([str(PY), "-c", "import uiautomator2"], capture_output=True).returncode == 0
    if ok():
        return
    say("creating", VENV, "with uiautomator2")
    r = subprocess.run([sys.executable, "-m", "venv", str(VENV)], capture_output=True, text=True)
    if r.returncode:
        stop("FAILED", "python could not create a virtual environment (Debian/Ubuntu: install python3-venv). " + r.stderr[-300:])
    for args in (["--upgrade", "pip"], ["uiautomator2>=3.2,<4"]):
        r = subprocess.run([str(PY), "-m", "pip", "install", "-q", *args], capture_output=True, text=True)
        if r.returncode:
            stop("FAILED", "pip could not install " + args[-1] + " (is the computer online?) " + r.stderr[-300:])
    if not ok():
        stop("FAILED", "uiautomator2 did not install")


def main():
    global ADB
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", help="IP:PORT from the 'Pair device with pairing code' screen")
    ap.add_argument("--code", help="the six-digit pairing code on that screen")
    ap.add_argument("--connect", help="IP:PORT from the main Wireless debugging screen, if mDNS can't find it")
    ap.add_argument("--no-pin", action="store_true", help="stay on the Wireless debugging port")
    a = ap.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    ADB = find_adb()
    say("adb:", ADB, "|", adb("version").splitlines()[0])
    saved = json.loads(STATE.read_text()) if STATE.exists() else {}

    serial = None
    if a.pair:
        if not a.code:
            stop("NEED_PAIR", "--pair needs --code: the six digits under 'Wi-Fi pairing code' on the same screen")
        out = adb("pair", a.pair, a.code, timeout=40)
        say(out)
        if "Successfully paired" not in out:
            stop("NEED_PAIR", "pairing failed. Same Wi-Fi on both? On the phone tap 'Pair device with pairing code' again and send the new "
                              "IP address & port and code (each code works once and expires when the screen closes).")
        ip = a.pair.split(":")[0]
        serial = a.connect or find_connect_port(ip=ip)
    elif a.connect:
        serial = a.connect
    elif saved.get("serial"):
        if online(saved["serial"]) or connect(saved["serial"]):
            serial = saved["serial"]
        else:
            serial = find_connect_port(ip=saved.get("ip"), sn=saved.get("sn"))  # DHCP may have moved the IP
    else:
        stop("NEED_PAIR", "no phone saved yet. On the phone: Settings → Developer options → Wireless debugging → "
                          "Pair device with pairing code; send the IP address & port and the six-digit code.")

    if not serial:
        stop("NEED_CONNECT_PORT", "can't find the phone's connection port on the Wi-Fi. Is Wireless debugging on? On its "
                                  "main screen read 'IP address & port' and run: connect.py --connect IP:PORT")
    if not (online(serial) or connect(serial)):
        stop("FAILED", f"could not connect to {serial}: are the phone and this computer on the same Wi-Fi, and is "
                       "Wireless debugging still on?")
    if not a.no_pin:
        serial = pin_5555(serial) or stop("FAILED", "lost the phone while pinning port 5555; run connect.py again")

    def shell(*c):  # adbd can still be settling after the 5555 restart ("error: closed")
        for _ in range(6):
            out = adb("-s", serial, "shell", *c)
            if not out.startswith(("error", "timeout")):
                return out
            time.sleep(2)
        stop("FAILED", f"the phone stopped answering on {serial}: run connect.py again")
    model, sn = shell("getprop", "ro.product.model"), shell("getprop", "ro.serialno")
    insta = "package:" in shell("pm", "path", "com.instagram.android")
    STATE.write_text(json.dumps({"serial": serial, "ip": serial.split(":")[0], "sn": sn, "model": model, "adb": ADB}, indent=1))

    ensure_venv()
    try:
        chk = subprocess.run([str(PY), "-c", "import sys, uiautomator2 as u; d = u.connect(sys.argv[1]); "
                                             "print(d.window_size(), d.app_current().get('package'))", serial],
                             capture_output=True, text=True, timeout=180, env={**os.environ, "ADBUTILS_ADB_PATH": ADB})
    except subprocess.TimeoutExpired:
        stop("FAILED", "uiautomator2 took over 3 minutes to reach the screen: unlock the phone, accept any prompt "
                       "on it, and run connect.py again")
    if chk.returncode:
        stop("FAILED", "uiautomator2 could not reach the screen: " + chk.stderr.strip()[-400:])
    say("screen", chk.stdout.strip())
    if not insta:
        stop("FAILED", f"connected to {model}, but Instagram isn't installed on it")
    print(f"READY {model} {serial}")


if __name__ == "__main__":
    main()
