"""Vigia: publica o painel no Vercel sempre que os arquivos mudam (depois de cada coleta, de cada cotação ou de um ajuste).

Por que existe: a CLI do Vercel não enxerga o login do usuário quando roda dentro da tarefa agendada do coletor
("Logged out"), mas funciona numa sessão normal. Este vigia roda na sessão do usuário (atalho na pasta Inicializar do
Windows) e faz a publicação por lá.

- Confere os arquivos da pasta OFICIAL do painel (a do SharePoint, ver publicar_vercel.origem) a cada 30 s; se algum mudou, espera 25 s (a coleta ainda pode estar gravando/copiando) e publica.
- No máximo 1 publicação a cada 10 min (as cotações mudam o mercado.js toda hora); mudanças no meio do intervalo esperam.
- Se a publicação falhar, tenta de novo em 5 min.
- Uma instância só (porta local 48123). Log em coletor/vigia_vercel.log.
- Rodar à mão: python coletor\\vigia_vercel.py   (ou pythonw para sem janela)
"""
import socket
import sys
import time
from datetime import datetime
from pathlib import Path

import publicar_vercel

RAIZ = Path(__file__).resolve().parent.parent
LOG = Path(__file__).resolve().parent / "vigia_vercel.log"
ARQUIVOS = publicar_vercel.ARQUIVOS
CONFERIR_S, ASSENTAR_S, INTERVALO_MIN_S, REPETIR_S = 30, 25, 600, 300


def log(msg):
    linha = f"{datetime.now():%d/%m %H:%M:%S} {msg}"
    try:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(linha + "\n")
    except OSError:
        pass
    print(linha, flush=True)


def assinatura():
    out = []
    for a in ARQUIVOS:
        p = publicar_vercel.origem() / a
        try:
            st = p.stat()
            out.append((a, st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((a, 0, 0))
    return tuple(out)


def main():
    trava = socket.socket()
    try:
        trava.bind(("127.0.0.1", 48123))             # segunda instância encontra a porta ocupada e sai
    except OSError:
        print("vigia já está rodando"); return
    log("vigia iniciado")
    publicada = None                                  # assinatura da última publicação bem-sucedida
    ultima_tentativa = 0.0
    while True:
        try:
            sig = assinatura()
            agora = time.time()
            espera = (REPETIR_S if publicada is None and ultima_tentativa else INTERVALO_MIN_S)
            if sig != publicada and agora - ultima_tentativa >= espera:
                time.sleep(ASSENTAR_S)
                sig = assinatura()                    # pega o estado depois de assentar
                ultima_tentativa = time.time()
                ok = publicar_vercel.publicar()
                if ok:
                    publicada = sig
                    log("publicado no Vercel")
                else:
                    log("FALHA ao publicar; tenta de novo em 5 min | " + " ".join(publicar_vercel.ULTIMA_SAIDA.split())[-160:])
                    publicada = None
        except Exception as e:                        # o vigia nunca cai
            log("erro: " + str(e)[:150])
        time.sleep(CONFERIR_S)


if __name__ == "__main__":
    main()
