#!/usr/bin/env python3
"""Gera a animação do README: o personagem do portfólio atira nos quadrados
do gráfico de contribuições, como em Space Invaders.

Saída: invaders-dark.svg e invaders-light.svg (SVG com animação em CSS, sem
JavaScript, para funcionar dentro de <img>). Só usa a biblioteca padrão.

No GitHub Actions:  GITHUB_TOKEN=... python3 gerar_invasores.py --out dist
Sem rede:           python3 gerar_invasores.py --json resposta.json --out dist
"""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

CONSULTA = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{
contributionCount contributionLevel weekday}}}}}}"""

NIVEIS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

TEMAS = {
    "dark": {
        "fundo": "#161a33", "grama": "#1f5447", "rua": "#1f2555", "faixa": "#6b643b",
        "vazio": "#252c56", "niveis": ["#48a857", "#6fd060", "#a8ee7c", "#ffd23f"],
        "tiro": "#47e4f2", "explosao": "#ffd23f", "faisca": "#ffffff",
        "texto": "#ffffff", "estrela": "#8f9ad6",
    },
    "light": {
        "fundo": "#f4f7ff", "grama": "#a8dba0", "rua": "#c3cbe8", "faixa": "#ffffff",
        "vazio": "#e6eaf6", "niveis": ["#4f9e3a", "#388e3c", "#2e6b3a", "#1d4a27"],
        "tiro": "#b8380c", "explosao": "#ff8c1a", "faisca": "#b8380c",
        "texto": "#21142f", "estrela": "#aab6ea",
    },
}

# Personagem do portfólio (assets/rpg/jc-*.png), pixel por pixel, 18x22.
PALETA = {
    "a": "#21142f",
    "b": "#ff54a2",
    "c": "#ffabd4",
    "d": "#ce287e",
    "e": "#603040",
    "f": "#488fff",
    "g": "#47e4f2",
    "h": "#244bb8",
    "i": "#90492f",
    "j": "#353663",
    "k": "#fff9df",
    "l": "#c7794a",
}
SPRITES = {
    "back0": [
        "..................",
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbbbbddbbbbbda..",
        ".addbbbbbbbddbda..",
        "..adbddbddbbdda...",
        "..adddddbbdddda...",
        "...aaddddddddaa...",
        ".....aeeeeeea.....",
        "....affffffffa....",
        "...affaaaaaaffa...",
        "...afaggggggafa...",
        "...ahahhhhhhaha...",
        "...aiahgggghaia...",
        "....ajjajajjaa....",
        "....ajja.ajja.....",
        "....kkkk.kkkk.....",
        "....aaaa.aaaa.....",
    ],
    "back1": [
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbbbbddbbbbbda..",
        ".addbbbbbbbddbda..",
        "..adbddbddbbdda...",
        "..adddddbbdddda...",
        "...aaddddddddaa...",
        ".....aeeeeeea.....",
        "....affffffffa....",
        "...affaaaaaaffa...",
        "...afaggggggafa...",
        "...ahahhhhhhaha...",
        "...aiahgggghaia...",
        "...ajjajjjjjaa....",
        "...ajja...ajja....",
        "...kkkk...ajja....",
        "...aaaa...kkkk....",
        "..........aaaa....",
    ],
    "back2": [
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbbbbddbbbbbda..",
        ".addbbbbbbbddbda..",
        "..adbddbddbbdda...",
        "..adddddbbdddda...",
        "...aaddddddddaa...",
        ".....aeeeeeea.....",
        "....affffffffa....",
        "...affaaaaaaffa...",
        "...afaggggggafa...",
        "...ahahhhhhhaha...",
        "...aiahgggghaia...",
        "....aajjjjajja....",
        "...ajja...ajja....",
        "...ajja...kkkk....",
        "...kkkk...aaaa....",
        "...aaaa...........",
    ],
    "front0": [
        "..................",
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbdildddillbda..",
        ".addiilllilllida..",
        "..ailiaailiaaiia..",
        "..aiiiaailiaaiea..",
        "...aaiiiiiiiiaa...",
        ".....aeeiieea.....",
        "....affakkaffa....",
        "...afffhkkhfffa...",
        "...affahkkhaffa...",
        "...ahhahkkhahha...",
        "...aliahkkhaila...",
        "....ajjajajjaa....",
        "....ajja.ajja.....",
        "....kkkk.kkkk.....",
        "....aaaa.aaaa.....",
    ],
    "front1": [
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbdildddillbda..",
        ".addiilllilllida..",
        "..ailiaailiaaiia..",
        "..aiiiaailiaaiea..",
        "...aaiiiiiiiiaa...",
        ".....aeeiieea.....",
        "....affakkaffa....",
        "...afffhkkhfffa...",
        "...affahkkhaffa...",
        "...ahhahkkhahha...",
        "...aliahkkhaila...",
        "...ajjajjjjjaa....",
        "...ajja...ajja....",
        "...kkkk...ajja....",
        "...aaaa...kkkk....",
        "..........aaaa....",
    ],
    "front2": [
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbdildddillbda..",
        ".addiilllilllida..",
        "..ailiaailiaaiia..",
        "..aiiiaailiaaiea..",
        "...aaiiiiiiiiaa...",
        ".....aeeiieea.....",
        "....affakkaffa....",
        "...afffhkkhfffa...",
        "...affahkkhaffa...",
        "...ahhahkkhahha...",
        "...aliahkkhaila...",
        "....aajjjjajja....",
        "...ajja...ajja....",
        "...ajja...kkkk....",
        "...kkkk...aaaa....",
        "...aaaa...........",
    ],
    "side0": [
        "..................",
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbddbbbbdillda..",
        ".addbdddbdilllia..",
        "..addiidiiiiaaia..",
        "..addiiiiiiiaaila.",
        "...aadeeiiiiiiaa..",
        ".....aaeeeiiaa....",
        "....aaffffffa.....",
        "...aggafffffha....",
        "...aggaffaffha....",
        "...ahhahhaffha....",
        "...aggaliaffha....",
        "....ajjajajja.....",
        "....ajja.ajja.....",
        "....kkkk.kkkk.....",
        "....aaaa.aaaa.....",
    ],
    "side1": [
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbddbbbbdillda..",
        ".addbdddbdilllia..",
        "..addiidiiiiaaia..",
        "..addiiiiiiiaaila.",
        "...aadeeiiiiiiaa..",
        ".....aaeeeiiaa....",
        "....aaffffffa.....",
        "...aggafffffha....",
        "...aggaffaffha....",
        "...ahhahhaffha....",
        "...aggaliaffha....",
        "...ajjajjjjja.....",
        "...ajja...ajja....",
        "...kkkk...ajja....",
        "...aaaa...kkkk....",
        "..........aaaa....",
    ],
    "side2": [
        ".....aaa.aaa......",
        "...aabbbabbbaa....",
        "..abccbbbbcbbba...",
        ".abcbbbbbbbbbbda..",
        ".abbbbbbbbbdbbba..",
        "adbbbddbbbdbddbda.",
        ".adbddbbbbdillda..",
        ".addbdddbdilllia..",
        "..addiidiiiiaaia..",
        "..addiiiiiiiaaila.",
        "...aadeeiiiiiiaa..",
        ".....aaeeeiiaa....",
        "....aaffffffa.....",
        "...aggafffffha....",
        "...aggaffaffha....",
        "...ahhahhaffha....",
        "...aggaliaffha....",
        "....aaajjjajja....",
        "...ajja...ajja....",
        "...ajja...kkkk....",
        "...kkkk...aaaa....",
        "...aaaa...........",
    ],
}

FONTE = {  # 3x5, uma linha por grupo
    "P": "### #.# ### #.. #..",
    "O": "### #.# #.# #.# ###",
    "N": "##. #.# #.# #.# #.#",
    "T": "### .#. .#. .#. .#.",
    "S": "### #.. ### ..# ###",
    "0": "### #.# #.# #.# ###",
    "1": ".#. ##. .#. .#. ###",
    "2": "### ..# ### #.. ###",
    "3": "### ..# ### ..# ###",
    "4": "#.# #.# ### ..# ..#",
    "5": "### #.. ### ..# ###",
    "6": "### #.. ### #.# ###",
    "7": "### ..# ..# ..# ..#",
    "8": "### #.# ### #.# ###",
    "9": "### #.# ### ..# ###",
}

LARGURA, ALTURA = 304, 94
GRADE_X, GRADE_Y, PASSO = 20, 14, 5
JOGADOR_Y = 64
CANO_X = 18          # centro do cano da arma, em coordenadas do sprite
VEL = 75.0           # velocidade do personagem (unidades por segundo)
VEL_TIRO = 150.0
ENTRADA = 0.8        # pausa antes do primeiro tiro


def buscar(login):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Falta a variável GITHUB_TOKEN.")
    pedido = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": CONSULTA, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "gerar-invasores"},
    )
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return json.load(resposta)


def calendario(dados):
    if dados.get("errors") or not (dados.get("data") or {}).get("user"):
        sys.exit(f"Resposta do GraphQL sem dados: {dados.get('errors')}")
    return dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def caminho(pixels):
    """[(x, y)] -> atributo d, juntando pixels vizinhos da mesma linha."""
    partes, linhas = [], {}
    for x, y in pixels:
        linhas.setdefault(y, []).append(x)
    for y in sorted(linhas):
        xs = sorted(linhas[y])
        inicio = anterior = xs[0]
        for x in xs[1:] + [None]:
            if x != anterior + 1:
                partes.append(f"M{inicio} {y}h{anterior - inicio + 1}v1h-{anterior - inicio + 1}z")
                inicio = x
            anterior = x
    return "".join(partes)


def sprite(nome):
    cores = {}
    for y, linha in enumerate(SPRITES[nome]):
        for x, letra in enumerate(linha):
            if letra != ".":
                cores.setdefault(PALETA[letra], []).append((x, y))
    return "".join(f'<path fill="{cor}" d="{caminho(px)}"/>' for cor, px in cores.items())


def texto(palavra, x, y, cor):
    pixels = []
    for i, letra in enumerate(palavra):
        for p, marca in enumerate(FONTE[letra].replace(" ", "")):
            if marca == "#":
                pixels.append((x + i * 4 + p % 3, y + p // 3))
    return f'<path fill="{cor}" d="{caminho(pixels)}"/>'


# invasor clássico 8x8, desenhado na metade do tamanho para caber no quadrado
def molde(linhas, y0):
    return caminho([(x, y0 + y) for y, linha in enumerate(linhas) for x, c in enumerate(linha) if c == "#"])


CORPO = molde(["...##...", "..####..", ".######.", "##.##.##", "########"], 0)
PERNAS_A = molde(["..#..#..", ".#.##.#.", "#.#..#.#"], 5)
PERNAS_B = molde([".#.##.#.", "#......#", ".#....#."], 5)


def planejar(invasores):
    """Passadas alternadas: cada uma derruba o invasor mais baixo de cada coluna."""
    colunas = {}
    for inv in invasores:
        colunas.setdefault(inv["col"], []).append(inv)
    for fila in colunas.values():
        fila.sort(key=lambda i: i["lin"])          # o último é o mais baixo

    def x_jogador(col):
        return GRADE_X + col * PASSO + 2 - CANO_X

    x = x_inicial = x_jogador(min(colunas) if colunas else 0)
    t, percurso, ordem, sentido = ENTRADA, [(0.0, x), (ENTRADA, x)], [], 1
    while any(colunas.values()):
        vivas = sorted((c for c, f in colunas.items() if f), reverse=sentido < 0)
        for col in vivas:
            alvo = colunas[col].pop()
            destino = x_jogador(col)
            t += max(abs(destino - x) / VEL, 0.07)
            x = destino
            percurso.append((t, x))
            saida = JOGADOR_Y + 6
            chegada = GRADE_Y + alvo["lin"] * PASSO + 4
            alvo.update(t_tiro=t, t_fim=t + (saida - chegada) / VEL_TIRO,
                        tiro_de=saida, tiro_ate=chegada)
            ordem.append(alvo)
        sentido = -sentido
    return ordem, percurso, x_inicial, x, t


def svg(cal, tema):
    cor = TEMAS[tema]
    semanas = cal["weeks"][-53:]
    vazios, invasores = [], []
    for col, semana in enumerate(semanas):
        for dia in semana["contributionDays"]:
            lin = dia["weekday"]
            nivel = NIVEIS.get(dia["contributionLevel"], 0)
            if dia["contributionCount"] > 0:
                invasores.append({"col": col, "lin": lin, "nivel": max(nivel, 1),
                                  "n": dia["contributionCount"]})
            else:
                vazios.append((GRADE_X + col * PASSO, GRADE_Y + lin * PASSO))

    ordem, percurso, x_inicial, x_final, t_ultimo = planejar(invasores)
    limpo = max([i["t_fim"] for i in ordem], default=ENTRADA) + 0.3
    pulo_fim = limpo + 1.6
    volta_fim = pulo_fim + max(abs(x_final - x_inicial) / VEL, 0.4)
    total = volta_fim + 0.3

    def p(t):
        return f"{min(t / total * 100, 100):.3f}%"

    css = [
        f".l{{animation-duration:{total:.2f}s;animation-iteration-count:infinite;animation-timing-function:step-end}}",
        f".m{{animation-duration:{total:.2f}s;animation-iteration-count:infinite;animation-timing-function:linear}}",
        "@keyframes w0{0%{opacity:1}25%{opacity:0}50%{opacity:1}75%{opacity:0}}",
        "@keyframes w1{0%{opacity:0}25%{opacity:1}50%{opacity:0}}",
        "@keyframes w2{0%{opacity:0}75%{opacity:1}}",
        ".w0,.w1,.w2{animation:w0 .5s step-end infinite}.w1{animation-name:w1;opacity:0}.w2{animation-name:w2;opacity:0}",
        "@keyframes la{50%{opacity:0}}@keyframes lb{0%{opacity:0}50%{opacity:1}}",
        ".la{animation:la .8s step-end infinite}.lb{opacity:0;animation:lb .8s step-end infinite}",
        "@keyframes pisca{50%{opacity:.15}}.es{animation:pisca 2.4s step-end infinite}",
    ]
    corpo = [f'<rect width="{LARGURA}" height="{ALTURA}" fill="{cor["fundo"]}"/>']

    estrelas = [(9, 6), (58, 3), (97, 9), (143, 5), (188, 10), (231, 4), (262, 8),
                (295, 12), (6, 33), (297, 41), (13, 55), (291, 60), (76, 56), (157, 59),
                (219, 55)]
    for i, (x, y) in enumerate(estrelas):
        corpo.append(f'<path class="es" style="animation-delay:-{i % 5 * 0.47:.2f}s" fill="{cor["estrela"]}" d="M{x} {y}h1v1h-1z"/>')

    corpo.append(f'<path fill="{cor["grama"]}" d="M0 85h{LARGURA}v3h-{LARGURA}z"/>')
    corpo.append(f'<path fill="{cor["rua"]}" d="M0 88h{LARGURA}v6h-{LARGURA}z"/>')
    corpo.append(f'<path fill="{cor["faixa"]}" d="' + "".join(f"M{x} 91h8v1h-8z" for x in range(6, LARGURA, 20)) + '"/>')
    if vazios:
        corpo.append(f'<path fill="{cor["vazio"]}" d="' + "".join(f"M{x} {y}h4v4h-4z" for x, y in vazios) + '"/>')

    # invasores, tiros e explosões
    tiros, explosoes = [], []
    for i, inv in enumerate(ordem):
        x, y = GRADE_X + inv["col"] * PASSO, GRADE_Y + inv["lin"] * PASSO
        tinta = cor["niveis"][inv["nivel"] - 1]
        css.append(f"@keyframes h{i}{{{p(inv['t_fim'])}{{opacity:0}}}}")
        corpo.append(
            f'<g class="l" style="animation-name:h{i}" fill="{tinta}" transform="translate({x} {y}) scale(.5)">'
            f'<path d="{CORPO}"/><path class="la" d="{PERNAS_A}"/><path class="lb" d="{PERNAS_B}"/></g>'
        )
        sobe = inv["tiro_de"] - inv["tiro_ate"]
        ini, fim = p(inv["t_tiro"]), p(inv["t_fim"])
        css.append(
            f"@keyframes b{i}{{0%{{opacity:0;transform:translateY(0)}}"
            f"{p(inv['t_tiro'] - 0.002)}{{opacity:0;transform:translateY(0)}}"
            f"{ini}{{opacity:1;transform:translateY(0)}}"
            f"{fim}{{opacity:1;transform:translateY(-{sobe}px)}}"
            f"{p(inv['t_fim'] + 0.002)},100%{{opacity:0;transform:translateY(-{sobe}px)}}}}"
        )
        tiros.append(f'<path class="m" opacity="0" style="animation-name:b{i}" d="M{x + 1} {inv["tiro_de"] - 4}h2v4h-2z"/>')
        css.append(f"@keyframes x{i}{{0%{{opacity:0}}{fim}{{opacity:1}}{p(inv['t_fim'] + 0.16)}{{opacity:0}}}}")
        explosoes.append(
            f'<g class="l" opacity="0" style="animation-name:x{i}" transform="translate({x} {y})">'
            f'<path fill="{cor["explosao"]}" d="M-1 -1h1v1h-1zM4 -1h1v1h-1zM1 1h2v2h-2zM-1 4h1v1h-1zM4 4h1v1h-1z"/>'
            f'<path fill="{cor["faisca"]}" d="M1 -2h2v1h-2zM-2 1h1v2h-1zM5 1h1v2h-1zM1 5h2v1h-2z"/></g>'
        )
    corpo.append(f'<g fill="{cor["tiro"]}">{"".join(tiros)}</g>')
    corpo.extend(explosoes)

    # placar: soma das contribuições derrubadas
    corpo.append(texto("PONTOS", GRADE_X, 5, cor["texto"]))
    pontos, soma = [(0.0, 0)], 0
    for inv in sorted(ordem, key=lambda i: i["t_fim"]):
        soma += inv["n"]
        pontos.append((inv["t_fim"], soma))
    casas = max(4, len(str(soma)))
    for casa in range(casas):
        peso = 10 ** (casas - 1 - casa)
        quadros, anterior = [], 0
        for t, valor in pontos:
            d = valor // peso % 10
            if d != anterior:
                quadros.append(f"{p(t)}{{transform:translateY(-{d * 6}px)}}")
                anterior = d
        estilo = ""
        if quadros:
            css.append(f"@keyframes d{casa}{{0%{{transform:translateY(0)}}{''.join(quadros)}}}")
            estilo = f' class="l" style="animation-name:d{casa}"'
        tira = "".join(texto(str(d), 0, d * 6, cor["texto"]) for d in range(10))
        corpo.append(f'<svg x="{GRADE_X + 28 + casa * 4}" y="5" width="3" height="5" viewBox="0 0 3 5"><g{estilo}>{tira}</g></svg>')

    # personagem: posição no eixo x, pulo de vitória e qual vista aparece
    pontos_x = percurso + [(limpo, x_final), (pulo_fim, x_final), (volta_fim, x_inicial), (total, x_inicial)]
    simples = []
    for ponto in pontos_x:
        # tira os pontos que ficam no meio de um trecho de velocidade constante
        if len(simples) > 1:
            (ta, xa), (tb, xb) = simples[-2], simples[-1]
            if abs((xb - xa) * (ponto[0] - ta) - (ponto[1] - xa) * (tb - ta)) < 1e-6:
                simples.pop()
        simples.append(ponto)
    css.append("@keyframes mv{" + "".join(f"{p(t)}{{transform:translateX({x}px)}}" for t, x in simples) + "}")

    pulos = []
    for k in range(3):
        base = limpo + 0.1 + k * 0.48
        for dt, dy in ((0, -3), (0.08, -5), (0.2, -3), (0.28, 0)):
            pulos.append(f"{p(base + dt)}{{transform:translateY({dy}px)}}")
    css.append("@keyframes pulo{0%{transform:translateY(0)}" + "".join(pulos) + "}")

    janelas = {
        "costas": f"0%{{opacity:1}}{p(limpo)}{{opacity:0}}",
        "frente": f"0%{{opacity:0}}{p(limpo)}{{opacity:1}}{p(pulo_fim)}{{opacity:0}}",
        "lado": f"0%{{opacity:0}}{p(pulo_fim)}{{opacity:1}}{p(volta_fim)}{{opacity:0}}",
        "parado": f"0%{{opacity:0}}{p(volta_fim)}{{opacity:1}}",
    }
    for nome, quadros in janelas.items():
        css.append(f"@keyframes v-{nome}{{{quadros}}}")

    def ciclo(vista):
        return "".join(
            f'<g class="w{i}"{"" if i == 0 else " opacity=\"0\""}>{sprite(vista + str(q))}</g>'
            for i, q in enumerate((0, 1, 2))
        )

    arma = (  # lançador na mão direita; o cano fica em CANO_X
        '<path fill="#21142f" d="M16 7h4v6h-4zM13 12h7v6h-7z"/>'
        '<path fill="#a9b4e8" d="M17 8h2v5h-2zM14 13h5v4h-5z"/>'
        '<path fill="#47e4f2" d="M17 6h2v2h-2zM15 14h3v1h-3z"/>'
        '<path fill="#90492f" d="M13 16h3v2h-3z"/>'
    )
    # as vistas de lado olham para a direita; espelha quando volta para a esquerda
    espelho = ' transform="translate(18 0) scale(-1 1)"' if x_inicial < x_final else ""
    corpo.append(
        f'<g class="m" style="animation-name:mv" transform="translate({x_inicial} 0)">'
        f'<g transform="translate(0 {JOGADOR_Y})">'
        f'<g class="l" style="animation-name:v-costas">{ciclo("back")}{arma}</g>'
        f'<g class="l" opacity="0" style="animation-name:v-frente"><g class="l" style="animation-name:pulo">{sprite("front0")}</g></g>'
        f'<g class="l" opacity="0" style="animation-name:v-lado"><g{espelho}>{ciclo("side")}</g></g>'
        f'<g class="l" opacity="0" style="animation-name:v-parado">{sprite("back0")}{arma}</g>'
        "</g></g>"
    )

    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    rotulo = ("Personagem em pixel art atirando nos quadrados do gráfico de "
              "contribuições, como em Space Invaders")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="912" height="{ALTURA * 3}" '
        f'viewBox="0 0 {LARGURA} {ALTURA}" shape-rendering="crispEdges" role="img" aria-label="{rotulo}">'
        f"<title>{rotulo}</title><style>{''.join(css)}</style>{''.join(corpo)}</svg>\n"
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "JCsvg"))
    ap.add_argument("--json", help="usa uma resposta salva do GraphQL em vez de consultar")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    dados = json.loads(Path(args.json).read_text()) if args.json else buscar(args.user)
    cal = calendario(dados)
    saida = Path(args.out)
    saida.mkdir(parents=True, exist_ok=True)
    for tema in TEMAS:
        arquivo = saida / f"invaders-{tema}.svg"
        arquivo.write_text(svg(cal, tema), encoding="utf-8")
        print(f"{arquivo}: {arquivo.stat().st_size} bytes")


if __name__ == "__main__":
    main()
