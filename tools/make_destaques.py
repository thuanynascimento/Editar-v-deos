#!/usr/bin/env python3
"""Textos de destaque no estilo "clean" (folha de estilo Paula Costa — Elegante e natural).

Dois níveis, por cima da pessoa (z 60+), sempre na metade de baixo:
  B. conceito  — 1 palavra-chave isolada, Poppins 300, 90 px, branca, minúscula, y ≈ 73.5%.
                 Entrada blur-in (opacidade 0→1, blur 12→0 px, sobe 10 px, 0,35 s power2.out);
                 fica até o fim da palavra + 0,4 s; sai com fade de 0,2 s.
  C. impacto   — kicker Work Sans 400 40 px dourado + palavra Poppins 700 105 px branca + fio dourado
                 3 px × 40% da largura, 14 px abaixo. y = 72%. O kicker aparece primeiro (fade 0,25 s);
                 a palavra "pousa" na sílaba tônica (escala 0.9→1 + opacidade, 0,3 s power3.out);
                 o fio se desenha da esquerda para a direita em 0,4 s logo depois.

Spec JSON (tempos na timeline do vídeo CORTADO):
  [{"tipo": "conceito", "id": "b-indicar", "texto": "indicar", "ini": 0.7, "fim": 2.2},
   {"tipo": "impacto", "id": "c-trabalho", "kicker": "por que escolher o seu", "texto": "trabalho?",
    "ini": 5.4, "pouso": 6.48, "fim": 7.0}]
  Opcionais: "y" (% da altura, centro), "size" (px), "cor" (texto), "kicker_cor".

Uso:
    python tools/make_destaques.py videos/proj/edit/hyperframes destaques.json
Imprime a string para `make_captions.py --exclude` (a legenda some quando B/C aparece).
Fontes: assets/fonts/{poppins,work-sans}/package/files/*-latin-<peso>-normal.woff2
(npm pack @fontsource/poppins @fontsource/work-sans).
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAVY_SHADOW = "0 2px 12px rgba(36,51,71,.35)"
GOLD = "#B8A98A"
CFG = {"fio": GOLD, "y_conceito": 73.5, "y_impacto": 72.0, "max_w": 900}


def fit(size, text, k):
    """reduz a fonte se a palavra passar da largura segura (k = largura média do caractere em em)."""
    return min(size, int(CFG["max_w"] / (max(1, len(text)) * k)))


def font_face(hf: Path, family: str, slug: str, weight: int) -> str:
    for c in sorted((hf / "assets" / "fonts").glob(f"**/{slug}-latin-{weight}-normal.woff2")):
        rel = c.relative_to(hf).as_posix()
        return (f'    @font-face {{ font-family: "{family}"; font-weight: {weight}; '
                f'src: url("{rel}") format("woff2"); }}\n')
    print(f"  aviso: fonte {slug} {weight} não encontrada em assets/fonts (vai cair no fallback)", file=sys.stderr)
    return ""


def conceito(hf, d, W, H):
    i = d["id"]
    dur = round(d["fim"] - d["ini"], 3)
    y = d.get("y", CFG["y_conceito"]) / 100 * H
    size = fit(d.get("size", 90), d["texto"], 0.46)
    cor = d.get("cor", "#FFFFFF")
    ff = font_face(hf, "Poppins", "poppins", 300)
    return f"""<!-- B. palavra-conceito — gerado por tools/make_destaques.py -->
<template>
  <style>
{ff}    #root {{ position: absolute; inset: 0; background: transparent; }}
    #{i}-t {{ position: absolute; left: 0; width: {W}px; top: {y - size * 0.6:.0f}px; text-align: center;
      font-family: "Poppins", sans-serif; font-weight: 300; font-size: {size}px; line-height: 1.2;
      color: {cor}; text-transform: lowercase; letter-spacing: -0.005em; white-space: nowrap;
      text-shadow: {NAVY_SHADOW}; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="{i}" data-width="{W}" data-height="{H}">
    <div id="{i}-t">{html.escape(d["texto"])}</div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#{i}-t", {{ opacity: 0, filter: "blur(12px)", y: 10 }},
                {{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.35, ease: "power2.out" }}, 0)
        .to("#{i}-t", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {max(0.4, dur - 0.2):.3f});
      window.__timelines["{i}"] = tl;
    }})();
  </script>
</template>
"""


def impacto(hf, d, W, H):
    i = d["id"]
    dur = round(d["fim"] - d["ini"], 3)
    pouso = round(d.get("pouso", d["ini"] + 0.5) - d["ini"], 3)
    y = d.get("y", CFG["y_impacto"]) / 100 * H   # centro da PALAVRA grande
    size = fit(d.get("size", 105), d["texto"], 0.62)
    cor = d.get("cor", "#FFFFFF")
    kcor = d.get("kicker_cor", GOLD)
    ff = (font_face(hf, "Poppins", "poppins", 700) + font_face(hf, "Work Sans", "work-sans", 400))
    w_start = max(0.25, pouso - 0.3)
    return f"""<!-- C. frase de impacto — gerado por tools/make_destaques.py -->
<template>
  <style>
{ff}    #root {{ position: absolute; inset: 0; background: transparent; }}
    #{i}-box {{ position: absolute; left: 0; width: {W}px; top: {y - 54 - size * 0.45:.0f}px;
      display: flex; flex-direction: column; align-items: center; }}
    #{i}-k {{ font-family: "Work Sans", sans-serif; font-weight: 400; font-size: 40px; letter-spacing: 0.04em;
      color: {kcor}; text-transform: lowercase; line-height: 1.1; text-shadow: {NAVY_SHADOW}; opacity: 0; }}
    #{i}-w {{ font-family: "Poppins", sans-serif; font-weight: 700; font-size: {size}px; line-height: 0.9;
      color: {cor}; text-transform: lowercase; white-space: nowrap; margin-top: 10px;
      text-shadow: {NAVY_SHADOW}; opacity: 0; transform-origin: 50% 70%; }}
    #{i}-l {{ width: {W * 0.4:.0f}px; height: 3px; background: {d.get("fio_cor", CFG["fio"])}; margin-top: 14px;
      transform: scaleX(0); transform-origin: 0 50%; }}
  </style>
  <div id="root" data-composition-id="{i}" data-width="{W}" data-height="{H}">
    <div id="{i}-box">
      <div id="{i}-k">{html.escape(d["kicker"])}</div>
      <div id="{i}-w">{html.escape(d["texto"])}</div>
      <div id="{i}-l"></div>
    </div>
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#{i}-k", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25, ease: "power1.out" }}, 0)
        .fromTo("#{i}-w", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "power3.out" }}, {w_start:.3f})
        .fromTo("#{i}-l", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.4, ease: "power2.inOut" }}, {w_start + 0.3:.3f})
        .to("#{i}-box", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {max(w_start + 0.7, dur - 0.2):.3f});
      window.__timelines["{i}"] = tl;
    }})();
  </script>
</template>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--fio", default=GOLD, help="cor do fio sob a palavra de impacto")
    ap.add_argument("--y-conceito", type=float, default=73.5, help="centro vertical do B, %% da altura")
    ap.add_argument("--y-impacto", type=float, default=72.0,
                    help="centro vertical da palavra do C, %% (Reels: 61 deixa o fio acima de 65%%)")
    ap.add_argument("--z", type=int, default=60, help="z-index inicial (acima do recorte da pessoa, z 50)")
    args = ap.parse_args()
    CFG.update(fio=args.fio, y_conceito=args.y_conceito, y_impacto=args.y_impacto)
    hf = args.hf_dir.resolve()
    spec = json.loads(args.spec.read_text())
    index = hf / "index.html"
    W, H = map(int, re.search(r'data-width="(\d+)" data-height="(\d+)"', index.read_text()).groups())
    tool = [sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf)]

    excl = []
    for n, d in enumerate(sorted(spec, key=lambda d: d["ini"])):
        subprocess.run(tool + ["--remove", d["id"]], check=True, stdout=subprocess.DEVNULL)
        comp = (conceito if d["tipo"] == "conceito" else impacto)(hf, d, W, H)
        (hf / "compositions" / f"{d['id']}.html").write_text(comp)
        subprocess.run(tool + [d["id"], d["id"], str(d["ini"]), str(round(d["fim"] - d["ini"], 3)), "--custom"],
                       check=True)
        # z acima da pessoa
        txt = index.read_text()
        txt = re.sub(rf'(<div id="{re.escape(d["id"])}" data-composition-id=.*?style="z-index: )\d+',
                     rf"\g<1>{args.z + n}", txt, count=1, flags=re.S)
        index.write_text(txt)
        excl.append(f'{d["ini"]:.2f}-{d["fim"]:.2f}')
    print("\n--exclude \"" + ",".join(excl) + "\"")


if __name__ == "__main__":
    main()
