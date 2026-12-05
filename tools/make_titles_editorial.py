"""Títulos do estilo "Editorial de Autoridade" (HyperFrames).

Elegante e sóbrio: texto branco, sem cor de destaque, uma palavra-chave por vez no alto da
tela (sempre acima da cabeça). Dois tipos, alternados (o último é sempre um destaque):

  leve      Poppins Light 300 · 88 px · minúsculas · centro a 22 % da altura.
            Entra com fade + desfoque (0,2 s) exatamente na palavra falada; dura 0,8–1,5 s.
  destaque  frase de apoio em Work Sans 400 · 38 px · +0,06 em (entra quando começa a ser dita)
            + palavra em Poppins Bold 700 · 103 px (entra quando é dita, 0,5–1,2 s depois)
            + sublinhado azul-marinho #233045, 3 px, 65 % da palavra, desenhado da esquerda (0,45 s).
            Dura 1,5–2,2 s. Palavra longa: a fonte reduz para caber em 80 % da largura.
  Saída: 0,18 s. Sombra preta difusa (28–55 %) para ler sobre qualquer fundo.

Spec JSON (lista; tempos na timeline do vídeo CORTADO):
  [{"id": "t1", "tipo": "destaque", "start": 0.0, "end": 2.2, "apoio": "a mesa da",
    "palavra": "autoridade", "palavra_at": 0.97},
   {"id": "t2", "tipo": "leve", "start": 3.67, "end": 4.9, "palavra": "espaço"}]
  Opcionais: "y" (centro da palavra em % da altura), "size", "apoio_size".

Posição/tamanho padrão para todos (CLI): --y 22 --size-leve 88 --size-destaque 103 --size-apoio 38
(folha original: no alto, acima da cabeça). No colo, abaixo do queixo:
  --y 70 --size-leve 64 --size-destaque 76 --size-apoio 30

Uso:
    python tools/make_titles_editorial.py <hf_dir> titulos.json
    → imprime as faixas ocupadas, para passar em make_captions.py --exclude
Copia as fontes de estilos/editorial-autoridade/fonts para assets/fonts do projeto.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "estilos" / "editorial-autoridade" / "fonts"
NAVY = "#233045"
SHADOW = "0 2px 6px rgba(0,0,0,.28), 0 6px 26px rgba(0,0,0,.42), 0 0 60px rgba(0,0,0,.30)"

DEF = {"y": 22.0, "leve": 88, "destaque": 103, "apoio": 38}

FONTS = """
    @font-face { font-family: "PoppinsE"; font-weight: 300; src: url("assets/fonts/poppins-300-normal.woff2") format("woff2"); }
    @font-face { font-family: "PoppinsE"; font-weight: 700; src: url("assets/fonts/poppins-700-normal.woff2") format("woff2"); }
    @font-face { font-family: "WorkSansE"; font-weight: 400; src: url("assets/fonts/work-sans-400-normal.woff2") format("woff2"); }
"""


@lru_cache(maxsize=None)
def _font(name: str):
    from fontTools.ttLib import TTFont
    f = TTFont(str(FONT_DIR / name))
    return f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm


def text_width(text: str, font: str, size: float, tracking_em: float = 0.0) -> float:
    cmap, hmtx, upm = _font(font)
    w = 0.0
    for ch in text:
        g = cmap.get(ord(ch))
        w += (hmtx[g][0] if g in hmtx else upm * 0.55) / upm * size + tracking_em * size
    return w


def fit(text: str, font: str, base: int, max_w: float) -> int:
    w = text_width(text, font, base)
    return base if w <= max_w else int(base * max_w / w)


def leve(sp: dict, W: int, H: int):
    tid, s = sp["id"], sp["start"]
    word = sp["palavra"].lower()
    size = fit(word, "poppins-300-normal.woff2", sp.get("size", DEF["leve"]), W * 0.80)
    cy = H * sp.get("y", DEF["y"]) / 100
    css = f"""
    #{tid}-w {{ position: absolute; left: 0; width: {W}px; top: {cy - size * 0.62:.0f}px; text-align: center;
      font-family: "PoppinsE", sans-serif; font-weight: 300; font-size: {size}px; line-height: 1.24;
      color: #fff; white-space: nowrap; text-shadow: {SHADOW}; }}
"""
    markup = f'<div id="{tid}-w">{html.escape(word)}</div>'
    js = [f'tl.fromTo("#{tid}-w", {{ opacity: 0, filter: "blur(10px)" }}, '
          f'{{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power1.out" }}, {s:.3f});']
    return css, markup, js, [f"#{tid}-w"]


def destaque(sp: dict, W: int, H: int):
    tid, s = sp["id"], sp["start"]
    word = sp["palavra"].lower()
    apoio = sp.get("apoio", "").lower()
    size = fit(word, "poppins-700-normal.woff2", sp.get("size", DEF["destaque"]), W * 0.80)
    word_w = text_width(word, "poppins-700-normal.woff2", size)
    a_size = sp.get("apoio_size", DEF["apoio"])
    a_w = text_width(apoio, "work-sans-400-normal.woff2", a_size, 0.06)
    if a_w > W * 0.80:
        a_size = int(a_size * W * 0.80 / a_w)
    cy = H * sp.get("y", DEF["y"]) / 100
    w_top = cy - size * 0.62
    a_top = w_top - a_size * 1.05
    line_w = word_w * 0.65
    line_top = w_top + size * 1.12
    at = sp.get("palavra_at", s + 0.8)
    css = f"""
    #{tid}-a {{ position: absolute; left: 0; width: {W}px; top: {a_top:.0f}px; text-align: center;
      font-family: "WorkSansE", sans-serif; font-weight: 400; font-size: {a_size}px; letter-spacing: 0.06em;
      line-height: 1.2; color: #fff; white-space: nowrap; text-shadow: {SHADOW}; }}
    #{tid}-w {{ position: absolute; left: 0; width: {W}px; top: {w_top:.0f}px; text-align: center;
      font-family: "PoppinsE", sans-serif; font-weight: 700; font-size: {size}px; line-height: 1.24;
      color: #fff; white-space: nowrap; text-shadow: {SHADOW}; }}
    #{tid}-u {{ position: absolute; left: {(W - line_w) / 2:.0f}px; width: {line_w:.0f}px; top: {line_top:.0f}px;
      height: 3px; background: {NAVY}; transform-origin: 0 50%; }}
"""
    markup = (f'<div id="{tid}-a">{html.escape(apoio)}</div><div id="{tid}-w">{html.escape(word)}</div>'
              f'<div id="{tid}-u"></div>')
    js = []
    if apoio:
        js.append(f'tl.fromTo("#{tid}-a", {{ opacity: 0, filter: "blur(8px)" }}, '
                  f'{{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power1.out" }}, {s:.3f});')
    js.append(f'tl.fromTo("#{tid}-w", {{ opacity: 0, filter: "blur(10px)" }}, '
              f'{{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power1.out" }}, {at:.3f});')
    js.append(f'tl.fromTo("#{tid}-u", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.45, ease: "power2.out" }}, {at + 0.12:.3f});')
    return css, markup, js, [f"#{tid}-a", f"#{tid}-w", f"#{tid}-u"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--y", type=float, default=22.0, help="centro da palavra, %% da altura")
    ap.add_argument("--size-leve", type=int, default=88)
    ap.add_argument("--size-destaque", type=int, default=103)
    ap.add_argument("--size-apoio", type=int, default=38)
    args = ap.parse_args()
    DEF.update(y=args.y, leve=args.size_leve, destaque=args.size_destaque, apoio=args.size_apoio)

    hf = args.hf_dir.resolve()
    (hf / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for f in FONT_DIR.glob("*.woff2"):
        shutil.copy2(f, hf / "assets" / "fonts" / f.name)
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    specs = json.loads(args.spec.read_text())

    for sp in specs:
        tid, s0 = sp["id"], sp["start"]
        css, markup, js, targets = (destaque if sp.get("tipo") == "destaque" else leve)(sp, W, H)
        dur = round(sp["end"] - s0, 3)
        js.append(f'tl.to({json.dumps(", ".join(targets))}, {{ opacity: 0, duration: 0.18, ease: "power1.in" }}, '
                  f'{sp["end"] - 0.18:.3f});')
        js = [re.sub(r"\}, (\d+\.\d+)\);$", lambda m: f"}}, {float(m.group(1)) - s0:.3f});", j) for j in js]
        comp = f"""<!-- Título editorial gerado por tools/make_titles_editorial.py ({sp.get('tipo', 'leve')}) -->
<template>
  <style>
{FONTS}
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
        print(f"  {s0:6.2f}-{sp['end']:6.2f}  {sp.get('tipo', 'leve'):8s} "
              f"{(sp.get('apoio', '') + ' / ') if sp.get('apoio') else ''}{sp['palavra']}")
    print("--exclude " + ",".join(f"{sp['start']:.2f}-{sp['end']:.2f}" for sp in specs))


if __name__ == "__main__":
    main()
