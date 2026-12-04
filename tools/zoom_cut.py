#!/usr/bin/env python3
"""Corte com "punch-in": refaz o vídeo cortado a partir da FONTE (4K) com zoom por trecho.

Estilo da referência (reels-02): o enquadramento é mais fechado que o bruto e, a cada corte,
alterna entre um plano "normal" e um plano mais fechado (~20% a mais). Fazer o zoom a partir
do 4K mantém a nitidez (o render padrão já entrega 1080×1920, e dar zoom nele borra).

Mesmos -ss/-t/-r do render.py do video-use → mesma contagem de quadros por trecho; o áudio é
copiado do cortado.mp4 (já normalizado), então a sincronia não muda.

Uso:
    python tools/zoom_cut.py videos/proj/edit                       # gera edit/cortado_zoom.mp4
    python tools/zoom_cut.py videos/proj/edit --zooms 1.18,1.40 --cx 0.55 --head 0.405 \
        --head-out 0.32,0.29 --pattern NPNPNPNPNPN

    --zooms     fator de zoom do plano normal (N) e do fechado (P), relativo ao bruto inteiro
    --cx        centro horizontal da pessoa no bruto (0–1)
    --head      topo da cabeça no bruto (fração da altura)
    --head-out  onde o topo da cabeça deve ficar na saída, para N e P
    --pattern   sequência N/P por trecho do EDL (padrão: alterna começando em N)
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "vendor/video-use/helpers"))
import render as vu  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit_dir")
    ap.add_argument("--zooms", default="1.18,1.40")
    ap.add_argument("--cx", type=float, default=0.52)
    ap.add_argument("--head", type=float, default=0.40)
    ap.add_argument("--head-out", default="0.32,0.29")
    ap.add_argument("--pattern", default="")
    ap.add_argument("--fps", default="24")
    ap.add_argument("--crf", default="18")
    ap.add_argument("-o", "--output", default="")
    a = ap.parse_args()

    ed = Path(a.edit_dir)
    edl = json.loads((ed / "edl.json").read_text())
    ranges = edl["ranges"]
    zN, zP = [float(x) for x in a.zooms.split(",")]
    hN, hP = [float(x) for x in a.head_out.split(",")]
    pat = a.pattern or "".join("NP"[i % 2] for i in range(len(ranges)))
    if len(pat) < len(ranges):
        sys.exit(f"--pattern tem {len(pat)} letras, o EDL tem {len(ranges)} trechos")
    grade = edl.get("grade") or ""
    if grade in ("none", "auto"):
        grade = ""

    tmp = ed / "clips_zoom"
    tmp.mkdir(exist_ok=True)
    segs = []
    for i, r in enumerate(ranges):
        src = Path(edl["sources"][r["source"]])
        z, hout = (zN, hN) if pat[i] == "N" else (zP, hP)
        # recorte em frações do quadro (já rotacionado)
        w = 1 / z
        x = min(max(a.cx - w / 2, 0), 1 - w)
        y = min(max(a.head - hout * w, 0), 1 - w)
        crop = f"crop=iw*{w:.5f}:ih*{w:.5f}:iw*{x:.5f}:ih*{y:.5f}"
        vf = []
        if vu.is_hdr_source(src):
            vf.append(vu.TONEMAP_CHAIN)
        vf += [crop, "scale=1080:1920:flags=lanczos", "setsar=1"]
        if grade:
            vf.append(grade)
        out = tmp / f"z_{i:02d}.mp4"
        dur = r["end"] - r["start"]
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{r['start']:.3f}", "-i", str(src),
               "-t", f"{dur:.3f}", "-vf", ",".join(vf), "-an",
               "-c:v", "libx264", "-preset", "fast", "-crf", a.crf, "-pix_fmt", "yuv420p",
               "-r", a.fps, str(out)]
        subprocess.run(cmd, check=True)
        print(f"  trecho {i:2d} {pat[i]} zoom {z:.2f}  {r['start']:.2f}-{r['end']:.2f}")
        segs.append(out)

    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{s.resolve()}'\n" for s in segs))
    video = tmp / "video.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(video)], check=True)
    out = Path(a.output) if a.output else ed / "cortado_zoom.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(ed / "cortado.mp4"),
                    "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest",
                    "-movflags", "+faststart", str(out)], check=True)
    print(f"→ {out}")


if __name__ == "__main__":
    main()
