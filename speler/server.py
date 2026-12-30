"""Plaintune: lokale muziekspeler. Luistert alleen op deze computer (127.0.0.1)."""
import difflib, hashlib, json, os, re, shutil, signal, subprocess, sys, threading, time, unicodedata, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlencode, urlsplit, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mutagen
from mutagen.flac import Picture

VERSION = 5
APP_PID = int(os.environ.get("MM_PID", "0"))     # het Mac-venster waar deze speler bij hoort
MAC = sys.platform == "darwin"
PORT = int(os.environ.get("MM_PORT", "47816"))
URL = "http://127.0.0.1:%d/" % PORT
DATA = os.environ.get("MM_DATA") or os.path.expanduser(
    "~/Library/Application Support/Plaintune" if MAC else "~/.plaintune")
CACHE = os.path.join(DATA, "omgezet")
CACHE_MAX = 3 * 1024 ** 3
ART = os.path.join(DATA, "hoezen")
os.makedirs(ART, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)

MIME = {"mp3": "audio/mpeg", "flac": "audio/flac", "wav": "audio/wav", "m4a": "audio/mp4", "m4b": "audio/mp4",
        "mp4": "audio/mp4", "aac": "audio/aac", "ogg": "audio/ogg", "oga": "audio/ogg", "opus": "audio/ogg",
        "aif": "audio/aiff", "aiff": "audio/aiff", "aifc": "audio/aiff"}
# Kan geen browser afspelen: altijd omzetten.
CONVERT = {"wma", "ape", "wv", "mpc", "tta", "dsf", "dff", "caf", "ac3", "mka", "amr", "mp2"}
EXTS = set(MIME) | CONVERT

lock = threading.RLock()
state = {"version": 0, "scanning": False, "done": 0, "total": 0, "drm": 0, "missing": [], "app": VERSION, "quit": False,
         "art": 0, "artbusy": False, "artdone": 0, "arttotal": 0, "artoffline": False}
tracks = {}     # id -> gegevens
live = 0
seen = False      # is er al een venster geweest?
browser = ""      # programma waarin de speler open staat
last_live = time.monotonic()
rescan = threading.Event()


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(name, obj):
    with lock:
        tmp = os.path.join(DATA, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, os.path.join(DATA, name))


settings = load("instellingen.json", {"folders": []})

# ---------- tags ----------
KEYS = {
    "title": ("TIT2", "title", "\xa9nam", "Title"),
    "artist": ("TPE1", "artist", "\xa9ART", "Author"),
    "albumartist": ("TPE2", "albumartist", "album artist", "aART", "WM/AlbumArtist"),
    "album": ("TALB", "album", "\xa9alb", "WM/AlbumTitle"),
    "genre": ("TCON", "genre", "\xa9gen", "WM/Genre"),
    "year": ("TDRC", "TYER", "date", "year", "\xa9day", "WM/Year"),
    "track": ("TRCK", "tracknumber", "track", "trkn", "WM/TrackNumber"),
    "disc": ("TPOS", "discnumber", "disc", "disk", "WM/PartOfSet"),
}


def tag(tags, name):
    for k in KEYS[name]:
        try:
            v = tags[k]
        except Exception:
            continue
        v = getattr(v, "text", v)
        if isinstance(v, (list, tuple)):
            if not v:
                continue
            if name == "artist" and len(v) > 1:
                return ", ".join(dict.fromkeys(str(x) for x in v))
            v = v[0]
        if isinstance(v, tuple):
            v = v[0]
        s = str(v).strip().strip("\0")
        if s:
            return s
    return ""


def num(s):
    m = re.match(r"\s*(\d+)", s or "")
    return int(m.group(1)) if m else 0


def pictures(f):
    """Geeft (data, mime) van de ingesloten hoes, of None."""
    t = f.tags
    found = []
    for p in getattr(f, "pictures", None) or []:
        found.append((p.type != 3, p.data, p.mime))
    if t is not None:
        if hasattr(t, "getall"):
            for p in t.getall("APIC"):
                found.append((p.type != 3, p.data, p.mime))
        else:
            for k in ("covr", "metadata_block_picture", "Cover Art (Front)"):
                try:
                    v = t[k]
                except Exception:
                    continue
                if k == "covr" and v:
                    found.append((False, bytes(v[0]), ""))
                elif k == "metadata_block_picture" and v:
                    import base64
                    try:
                        p = Picture(base64.b64decode(v[0]))
                        found.append((p.type != 3, p.data, p.mime))
                    except Exception:
                        pass
                elif k.startswith("Cover"):
                    found.append((False, v.value.split(b"\0", 1)[-1], ""))
    found = [x for x in found if x[1]]
    if not found:
        return None
    d = min(found, key=lambda x: x[0])[1]
    return d, sniff(d)


def sniff(d):
    if d[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if d[:4] == b"\x89PNG":
        return "image/png"
    if d[:4] == b"GIF8":
        return "image/gif"
    if d[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def folder_cover(d):
    try:
        names = {n.lower(): n for n in os.listdir(d)}
    except OSError:
        return None
    for base in ("cover", "folder", "front", "album", "albumart"):
        for e in (".jpg", ".jpeg", ".png", ".webp"):
            if base + e in names:
                return os.path.join(d, names[base + e])
    return None


def read_track(path, st):
    ext = path.rsplit(".", 1)[-1].lower()
    t = {"path": path, "mtime": st.st_mtime, "size": st.st_size, "ext": ext}
    name = os.path.splitext(os.path.basename(path))[0]
    m = re.match(r"^(\d{1,3})\s*[-._ ]\s*(.+)$", name)
    f = None
    try:
        f = mutagen.File(path)
    except Exception:
        pass
    tags = f.tags if f is not None and f.tags is not None else {}
    info = getattr(f, "info", None)
    g = lambda n: tag(tags, n)
    t["title"] = g("title") or (m.group(2) if m else name).replace("_", " ")
    t["artist"] = g("artist")
    t["albumartist"] = g("albumartist")
    t["album"] = g("album")
    t["genre"] = g("genre")
    y = re.search(r"\d{4}", g("year"))
    t["year"] = int(y.group()) if y else 0
    t["track"] = num(g("track")) or (int(m.group(1)) if m else 0)
    t["disc"] = num(g("disc"))
    t["dur"] = round(float(getattr(info, "length", 0) or 0), 1)
    t["rate"] = int(getattr(info, "sample_rate", 0) or 0)
    t["bits"] = int(getattr(info, "bits_per_sample", 0) or 0)
    t["kbps"] = int((getattr(info, "bitrate", 0) or 0) / 1000)
    t["codec"] = "alac" if str(getattr(info, "codec", "")).startswith("alac") else ext
    try:
        t["cover"] = bool(f is not None and pictures(f))
    except Exception:
        t["cover"] = False
    return t


# ---------- scannen ----------
def tid(path):
    return hashlib.sha1(path.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def publish(new):
    global tracks
    with lock:
        tracks = dict(new)
        state["version"] += 1


def scan():
    cache = {t["path"]: t for t in load("bibliotheek.json", [])}
    roots = list(settings["folders"])
    missing = [r for r in roots if not os.path.isdir(r)]
    files, drm = [], 0
    state.update(scanning=True, done=0, total=0, missing=missing)
    seen = set()
    for root in roots:
        for d, dirs, names in os.walk(root):
            dirs[:] = [x for x in dirs if not x.startswith(".") and not x.endswith((".musiclibrary", ".app"))]
            for n in names:
                if n.startswith("."):
                    continue
                e = n.rsplit(".", 1)[-1].lower()
                p = os.path.join(d, n)
                if e == "m4p":
                    drm += 1
                elif e in EXTS and p not in seen:
                    seen.add(p)
                    files.append(p)
    state.update(total=len(files), drm=drm)
    new, folder_covers, tick = {}, {}, time.monotonic()
    for i, p in enumerate(files):
        if rescan.is_set():
            break
        try:
            p.encode("utf-8")
            st = os.stat(p)
            t = cache.get(p)
            if not t or t["mtime"] != st.st_mtime or t["size"] != st.st_size:
                t = read_track(p, st)
            d = os.path.dirname(p)
            if d not in folder_covers:
                folder_covers[d] = bool(folder_cover(d))
            t = dict(t, hascover=t["cover"] or folder_covers[d])
            new[tid(p)] = t
        except (OSError, UnicodeError):
            pass
        state["done"] = i + 1
        if time.monotonic() - tick > 3:
            tick = time.monotonic()
            if len(new) > len(tracks):
                publish(new)
    else:
        publish(new)
        # Gegevens van een niet-aangesloten schijf blijven bewaard.
        keep = [t for p, t in cache.items() if any(p.startswith(r.rstrip("/") + "/") for r in missing)]
        save("bibliotheek.json", list(new.values()) + keep)
    state["scanning"] = False


def scanner():
    while True:
        rescan.wait()
        rescan.clear()
        try:
            scan()
        except Exception as e:
            print("scanfout:", repr(e), flush=True)
            state["scanning"] = False


# ---------- omzetten ----------
conv_locks = {}


def find_ffmpeg():
    for p in (shutil.which("ffmpeg"), "/opt/homebrew/bin/ffmpeg", os.path.expanduser("~/.homebrew/bin/ffmpeg"),
              "/usr/local/bin/ffmpeg"):
        if p and os.path.exists(p):
            return p


def converted(i, t):
    """Pad naar een verliesvrije kopie die elke browser kan afspelen, of None."""
    key = "%s-%d" % (i, int(t["mtime"]))
    with lock:
        l = conv_locks.setdefault(key, threading.Lock())
    with l:
        for e in (".flac", ".wav"):
            if os.path.exists(os.path.join(CACHE, key + e)):
                os.utime(os.path.join(CACHE, key + e))
                return os.path.join(CACHE, key + e)
        ff, jobs = find_ffmpeg(), []
        if ff:
            rate = ["-ar", "88200"] if t["ext"] in ("dsf", "dff") else []
            jobs.append((".flac", lambda o: [ff, "-v", "error", "-nostdin", "-y", "-i", t["path"], "-map", "0:a:0",
                                             "-map_metadata", "-1", *rate, "-c:a", "flac", "-f", "flac", o]))
        if MAC:
            jobs.append((".wav", lambda o: ["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI24", t["path"], o]))
        for e, cmd in jobs:
            out = os.path.join(CACHE, key + e)
            tmp = out + ".deel"
            try:
                ok = subprocess.run(cmd(tmp), stdin=subprocess.DEVNULL, timeout=600).returncode == 0
            except (OSError, subprocess.SubprocessError):
                ok = False
            if ok and os.path.exists(tmp) and os.path.getsize(tmp):
                os.replace(tmp, out)
                prune(out)
                return out
            if os.path.exists(tmp):
                os.remove(tmp)
    return None


def prune(keep):
    fs = [os.path.join(CACHE, n) for n in os.listdir(CACHE) if not n.endswith(".deel")]
    fs.sort(key=os.path.getmtime, reverse=True)
    total = 0
    for p in fs:
        total += os.path.getsize(p)
        if total > CACHE_MAX and p != keep:
            os.remove(p)


# ---------- albumhoezen online zoeken ----------
# Alleen de naam van artiest en album gaat naar de zoekdienst, nooit de muziek zelf.
CURL = os.environ.get("MM_CURL", "/usr/bin/curl")
art = load("hoezen.json", {})      # albumsleutel -> bestandsnaam, of "" als er niets is gevonden
art_queue, art_wake = [], threading.Event()
HOSTS = ("mzstatic.com", "dzcdn.net")


class Offline(Exception):
    pass


def curl(url, limit):
    """Via curl: die gebruikt de certificaten van macOS, wat Python daar niet altijd doet."""
    try:
        r = subprocess.run([CURL, "-sS", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
                            "--max-time", "20", "--max-filesize", str(limit), "--url", url],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        raise Offline()
    if r.returncode:
        raise Offline()
    return r.stdout


def norm(s, album=False):
    s = s.replace("\u00f8", "o").replace("\u00d8", "o")
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
    if album:
        t = re.sub(r"[(\[][^)\]]*[)\]]?", " ", s)
        t = re.sub(r"\b(deluxe|expanded|special|anniversary|remaster(ed)?|edition|version)\b", " ", t)
        s = t if re.search(r"\w", t) or re.search(r"[^\w\s()\[\]]", t) else s
    s = s.replace("&", " and ")
    w = [x for x in re.sub(r"['\u2019.!/]", "", s).split() if x not in ("the", "and", "en", "a")]
    s = re.sub(r"[^\w\u00f7]+", " ", " ".join(w)).strip()
    return s


def similar(a, b):
    a, b = a.replace(" ", ""), b.replace(" ", "")
    if not a or not b:
        return 0
    # Cijfers moeten kloppen: deel 1 is niet deel 2.
    if re.findall(r"\d+", a) != re.findall(r"\d+", b):
        return 0
    return difflib.SequenceMatcher(None, a, b).ratio()


def search(artist, album, various):
    clean = re.sub(r"\s*[(\[].*$", "", album).strip() or album
    term = clean if various else artist + " " + clean
    failed = False
    for service in ("itunes", "deezer"):
        try:
            img = search_one(service, term, artist, album, various)
        except Offline:
            failed = True
            continue
        if img:
            return img
    if failed:
        raise Offline()
    return None


def search_one(service, term, artist, album, various):
    if service == "itunes":
        d = curl("https://itunes.apple.com/search?" + urlencode(
            {"term": term, "entity": "album", "country": "nl", "limit": 25}), 5000000)
    else:
        d = curl("https://api.deezer.com/search/album?" + urlencode({"q": term, "limit": 25}), 5000000)
    try:
        d = json.loads(d)
    except ValueError:
        raise Offline()
    if service == "itunes":
        rows = [(r.get("artistName"), r.get("collectionName"), re.sub(r"/\d+x\d+(bb)?\.", "/600x600bb.", r.get("artworkUrl100") or ""))
                for r in d.get("results") or []]
    else:
        if d.get("error"):
            raise Offline()
        rows = [((r.get("artist") or {}).get("name"), r.get("title"), r.get("cover_xl") or r.get("cover_big")) for r in d.get("data") or []]
    best = (0, None)
    for a, t, u in rows:
        if not (a and t and u):
            continue
        host = urlsplit(u).hostname or ""
        if not any(host == h or host.endswith("." + h) for h in HOSTS):
            continue
        if various:
            if not re.match(r"(various|verschillende|diverse|multi)", a.lower()):
                continue
        elif similar(norm(artist), norm(a)) < 0.85:
            continue
        score = similar(norm(album, True), norm(t, True)) + 0.02 * similar(norm(album), norm(t))
        if score > best[0]:
            best = (score, u)
    if best[0] >= 0.88:
        img = curl(best[1], 10000000)
        if sniff(img).startswith("image/"):
            return img
    return None


def set_art(key, img):
    name = ""
    if img:
        name = hashlib.sha1(img).hexdigest()[:20]
        with open(os.path.join(ART, name), "wb") as f:
            f.write(img)
    with lock:
        art[key] = name
        save("hoezen.json", art)
        state["art"] += 1


def art_worker():
    while True:
        art_wake.wait()
        art_wake.clear()
        fails = 0
        state.update(artbusy=True, artoffline=False)
        while True:
            with lock:
                if not art_queue:
                    break
                a = art_queue.pop(0)
            t0 = time.monotonic()
            try:
                img = search(a["artist"], a["album"], a["various"])
                if a["key"] not in art or not art[a["key"]]:
                    set_art(a["key"], img)
                fails = 0
            except Offline:
                fails += 1      # niet onthouden, zodat het later opnieuw wordt geprobeerd
                if fails >= 4:
                    with lock:
                        art_queue.clear()
                    state["artoffline"] = True
                    break
            except Exception as e:
                print("hoesfout:", repr(e), flush=True)
            state["artdone"] += 1
            # Rustig aan: de zoekdienst staat ongeveer 20 vragen per minuut toe.
            time.sleep(max(0, float(os.environ.get("MM_PAUSE", "3.2")) - (time.monotonic() - t0)))
        state["artbusy"] = False


# ---------- webserver ----------
PUBLIC = ("title", "artist", "albumartist", "album", "genre", "year", "track", "disc", "dur", "rate", "bits", "kbps",
          "codec", "ext", "hascover")


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def allowed(self):
        # Weert websites die via een omweg bij de speler proberen te komen.
        if self.headers.get("Host") in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT):
            return True
        self.reply(403, b"")
        return False

    def reply(self, code, body, ctype="application/json", extra=()):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in extra or [("Cache-Control", "no-store")]:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def js(self, obj, code=200):
        self.reply(code, json.dumps(obj, ensure_ascii=False).encode())

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.allowed():
            return
        u = urlsplit(self.path)
        p = u.path
        try:
            if p == "/":
                with open(os.path.join(HERE, "index.html"), "rb") as f:
                    self.reply(200, f.read(), "text/html; charset=utf-8")
            elif p == "/icon.png":
                with open(os.path.join(HERE, "icon.png"), "rb") as f:
                    self.reply(200, f.read(), "image/png")
            elif p == "/api/hello":
                self.js({"app": "plaintune", "v": VERSION})
            elif p == "/api/library":
                with lock:
                    v, items = state["version"], list(tracks.items())
                out = []
                for i, t in items:
                    r = {k: t[k] for k in PUBLIC}
                    r["id"] = i
                    r["dir"] = tid(os.path.dirname(t["path"]))[:8]
                    r["folder"] = os.path.basename(os.path.dirname(t["path"]))
                    out.append(r)
                self.js({"version": v, "tracks": out})
            elif p == "/api/user":
                self.js(load("lijsten.json", {"favorites": [], "playlists": []}))
            elif p == "/api/art":
                with lock:
                    self.js({"art": art, "auto": settings.get("covers", True)})
            elif re.match(r"/art/[0-9a-f]{20}$", p) and os.path.exists(os.path.join(ART, p[5:])):
                with open(os.path.join(ART, p[5:]), "rb") as f:
                    b = f.read()
                self.reply(200, b, sniff(b), [("Cache-Control", "max-age=31536000")])
            elif p == "/api/live":
                self.live()
            elif p.startswith("/cover/"):
                self.cover(tracks.get(p[7:]))
            elif p.startswith("/audio/"):
                self.audio(p[7:], "convert" in parse_qs(u.query))
            else:
                self.reply(404, b"")
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def do_POST(self):
        if not self.allowed():
            return
        size = int(self.headers.get("Content-Length") or 0)
        if size > 25000000:
            self.close_connection = True
            return self.js({"error": "size"}, 413)
        body = self.rfile.read(size)
        if self.headers.get("X-Plaintune") != "1":
            return self.reply(403, b"")
        if urlsplit(self.path).path == "/api/ownart":
            if not sniff(body).startswith("image/"):
                return self.js({"error": "type"}, 400)
            set_art(parse_qs(urlsplit(self.path).query)["key"][0], body)
            return self.js({"ok": True})
        try:
            d = json.loads(body or b"{}")
        except ValueError:
            return self.reply(400, b"")
        p = self.path
        if p == "/api/user":
            save("lijsten.json", {"favorites": d["favorites"], "playlists": d["playlists"]})
        elif p == "/api/choose":
            return self.choose(d.get("lang") == "nl")
        elif p == "/api/add":
            f = os.path.abspath(os.path.expanduser(d.get("path", "")))
            if not d.get("path") or not os.path.isdir(f):
                return self.js({"error": "path"}, 400)
            self.add(f)
        elif p == "/api/remove":
            settings["folders"] = [x for x in settings["folders"] if x != d.get("path")]
            save("instellingen.json", settings)
            rescan.set()
        elif p == "/api/findart":
            with lock:
                known = {a["key"] for a in art_queue}
                new = [{"key": str(a["key"]), "artist": str(a["artist"]), "album": str(a["album"]), "various": bool(a["various"])}
                       for a in d["albums"] if a["key"] not in known and not art.get(a["key"])
                       and (d.get("retry") or a["key"] not in art)]
                if new:
                    if not state["artbusy"]:
                        state.update(artdone=0, arttotal=0)
                    art_queue.extend(new)
                    state["arttotal"] += len(new)
                    art_wake.set()
            return self.js({"ok": True, "count": len(new)})
        elif p == "/api/show":
            show()
        elif p == "/api/quit":
            state["quit"] = True
            threading.Timer(1.2, os._exit, [0]).start()
        elif p == "/api/noart":
            set_art(d["key"], None)
        elif p == "/api/autoart":
            settings["covers"] = bool(d["on"])
            save("instellingen.json", settings)
            if not d["on"]:
                with lock:
                    art_queue.clear()
        elif p == "/api/rescan":
            rescan.set()
        elif p == "/api/reveal" and MAC and d.get("id") in tracks:
            subprocess.Popen(["open", "-R", tracks[d["id"]]["path"]])
        else:
            return self.reply(404, b"")
        self.js({"ok": True, "folders": settings["folders"]})

    def add(self, f):
        if f not in settings["folders"]:
            settings["folders"].append(f)
            save("instellingen.json", settings)
        rescan.set()

    def choose(self, nl):
        if not MAC:
            return self.js({"manual": True})
        vraag = "Kies de map met je muziek" if nl else "Choose the folder with your music"
        r = subprocess.run(["osascript", "-e", "activate", "-e", 'POSIX path of (choose folder with prompt "%s")' % vraag],
                           capture_output=True, text=True)
        f = r.stdout.strip()
        if r.returncode:
            # -128 betekent dat er op Annuleer is geklikt.
            return self.js({"cancelled": True} if "-128" in r.stderr else {"manual": True})
        self.add(f.rstrip("/") or "/")
        self.js({"ok": True})

    def live(self):
        """Open verbinding zolang het venster open is; geeft de voortgang door."""
        global live, last_live, seen, browser
        ua = self.headers.get("User-Agent", "")
        if not browser:
            browser = next((n for k, n in (("Edg/", "Microsoft Edge"), ("Firefox/", "Firefox"), ("Chrome/", "Google Chrome"),
                                           ("Safari/", "Safari")) if k in ua), "")
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        with lock:
            seen = True
            live += 1
        prev, t0 = None, time.monotonic()
        try:
            while True:
                s = json.dumps(dict(state, folders=settings["folders"], mac=MAC))
                if s != prev or time.monotonic() - t0 > 10:
                    self.wfile.write(("data: %s\n\n" % s).encode())
                    self.wfile.flush()
                    prev, t0 = s, time.monotonic()
                time.sleep(0.4)
        except OSError:
            pass
        finally:
            with lock:
                live -= 1
                last_live = time.monotonic()

    def cover(self, t):
        if not t:
            return self.reply(404, b"")
        pic = None
        if t["cover"]:
            try:
                pic = pictures(mutagen.File(t["path"]))
            except Exception:
                pass
        if not pic:
            f = folder_cover(os.path.dirname(t["path"]))
            if f:
                with open(f, "rb") as h:
                    b = h.read()
                pic = b, sniff(b)
        if not pic:
            return self.reply(404, b"")
        self.reply(200, pic[0], pic[1], [("Cache-Control", "max-age=86400")])

    def audio(self, i, convert):
        t = tracks.get(i)
        if not t or not os.path.exists(t["path"]):
            return self.reply(404, b"")
        path, mime = t["path"], MIME.get(t["ext"])
        if convert or not mime:
            path = converted(i, t)
            if not path:
                return self.reply(415, b"")
            mime = "audio/flac" if path.endswith(".flac") else "audio/wav"
        with open(path, "rb") as f:
            size = os.fstat(f.fileno()).st_size
            a, b, code = 0, size - 1, 200
            m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
            if m and (m.group(1) or m.group(2)):
                code = 206
                if m.group(1):
                    a = int(m.group(1))
                    b = min(int(m.group(2)), b) if m.group(2) else b
                else:
                    a = max(0, size - int(m.group(2)))
                if a > b:
                    return self.reply(416, b"", mime, [("Content-Range", "bytes */%d" % size)])
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(b - a + 1))
            if code == 206:
                self.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, size))
            self.end_headers()
            if self.command == "HEAD":
                return
            f.seek(a)
            left = b - a + 1
            while left > 0:
                chunk = f.read(min(262144, left))
                if not chunk:
                    self.close_connection = True
                    break
                self.wfile.write(chunk)
                left -= len(chunk)


def show():
    """Haalt het bestaande venster naar voren, of opent een nieuw."""
    if not live:
        open_window()
    elif MAC and browser and not os.environ.get("MM_NOOPEN"):
        subprocess.run(["open", "-a", browser])


def open_window():
    global browser
    browser = ""
    if os.environ.get("MM_NOOPEN"):
        return
    if MAC:
        # Chromium-browsers kunnen een los venster zonder tabbladen openen.
        for app in ("Google Chrome", "Microsoft Edge", "Brave Browser"):
            if any(os.path.isdir(os.path.join(d, app + ".app")) for d in ("/Applications", os.path.expanduser("~/Applications"))):
                if subprocess.run(["open", "-na", app, "--args", "--app=" + URL]).returncode == 0:
                    browser = app
                    return
        subprocess.run(["open", URL])
    else:
        import webbrowser
        webbrowser.open(URL)


def main():
    global last_live
    ThreadingHTTPServer.daemon_threads = True
    srv, ok = None, False
    for attempt in range(20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
            break
        except OSError:
            pass
        try:
            hello = json.load(urllib.request.urlopen(URL + "api/hello", timeout=3))
            ok = hello.get("app") in ("plaintune", "mijn-muziek")     # mijn-muziek: naam tot en met versie 2.2
        except Exception:
            time.sleep(0.25)
            continue
        if not ok or (hello.get("v", 1) >= VERSION and not APP_PID):
            break
        # Er draait nog een oudere versie van de speler: die sluiten en overnemen.
        r = subprocess.run(["lsof", "-nP", "-t", "-iTCP@127.0.0.1:%d" % PORT, "-sTCP:LISTEN"], capture_output=True, text=True)
        for pid in r.stdout.split():
            os.kill(int(pid), signal.SIGTERM)
        time.sleep(0.5)
    if not srv:
        if ok:
            urllib.request.urlopen(urllib.request.Request(URL + "api/show", b"{}", {"X-Plaintune": "1"}), timeout=10)
        elif MAC:
            tekst = ('"Plaintune kan niet starten" message "Een ander programma gebruikt poort %d."' if os.environ.get("MM_LANG") == "nl"
                     else '"Plaintune can\'t start" message "Another program is using port %d."')
            subprocess.run(["osascript", "-e", "display alert " + tekst % PORT])
        return
    for n in os.listdir(CACHE):
        if n.endswith(".deel"):
            os.remove(os.path.join(CACHE, n))
    threading.Thread(target=scanner, daemon=True).start()
    threading.Thread(target=art_worker, daemon=True).start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if settings["folders"]:
        rescan.set()
    open_window()
    last_live = time.monotonic()
    # Hoort bij het Mac-venster: draait door zolang die app open is.
    while APP_PID:
        try:
            os.kill(APP_PID, 0)
        except OSError:
            return
        time.sleep(2)
    # Stopt vanzelf kort nadat het venster is gesloten.
    while live or time.monotonic() - last_live < (15 if seen else 120):
        time.sleep(2)


if __name__ == "__main__":
    main()
