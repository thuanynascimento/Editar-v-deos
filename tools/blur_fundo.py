"""Fundo desfocado ("modo retrato") com a pessoa nítida.

Precisa do recorte da pessoa com alpha, feito sobre o MESMO vídeo:
    node_modules/.bin/hyperframes remove-background edit/cortado_zoom.mp4 -o edit/recorte/pessoa.webm --quality best

O fundo é o próprio vídeo com desfoque gaussiano (--blur, px em 1080 de largura; 14 = folha de
estilo); a pessoa entra por cima com a borda do alpha levemente suavizada.

Uso:
    python tools/blur_fundo.py videos/proj/edit                      # cortado_zoom.mp4 → cortado_estilo.mp4
    python tools/blur_fundo.py videos/proj/edit --video edit/cortado.mp4 --blur 10
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit_dir", type=Path)
    ap.add_argument("--video", type=Path, default=None, help="padrão: edit/cortado_zoom.mp4")
    ap.add_argument("--matte", type=Path, default=None, help="padrão: edit/recorte/pessoa.webm")
    ap.add_argument("--blur", type=float, default=14.0)
    ap.add_argument("--feather", type=float, default=1.5, help="suavização da borda do alpha (px)")
    ap.add_argument("--crf", default="17")
    ap.add_argument("-o", "--output", type=Path, default=None)
    args = ap.parse_args()

    ed = args.edit_dir.resolve()
    video = (args.video or ed / "cortado_zoom.mp4").resolve()
    matte = (args.matte or ed / "recorte" / "pessoa.webm").resolve()
    out = args.output or (ed / "cortado_estilo.mp4")
    # gblur sigma ≈ raio/2 para parecer com o "blur 14 px" de editores (CSS/CapCut)
    sigma = args.blur / 2
    fc = (
        f"[0:v]split[a][b];"
        f"[a]gblur=sigma={sigma:.2f}:steps=3[bg];"
        # alpha do recorte (VP9 com alpha precisa do decoder libvpx)
        f"[1:v]format=yuva420p,alphaextract,gblur=sigma={args.feather}[m];"
        f"[b][m]alphamerge[fg];"
        f"[bg][fg]overlay=shortest=1:format=auto,format=yuv420p[v]"
    )
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-c:v", "libvpx-vp9", "-i", str(matte),
                    "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
                    "-crf", args.crf, "-c:a", "copy", "-movflags", "+faststart", str(out)], check=True)
    print(f"→ {out}")


if __name__ == "__main__":
    main()
