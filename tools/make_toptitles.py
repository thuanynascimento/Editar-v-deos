"""Títulos no alto da tela, estilo "autoridade minimalista" (referência videos/reels-02/referencia).

Dois tipos, sempre centralizados, acima da cabeça (~22% da altura):
  * "palavra"  — uma palavra/expressão em Poppins Light, grande, branca; fade in/out rápido.
  * "destaque" — frase curta pequena (Poppins Regular, espaçada) entra primeiro; depois a
    palavra-chave em Poppins Bold grande, com um sublinhado fino azul-marinho que se desenha
    da esquerda para a direita.

Enquanto um título está na tela a legenda do peito some (o título É a legenda daquele trecho):
o script imprime a lista para `make_captions.py --exclude`.

Spec (JSON, lista):
    [{"t": 0.5, "text": "dominar"},
     {"t": 4.4, "lead": "ter dificuldade de", "word": "transmitir"}]
`t` é aproximado (timeline do vídeo CORTADO): o script procura em assets/words.json a sequência
de palavras mais próxima e sincroniza com os tempos reais. Campos opcionais: "size", "hold".

Uso:
    python tools/make_toptitles.py <edit>/hyperframes topo.json
Precisa de assets/fonts/poppins-{300,400,700}-normal.woff2 no projeto.
"""
import argparse
import html
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w]", "", s)


def find(words, phrase, t):
    toks = [norm(x) for x in phrase.split()]
    best = None
    for i in range(len(words) - len(toks) + 1):
        if [norm(w["text"]) for w in words[i:i + len(toks)]] == toks:
            d = abs(words[i]["start"] - t)
            if best is None or d < best[0]:
                best = (d, i)
    if best is None:
        raise SystemExit(f"não achei '{phrase}' em words.json")
    i = best[1]
    return words[i]["start"], words[i + len(toks) - 1]["end"], i, i + len(toks) - 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hf_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--y", type=float, default=21.8, help="centro vertical da palavra, %% da altura")
    ap.add_argument("--y-ranges", default="", help="'ini-fim:y,...' centro vertical por trecho")
    ap.add_argument("--scale", type=float, default=1.0, help="multiplica o tamanho das palavras grandes")
    ap.add_argument("--lead-size", type=float, default=36, help="px da frase pequena (em 1080)")
    ap.add_argument("--colo", action="store_true",
                    help="títulos no mesmo lugar da legenda: janelas curtas e --exclude cobre a janela inteira")
    ap.add_argument("--line", default="#22304f", help="cor do sublinhado")
    args = ap.parse_args()

    hf = args.hf_dir.resolve()
    page = (hf / "index.html").read_text()
    W, H = (int(x) for x in re.search(r'data-width="(\d+)" data-height="(\d+)"', page).groups())
    root_dur = float(re.search(r'data-composition-id="main" data-start="0" data-duration="([\d.]+)"', page).group(1))
    words = [w for w in json.loads((hf / "assets" / "words.json").read_text()) if w["text"].strip()]
    spec_path = args.spec if args.spec.is_absolute() else (hf / args.spec if (hf / args.spec).exists() else args.spec)
    spec = json.loads(Path(spec_path).read_text())

    k = W / 1080
    cy = H * args.y / 100
    starts = []
    for it in spec:
        ph = it.get("lead") or it.get("word") or it["text"]
        starts.append(find(words, ph, it["t"])[0] - 0.12)
    items, js, excl = [], [], []
    def y_at(t):
        for r in args.y_ranges.split(","):
            if r.strip():
                (a, b), y = r.split(":")[0].split("-"), r.split(":")[1]
                if float(a) <= t < float(b):
                    return H * float(y) / 100
        return H * args.y / 100

    for n, it in enumerate(spec):
        tid = f"tt{n}"
        cy = y_at(starts[n] + 0.12)
        if "word" in it:
            ls, le, li, _ = find(words, it["lead"], it["t"]) if it.get("lead") else (None, None, None, None)
            ws, we, _, wj = find(words, it["word"], it["t"] + 0.5)
            start = (ls if ls is not None else ws) - 0.12
            nxt = words[wj + 1]["start"] if wj + 1 < len(words) else root_dur
            end = max(we + it.get("hold", 0.55), ws + 1.3)
            if nxt - we > 0.5:  # pausa depois: segura até a próxima fala começar
                end = min(max(end, nxt - 0.05), we + 1.4)
            if args.colo:  # some quando a próxima palavra (fora do título) começa: ela vira legenda
                end = max(min(we + 0.3, nxt - 0.02), ws + 0.6)
            size = it.get("size", 92) * k * args.scale
            lead_html = f'<div id="{tid}-l" class="ld">{html.escape(it["lead"])}</div>' if it.get("lead") else ""
            items.append(f'    <div id="{tid}" class="tt b" style="top:{cy - size * 1.15:.0f}px">{lead_html}'
                         f'<div id="{tid}-w" class="bw" style="font-size:{size:.0f}px">{html.escape(it["word"])}'
                         f'<i id="{tid}-u" class="ul"></i></div></div>')
            if it.get("lead"):
                js.append(f'tl.fromTo("#{tid}-l", {{opacity:0}}, {{opacity:1, duration:0.12}}, {start:.3f});')
            tw = ws - 0.06
            js.append(f'tl.fromTo("#{tid}-w", {{opacity:0, filter:"blur(6px)"}}, {{opacity:1, filter:"blur(0px)", duration:0.16, ease:"power1.out"}}, {tw:.3f});')
            js.append(f'tl.fromTo("#{tid}-u", {{scaleX:0}}, {{scaleX:1, duration:0.45, ease:"power2.out"}}, {tw + 0.2:.3f});')
        else:
            ws, we, _, wj = find(words, it["text"], it["t"])
            start = ws - 0.1
            nxt = words[wj + 1]["start"] if wj + 1 < len(words) else root_dur
            end = max(we + it.get("hold", 0.7), ws + 1.2)
            if nxt - we > 0.5:
                end = min(max(end, nxt - 0.05), we + 1.5)
            if args.colo:  # some quando a próxima palavra (fora do título) começa: ela vira legenda
                end = max(min(we + 0.3, nxt - 0.02), ws + 0.6)
            size = it.get("size", 84) * k * args.scale
            items.append(f'    <div id="{tid}" class="tt a" style="top:{cy - size * 0.62:.0f}px">'
                         f'<div id="{tid}-w" class="aw" style="font-size:{size:.0f}px">{html.escape(it["text"])}</div></div>')
            js.append(f'tl.fromTo("#{tid}-w", {{opacity:0, filter:"blur(5px)"}}, {{opacity:1, filter:"blur(0px)", duration:0.2, ease:"power1.out"}}, {start:.3f});')
        end = min(end, root_dur, starts[n + 1] - 0.06 if n + 1 < len(spec) else root_dur)
        js.insert(len(js), f'tl.to("#{tid}", {{opacity:0, filter:"blur(4px)", duration:0.18, ease:"power1.in"}}, {end - 0.18:.3f});')
        js.insert(0, f'tl.set("#{tid}", {{opacity:1}}, {start:.3f});')
        spoken0 = (ls if "word" in it and ls is not None else ws)
        excl.append((round(start, 2), round(end, 2)) if args.colo else (round(spoken0 - 0.05, 2), round(we - 0.04, 2)))
        print(f"  {start:6.2f}-{end:6.2f}  {it.get('lead', '')} | {it.get('word', it.get('text'))}")

    faces = "".join(
        f'    @font-face {{ font-family: "PoppinsT"; font-weight: {w}; src: url("assets/fonts/poppins-{w}-normal.woff2") format("woff2"); }}\n'
        for w in (300, 400, 700))
    shadow = "0 2px 16px rgba(0,0,0,.40), 0 1px 3px rgba(0,0,0,.30)"
    comp = f"""<!-- Títulos do topo gerados por tools/make_toptitles.py -->
<template>
  <style>
{faces}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    .tt {{ position: absolute; left: 0; width: {W}px; display: flex; flex-direction: column; align-items: center;
      font-family: "PoppinsT", "Poppins", sans-serif; color: #fff; text-shadow: {shadow}; opacity: 0; }}
    .ld {{ font-weight: 400; font-size: {args.lead_size * k:.0f}px; letter-spacing: 0.06em; opacity: 0; margin-bottom: {4 * k:.0f}px; }}
    .bw {{ position: relative; font-weight: 700; line-height: 1.05; letter-spacing: -0.005em; opacity: 0; white-space: nowrap; }}
    .ul {{ position: absolute; left: 17%; right: 7%; bottom: -0.1em; height: {3.5 * k:.1f}px; background: {args.line};
      transform-origin: 0 50%; transform: scaleX(0); box-shadow: none; }}
    .aw {{ font-weight: 300; line-height: 1.1; letter-spacing: 0.01em; opacity: 0; white-space: nowrap; }}
  </style>
  <div id="root" data-composition-id="topo" data-width="{W}" data-height="{H}">
{chr(10).join(items)}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + '      ').join(js)}
      window.__timelines["topo"] = tl;
    }})();
  </script>
</template>
"""
    tool = [sys.executable, str(ROOT / "tools" / "add_overlay.py"), str(hf)]
    subprocess.run(tool + ["--remove", "topo"], check=True, stdout=subprocess.DEVNULL)
    (hf / "compositions" / "topo.html").write_text(comp)
    subprocess.run(tool + ["topo", "topo", "0", str(root_dur), "--custom"], check=True)
    print("--exclude " + ",".join(f"{a}-{b}" for a, b in excl))


if __name__ == "__main__":
    main()
