"""Textos de palavra-chave no estilo "Elegante e natural" (folha de estilo Paula Costa).

Dois níveis (seção 4 da folha de estilo):
  B. conceito  — 1 palavra, Poppins 300, 90 px, branca, minúscula, y 72–75 %.
                 blur-in (opacidade 0→1, desfoque 12→0, sobe 10 px, 0,35 s power2.out);
                 fica até o fim da palavra +0,4 s; sai com fade 0,2 s.
  C. impacto   — kicker Work Sans 400 40 px dourado (letter-spacing .04em) + palavra Poppins 700
                 105 px branca + fio dourado 3 px × 40 % da largura, 14 px abaixo. y 72 %.
                 kicker aparece primeiro (fade 0,25 s); a palavra pousa (escala .9→1, 0,3 s
                 power3.out); o fio se desenha da esquerda para a direita em 0,4 s logo depois.
Todos sem contorno, sombra suave Navy: 0 2px 12px rgba(36,51,71,.35).

Spec JSON (lista, tempos na timeline do vídeo cortado):
  [{"id": "k-autoridade", "tipo": "B", "texto": "autoridade", "start": 2.0, "at": 2.34, "end": 3.35},
   {"id": "k-30", "tipo": "C", "kicker": "há quase", "texto": "30 anos", "start": 0.0, "at": 0.46, "end": 1.9}]
  at = momento em que a palavra pousa (sílaba tônica). y opcional (% da altura).

Uso:
    python tools/make_textos_marca.py <hf_dir> textos.json
Precisa de assets/fonts/{poppins-300,poppins-700,work-sans-400}.woff2 no projeto.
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
GOLD, WHITE, OFF = "#B8A98A", "#FFFFFF", "#F5F2EE"
SHADOW = "0 2px 12px rgba(36,51,71,.35)"

FONTS = """
    @font-face { font-family: "PoppinsM"; font-weight: 300; src: url("assets/fonts/poppins-300.woff2") format("woff2"); }
    @font-face { font-family: "PoppinsM"; font-weight: 700; src: url("assets/fonts/poppins-700.woff2") format("woff2"); }
    @font-face { font-family: "WorkSansM"; font-weight: 400; src: url("assets/fonts/work-sans-400.woff2") format("woff2"); }
"""


def conceito(sp: dict, W: int, H: int):
    tid = sp["id"]
    size = sp.get("size", 90)
    cy = H * sp.get("y", 74) / 100
    color = OFF if sp.get("off_white") else WHITE
    css = f"""
    #{tid}-t {{ position: absolute; left: 0; width: {W}px; top: {int(cy - size * 0.6)}px; text-align: center;
      font-family: "PoppinsM", sans-serif; font-weight: 300; font-size: {size}px; line-height: 1.1;
      color: {color}; text-shadow: {SHADOW}; white-space: nowrap; }}
"""
    markup = f'<div id="{tid}-t">{html.escape(sp["texto"])}</div>'
    at = sp.get("at", sp["start"] + 0.35)
    t_in = max(sp["start"], at - 0.3)
    js = [
        f'tl.fromTo("#{tid}-t", {{ opacity: 0, y: 10, filter: "blur(12px)" }}, '
        f'{{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.35, ease: "power2.out" }}, {t_in:.3f});',
        f'tl.to("#{tid}-t", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {sp["end"] - 0.2:.3f});',
    ]
    return css, markup, js


def impacto(sp: dict, W: int, H: int):
    tid = sp["id"]
    big = sp["texto"]
    size = sp.get("size", 105)
    # Poppins 700: ~0.62 em por caractere; cabe em 86 % da largura
    size = int(min(size, W * 0.86 / max(1, len(big) * 0.62)))
    cy = H * sp.get("y", 75) / 100
    k_size = 40
    k_color = OFF if sp.get("kicker_off_white") else GOLD
    top = int(cy - (k_size + size * 0.9) / 2)
    rule_w = int(W * 0.40)
    css = f"""
    #{tid}-box {{ position: absolute; left: 0; top: {top}px; width: {W}px; text-align: center; }}
    #{tid}-k {{ font-family: "WorkSansM", sans-serif; font-weight: 400; font-size: {k_size}px;
      letter-spacing: 0.04em; color: {k_color}; text-shadow: {SHADOW}; line-height: 1.2; white-space: nowrap; }}
    #{tid}-w {{ font-family: "PoppinsM", sans-serif; font-weight: 700; font-size: {size}px;
      line-height: 0.9; color: {WHITE}; text-shadow: {SHADOW}; white-space: nowrap; margin-top: 4px; }}
    #{tid}-r {{ width: {rule_w}px; height: 3px; background: {GOLD}; margin: 14px auto 0; transform-origin: 0% 50%;
      box-shadow: {SHADOW}; }}
"""
    markup = (f'<div id="{tid}-box"><div id="{tid}-k">{html.escape(sp.get("kicker", ""))}</div>'
              f'<div id="{tid}-w">{html.escape(big)}</div><div id="{tid}-r"></div></div>')
    at = sp.get("at", sp["start"] + 0.4)
    k_at = sp.get("kicker_at", max(sp["start"], at - 0.45))
    js = [
        f'tl.fromTo("#{tid}-k", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25, ease: "power1.out" }}, {k_at:.3f});',
        f'tl.fromTo("#{tid}-w", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "power3.out" }}, {max(sp["start"], at - 0.08):.3f});',
        f'tl.fromTo("#{tid}-r", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.4, ease: "power2.out" }}, {at + 0.18:.3f});',
        f'tl.to("#{tid}-box", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {sp["end"] - 0.2:.3f});',
    ]
    return css, markup, js


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--z", type=int, default=60, help="camada (acima do recorte da pessoa, z 50)")
    args = ap.parse_args()

    hf = args.hf_dir.resolve()
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    for sp in json.loads(args.spec.read_text()):
        tid, s0 = sp["id"], sp["start"]
        css, markup, js = (impacto if sp.get("tipo", "B").upper() == "C" else conceito)(sp, W, H)
        js = [re.sub(r"\}, (-?\d+\.\d+)\);$", lambda m: f"}}, {max(0.0, float(m.group(1)) - s0):.3f});", j) for j in js]
        dur = round(sp["end"] - s0, 3)
        comp = f"""<!-- Texto de marca gerado por tools/make_textos_marca.py ({sp.get('tipo', 'B')}) -->
<template>
  <style>
{FONTS}
    #root {{ position: absolute; inset: 0; background: transparent; }}
{css}
  </style>
  <div id="root" data-composition-id="{tid}" data-width="{W}" data-height="{H}">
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
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (hf / "compositions" / f"{tid}.html").write_text(comp)
        subprocess.run([sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf), "x", tid,
                        str(s0), str(dur), "--custom"], check=True, stdout=subprocess.DEVNULL)
        idx = hf / "index.html"
        t = idx.read_text()
        t = re.sub(rf'(<div id="{re.escape(tid)}" [^>]*?style="z-index: )\d+', rf"\g<1>{args.z}", t, flags=re.S)
        idx.write_text(t)
        print(f"  {tid:16s} {sp.get('tipo', 'B')}  {s0:7.2f}s +{dur:.2f}s  {sp.get('kicker', '')} {sp['texto']}")


if __name__ == "__main__":
    main()
