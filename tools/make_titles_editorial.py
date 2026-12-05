#!/usr/bin/env python3
"""Títulos "editorial de autoridade" (estilo da referência reels-02) para HyperFrames.

Medido quadro a quadro na referência (1080×1920):

  leve      uma palavra/expressão curta em Poppins Light (300), branca, ~88 px,
            centrada, no alto (topo das letras em y≈386 → centro ≈21,8% da altura).
            Entra com fade + desfoque (0,2 s) NA palavra falada, fica ~0,8–1,5 s, sai em 0,18 s.

  destaque  "kicker" pequeno em Work Sans 400, ~38 px, espaçado (+0,06 em), em y≈17,9%
            → aparece quando o kicker é falado; a PALAVRA em Poppins Bold (700), ~103 px,
            entra (fade + desfoque) na palavra falada; um sublinhado azul-marinho fino
            (#233045, 3 px, 65% da largura da palavra, centrado, 22 px abaixo da linha de base)
            se desenha da esquerda para a direita ~0,25 s depois.

  Regras: títulos nunca cobrem o rosto (ficam acima da cabeça); enquanto um título está na tela
  a legenda some (use --exclude no make_captions com as faixas que este script imprime).

Spec JSON (lista; tempos na timeline do vídeo CORTADO):
  [{"id": "t1", "style": "leve", "text": "conheceu", "start": 1.35, "end": 2.25},
   {"id": "t2", "style": "destaque", "kicker": "o momento do seu", "big": "negócio?",
    "start": 7.95, "big_at": 8.87, "end": 9.35}]
  Opcionais: "y" (centro em % — leve 21.8, destaque 17.9 para o kicker), "size".

Uso:
    python tools/make_titles_editorial.py <hf_dir> titulos.json
Fontes (copiadas para assets/fonts/ se faltarem): poppins-300/700, work-sans-400, inter-500.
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

ROOT = Path(__file__).resolve().parent.parent

FONT_FILES = {
    "poppins-300-normal.woff2": "@fontsource/poppins/files/poppins-latin-300-normal.woff2",
    "poppins-700-normal.woff2": "@fontsource/poppins/files/poppins-latin-700-normal.woff2",
    "work-sans-400-normal.woff2": "@fontsource/work-sans/files/work-sans-latin-400-normal.woff2",
    "inter-500-normal.woff2": "@fontsource/inter/files/inter-latin-500-normal.woff2",
}

FONTS = """
    @font-face { font-family: "Poppins"; font-weight: 300; src: url("assets/fonts/poppins-300-normal.woff2") format("woff2"); }
    @font-face { font-family: "Poppins"; font-weight: 700; src: url("assets/fonts/poppins-700-normal.woff2") format("woff2"); }
    @font-face { font-family: "Work Sans"; font-weight: 400; src: url("assets/fonts/work-sans-400-normal.woff2") format("woff2"); }
"""

LINE_COLOR = "#233045"
# posições/tamanhos padrão (mudam com --y-leve/--y-destaque/--size-leve/--size-destaque)
SHADOW = "0 2px 14px rgba(0,0,0,.28), 0 1px 2px rgba(0,0,0,.18)"
# roupa clara (camisa branca) atrás do texto: sombra escura difusa, senão o branco some
SHADOW_CLARO = "0 0 14px rgba(0,0,0,.6), 0 1px 3px rgba(0,0,0,.55)"
CFG = {"shadow": SHADOW, "y_leve": 22.1, "y_destaque": 17.9, "size_leve": 88, "size_destaque": 103}


def ensure_fonts(hf: Path) -> None:
    dst = hf / "assets" / "fonts"
    dst.mkdir(parents=True, exist_ok=True)
    missing = [n for n in FONT_FILES if not (dst / n).exists()]
    if not missing:
        return
    cache = Path.home() / ".cache" / "fontsource"
    cache.mkdir(parents=True, exist_ok=True)
    for n in missing:
        pkg, rel = FONT_FILES[n].split("/files/")
        pdir = cache / pkg.replace("/", "_")
        if not (pdir / "package" / "files" / rel).exists():
            out = subprocess.run(["npm", "pack", pkg, "--silent"], cwd=cache, check=True,
                                 capture_output=True, text=True).stdout.strip().splitlines()[-1]
            pdir.mkdir(exist_ok=True)
            subprocess.run(["tar", "xzf", str(cache / out), "-C", str(pdir)], check=True)
        shutil.copy(pdir / "package" / "files" / rel, dst / n)


def fit(text: str, base: int, per_char: float, max_w: int) -> int:
    return int(min(base, max_w / max(1, len(text) * per_char)))


def leve(sp, W, H):
    tid, s, e = sp["id"], sp["start"], sp["end"]
    text = sp["text"]
    size = sp.get("size") or fit(text, CFG["size_leve"], 0.50, int(W * 0.88))
    cy = H * sp.get("y", CFG["y_leve"]) / 100
    top = int(cy - size * 0.62)
    css = f"""
    #{tid}-t {{ position: absolute; left: 0; top: {top}px; width: {W}px; text-align: center; white-space: nowrap;
      font-family: "Poppins", sans-serif; font-weight: 300; font-size: {size}px; line-height: 1.2;
      color: #fff; text-shadow: {CFG["shadow"]}; }}
"""
    markup = f'<div id="{tid}-t">{html.escape(text)}</div>'
    js = [
        f'tl.fromTo("#{tid}-t", {{ opacity: 0, filter: "blur(10px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out" }}, {s:.3f});',
        f'tl.to("#{tid}-t", {{ opacity: 0, filter: "blur(6px)", duration: 0.18, ease: "power2.in" }}, {max(s + 0.3, e - 0.18):.3f});',
    ]
    return css, markup, js


def destaque(sp, W, H):
    tid, s, e = sp["id"], sp["start"], sp["end"]
    big, kicker = sp["big"], sp.get("kicker", "")
    bat = sp.get("big_at", s + 0.6)
    base = CFG["size_destaque"]
    f = base / 103                 # escala do conjunto (103 px = medida da referência)
    size = sp.get("size") or fit(big, base, 0.60, int(W * 0.80))
    ky = H * sp.get("y", CFG["y_destaque"]) / 100
    k_size = max(28, round(38 * f))
    k_top = int(ky - k_size * 0.62)
    b_top = k_top + round(56 * f)  # medido: linha de base do kicker 355 → da palavra 462
    line_top = b_top + int(size * 0.85) + round(22 * f)   # sublinhado abaixo da linha de base
    css = f"""
    #{tid}-k {{ position: absolute; left: 0; top: {k_top}px; width: {W}px; text-align: center; white-space: nowrap;
      font-family: "Work Sans", sans-serif; font-weight: 400; font-size: {k_size}px; line-height: 1.2;
      letter-spacing: 0.06em; color: #fff; text-shadow: {CFG["shadow"]}; opacity: 0; }}
    #{tid}-b {{ position: absolute; left: 0; top: {b_top}px; width: {W}px; text-align: center; white-space: nowrap;
      font-family: "Poppins", sans-serif; font-weight: 700; font-size: {size}px; line-height: 1;
      color: #fff; text-shadow: {CFG["shadow"]}; opacity: 0; }}
    #{tid}-lw {{ position: absolute; left: 0; top: {line_top}px; width: {W}px; height: 3px; display: flex; justify-content: center; }}
    #{tid}-l {{ height: 3px; background: {LINE_COLOR}; transform-origin: 0 50%; transform: scaleX(0); border-radius: 2px; }}
"""
    markup = (f'<div id="{tid}-k">{html.escape(kicker)}</div>'
              f'<div id="{tid}-b"><span id="{tid}-bs">{html.escape(big)}</span></div>'
              f'<div id="{tid}-lw"><div id="{tid}-l"></div></div>')
    js = [
        # largura do sublinhado = 65% da palavra medida (determinístico: só depende da fonte)
        f'(function(){{ const w = document.getElementById("{tid}-bs").getBoundingClientRect().width; '
        f'document.getElementById("{tid}-l").style.width = Math.round(w * 0.65) + "px"; }})();',
    ]
    if kicker:
        js.append(f'tl.fromTo("#{tid}-k", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out" }}, {s:.3f});')
    js.append(f'tl.fromTo("#{tid}-b", {{ opacity: 0, filter: "blur(12px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power2.out" }}, {bat:.3f});')
    js.append(f'tl.fromTo("#{tid}-l", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.45, ease: "power2.out" }}, {bat + 0.25:.3f});')
    out = max(bat + 0.5, e - 0.18)
    js.append(f'tl.to(["#{tid}-k", "#{tid}-b", "#{tid}-lw"], {{ opacity: 0, filter: "blur(6px)", duration: 0.18, ease: "power2.in" }}, {out:.3f});')
    return css, markup, js


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--y-leve", type=float, default=CFG["y_leve"], help="centro do título leve, %% da altura")
    ap.add_argument("--y-destaque", type=float, default=CFG["y_destaque"], help="centro do kicker do destaque, %% da altura")
    ap.add_argument("--size-leve", type=int, default=CFG["size_leve"])
    ap.add_argument("--size-destaque", type=int, default=CFG["size_destaque"], help="px da palavra em negrito (kicker e espaços escalam junto)")
    ap.add_argument("--roupa-clara", action="store_true", help="sombra escura reforçada (texto sobre camisa branca)")
    a = ap.parse_args()
    if a.roupa_clara:
        CFG["shadow"] = SHADOW_CLARO
    CFG.update(y_leve=a.y_leve, y_destaque=a.y_destaque, size_leve=a.size_leve, size_destaque=a.size_destaque)
    hf = a.hf_dir.resolve()
    ensure_fonts(hf)
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    specs = json.loads(a.spec.read_text())
    spans = []
    for sp in specs:
        tid, s0 = sp["id"], sp["start"]
        css, markup, js = (destaque if sp.get("style") == "destaque" else leve)(sp, W, H)
        js = [re.sub(r"\}, (\d+\.\d+)\);$", lambda m: f"}}, {float(m.group(1)) - s0:.3f});", j) for j in js]
        dur = round(sp["end"] - s0, 3)
        comp = f"""<!-- Título gerado por tools/make_titles_editorial.py ({sp.get('style', 'leve')}) -->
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
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (hf / "compositions" / f"{tid}.html").write_text(comp)
        subprocess.run([sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf), "x", tid,
                        str(s0), str(dur), "--custom"], check=True, stdout=subprocess.DEVNULL)
        spans.append(f"{s0 - 0.05:.2f}-{sp['end']:.2f}")
    print(f"{len(specs)} títulos. Para esconder a legenda durante eles:")
    print(f'  --exclude "{",".join(spans)}"')


if __name__ == "__main__":
    main()
