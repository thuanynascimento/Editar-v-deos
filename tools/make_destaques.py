"""Destaques no estilo "Elegante e natural" (folha de estilo Paula Costa / Clean clínica).

Dois tipos, um de cada vez, sempre com a legenda escondida durante o destaque:
  * conceito — palavra sozinha, Poppins 300 grande, branca, minúscula; entra de um desfoque
    (opacidade 0→1, blur 12→0, sobe 10 px, 0,35 s power2.out) e "pousa" na palavra;
    fica enquanto é dita + 0,4 s e sai com fade de 0,2 s.
  * impacto — linha pequena (Work Sans 500, azul #243347 sobre etiqueta off-white) e embaixo
    a palavra grande em Poppins 700 com fio azul que se desenha da esquerda para a direita.

Entrada: JSON com uma lista de itens
    [{"tipo": "impacto", "linha": "uma apresentação", "palavra": "impecável", "perto": 1.8},
     {"tipo": "conceito", "palavra": "posicionamento", "perto": 8.6}]
"palavra" é procurada em assets/words.json (sequência de palavras, a ocorrência mais próxima
de "perto"); o destaque pousa no início dela. "texto" opcional troca o que aparece na tela.

Uso:
    python tools/make_destaques.py videos/proj/edit/hyperframes destaques.json --y 52
Escreve compositions/destaques.html, monta o host (z 60) e imprime as faixas para
make_captions.py --exclude.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAVY, OFF = "#243347", "#F5F2EE"
SHADOW = "0 2px 12px rgba(36,51,71,.35)"


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^\w%]", "", t)


def find(words, phrase, near):
    seq = [norm(t) for t in phrase.split()]
    toks = [norm(w["text"]) for w in words]
    hits = [i for i in range(len(toks) - len(seq) + 1) if toks[i:i + len(seq)] == seq]
    if not hits:
        sys.exit(f"não achei '{phrase}' em words.json")
    i = min(hits, key=lambda k: abs(words[k]["start"] - near))
    return words[i]["start"], words[i + len(seq) - 1]["end"]


def size_for(tipo, text):
    """Tabela D da folha (largura útil 800 px). Retorna (px, quebrar_em_2_linhas)."""
    n = len(text)
    if tipo == "impacto":
        return (100, False) if n <= 12 else (88, False) if n <= 14 else (78, False) if n <= 16 else (88, True)
    return (90, False) if n <= 14 else (80, False) if n <= 16 else (80, True)


def two_lines(text):
    parts = text.split()
    if len(parts) < 2:
        return html.escape(text)
    best = min(range(1, len(parts)), key=lambda k: abs(len(" ".join(parts[:k])) - len(" ".join(parts[k:]))))
    return html.escape(" ".join(parts[:best])) + "<br>" + html.escape(" ".join(parts[best:]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--y", type=float, default=18.0, help="centro vertical do bloco, %% da altura")
    ap.add_argument("--closes", default="", help="faixas 'ini-fim,...' em close")
    ap.add_argument("--y-close", type=float, default=None, help="centro vertical (%%) nos closes")
    ap.add_argument("--escala", type=float, default=1.0, help="multiplica o tamanho das palavras e da linha pequena")
    ap.add_argument("--etiqueta", action="store_true", help="etiqueta off-white atrás da linha pequena")
    ap.add_argument("--linha-cor", default="#FFFFFF", help="cor da linha pequena (navy só com --etiqueta)")
    ap.add_argument("--fio-borda", action="store_true", help="brilho off-white em volta do fio azul")
    args = ap.parse_args()

    hf = args.hf_dir.resolve()
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    dur = float(re.search(r'data-composition-id="main" data-start="0" data-duration="([\d.]+)"', page).group(1))
    words = [w for w in json.loads((hf / "assets" / "words.json").read_text()) if w["text"].strip()]
    items = json.loads(args.spec.read_text())

    blocks, js, ranges = [], [], []
    for k, it in enumerate(items):
        did = f"d{k}"
        ws, we = find(words, it["palavra"], it.get("perto", 0))
        text = it.get("texto", it["palavra"]).lower()
        px, brk = size_for(it["tipo"], text)
        px = round(px * args.escala)
        word_html = two_lines(text) if brk else html.escape(text)
        closes = [tuple(float(v) for v in r.split("-")) for r in args.closes.split(",") if r.strip()]
        in_close = args.y_close is not None and any(a <= ws < b for a, b in closes)
        y_center = round(H * it.get("y", args.y_close if in_close else args.y) / 100)
        if it["tipo"] == "conceito":
            s, e = max(0.0, ws - 0.35), min(dur, we + 0.6)
            blocks.append(
                f'    <div id="{did}" class="clip blk" data-start="{s:.3f}" data-duration="{e - s:.3f}" data-track-index="0" '
                f'style="top:{y_center}px"><div id="{did}-w" class="conceito" style="font-size:{px}px">{word_html}</div></div>')
            js.append(f'tl.fromTo("#{did}-w", {{ opacity: 0, filter: "blur(12px)", y: 10 }}, '
                      f'{{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.35, ease: "power2.out" }}, {s:.3f});')
            js.append(f'tl.to("#{did}-w", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {e - 0.2:.3f});')
        else:
            land = ws + it.get("tonica", 0.08)
            s = max(0.0, land - 0.55)
            e = min(dur, max(land + 1.1, we + 0.35))
            linha = html.escape(it.get("linha", "").lower())
            blocks.append(
                f'    <div id="{did}" class="clip blk" data-start="{s:.3f}" data-duration="{e - s:.3f}" data-track-index="0" '
                f'style="top:{y_center}px"><div class="stack">'
                f'<div id="{did}-l" class="linha">{linha}</div>'
                f'<div id="{did}-w" class="impacto" style="font-size:{px}px">{word_html}</div>'
                f'<div class="fio-box"><div id="{did}-f" class="fio"></div></div></div></div>')
            js.append(f'tl.fromTo("#{did}-l", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25, ease: "power1.out" }}, {s:.3f});')
            js.append(f'tl.fromTo("#{did}-w", {{ opacity: 0, scale: 0.9 }}, '
                      f'{{ opacity: 1, scale: 1, duration: 0.3, ease: "power3.out" }}, {land - 0.12:.3f});')
            js.append(f'tl.fromTo("#{did}-f", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.4, ease: "power2.out" }}, {land + 0.1:.3f});')
            js.append(f'tl.to("#{did} .stack", {{ opacity: 0, duration: 0.2, ease: "power1.in" }}, {e - 0.2:.3f});')
        ranges.append((s, e))
        print(f"  {it['tipo']:8s} {s:6.2f}-{e:6.2f}  pousa {ws:6.2f}  {it.get('linha', '')} / {text}  ({px}px)")

    def face(fam, slug, wgt):
        return (f'    @font-face {{ font-family: "{fam}"; font-weight: {wgt}; '
                f'src: url("assets/fonts/{slug}/package/files/{slug}-latin-{wgt}-normal.woff2") format("woff2"); }}')

    faces = "\n".join([face("Poppins", "poppins", 300), face("Poppins", "poppins", 700),
                       face("Work Sans", "work-sans", 500)])
    comp = f"""<!-- Destaques gerados por tools/make_destaques.py (estilo Elegante e natural). -->
<template>
  <style>
{faces}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    .blk {{ position: absolute; left: 0; width: {W}px; height: 0; display: flex; align-items: center;
      justify-content: center; overflow: visible; }}
    .stack {{ display: flex; flex-direction: column; align-items: center; max-width: 800px; }}
    .conceito {{ font-family: "Poppins", sans-serif; font-weight: 300; color: #FFFFFF; line-height: 1.0;
      text-align: center; max-width: 800px; letter-spacing: -0.01em; text-shadow: {SHADOW}; opacity: 0; }}
    .linha {{ font-family: "Work Sans", sans-serif; font-weight: 500; font-size: {round(36 * args.escala)}px; letter-spacing: 0.04em;
      color: {args.linha_cor}; {"background: rgba(245,242,238,.85); border-radius: 6px; padding: 4px 12px;" if args.etiqueta else "text-shadow: " + SHADOW + ";"}
      margin-bottom: 14px; white-space: nowrap; opacity: 0; }}
    .impacto {{ font-family: "Poppins", sans-serif; font-weight: 700; color: #FFFFFF; line-height: 0.9;
      text-align: center; letter-spacing: -0.01em; text-shadow: {SHADOW}; opacity: 0; transform-origin: 50% 70%; }}
    .fio-box {{ width: 40%; height: 3px; margin-top: 14px; }}
    .fio {{ width: 100%; height: 3px; background: {NAVY};{" box-shadow: 0 0 0 1px rgba(245,242,238,.6);" if args.fio_borda else ""}
      transform-origin: 0% 50%; transform: scaleX(0); }}
  </style>
  <div id="root" data-composition-id="destaques" data-width="{W}" data-height="{H}" data-layout-allow-overflow>
{chr(10).join(blocks)}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + '      ').join(js)}
      window.__timelines["destaques"] = tl;
    }})();
  </script>
</template>
"""
    add = [sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf)]
    subprocess.run(add + ["--remove", "destaques"], check=True, stdout=subprocess.DEVNULL)
    (hf / "compositions" / "destaques.html").write_text(comp)
    subprocess.run(add + ["destaques", "destaques", "0", f"{dur}", "--custom"], check=True, stdout=subprocess.DEVNULL)
    t = (hf / "index.html").read_text()
    t = re.sub(r'(<div id="destaques" [^>]*?style="z-index: )\d+', r"\g<1>60", t, flags=re.S)
    (hf / "index.html").write_text(t)
    print("--exclude \"" + ",".join(f"{a:.2f}-{b:.2f}" for a, b in ranges) + "\"")


if __name__ == "__main__":
    main()
