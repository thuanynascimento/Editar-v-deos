#!/usr/bin/env python3
"""Títulos no estilo "minimal de autoridade" (referência videos/reels-02/referencia).

Dois tipos de título, no alto da tela (acima da cabeça), sincronizados com a fala:
  * "leve":   frase curta em Poppins Light com tracking aberto; as palavras surgem quando são ditas.
  * "forte":  kicker pequeno (Work Sans, tracking aberto) que surge palavra a palavra +
              PALAVRA em Poppins Bold que "pousa" quando é dita + sublinhado fino que se desenha.

Spec JSON (lista):
  [{"tipo": "forte", "kicker": "a sua", "palavra": "opinião?", "ini": 17.78, "fim": 18.92},
   {"tipo": "leve",  "texto": "conteúdo relevante", "ini": 23.78, "fim": 25.45}]
Opcionais por item: "size" (px do texto principal), "y" (% da altura, centro do texto principal).
Os tempos de cada palavra vêm de assets/words.json (procura a sequência dentro da janela);
se não achar, distribui a revelação no início da janela.

Uso:
    python tools/make_titulos_minimal.py videos/proj/edit/hyperframes titulos.json [--y 15] [--zoom 1.13]
Depois rode make_captions.py com --exclude "<faixas impressas aqui>" (a legenda some enquanto
o título está na tela, como na referência).

--zoom N: além dos títulos, alterna o enquadramento (aberto / fechado N×) a cada corte do EDL,
ancorado no topo da cabeça (--zoom-origin, % da altura), para disfarçar os jump cuts.
Fontes: assets/fonts/poppins-{300,700}-normal.woff2 e work-sans-400-normal.woff2
(npm pack @fontsource/poppins @fontsource/work-sans).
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


def norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if unicodedata.category(c) != "Mn"))


def word_times(words, tokens, ini, fim):
    """Tempo de início de cada token, procurando a sequência em words.json dentro de [ini-0.6, fim]."""
    cand = [w for w in words if ini - 0.6 <= w["start"] <= fim]
    nt = [norm(t) for t in tokens]
    for i in range(len(cand) - len(nt) + 1):
        if all(norm(cand[i + k]["text"]) == nt[k] for k in range(len(nt))):
            return [max(ini, cand[i + k]["start"]) for k in range(len(nt))]
    step = min(0.25, (fim - ini) / max(1, len(nt)) / 2)
    return [ini + k * step for k in range(len(nt))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--y", type=float, default=15.0, help="centro do texto principal, %% da altura")
    ap.add_argument("--color", default="#FFFFFF")
    ap.add_argument("--line", default="#2B3446", help="cor do sublinhado do título forte")
    ap.add_argument("--zoom", type=float, default=0.0)
    ap.add_argument("--zoom-origin", type=float, default=22.0)
    ap.add_argument("--big-max", type=int, default=104, help="tamanho máx. (px) da palavra em negrito")
    ap.add_argument("--light-max", type=int, default=76, help="tamanho máx. (px) do título leve")
    ap.add_argument("--kicker-size", type=int, default=40)
    ap.add_argument("--shadow", default="0 2px 18px rgba(0,0,0,.35), 0 1px 3px rgba(0,0,0,.25)")
    args = ap.parse_args()

    hf = args.hf_dir.resolve()
    index = hf / "index.html"
    page = index.read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    root_dur = float(re.search(r'data-composition-id="main" data-start="0" data-duration="([\d.]+)"', page).group(1))
    words = json.loads((hf / "assets" / "words.json").read_text())
    spec = json.loads((hf / args.spec).read_text() if not args.spec.is_absolute() and (hf / args.spec).exists()
                      else args.spec.read_text())

    blocks, js, faixas = [], [], []
    for i, t in enumerate(spec):
        ini, fim = float(t["ini"]), min(float(t["fim"]), root_dur)
        y = float(t.get("y", args.y)) / 100 * H
        tid = f"tt-{i}"
        faixas.append(f"{ini:.2f}-{fim:.2f}")
        inner = []
        if t["tipo"] == "forte":
            ktoks = t.get("kicker", "").split()
            ptoks = t["palavra"].split()
            times = word_times(words, ktoks + ptoks, ini, fim)
            kt, pt = times[:len(ktoks)], times[len(ktoks):]
            size = int(t.get("size", 0)) or min(args.big_max, int(W * 0.74 / max(1, len(t["palavra"])) / 0.6))
            ksize = args.kicker_size
            if ktoks:
                ks = "".join(f'<span id="{tid}-k{k}" class="kw">{html.escape(w)}</span> ' for k, w in enumerate(ktoks))
                inner.append(f'<div class="kick" style="top:{y - size * 0.62 - ksize * 1.1:.0f}px;font-size:{ksize}px">{ks.strip()}</div>')
            inner.append(f'<div class="big" style="top:{y - size * 0.62:.0f}px;font-size:{size}px">'
                         f'<span id="{tid}-p" class="bw">{html.escape(t["palavra"])}'
                         f'<i id="{tid}-u" class="ul"></i></span></div>')
            for k, tk in enumerate(kt):
                js.append(f'tl.fromTo("#{tid}-k{k}", {{opacity: 0}}, {{opacity: 1, duration: 0.14, ease: "power1.out"}}, {tk:.3f});')
            p0 = pt[0] if pt else ini
            js.append(f'tl.fromTo("#{tid}-p", {{opacity: 0, scale: 0.9, y: 8}}, {{opacity: 1, scale: 1, y: 0, duration: 0.2, ease: "back.out(2)"}}, {p0:.3f});')
            js.append(f'tl.fromTo("#{tid}-u", {{scaleX: 0}}, {{scaleX: 1, duration: 0.4, ease: "power2.out"}}, {min(p0 + 0.22, fim - 0.5):.3f});')
        else:
            toks = t["texto"].split()
            times = word_times(words, toks, ini, fim)
            size = int(t.get("size", 0)) or min(args.light_max, int(W * 0.84 / max(1, len(t["texto"])) / 0.62))
            ws = "".join(f'<span id="{tid}-w{k}" class="lw">{html.escape(w)}</span> ' for k, w in enumerate(toks))
            inner.append(f'<div class="light" style="top:{y - size * 0.62:.0f}px;font-size:{size}px">{ws.strip()}</div>')
            for k, tk in enumerate(times):
                js.append(f'tl.fromTo("#{tid}-w{k}", {{opacity: 0, y: 6}}, {{opacity: 1, y: 0, duration: 0.18, ease: "power1.out"}}, {tk:.3f});')
        js.append(f'tl.to("#{tid}-in", {{opacity: 0, duration: 0.08}}, {fim - 0.08:.3f});')
        blocks.append(f'    <div id="{tid}" class="clip tt" data-start="{ini:.3f}" data-duration="{fim - ini:.3f}" data-track-index="0">'
                      f'<div id="{tid}-in" class="tin">{"".join(inner)}</div></div>')

    comp = f"""<!-- Títulos gerados por tools/make_titulos_minimal.py -->
<template>
  <style>
    @font-face {{ font-family: "PoppinsT"; font-weight: 300; src: url("assets/fonts/poppins-300-normal.woff2") format("woff2"); }}
    @font-face {{ font-family: "PoppinsT"; font-weight: 700; src: url("assets/fonts/poppins-700-normal.woff2") format("woff2"); }}
    @font-face {{ font-family: "WorkSansT"; font-weight: 400; src: url("assets/fonts/work-sans-400-normal.woff2") format("woff2"); }}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    .tt {{ position: absolute; inset: 0; }}
    .tin {{ position: absolute; inset: 0; }}
    .kick, .big, .light {{ position: absolute; left: 0; width: {W}px; text-align: center; color: {args.color};
      white-space: nowrap; line-height: 1.2; text-shadow: {args.shadow}; }}
    .kick {{ font-family: "WorkSansT", sans-serif; font-weight: 400; letter-spacing: 0.07em; }}
    .big {{ font-family: "PoppinsT", sans-serif; font-weight: 700; letter-spacing: -0.005em; }}
    .light {{ font-family: "PoppinsT", sans-serif; font-weight: 300; letter-spacing: 0.045em; }}
    .kw, .lw {{ display: inline-block; opacity: 0; }}
    .bw {{ display: inline-block; position: relative; opacity: 0; transform-origin: 50% 70%; }}
    .ul {{ position: absolute; left: 4%; width: 90%; bottom: -0.02em; height: 4px; border-radius: 2px;
      background: {args.line}; opacity: .9; transform-origin: 0 50%; transform: scaleX(0); }}
  </style>
  <div id="root" data-composition-id="titulos" data-width="{W}" data-height="{H}" data-layout-allow-overflow>
{chr(10).join(blocks)}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + '      ').join(js)}
      window.__timelines["titulos"] = tl;
    }})();
  </script>
</template>
"""
    add = [sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf)]
    subprocess.run(add + ["--remove", "titulos"], check=True, stdout=subprocess.DEVNULL)
    (hf / "compositions" / "titulos.html").write_text(comp)
    subprocess.run(add + ["titulos", "titulos", "0", str(root_dur), "--custom"], check=True)

    # enquadramento alternado nos cortes (punch-in)
    page = index.read_text()
    page = re.sub(r"\n\s*// ZOOM-INI.*?// ZOOM-FIM", "", page, flags=re.S)
    if args.zoom:
        edl = json.loads((hf.parent / "edl.json").read_text())
        t, cuts = 0.0, []
        for r in edl["ranges"]:
            t += r["end"] - r["start"]
            cuts.append(round(t, 3))
        lines = [f'tl.set("#base", {{ scale: 1, transformOrigin: "50% {args.zoom_origin}%" }}, 0);']
        for k, c in enumerate(cuts[:-1]):
            if c < root_dur - 0.3:
                lines.append(f'tl.set("#base", {{ scale: {args.zoom if k % 2 == 0 else 1} }}, {c});')
        block = "\n      // ZOOM-INI (make_titulos_minimal --zoom)\n      " + "\n      ".join(lines) + "\n      // ZOOM-FIM"
        page = re.sub(r'(window\.__timelines\["main"\] = gsap\.timeline\(\{ paused: true \}\);)',
                      lambda m: m.group(1).replace("window.__timelines[\"main\"] = ", "const tl = ") + block
                      + '\n      window.__timelines["main"] = tl;', page, count=1) \
            if 'const tl = gsap.timeline' not in page else \
            re.sub(r'(const tl = gsap\.timeline\(\{ paused: true \}\);)', lambda m: m.group(1) + block, page, count=1)
        print(f"zoom {args.zoom}× alternado em {len(lines) - 1} cortes")
    index.write_text(page)

    print(f"{len(spec)} títulos. Para a legenda sumir durante eles:\n  --exclude \"{','.join(faixas)}\"")


if __name__ == "__main__":
    main()
