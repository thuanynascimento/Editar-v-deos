"""Títulos do estilo "Editorial de Autoridade" (HyperFrames).

Dois tipos (folha de estilo em estilos/editorial-autoridade/README.md):
  * leve      — Poppins Light 300, 88 px, branco, minúsculas, centro a 22% da altura.
                Uma palavra/expressão forte isolada. Duração 0,8–1,5 s.
  * destaque  — frase de apoio (Work Sans 400, 38 px, +0,06 em) entra quando começa a ser dita;
                a palavra (Poppins Bold 700, 103 px) entra 0,5–1,2 s depois, NA palavra falada;
                sublinhado azul-marinho #233045, 3 px, 65% da largura da palavra, desenha da
                esquerda em 0,45 s. Duração 1,5–2,2 s.
  Entrada: fade + desfoque 0,2 s. Saída: 0,18 s. Sombra escura difusa. Palavra longa reduz para
  caber em 80% da largura.

Spec JSON (lista; tempos na timeline do vídeo CORTADO):
  [{"tipo": "leve", "texto": "30 segundos", "at": 3.58, "fim": 5.0},
   {"tipo": "destaque", "apoio": "ou pelo", "apoio_at": 8.32, "texto": "valor", "at": 8.96, "fim": 10.7,
    "y": 20}]
  y = centro vertical da palavra em % da altura (padrão 22). Título sempre ACIMA da cabeça.

Uso:
    python tools/make_titles_editorial.py <hf_dir> titulos.json
Imprime as faixas ocupadas por títulos, para esconder a legenda nelas:
    python tools/make_captions.py <hf_dir> ... --exclude "<faixas>"
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "estilos" / "editorial-autoridade" / "fonts"
FONTS = {"poppins-300": "poppins-300-normal.woff2", "poppins-700": "poppins-700-normal.woff2",
         "work-sans-400": "work-sans-400-normal.woff2", "inter-500": "inter-500-normal.woff2"}
NAVY = "#233045"
SHADOW = "0 2px 20px rgba(0,0,0,.42), 0 1px 4px rgba(0,0,0,.28)"

_fonts: dict[str, TTFont] = {}


def text_width(text: str, font: str, size: float, tracking_em: float = 0.0) -> float:
    f = _fonts.setdefault(font, TTFont(str(FONT_DIR / FONTS[font])))
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    adv = sum(hmtx[cmap.get(ord(c), cmap.get(ord("?")))][0] for c in text)
    return adv / upm * size + tracking_em * size * len(text)


def fit(text: str, font: str, size: float, max_w: float) -> int:
    w = text_width(text, font, size)
    return int(size if w <= max_w else size * max_w / w)


def build(sp: dict, W: int, H: int, sizes=(88, 103, 38)):
    tid, s, e = sp["id"], sp["start"], sp["end"]
    cy = H * sp.get("y", 22) / 100
    max_w = W * 0.80
    css, js = [], []
    shown = []
    if sp["tipo"] == "leve":
        size = fit(sp["texto"], "poppins-300", sp.get("size", sizes[0]), max_w)
        css.append(f"#{tid}-p {{ position: absolute; left: 0; width: {W}px; top: {cy - size * 0.62:.0f}px; text-align: center;"
                   f" font-family: 'PoppinsE'; font-weight: 300; font-size: {size}px; line-height: 1.24; color: #fff;"
                   f" white-space: nowrap; text-shadow: {SHADOW}; opacity: 0; }}")
        markup = f'<div id="{tid}-p">{html.escape(sp["texto"].lower())}</div>'
        shown.append((f"#{tid}-p", sp["at"]))
    else:
        size = fit(sp["texto"], "poppins-700", sp.get("size", sizes[1]), max_w)
        word_w = text_width(sp["texto"], "poppins-700", size)
        a_size = sp.get("apoio_size", sizes[2])
        top_p = cy - size * 0.62
        css.append(f"#{tid}-a {{ position: absolute; left: 0; width: {W}px; top: {top_p - a_size * 1.25:.0f}px; text-align: center;"
                   f" font-family: 'WorkSansE'; font-weight: 400; font-size: {a_size}px; letter-spacing: 0.06em; line-height: 1.2;"
                   f" color: #fff; white-space: nowrap; text-shadow: {SHADOW}; opacity: 0; }}")
        css.append(f"#{tid}-p {{ position: absolute; left: 0; width: {W}px; top: {top_p:.0f}px; text-align: center;"
                   f" font-family: 'PoppinsE'; font-weight: 700; font-size: {size}px; line-height: 1.24; color: #fff;"
                   f" white-space: nowrap; text-shadow: {SHADOW}; opacity: 0; }}")
        ul_w = word_w * 0.65
        css.append(f"#{tid}-u {{ position: absolute; left: {(W - ul_w) / 2:.0f}px; width: {ul_w:.0f}px; height: 3px;"
                   f" top: {top_p + size * 1.24 + 2:.0f}px; background: {NAVY}; transform-origin: 0 50%;"
                   f" transform: scaleX(0); box-shadow: 0 0 8px rgba(255,255,255,.18); }}")
        markup = (f'<div id="{tid}-a">{html.escape(sp["apoio"].lower())}</div>'
                  f'<div id="{tid}-p">{html.escape(sp["texto"].lower())}</div><div id="{tid}-u"></div>')
        shown += [(f"#{tid}-a", sp["apoio_at"]), (f"#{tid}-p", sp["at"])]
        js.append(f'tl.fromTo("#{tid}-u", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.45, ease: "power2.out" }}, {sp["at"] + 0.12:.3f});')
    for sel, t in shown:
        js.append(f'tl.fromTo("{sel}", {{ opacity: 0, filter: "blur(10px)" }}, '
                  f'{{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power1.out" }}, {t:.3f});')
    js.append(f'tl.to("#{tid}-box", {{ opacity: 0, duration: 0.18, ease: "power1.in" }}, {e - 0.18:.3f});')
    markup = f'<div id="{tid}-box" style="position:absolute;inset:0">{markup}</div>'
    return "\n    ".join(css), markup, js


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--tamanhos", default="88,103,38", help="px de leve,palavra destaque,apoio (padrão da folha)")
    ap.add_argument("--y", type=float, default=None, help="centro da palavra em %% da altura para TODOS os títulos")
    args = ap.parse_args()
    sizes = tuple(int(v) for v in args.tamanhos.split(","))

    hf = args.hf_dir.resolve()
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    (hf / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for fn in FONTS.values():
        shutil.copy(FONT_DIR / fn, hf / "assets" / "fonts" / fn)
    faces = (
        '@font-face { font-family: "PoppinsE"; font-weight: 300; src: url("assets/fonts/poppins-300-normal.woff2") format("woff2"); }\n'
        '    @font-face { font-family: "PoppinsE"; font-weight: 700; src: url("assets/fonts/poppins-700-normal.woff2") format("woff2"); }\n'
        '    @font-face { font-family: "WorkSansE"; font-weight: 400; src: url("assets/fonts/work-sans-400-normal.woff2") format("woff2"); }')

    specs = json.loads(args.spec.read_text())
    ranges = []
    for i, sp in enumerate(specs):
        sp.setdefault("id", f"tit-{i:02d}")
        sp["start"] = round((sp["apoio_at"] if sp["tipo"] == "destaque" else sp["at"]) - 0.04, 3)
        sp["end"] = round(sp["fim"], 3)
        if args.y is not None:
            sp["y"] = args.y
        css, markup, js = build(sp, W, H, sizes)
        s0, tid = sp["start"], sp["id"]
        js = [re.sub(r"\}, (-?\d+\.\d+)\);$", lambda m: f"}}, {max(0.0, float(m.group(1)) - s0):.3f});", j) for j in js]
        dur = round(sp["end"] - s0, 3)
        comp = f"""<!-- Título gerado por tools/make_titles_editorial.py ({sp['tipo']}) -->
<template>
  <style>
    {faces}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    {css}
  </style>
  <div id="root" data-composition-id="{tid}" data-width="{W}" data-height="{H}" data-layout-allow-overflow>
    <div id="{tid}-clip" class="clip" data-start="0" data-duration="{dur}" data-track-index="0">{markup}</div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + '      ').join(js)}
      window.__timelines["{tid}"] = tl;
    }})();
  </script>
</template>
"""
        subprocess.run([sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf), "--remove", tid],
                       stdout=subprocess.DEVNULL)
        (hf / "compositions" / f"{tid}.html").write_text(comp)
        subprocess.run([sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf), "x", tid,
                        str(s0), str(dur), "--custom"], check=True, stdout=subprocess.DEVNULL)
        ranges.append(f"{s0:.2f}-{sp['end']:.2f}")
        print(f"  {s0:6.2f}-{sp['end']:6.2f}  {sp['tipo']:8s} {sp.get('apoio', '')!s:>24}  {sp['texto']}")
    print("--exclude \"" + ",".join(ranges) + "\"")


if __name__ == "__main__":
    main()
