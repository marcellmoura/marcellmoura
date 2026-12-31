"""Desenha a cobrinha que percorre as contribuições do último ano.

Uso: python3 scripts/cobrinha.py calendario.json pasta-de-saida
"""
import json
import sys
from collections import deque
from pathlib import Path

CASA, VAO, MARGEM, CORPO, PASSO = 12, 4, 16, 5, 0.09
LADO = CASA + VAO
TEMAS = {
    "claro": (["#E8EDFC", "#C3D0FA", "#8FA4EF", "#5570DC", "#233FC4"], "#F5B52E"),
    "escuro": (["#161B22", "#22307A", "#3450CF", "#6C85EE", "#A9B9F1"], "#F5B52E"),
}
NIVEIS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def caminho(cheias, colunas):
    """Vai sempre à contribuição mais próxima, sem passar por cima do próprio corpo."""
    trilha = [(-CORPO + i, 0) for i in range(CORPO)]
    faltam, comida = set(cheias), {}
    while faltam:
        fila, visto, achou = deque([(trilha[-1], ())]), {trilha[-1], *trilha[-CORPO:]}, None
        while fila:
            casa, passos = fila.popleft()
            if casa in faltam:
                achou = passos
                break
            for dx, dy in ((1, 0), (0, 1), (0, -1), (-1, 0)):
                nova = (casa[0] + dx, casa[1] + dy)
                if -1 <= nova[0] <= colunas and -1 <= nova[1] <= 7 and nova not in visto:
                    visto.add(nova)
                    fila.append((nova, passos + (nova,)))
        if achou is None:
            break
        for casa in achou:
            trilha.append(casa)
            if casa in faltam:
                faltam.discard(casa)
                comida[casa] = len(trilha) - 1
    x, y = trilha[-1]
    trilha += [(i, y) for i in range(x + 1, colunas + CORPO + 1)]
    return trilha, comida


def desenhar(semanas, tema):
    cores, cobra = TEMAS[tema]
    casas = {(x, d["weekday"]): NIVEIS.index(d["contributionLevel"])
             for x, s in enumerate(semanas) for d in s["contributionDays"]}
    trilha, comida = caminho([c for c, n in casas.items() if n], len(semanas))
    total = len(trilha) + CORPO + 12
    pct = lambda i: f"{100 * i / total:.2f}%"
    px = lambda c: f"translate({c[0] * LADO}px,{c[1] * LADO}px)"
    # só as curvas viram quadros da animação
    quadros = [i for i in range(len(trilha)) if i in (0, len(trilha) - 1) or
               (trilha[i][0] - trilha[i - 1][0], trilha[i][1] - trilha[i - 1][1]) !=
               (trilha[i + 1][0] - trilha[i][0], trilha[i + 1][1] - trilha[i][1])]
    css = [f"rect{{rx:3px}}.c{{animation:{total * PASSO:.1f}s linear infinite both}}",
           "@keyframes anda{" + "".join(f"{pct(i)}{{transform:{px(trilha[i])}}}" for i in quadros) +
           f"100%{{transform:{px(trilha[-1])}}}}}",
           f".s{{fill:{cobra};animation-name:anda}}",
           "@media (prefers-reduced-motion:reduce){.c{animation:none!important}.s{display:none}}"]
    corpo = []
    for (x, y), nivel in casas.items():
        extra = ""
        if (x, y) in comida:
            i, nome = comida[x, y], f"k{x}-{y}"
            css.append(f"@keyframes {nome}{{0%,{pct(i)}{{fill:{cores[nivel]}}}{pct(i + .5)},98%{{fill:{cores[0]}}}100%{{fill:{cores[nivel]}}}}}")
            extra = f' class="c" style="animation-name:{nome}"'
        corpo.append(f'<rect{extra} x="{x * LADO}" y="{y * LADO}" width="{CASA}" height="{CASA}" fill="{cores[nivel]}"/>')
    for k in range(CORPO):
        folga = k * .8
        corpo.append(f'<rect class="c s" style="animation-delay:{k * PASSO:.2f}s" x="{folga}" y="{folga}" '
                     f'width="{CASA - 2 * folga}" height="{CASA - 2 * folga}"/>')
    larg, alt = len(semanas) * LADO - VAO + 2 * MARGEM, 7 * LADO - VAO + 2 * MARGEM
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-MARGEM} {-MARGEM} {larg} {alt}" width="{larg}" height="{alt}">'
            f'<style>{"".join(css)}</style>{"".join(corpo)}</svg>')


if __name__ == "__main__":
    dados = json.loads(Path(sys.argv[1]).read_text())
    semanas = dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    saida = Path(sys.argv[2])
    saida.mkdir(parents=True, exist_ok=True)
    for tema in TEMAS:
        (saida / f"cobrinha-{tema}.svg").write_text(desenhar(semanas, tema))
