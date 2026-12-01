"""Check-ins abertos de EMBARQUE nas fazendas (BI 'Painel Checkin', página 'Pátio agora').

A tabela 'Check-ins abertos (mais antigos primeiro)' tem 9 colunas: Fazenda | Tipo | Placa | Motorista | Empresa | OS / NF |
Pesagem (código) | Entrada | Aberto há (h). Células vazias vêm como espaço duro, então cada linha tem sempre 9 campos.
O painel cruza estes caminhões com os contratos de grãos ativos de cada fazenda (pela empresa = cliente do contrato).
"""
import re

from extracoes import abrir_pagina, frame_relatorio, ler_tabela

TIPOS = ("Embarque", "Desembarque", "Prestador")


def _linhas_primeira_tabela(fr):
    """Só a tabela de check-ins (a 1ª da página); a de OS abertas, ao lado, tem outro formato."""
    try:
        t = fr.locator(".tableEx").first.inner_text()
    except Exception:
        return []
    partes = [p.strip() for p in t.replace("\xa0", " ").split("\n")]
    out, i = [], 0
    while i < len(partes):
        if partes[i] == "Selecionar Linha" and i + 9 < len(partes) + 1:
            out.append(tuple(partes[i + 1:i + 10]))
            i += 9
        i += 1
    return out


def checkins_abertos(page, esperar):
    abrir_pagina(page, "Pátio agora", esperar)
    fr = frame_relatorio(page)
    linhas = ler_tabela(page, 9, extrator=_linhas_primeira_tabela)
    out = []
    for faz, tipo, placa, mot, emp, _osnf, pes, entrada, horas in linhas:
        if tipo not in TIPOS or not re.fullmatch(r"\d\d/\d\d/\d{4} \d\d:\d\d", entrada):
            continue
        if tipo != "Embarque":
            continue
        out.append({"fazenda": faz, "placa": placa, "motorista": mot, "empresa": emp, "pesagem": pes,
                    "entrada": entrada, "horas": float(horas.replace(".", "").replace(",", ".")) if re.fullmatch(r"-?[\d.]+,\d+", horas) else None})
    print(f"  checkin: {len(linhas)} abertos lidos, {len(out)} de embarque", flush=True)
    return out
