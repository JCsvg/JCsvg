#!/usr/bin/env python3
"""Tira a barra de progresso que o Platane/snk desenha embaixo do grid.

A barra sao os <rect class="u uN"> e as regras CSS .u, .u.uN e @keyframes uN.
Depois de remover, o viewBox e o height sao recalculados a partir do que
sobrou (celulas do grid e caminho da cobrinha), com 16 px de margem embaixo,
a mesma que o snk deixa em cima.

Falha segura: se o formato nao for o esperado, escreve um aviso e deixa o
arquivo como esta. Sai sempre com 0 para nao derrubar a publicacao.
"""
import re
import sys

MARGEM = 16  # um passo de celula do snk

RECT_BARRA = re.compile(r'<rect class="u(?: [^"]*)?"[^>]*/>')
CSS_BARRA = [
    re.compile(r'(?<![\w-])\.u\{[^{}]*\}'),
    re.compile(r'\.u\.u[0-9a-z]+\{[^{}]*\}'),
    re.compile(r'@keyframes u[0-9a-z]+\{(?:[^{}]*\{[^{}]*\})*\}'),
]
SVG_TAG = re.compile(r'<svg\b[^>]*>')
VIEWBOX = re.compile(r'viewBox="([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)"')
HEIGHT = re.compile(r'(?<![\w-])height="[-\d.]+"')
CELULA_Y = re.compile(r'<rect class="c[^"]*"[^>]*?\by="([-\d.]+)"')
COBRA_Y = re.compile(r'translate\([-\d.]+px,\s*([-\d.]+)px\)')


def aviso(arq, msg):
    print(f"::warning::tirar_barra: {arq}: {msg}; arquivo mantido sem alteracao",
          file=sys.stderr)


def processar(arq):
    try:
        with open(arq, encoding="utf-8") as f:
            svg = f.read()
    except OSError as e:
        aviso(arq, f"nao abriu ({e})")
        return

    rects = RECT_BARRA.findall(svg)
    regras = [p for p in CSS_BARRA if p.search(svg)]
    if not rects or len(regras) != len(CSS_BARRA):
        aviso(arq, "barra nao encontrada (o snk mudou o formato ou ja foi tirada)")
        return

    tag = SVG_TAG.search(svg)
    vb = VIEWBOX.search(tag.group(0)) if tag else None
    cel = [float(y) for y in CELULA_Y.findall(svg)]
    cob = [float(y) for y in COBRA_Y.findall(svg)]
    if not vb or not cel or not cob:
        aviso(arq, "viewBox, grid ou cobrinha nao encontrados")
        return

    x, y, w, h = (float(v) for v in vb.groups())
    # celula ocupa 16 px de passo (12 de quadrado + folga); cobrinha idem
    fundo = max(max(cel), max(cob)) + 16 + MARGEM
    novo_h = min(fundo - y, h)  # nunca aumenta

    novo = RECT_BARRA.sub("", svg)
    for p in CSS_BARRA:
        novo = p.sub("", novo)
    num = lambda v: f"{v:g}"
    nova_tag = VIEWBOX.sub(
        f'viewBox="{num(x)} {num(y)} {num(w)} {num(novo_h)}"', tag.group(0), 1)
    nova_tag = HEIGHT.sub(f'height="{num(novo_h)}"', nova_tag, 1)
    novo = novo.replace(tag.group(0), nova_tag, 1)

    if 'class="s' not in novo or 'class="c' not in novo:
        aviso(arq, "resultado sem grid ou sem cobrinha")
        return

    with open(arq, "w", encoding="utf-8") as f:
        f.write(novo)
    print(f"tirar_barra: {arq}: {len(rects)} rect(s) removido(s), "
          f"altura {num(h)} -> {num(novo_h)}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: tirar_barra.py arquivo.svg [...]", file=sys.stderr)
    for a in sys.argv[1:]:
        processar(a)
    sys.exit(0)
