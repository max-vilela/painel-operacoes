"""Publica o painel no Vercel (acesso interno por link difícil de adivinhar, fora dos buscadores).

- Monta a pasta `vercel-site/` com os arquivos do painel (index.html, estilo.css, painel.js, fazendas.js, data.js, bi.js, mercado.js).
- Sem tela de login: a proteção é o endereço (nome do projeto aleatório em coletor/vercel_projeto.txt) + nada de indexação:
  robots.txt com Disallow, cabeçalho X-Robots-Tag em todas as respostas e <meta name="robots"> no index.html.
- Roda `npx vercel deploy --prod` (a CLI precisa estar logada: `npx vercel login`, uma vez).
- Chamado no fim de cada coleta (coletor.py) e à mão: `python coletor\\publicar_vercel.py`.
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITE = RAIZ / "vercel-site"



def origem():
    """De onde vêm os arquivos publicados: a pasta OFICIAL do painel (a do SharePoint, em destino.txt, a mesma que a TV abre),
    não a pasta de trabalho. Assim código em teste no localhost não vaza para o Vercel; o publicar_painel.py copia o código
    para a pasta oficial antes de publicar, e o coletor copia o bi.js para lá a cada coleta."""
    try:
        d = Path((Path(__file__).resolve().parent / "destino.txt").read_text(encoding="utf-8").strip())
        if d.is_dir():
            return d
    except OSError:
        pass
    return RAIZ
NOME = Path(__file__).resolve().parent / "vercel_projeto.txt"
ARQUIVOS = ["index.html", "estilo.css", "painel.js", "fazendas.js", "data.js", "bi.js", "mercado.js"]

VERCEL_JSON = {
    "cleanUrls": True,
    "headers": [
        {"source": "/(.*)", "headers": [
            {"key": "X-Robots-Tag", "value": "noindex, nofollow, noarchive, nosnippet, noimageindex"},
            {"key": "Referrer-Policy", "value": "no-referrer"},
            {"key": "Cache-Control", "value": "public, max-age=0, must-revalidate"},
        ]},
    ],
}
ROBOTS = "User-agent: *\nDisallow: /\n"
META = '<meta name="robots" content="noindex, nofollow, noarchive, nosnippet"><meta name="referrer" content="no-referrer">'


def nome_do_projeto():
    """Nome aleatório e fixo: o endereço é <nome>.vercel.app. Fica em vercel_projeto.txt (não versionado)."""
    if NOME.exists() and NOME.read_text(encoding="utf-8").strip():
        return NOME.read_text(encoding="utf-8").strip()
    n = "painel-ops-" + secrets.token_hex(10)
    NOME.write_text(n, encoding="utf-8")
    return n


def montar():
    SITE.mkdir(exist_ok=True)
    for a in ARQUIVOS:
        src = origem() / a
        if not src.exists():
            print("AVISO: falta", a)
            continue
        if a == "index.html":
            html = src.read_text(encoding="utf-8")
            if 'name="robots"' not in html:
                html = html.replace("<head>", "<head>\n" + META, 1)
            (SITE / a).write_text(html, encoding="utf-8")
        else:
            shutil.copyfile(src, SITE / a)
    (SITE / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    (SITE / "vercel.json").write_text(json.dumps(VERCEL_JSON, indent=2), encoding="utf-8")


def mostrar(txt):
    print(txt.encode("ascii", "replace").decode())


def vercel(*args, check=True):
    npx = shutil.which("npx") or "npx"
    env = os.environ.copy()
    # A tarefa agendada roda sem as variáveis de ambiente do usuário e a CLI não achava o login (guardado em
    # %APPDATA%\com.vercel.cli, com renovação automática a cada ~8 h). Aponta para a pasta certa e deixa a CLI renovar.
    env.setdefault("APPDATA", str(Path.home() / "AppData" / "Roaming"))
    env.setdefault("USERPROFILE", str(Path.home()))
    env.setdefault("HOME", str(Path.home()))
    # Fora do console (tarefa agendada) a CLI às vezes não enxerga o login interativo. Alternativa estável: um token de
    # acesso da conta Vercel em coletor/vercel_token.txt (não versionado) ou na variável VERCEL_TOKEN.
    arq = Path(__file__).with_name("vercel_token.txt")
    if arq.exists() and arq.read_text(encoding="utf-8").strip():
        env["VERCEL_TOKEN"] = arq.read_text(encoding="utf-8").strip()
    return subprocess.run([npx, "--yes", "vercel@latest", *args], cwd=SITE, capture_output=True, text=True, env=env,
                          encoding="utf-8", errors="replace", check=check, timeout=600)


ULTIMA_SAIDA = ""


def publicar():
    montar()
    if not (SITE / ".vercel" / "project.json").exists():
        r = vercel("link", "--yes", "--project", nome_do_projeto(), check=False)
        mostrar((r.stdout + r.stderr).strip()[-400:])
    r = vercel("deploy", "--prod", "--yes", check=False)
    saida = (r.stdout + "\n" + r.stderr).strip()
    mostrar(saida[-600:])
    global ULTIMA_SAIDA
    ULTIMA_SAIDA = saida[-300:]
    return r.returncode == 0


if __name__ == "__main__":
    sys.exit(0 if publicar() else 1)
