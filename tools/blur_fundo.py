"""Desfoque de fundo ("modo retrato") usando o recorte da pessoa.

Entrada: edit/cortado.mp4 + edit/recorte/pessoa.webm (hyperframes remove-background).
Saída:   edit/hyperframes/assets/video.mp4 (substitui o vídeo base do HyperFrames; o áudio
         é copiado do cortado). O original vai para assets/video_nitido.mp4 na 1ª vez.

A pessoa fica nítida; o fundo recebe gblur. Opcionalmente, a faixa de baixo da tela (mesa,
notebook — mesmo plano de foco da pessoa) continua nítida com --nitido-abaixo (px, em 1920).

Uso:
    python tools/blur_fundo.py videos/proj/edit --sigma 14 --nitido-abaixo 1500
"""
import argparse
import shutil
import subprocess
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit_dir", type=Path)
    ap.add_argument("--sigma", type=float, default=14, help="intensidade do desfoque do fundo")
    ap.add_argument("--nitido-abaixo", type=int, default=0, help="y (px) a partir do qual nada é desfocado; 0 = desliga")
    ap.add_argument("--rampa", type=int, default=140, help="altura (px) da transição para a faixa nítida")
    ap.add_argument("--borda", type=float, default=2.5, help="suavização da borda do recorte (sigma)")
    args = ap.parse_args()

    e = args.edit_dir.resolve()
    hf_assets = e / "hyperframes" / "assets"
    src = e / "cortado.mp4"
    matte = e / "recorte" / "pessoa.webm"
    keep = hf_assets / "video_nitido.mp4"
    if not keep.exists():
        shutil.copy2(hf_assets / "video.mp4", keep)

    m = "[1:v]alphaextract,format=gray"
    if args.nitido_abaixo:
        y0, r = args.nitido_abaixo - args.rampa, args.rampa
        m += f",geq=lum='max(p(X,Y),clip((Y-{y0})*255/{r},0,255))'"
    m += f",gblur=sigma={args.borda}[mask]"
    fc = (f"{m};[0:v]split[a][b];[a]gblur=sigma={args.sigma}[bg];"
          f"[b][mask]alphamerge[fg];[bg][fg]overlay=format=auto,format=yuv420p[v]")
    out = hf_assets / "video.mp4"
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y", "-i", str(src), "-c:v", "libvpx-vp9", "-i", str(matte),
           "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "16",
           "-preset", "medium", "-c:a", "copy", "-r", "24", str(out)]
    subprocess.run(cmd, check=True)
    print(f"→ {out}")


if __name__ == "__main__":
    main()
