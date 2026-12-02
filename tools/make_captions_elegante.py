"""Legendas no estilo "elegante" (referência da cliente IMO, videos/legenda-01/referencia).

  * frase curta em letra pequena (Inter 400, branca, sombra suave), revelada PALAVRA A PALAVRA
    no momento em que cada palavra é dita (fade rápido);
  * palavras-chave (--emphasis) entram GRANDES em serifa (Playfair Display), embaixo da frase
    pequena do mesmo grupo — ex.: "e o motivo não é o" / "preço.";
  * a última linha de cada grupo fica sempre na mesma altura (--y), as anteriores sobem.

Uso:
    python tools/make_captions_elegante.py videos/proj/edit/hyperframes \
        --emphasis "preço,lembrar disso" --y 63

Fontes: assets/fonts/inter-400.woff2 e assets/fonts/playfair-400.woff2 dentro do projeto
(npm pack @fontsource/inter @fontsource/playfair-display → files/*-latin-400-normal.woff2).
Escreve compositions/legendas.html e (re)monta o host no index.html via add_overlay.py.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_captions import norm  # noqa: E402


def find_emphasis(words, phrases):
    """Devolve lista de (i_ini, i_fim_exclusivo) das ocorrências de ênfase."""
    toks = [norm(w["text"]) for w in words]
    hits = []
    for p in phrases:
        at = None
        if "@" in p:  # "aroma@56" → só a ocorrência que começa a até 1 s de 56 s
            p, t = p.rsplit("@", 1)
            at = float(t)
        seq = [norm(t) for t in p.split()]
        if not seq:
            continue
        n = len(seq)
        for i in range(len(toks) - n + 1):
            if toks[i:i + n] == seq and (at is None or abs(words[i]["start"] - at) <= 1.0):
                hits.append((i, i + n))
    hits.sort()
    out, last = [], -1
    for a, b in hits:
        if a >= last:
            out.append((a, b))
            last = b
    return out


def build_groups(words, emph, max_words, max_chars, pause, breaks):
    """Grupo = {'small': [idx...], 'big': [idx...]}. Uma ênfase fecha o grupo onde está."""
    emph_start = {a: b for a, b in emph}
    toks = [norm(w["text"]) for w in words]
    break_at = {i for seq in breaks for i in range(len(toks)) if toks[i:i + len(seq)] == seq}
    groups, small = [], []
    i = 0
    while i < len(words):
        if i in emph_start:
            b = emph_start[i]
            groups.append({"small": small, "big": list(range(i, b))})
            small = []
            i = b
            continue
        if small and i in break_at:
            groups.append({"small": small, "big": []})
            small = []
        small.append(i)
        w = words[i]
        nxt = words[i + 1] if i + 1 < len(words) else None
        chars = len(" ".join(words[k]["text"] for k in small))
        nxt_is_emph = (i + 1) in emph_start
        emph_soon = nxt_is_emph or (i + 2) in emph_start  # "Primeiro, o [diagnóstico]"
        if nxt_is_emph:  # a frase pequena acompanha o destaque: só quebra em ponto final/pausa
            close = nxt["start"] - w["end"] >= pause * 2 or w["text"][-1] in ".?!"
        else:
            close = (nxt is None or w["text"][-1] in ".?!;:" or (w["text"][-1] == "," and not emph_soon)
                     or nxt["start"] - w["end"] >= pause
                     or len(small) >= max_words or chars + 1 + len(nxt["text"]) > max_chars)
        if close:
            groups.append({"small": small, "big": []})
            small = []
        i += 1
    if small:
        groups.append({"small": small, "big": []})
    # palavra curtinha sozinha: junta ao grupo anterior (se ele não tem destaque)
    merged = []
    for g in groups:
        if (merged and not g["big"] and len(g["small"]) == 1 and len(words[g["small"][0]]["text"]) <= 3
                and not merged[-1]["big"] and words[merged[-1]["small"][-1]]["text"][-1] not in ".?!"):
            merged[-1]["small"] += g["small"]
            continue
        merged.append(g)
    return merged


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("--emphasis", default="", help="palavras/expressões que entram grandes em serifa; \"x@t\" = só a ocorrência perto de t s")
    ap.add_argument("--break", dest="breaks", default="", help="força quebra de grupo antes destas expressões")
    ap.add_argument("--y", type=float, default=63.0, help="centro da ÚLTIMA linha, %% da altura")
    ap.add_argument("--size", type=int, default=0, help="letra pequena, px (0 = 3.9%% da largura)")
    ap.add_argument("--big", type=int, default=0, help="letra grande, px (0 = 11%% da largura)")
    ap.add_argument("--width", type=float, default=72.0, help="largura máxima, %% da tela")
    ap.add_argument("--max-words", type=int, default=6)
    ap.add_argument("--max-chars", type=int, default=30)
    ap.add_argument("--pause", type=float, default=0.30)
    ap.add_argument("--color", default="#FFFFFF")
    ap.add_argument("--shadow", type=float, default=1.0, help="força da sombra (1 = suave; 1.4 p/ fundos claros)")
    args = ap.parse_args()

    hf = args.hf_dir.resolve()
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    root_dur = float(re.search(r'data-composition-id="main" data-start="0" data-duration="([\d.]+)"', page).group(1))
    words = [w for w in json.loads((hf / "assets" / "words.json").read_text()) if w["text"].strip()]

    emph = find_emphasis(words, args.emphasis.split(","))
    breaks = [[norm(t) for t in b.split()] for b in args.breaks.split(",") if b.strip()]
    groups = build_groups(words, emph, args.max_words, args.max_chars, args.pause, breaks)

    small_px = args.size or round(W * 0.039)
    big_px = args.big or round(W * 0.11)
    max_w = round(W * args.width / 100)
    y_last = H * args.y / 100

    # janelas: abre 0.05 s antes da 1ª palavra; fecha no próximo grupo se a pausa for curta
    spans = []
    for g in groups:
        idx = g["small"] + g["big"]
        spans.append([max(0.0, words[idx[0]]["start"] - 0.05), words[idx[-1]]["end"]])
    for gi in range(len(spans)):
        nxt = spans[gi + 1][0] if gi + 1 < len(spans) else root_dur
        end = spans[gi][1] + (0.6 if groups[gi]["big"] else 0.35)
        if nxt - spans[gi][1] < 0.7:
            end = nxt
        spans[gi] = [round(spans[gi][0], 3), round(min(end, nxt, root_dur), 3)]

    k = args.shadow
    shadow = (f"0 2px {round(14 * k)}px rgba(0,0,0,{min(.45 * k, .9):.2f}), "
              f"0 1px {round(3 * k)}px rgba(0,0,0,{min(.30 * k, .8):.2f})")
    groups_html, js = [], []
    for gi, (g, (s, e)) in enumerate(zip(groups, spans)):
        gid = f"cap-{gi}"
        parts = []
        if g["small"]:
            ws = []
            for k in g["small"]:
                ws.append(f'<span id="{gid}-w{k}" class="w">{html.escape(words[k]["text"])}</span>')
                js.append(f'tl.fromTo("#{gid}-w{k}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.16, ease: "power1.out" }}, '
                          f'{max(s, words[k]["start"] - 0.03):.3f});')
            parts.append(f'<div class="sm">{" ".join(ws)}</div>')
        if g["big"]:
            ws = []
            for k in g["big"]:
                ws.append(f'<span id="{gid}-w{k}" class="w">{html.escape(words[k]["text"])}</span>')
                js.append(f'tl.fromTo("#{gid}-w{k}", {{ opacity: 0, y: 22, scale: 0.96 }}, '
                          f'{{ opacity: 1, y: 0, scale: 1, duration: 0.32, ease: "power3.out" }}, '
                          f'{max(s, words[k]["start"] - 0.06):.3f});')
            parts.append(f'<div class="bg">{" ".join(ws)}</div>')
        js.append(f'tl.to("#{gid}-in", {{ opacity: 0, duration: 0.12, ease: "power1.in" }}, {max(s, e - 0.12):.3f});')
        # base do bloco: centro da última linha em y_last
        last_h = big_px * 0.98 if g["big"] else small_px * 1.3
        bottom = round(H - (y_last + last_h / 2))
        groups_html.append(
            f'    <div id="{gid}" class="clip grp" data-start="{s}" data-duration="{round(e - s, 3)}" data-track-index="0" '
            f'style="bottom: {bottom}px"><div id="{gid}-in" class="in">{"".join(parts)}</div></div>')

    comp = f"""<!-- Legendas "elegante" geradas por tools/make_captions_elegante.py — edite o texto aqui ou rode o script de novo. -->
<template>
  <style>
    @font-face {{ font-family: "InterCap"; font-weight: 400; src: url("assets/fonts/inter-400.woff2") format("woff2"); }}
    @font-face {{ font-family: "PlayfairCap"; font-weight: 400; src: url("assets/fonts/playfair-400.woff2") format("woff2"); }}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    .grp {{ position: absolute; left: 0; width: {W}px; display: flex; justify-content: center; overflow: visible; }}
    .in {{ max-width: {max_w}px; text-align: center; color: {args.color}; text-shadow: {shadow}; }}
    .sm {{ font-family: "InterCap", sans-serif; font-weight: 400; font-size: {small_px}px; line-height: 1.3;
      letter-spacing: -0.005em; }}
    .bg {{ font-family: "PlayfairCap", serif; font-weight: 400; font-size: {big_px}px; line-height: 0.98;
      letter-spacing: -0.01em; margin-top: {round(small_px * 0.05)}px; }}
    .w {{ display: inline-block; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="legendas" data-width="{W}" data-height="{H}" data-layout-allow-caption-zone>
{chr(10).join(groups_html)}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + '      ').join(js)}
      window.__timelines["legendas"] = tl;
    }})();
  </script>
</template>
"""
    out = hf / "compositions" / "legendas.html"
    subprocess.run([sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf), "--remove", "legendas"],
                   check=True, stdout=subprocess.DEVNULL)
    out.write_text(comp)
    subprocess.run([sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf), "legendas", "legendas",
                    "0", str(root_dur), "--custom", "--kind", "captions"], check=True)

    print(f"{len(groups)} grupos, {len(emph)} destaques, pequena {small_px}px / grande {big_px}px, última linha em {args.y:.0f}%")
    for g, (s, e) in zip(groups, spans):
        sm = " ".join(words[k]["text"] for k in g["small"])
        bg = " ".join(words[k]["text"] for k in g["big"])
        print(f"  {s:6.2f}-{e:6.2f}  {sm}" + (f"  ⟶  [{bg}]" if bg else ""))


if __name__ == "__main__":
    main()
