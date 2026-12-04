"""Fundo suavemente desfocado com a pessoa nítida (sem halo) + closes com corte seco.

Usa edit/cortado.mp4 e o recorte edit/recorte/pessoa.webm (hyperframes remove-background).
Por quadro:
  1. alpha do recorte → erode ~2 px (tira a franja de fundo presa no cabelo) → suaviza 2–3 px;
  2. fundo desfocado SEM a silhueta: blur(fundo × máscara) / blur(máscara), com a máscara
     dilatada — a pessoa não "vaza" para o fundo como sombra/halo em volta do contorno;
  3. pessoa nítida por cima; 4. nos trechos de close, escala os dois juntos (origem 50% 30%).

Uso:
    python tools/fundo_desfocado.py videos/proj/edit --blur 6 --closes "8.46-14.34,26.26-33.71"
Saída: edit/composto.mp4 (com o áudio do cortado.mp4).
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np


def probe(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "json", str(path)],
                         capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(d)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit_dir", type=Path)
    ap.add_argument("--blur", type=float, default=6.0, help="desfoque do fundo (px, como CSS blur)")
    ap.add_argument("--closes", default="", help="faixas 'ini-fim,...' (s, timeline do corte) em close")
    ap.add_argument("--zoom", type=float, default=1.28)
    ap.add_argument("--origem", default="0.5,0.3", help="ponto fixo do close (fração x,y)")
    ap.add_argument("--erode", type=int, default=2, help="px tirados da borda do recorte")
    ap.add_argument("--feather", type=float, default=1.3, help="suavização da borda (sigma, px)")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("-o", "--output", type=Path)
    args = ap.parse_args()

    edit = args.edit_dir.resolve()
    src, matte = edit / "cortado.mp4", edit / "recorte" / "pessoa.webm"
    out = args.output or edit / "composto.mp4"
    W, H, fps = probe(src)
    closes = [tuple(float(v) for v in r.split("-")) for r in args.closes.split(",") if r.strip()]
    ox, oy = (float(v) for v in args.origem.split(","))

    dec_v = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(src), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                             stdout=subprocess.PIPE)
    dec_a = subprocess.Popen(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(matte),
                              "-vf", f"alphaextract,scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{W}x{H}", "-r", f"{fps}", "-i", "-", "-i", str(src),
                            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", str(args.crf),
                            "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", str(out)],
                           stdin=subprocess.PIPE)

    k_er = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * args.erode + 1,) * 2) if args.erode else None
    k_di = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    zw, zh = round(W * args.zoom), round(H * args.zoom)
    cx, cy = round(ox * zw - ox * W), round(oy * zh - oy * H)
    fsz, asz = W * H * 3, W * H
    i = 0
    while True:
        fb = dec_v.stdout.read(fsz)
        ab = dec_a.stdout.read(asz)
        if len(fb) < fsz:
            break
        frame = np.frombuffer(fb, np.uint8).reshape(H, W, 3).astype(np.float32)
        if len(ab) == asz:
            a = np.frombuffer(ab, np.uint8).reshape(H, W).astype(np.float32) / 255.0
        else:  # recorte acabou antes: reaproveita o último alpha
            pass
        hole = cv2.dilate((a > 0.15).astype(np.float32), k_di)
        m = 1.0 - hole
        num = cv2.GaussianBlur(frame * m[..., None], (0, 0), args.blur, borderType=cv2.BORDER_REFLECT)
        den = cv2.GaussianBlur(m, (0, 0), args.blur, borderType=cv2.BORDER_REFLECT)
        plain = cv2.GaussianBlur(frame, (0, 0), args.blur * 3, borderType=cv2.BORDER_REFLECT)
        w = np.clip(den / 0.25, 0, 1)[..., None]
        bg = np.where(den[..., None] > 1e-3, num / np.maximum(den, 1e-3)[..., None], plain)
        bg = bg * w + plain * (1 - w)
        ap_ = cv2.erode(a, k_er) if k_er is not None else a
        ap_ = cv2.GaussianBlur(ap_, (0, 0), args.feather)[..., None]
        comp = frame * ap_ + bg * (1 - ap_)
        t = i / fps
        if any(s <= t < e for s, e in closes):
            big = cv2.resize(comp, (zw, zh), interpolation=cv2.INTER_CUBIC)
            comp = big[cy:cy + H, cx:cx + W]
        enc.stdin.write(np.clip(comp, 0, 255).astype(np.uint8).tobytes())
        i += 1
        if i % 120 == 0:
            print(f"  {i} quadros ({t:.1f}s)", flush=True)
    enc.stdin.close()
    enc.wait()
    dec_v.wait()
    dec_a.kill()
    print(f"→ {out} ({i} quadros)")


if __name__ == "__main__":
    main()
