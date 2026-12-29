"""Testes com uma Meta de mentira (nada sai para a internet): python3 scripts/test_publicar.py"""
import datetime as dt, http.server, importlib.util, json, os, shutil, tempfile, threading, unittest, urllib.parse
E = {}
class Meta(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def r(self, o, c=200):
        b = json.dumps(o).encode(); self.send_response(c); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.path.split("?")[0]
        if E["chave_ruim"]: return self.r({"error": {"code": 190, "message": "session invalid"}}, 400)
        if p.endswith("/media"): return self.r({"data": E["posts"]})
        if p.endswith("/stories"): return self.r({"data": E["stories"]})
        if p == "/c1": return self.r({"status_code": "FINISHED"})
        if p.startswith("/m"): return self.r({"id": p[1:], "permalink": "https://ig/" + p[1:], "timestamp": "2026-12-29T12:00:00+0000"})
        return self.r({"username": E["usuario"]})
    def do_POST(self):
        d = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        if self.path.endswith("/media"): E["cont"] = d; return self.r({"id": "c1"})
        E["pub"] += 1
        em = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
        item = {"id": f"m{E['pub']}", "caption": E["cont"].get("caption"), "permalink": f"https://ig/m{E['pub']}", "timestamp": em}
        (E["stories"] if E["cont"].get("media_type") else E["posts"]).insert(0, item)
        if E["cai"]: return self.r({}, 503)
        self.r({"id": item["id"]})
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Meta); threading.Thread(target=srv.serve_forever, daemon=True).start()
class T(unittest.TestCase):
    def setUp(self):
        E.update(chave_ruim=False, usuario="anotajuros", posts=[], stories=[], pub=0, cai=False)
        self.d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.d)
        os.environ.update(GRAPH_URL=f"http://127.0.0.1:{srv.server_port}/", RAIZ_TESTE=self.d, SEM_GIT="1", PAUSA="0", IG_TOKEN="x", HORARIO_FORCADO="")
        s = importlib.util.spec_from_file_location("p", os.path.join(os.path.dirname(os.path.abspath(__file__)), "publicar.py"))
        self.p = importlib.util.module_from_spec(s); s.loader.exec_module(self.p)
        self.dia = self.p.agora().strftime("%Y-%m-%d")
        for h, t in (("0900", "feed"), ("1200", "story"), ("1700", "feed")): self.peca(h, t, "Titulo " + h)
    def peca(self, h, t, titulo, img=None):
        b = os.path.join(self.d, "fila", self.dia); os.makedirs(b, exist_ok=True)
        open(f"{b}/{h}-{t}.jpg", "w").write(img or titulo); json.dump({"tipo": t, "titulo": titulo, "legenda": titulo + " texto da legenda"}, open(f"{b}/{h}-{t}.json", "w"))
    def roda(self, h): os.environ["HORARIO_FORCADO"] = h; return self.p.main()
    def test_publica_uma_vez(self):
        for _ in range(3): self.assertEqual(self.roda("0900"), 0)
        self.assertEqual(E["pub"], 1); self.assertEqual(self.p.ler_registro()[-1]["link"], "https://ig/m1")
    def test_dia_completo_sao_tres(self):
        for h in ("0900", "1200", "1700") * 3: self.roda(h)
        self.assertEqual((E["pub"], len(E["posts"]), len(E["stories"])), (3, 2, 1))
    def test_limite_do_dia(self):
        for i in (1, 2): self.p.registrar({"peca": f"{self.dia}/extra{i}", "status": "publicado", "tipo": "feed", "titulo": str(i)})
        self.roda("0900"); self.assertEqual(E["pub"], 0)
    def test_titulo_ou_imagem_repetida(self):
        self.roda("0900"); self.peca("1700", "feed", "TÍTULO 0900!"); self.roda("1700")
        self.assertEqual(E["pub"], 1); self.assertEqual(self.p.ler_registro()[-1]["status"], "bloqueado")
    def test_queda_depois_de_publicar_nao_duplica(self):
        E["cai"] = True
        for h in ("0900", "0900", "1200", "1200"): self.assertEqual(self.roda(h), 0)
        self.assertEqual(E["pub"], 2)
    def test_registro_perdido_nao_duplica(self):
        self.roda("0900"); os.remove(self.p.REGISTRO); self.roda("0900"); self.assertEqual(E["pub"], 1)
    def test_conta_errada_e_chave_ruim(self):
        E["usuario"] = "outra"; self.assertEqual(self.roda("0900"), 1); E["chave_ruim"] = True; self.assertEqual(self.roda("0900"), 1)
        self.assertEqual(E["pub"], 0); self.assertFalse(json.load(open(self.p.SAUDE))["ok"])
    def test_pausar(self):
        open(os.path.join(self.d, "PAUSAR"), "w").close(); self.roda("0900"); self.assertEqual(E["pub"], 0)
    def test_horarios(self):
        f = lambda h, reg=(): self.p.proximo(list(reg), self.p.hora(self.dia, h)); ok = lambda x: {"peca": f"{self.dia}/{x}", "status": "publicado"}
        self.assertIsNone(f("0607")); self.assertEqual(f("0640"), ("0900", 140)); self.assertEqual(f("0900"), ("0900", 0)); self.assertEqual(f("1050"), ("0900", 0))
        self.assertEqual(f("1130"), ("1200", 30)); self.assertEqual(f("0930", [ok("0900-feed")]), ("1200", 150)); self.assertIsNone(f("1300", [ok("1200-story")]))
        self.assertEqual(f("1959"), ("1700", 0)); self.assertIsNone(f("2100"))
unittest.main()
