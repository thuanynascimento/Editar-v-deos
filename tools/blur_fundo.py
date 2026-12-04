#!/usr/bin/env python3
"""Fundo desfocado ("modo retrato"): pessoa nítida sobre o próprio vídeo desfocado.

Estilo da referência reels-02: todo o cenário (vidro, plantas, mesa) fica desfocado e só a
pessoa fica nítida. Usa o recorte com alpha gerado por:
    node_modules/.bin/hyperframes remove-background <video> -o <recorte.webm> --quality best

Uso:
    python tools/blur_fundo.py videos/proj/edit/cortado_zoom.mp4 videos/proj/edit/recorte/pessoa.webm \
        -o videos/proj/edit/cortado_blur.mp4 [--sigma 14] [--feather 1.5] [--grade "<filtro ffmpeg>"]

    --sigma    força do desfoque (gblur, em px a 1080×1920; referência ≈ 14)
    --feather  suaviza a borda do recorte (evita contorno serrilhado)
    --grade    filtro de cor aplicado no final (opcional)
    --hf       pasta do projeto HyperFrames: também grava assets/video.mp4 (keyframe a cada 1 s)
"""
import argparse
import subprocess
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("recorte")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--sigma", type=float, default=14)
    ap.add_argument("--feather", type=float, default=1.5)
    ap.add_argument("--grade", default="")
    ap.add_argument("--fps", default="24")
    ap.add_argument("--hf", default="")
    a = ap.parse_args()

    fc = (f"[0:v]gblur=sigma={a.sigma}:steps=3[bg];"
          f"[1:v]format=yuva420p,split[p][m];[m]alphaextract,gblur=sigma={a.feather}[ma];"
          f"[p][ma]alphamerge[pf];"
          f"[bg][pf]overlay=0:0:format=auto:shortest=1,format=yuv420p")
    if a.grade:
        fc += "," + a.grade
    fc += "[v]"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", a.video, "-c:v", "libvpx-vp9", "-i", a.recorte,
           "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
           "-crf", "17", "-pix_fmt", "yuv420p", "-r", a.fps, "-g", a.fps, "-c:a", "copy",
           "-movflags", "+faststart", a.output]
    subprocess.run(cmd, check=True)
    print(f"→ {a.output}")
    if a.hf:
        dst = Path(a.hf) / "assets" / "video.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.output, "-c", "copy", str(dst)], check=True)
        print(f"→ {dst}")


if __name__ == "__main__":
    main()
