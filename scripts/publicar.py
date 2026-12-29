#!/usr/bin/env python3
"""Publica no Instagram @anotajuros a peça do horário (Brasília): 09h feed, 12h story, 17h feed.

Fila: fila/AAAA-MM-DD/HHMM-<feed|story>.jpg + .json ({"tipo","titulo","legenda"}).

Pontualidade: o agendador do GitHub atrasa horas. Por isso a rotina é chamada várias vezes, chega antes
e ESPERA aqui dentro até o horário certo; se chegar depois, ainda publica dentro da tolerância.

Travas:
- só a conta @anotajuros (ID fixo, com conferência do @);
- limite por dia: 2 no feed e 1 story, mesmo em execução forçada;
- cada peça sai uma vez: a tentativa é gravada no repositório ANTES de publicar e, na dúvida, confere no Instagram;
- recusa título ou imagem já publicados;
- arquivo PAUSAR na raiz do repositório para tudo;
- nunca apaga nem edita publicações; a chave vem do segredo IG_TOKEN e nunca é impressa.
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

IG_ID = "17841415330772972"
IG_USUARIO = "anotajuros"
GRAPH = os.environ.get("GRAPH_URL", "https://graph.facebook.com/v25.0/")
# horário -> (tipo, minutos de tolerância depois do horário)
GRADE = {"0900": ("feed", 120), "1200": ("story", 180), "1700": ("feed", 210)}
LIMITE_DIA = {"feed": 2, "story": 1}
ESPERA_MAX_MIN = 150
BRT = dt.timezone(dt.timedelta(hours=-3))
RAIZ = os.environ.get("RAIZ_TESTE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRO = os.path.join(RAIZ, "registro", "publicados.jsonl")
SAUDE = os.path.join(RAIZ, "dados", "saude.json")
SEM_GIT = os.environ.get("SEM_GIT") == "1"


class Falha(RuntimeError):
    pass


class RespostaIncerta(Falha):
    """A Meta pode ter recebido o pedido: não repetir sem conferir."""


def agora():
    return dt.datetime.now(BRT)


def chamar(metodo, caminho, dados, token):
    params = dict(dados or {}, access_token=token)
    corpo = urllib.parse.urlencode(params)
    if metodo == "GET":
        req = urllib.request.Request(GRAPH + caminho + "?" + corpo)
    else:
        req = urllib.request.Request(GRAPH + caminho, data=corpo.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            erro = json.loads(e.read().decode()).get("error", {})
        except Exception:
            erro = {}
        msg = f"Meta recusou ({erro.get('code', e.code)}): {str(erro.get('message', 'sem detalhe')).replace(token, '[chave]')}"
        raise (RespostaIncerta if e.code >= 500 else Falha)(msg) from None
    except (OSError, ValueError) as e:
        raise RespostaIncerta(f"Sem resposta da Meta ({type(e).__name__})") from None


# ---------- registro ----------
def ler_registro():
    if not os.path.exists(REGISTRO):
        return []
    with open(REGISTRO, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def registrar(item):
    os.makedirs(os.path.dirname(REGISTRO), exist_ok=True)
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def git(*args):
    return subprocess.run(["git", "-C", RAIZ, *args], capture_output=True, text=True)


def salvar(msg):
    """Grava registro/ e dados/ no repositório. Devolve False se não conseguiu."""
    if SEM_GIT:
        return True
    git("add", "registro", "dados")
    if git("diff", "--cached", "--quiet").returncode != 0:
        git("commit", "-q", "-m", msg)
    for i in range(5):
        if git("pull", "--rebase", "--autostash", "-q", "origin", "main").returncode == 0 and git("push", "-q", "origin", "HEAD:main").returncode == 0:
            return True
        git("rebase", "--abort")
        time.sleep(3 * (i + 1))
    return False


def saude(ok, peca, erro=None):
    """Situação da última tentativa, lida pela tarefa diária. True se esta falha ainda não tinha sido avisada."""
    antes = {}
    if os.path.exists(SAUDE):
        with open(SAUDE, encoding="utf-8") as f:
            antes = json.load(f)
    novo = ok or antes.get("peca") != peca or antes.get("erro") != erro
    if novo:
        os.makedirs(os.path.dirname(SAUDE), exist_ok=True)
        with open(SAUDE, "w", encoding="utf-8") as f:
            json.dump({"ok": ok, "peca": peca, "erro": erro, "em": agora().isoformat()}, f, ensure_ascii=False, indent=1)
    return novo


# ---------- escolha ----------
def normal(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return " ".join("".join(c if c.isalnum() else " " for c in t if not unicodedata.combining(c)).split())


def hora(dia, h):
    return dt.datetime.strptime(dia + h, "%Y-%m-%d%H%M").replace(tzinfo=BRT)


def resolvida(reg, peca):
    return any(r["peca"] == peca and r["status"] in ("publicado", "bloqueado") for r in reg)


def proximo(reg, t):
    """(horário, minutos de espera) do horário aberto ou do próximo de hoje; None se não há o que fazer agora."""
    dia = t.strftime("%Y-%m-%d")
    for h, (tipo, tol) in GRADE.items():
        if resolvida(reg, f"{dia}/{h}-{tipo}"):
            continue
        delta = (t - hora(dia, h)).total_seconds() / 60
        if delta > tol:
            continue
        if delta >= 0:
            return h, 0
        return (h, -delta) if -delta <= ESPERA_MAX_MIN else None
    return None


# ---------- publicação ----------
def conferir_no_instagram(token, info, desde=None):
    """A peça já está no Instagram? Devolve o item encontrado ou None."""
    if info["tipo"] == "story":
        itens = chamar("GET", f"{IG_ID}/stories", {"fields": "id,permalink,timestamp"}, token).get("data", [])
        for s in itens:
            em = dt.datetime.strptime(s["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
            if desde and em >= desde - dt.timedelta(minutes=1):
                return s
        return None
    itens = chamar("GET", f"{IG_ID}/media", {"fields": "id,caption,permalink,timestamp", "limit": "50"}, token).get("data", [])
    alvo = normal(info["legenda"])[:90]
    return next((m for m in itens if normal(m.get("caption"))[:90] == alvo), None)


def conferir_conta(token):
    if not token:
        raise Falha("Segredo IG_TOKEN vazio.")
    if chamar("GET", IG_ID, {"fields": "username"}, token).get("username") != IG_USUARIO:
        raise Falha("A chave não corresponde ao @anotajuros; publicação bloqueada.")


def falhou(peca, erro, forcado=False):
    print(f"ERRO em {peca}: {erro}")
    nova = saude(False, peca, erro)
    if nova:
        salvar(f"Falha: {peca}")
    return 1 if nova or forcado else 0  # um e-mail por problema, não um por chamada


def publicar(horario, dia, token):
    tipo = GRADE[horario][0]
    peca = f"{dia}/{horario}-{tipo}"
    base = os.path.join(RAIZ, "fila", dia, f"{horario}-{tipo}")
    reg = ler_registro()
    if resolvida(reg, peca):
        print(f"{peca} já foi resolvida; não repito.")
        return 0
    feitas = [r for r in reg if r["status"] == "publicado" and r["peca"].startswith(dia + "/") and r.get("tipo") == tipo]
    if len(feitas) >= LIMITE_DIA[tipo]:
        print(f"Limite do dia atingido para {tipo} ({len(feitas)}); nada publicado.")
        return 0
    if not (os.path.exists(base + ".json") and os.path.exists(base + ".jpg")):
        raise Falha("Sem arte na fila para este horário.")
    with open(base + ".json", encoding="utf-8") as f:
        info = json.load(f)
    if info.get("tipo") != tipo or not info.get("titulo") or (tipo == "feed" and not info.get("legenda")):
        raise Falha("Arquivo da fila incompleto (tipo, título ou legenda).")
    with open(base + ".jpg", "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    ja = [r for r in reg if r["status"] == "publicado"]
    repetida = next((r for r in ja if r.get("imagem") == sha or (r.get("tipo") == tipo and normal(r.get("titulo")) == normal(info["titulo"]))), None)
    if repetida:
        registrar({"peca": peca, "status": "bloqueado", "motivo": f"repetida de {repetida['peca']}", "em": agora().isoformat()})
        salvar(f"Bloqueada por repetição: {peca}")
        print(f"{peca} repete {repetida['peca']}; bloqueada.")
        return 0

    conferir_conta(token)

    def concluir(m):
        registrar({"peca": peca, "status": "publicado", "tipo": tipo, "media_id": m.get("id"), "link": m.get("permalink"),
                   "em": m.get("timestamp") or agora().isoformat(), "titulo": info["titulo"], "imagem": sha})
        saude(True, peca)
        salvar(f"Publicado: {peca}")
        print(f"PUBLICADO {peca}: {m.get('permalink') or m.get('id')}")
        return 0

    tentativas = [r for r in reg if r["peca"] == peca and r["status"] == "tentando"]
    achado = conferir_no_instagram(token, info, dt.datetime.fromisoformat(tentativas[0]["em"]) if tentativas else None)
    if achado:
        print("Já estava no Instagram; só completo o registro.")
        return concluir(achado)
    if len(tentativas) >= 3:
        raise Falha("Três tentativas sem sucesso; parei para não arriscar duplicar.")

    inicio = agora()
    registrar({"peca": peca, "status": "tentando", "em": inicio.isoformat()})
    if not salvar(f"Tentativa: {peca}"):
        raise Falha("Não consegui gravar a trava no repositório; nada publicado.")

    commit = "main" if SEM_GIT else git("rev-parse", "HEAD").stdout.strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "edisonlevi2024-spec/anota-juros-instagram")
    rel = os.path.relpath(base + ".jpg", RAIZ).replace(os.sep, "/")
    dados = {"image_url": f"https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(rel)}"}
    if tipo == "story":
        dados["media_type"] = "STORIES"
    else:
        dados["caption"] = info["legenda"][:2200]
    cid = chamar("POST", f"{IG_ID}/media", dados, token)["id"]
    status = ""
    for _ in range(24):
        status = chamar("GET", cid, {"fields": "status_code"}, token).get("status_code", "")
        if status in ("FINISHED", "ERROR", "EXPIRED"):
            break
        time.sleep(float(os.environ.get("PAUSA", "5")))
    if status != "FINISHED":
        raise Falha(f"A imagem não ficou pronta na Meta (status {status}).")
    try:
        mid = chamar("POST", f"{IG_ID}/media_publish", {"creation_id": cid}, token)["id"]
    except RespostaIncerta:
        time.sleep(float(os.environ.get("PAUSA", "5")) * 4)
        achado = conferir_no_instagram(token, info, inicio)
        if achado:
            return concluir(achado)
        raise
    try:
        m = chamar("GET", mid, {"fields": "id,permalink,timestamp"}, token)
    except Falha:
        m = {"id": mid}
    return concluir(m)


def main():
    if os.path.exists(os.path.join(RAIZ, "PAUSAR")):
        print("Arquivo PAUSAR presente; nada publicado.")
        return 0
    token = os.environ.get("IG_TOKEN", "").strip()
    forcado = os.environ.get("HORARIO_FORCADO", "").strip()
    if forcado:
        if forcado not in GRADE:
            print("Horário inválido. Use 0900, 1200 ou 1700.")
            return 1
        horario = forcado
    else:
        alvo = proximo(ler_registro(), agora())
        if not alvo:
            print(f"{agora():%H:%M}: nenhum horário aberto nem próximo; nada a fazer.")
            return 0
        horario, espera = alvo
        if espera:
            # Chave ruim se descobre agora, não na hora de publicar (e o GitHub só relê a chave em outra execução).
            peca = f"{agora():%Y-%m-%d}/{horario}-{GRADE[horario][0]}"
            try:
                conferir_conta(token)
            except RespostaIncerta:
                pass
            except Falha as e:
                return falhou(peca, str(e))
            print(f"Espero {espera:.0f} min até {horario[:2]}h{horario[2:]}.", flush=True)
            time.sleep(max(0, (hora(agora().strftime("%Y-%m-%d"), horario) - agora()).total_seconds()) + 2)
        if not SEM_GIT:
            git("pull", "--rebase", "--autostash", "-q", "origin", "main")
        if os.path.exists(os.path.join(RAIZ, "PAUSAR")):
            print("Pausado durante a espera; nada publicado.")
            return 0
    dia = agora().strftime("%Y-%m-%d")
    peca = f"{dia}/{horario}-{GRADE[horario][0]}"
    try:
        return publicar(horario, dia, token)
    except (Falha, KeyError) as e:
        return falhou(peca, str(e), bool(forcado))


if __name__ == "__main__":
    sys.exit(main())
