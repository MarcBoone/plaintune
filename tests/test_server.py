"""Start de echte server op een eigen poort met zelfgemaakte geluidsbestanden."""
import json, os, struct, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 47899
BASE = "http://127.0.0.1:%d" % PORT


def call(path, data=None, headers=None):
    r = urllib.request.Request(BASE + path, data, headers or {})
    try:
        with urllib.request.urlopen(r, timeout=5) as f:
            return f.status, f.read(), f.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def post(path, obj):
    return call(path, json.dumps(obj).encode(), {"X-Plaintune": "1"})


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        cls.music = t / "muziek" / "Mijn album"
        cls.music.mkdir(parents=True)
        for n in (1, 2):
            with wave.open(str(cls.music / ("%02d - Lied %d.wav" % (n, n))), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
                w.writeframes(struct.pack("<h", 0) * 8000)
        (cls.music / "kapot.mp3").write_text("x")
        (cls.music / "beveiligd.m4p").write_text("x")
        (t / "data").mkdir()
        # Geen echt netwerkverkeer: curl wordt vervangen door een programma dat altijd faalt.
        env = dict(os.environ, MM_PORT=str(PORT), MM_DATA=str(t / "data"), MM_NOOPEN="1", MM_CURL="/usr/bin/false",
                   MM_PID=str(os.getpid()), PYTHONPATH=str(ROOT / "vendor"), PYTHONDONTWRITEBYTECODE="1")
        cls.p = subprocess.Popen([sys.executable, str(ROOT / "speler/server.py")], env=env)
        for _ in range(50):
            try:
                if call("/api/hello")[0] == 200:
                    break
            except OSError:
                time.sleep(0.1)
        post("/api/add", {"path": str(t / "muziek")})
        for _ in range(50):
            cls.lib = json.loads(call("/api/library")[1])["tracks"]
            if len(cls.lib) == 3:
                break
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.p.terminate(); cls.p.wait(); cls.tmp.cleanup()

    def test_scan(self):
        self.assertEqual(sorted(t["title"] for t in self.lib), ["Lied 1", "Lied 2", "kapot"])
        lied = next(t for t in self.lib if t["title"] == "Lied 2")
        self.assertEqual((lied["track"], lied["dur"], lied["folder"]), (2, 1.0, "Mijn album"))

    def test_range(self):
        i = next(t["id"] for t in self.lib if t["ext"] == "wav")
        code, body, h = call("/audio/" + i, headers={"Range": "bytes=0-3"})
        self.assertEqual((code, body), (206, b"RIFF"))
        self.assertTrue(h["Content-Range"].startswith("bytes 0-3/"))
        self.assertEqual(call("/audio/" + i, headers={"Range": "bytes=99999999-"})[0], 416)

    def test_beveiliging(self):
        self.assertEqual(call("/api/library", headers={"Host": "kwaad.example"})[0], 403)
        self.assertEqual(call("/api/rescan", b"{}")[0], 403)
        self.assertEqual(call("/audio/../../etc/passwd")[0], 404)
        self.assertEqual(call("/art/..%2Finstellingen.json")[0], 404)

    def test_foutcodes(self):
        # index.html vertaalt deze codes naar een tekst.
        self.assertEqual(json.loads(post("/api/add", {"path": "/bestaat/niet"})[1]), {"error": "path"})
        self.assertEqual(json.loads(call("/api/ownart?key=x", b"geen plaatje", {"X-Plaintune": "1"})[1]), {"error": "type"})

    def test_lijsten(self):
        d = {"favorites": ["a"], "playlists": [{"id": "1", "name": "Avond", "ids": ["a"]}]}
        self.assertEqual(post("/api/user", d)[0], 200)
        self.assertEqual(json.loads(call("/api/user")[1]), d)


if __name__ == "__main__":
    unittest.main()
