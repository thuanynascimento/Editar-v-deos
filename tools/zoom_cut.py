"""Zoom alternado a cada corte (estilo "Editorial de Autoridade").

Re-extrai cada segmento do EDL direto da FONTE (4K → sem perda ao aproximar), com um
enquadramento fixo por segmento — alterna "normal" (1,18×) e "fechado" (1,40×), corte seco,
sem zoom animado. O enquadramento segue o rosto (detector Haar do OpenCV, mediana de
3 quadros do segmento): centralizado na horizontal e com o topo da cabeça na altura pedida
(32 % no normal, 29 % no fechado).

Precisa do corte já renderizado pelo video-use (usa clips_graded/seg_NN.mp4 para contar os
quadros exatos de cada segmento — a timeline e as palavras não mudam) e substitui
edit/cortado.mp4 (o original fica em edit/cortado_sem_zoom.mp4).

Uso:
    python tools/zoom_cut.py videos/proj/edit
    python tools/zoom_cut.py videos/proj/edit --normal 1.18 --fechado 1.40 --head 32,29
    python tools/zoom_cut.py videos/proj/edit --comecar fechado
    python tools/zoom_cut.py videos/proj/edit --rotacao 1.5       # endireita câmera torta (graus, + = horário)

Rotação (--rotacao, ou campo "rotacao" do edl.json): gira a fonte e corta as bordas pretas; o
zoom de cada plano é compensado para o enquadramento final continuar 1,18×/1,40× da fonte.
Medir o ângulo pelas linhas verticais do cenário (caixilhos, portas, quinas) com HoughLinesP.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def frames_of(p: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
                        "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return int(r.stdout.strip())


PRE = ""  # filtro de rotação aplicado antes de tudo (definido em main)


def rotate_filter(deg: float, w: int, h: int) -> tuple[str, float]:
    """Gira deg graus (horário) e corta o maior retângulo de mesma proporção sem cantos pretos.
    Devolve (filtro, fator de zoom já aplicado)."""
    import math
    if abs(deg) < 1e-3:
        return "", 1.0
    t = math.radians(abs(deg))
    k = math.cos(t) + max(w / h, h / w) * math.sin(t)
    return (f"rotate={deg}*PI/180:ow=iw:oh=ih:c=black:bilinear=1,"
            f"crop=trunc(iw/{k:.6f}/2)*2:trunc(ih/{k:.6f}/2)*2"), k


def grab(src: str, t: float, out: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1",
                    "-vf", (PRE + "," if PRE else "") + "scale=720:-2", str(out)], check=True)


def detect_head(src: str, start: float, end: float, tmp: Path) -> tuple[float, float] | None:
    """(centro_x, topo_da_cabeça) normalizados, mediana de 3 quadros."""
    import cv2
    import numpy as np
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    xs, tops = [], []
    for k, f in enumerate((0.2, 0.5, 0.8)):
        img_p = tmp / f"h{k}.jpg"
        grab(src, start + (end - start) * f, img_p)
        img = cv2.imread(str(img_p))
        h, w = img.shape[:2]
        faces = casc.detectMultiScale(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(w // 10, w // 10))
        if len(faces) == 0:
            continue
        x, y, fw, fh = max(faces, key=lambda b: b[2] * b[3])
        xs.append((x + fw / 2) / w)
        tops.append((y - 0.20 * fh) / h)  # a caixa do Haar começa na testa; topo do cabelo ~0,2 da caixa acima (calibrado)
    if not xs:
        return None
    return float(np.median(xs)), float(np.median(tops))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit_dir", type=Path)
    ap.add_argument("--normal", type=float, default=1.18)
    ap.add_argument("--fechado", type=float, default=1.40)
    ap.add_argument("--head", default="32,29", help="topo da cabeça em %% da altura: normal,fechado")
    ap.add_argument("--comecar", choices=["normal", "fechado"], default="normal")
    ap.add_argument("--crf", default="16")
    ap.add_argument("--rotacao", type=float, default=None,
                    help="graus para endireitar (+ = horário); padrão: campo 'rotacao' do edl.json ou 0")
    args = ap.parse_args()

    edit = args.edit_dir.resolve()
    edl = json.loads((edit / "edl.json").read_text())
    grade = edl.get("grade") or ""
    if grade in ("none", "auto") or grade.replace("_", "").isalnum():
        grade = ""  # presets do video-use não se aplicam aqui; use filtro ffmpeg cru
    segs = sorted((edit / "clips_graded").glob("seg_*.mp4"))
    if len(segs) != len(edl["ranges"]):
        raise SystemExit("rode o render.py do video-use antes (clips_graded não bate com o EDL)")
    base = edit / "cortado_sem_zoom.mp4"
    if not base.exists():
        shutil.copy2(edit / "cortado.mp4", base)
    fps_raw = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=r_frame_rate", "-of", "csv=p=0", str(base)],
                             capture_output=True, text=True).stdout.strip()
    head_n, head_f = (float(v) / 100 for v in args.head.split(","))
    deg = args.rotacao if args.rotacao is not None else float(edl.get("rotacao", 0))
    if args.rotacao is not None:
        edl["rotacao"] = deg
        (edit / "edl.json").write_text(json.dumps(edl, indent=2, ensure_ascii=False))
    src0 = next(iter(edl["sources"].values()))
    dims = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height:stream_side_data=rotation", "-of", "json", src0],
                          capture_output=True, text=True).stdout
    st = json.loads(dims)["streams"][0]
    sw, sh = st["width"], st["height"]
    if any(abs(int(sd.get("rotation", 0))) % 180 == 90 for sd in st.get("side_data_list", [])):
        sw, sh = sh, sw
    global PRE
    PRE, k_rot = rotate_filter(deg, sw, sh)
    if PRE:
        print(f"  rotação {deg:+.2f}° (corte de bordas {k_rot:.3f}×, compensado no zoom)")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        parts = []
        last = (0.5, 0.27)
        for i, (r, seg) in enumerate(zip(edl["ranges"], segs)):
            src = edl["sources"][r["source"]]
            fechado = (i % 2 == 1) ^ (args.comecar == "fechado")
            z, head = (args.fechado, head_f) if fechado else (args.normal, head_n)
            det = detect_head(src, r["start"], r["end"], tmp) or last
            last = det
            cx, top = det
            cw = k_rot / z  # largura da janela relativa ao quadro já endireitado
            x0 = min(max(cx - cw / 2, 0), 1 - cw)
            y0 = min(max(top - head * cw, 0), 1 - cw)
            n = frames_of(seg)
            vf = ((PRE + ",") if PRE else "") + (f"crop=trunc(iw*{cw:.5f}/2)*2:trunc(ih*{cw:.5f}/2)*2:iw*{x0:.5f}:ih*{y0:.5f},"
                  f"scale=1080:1920:flags=lanczos,setsar=1" + (f",{grade}" if grade else ""))
            out = tmp / f"z{i:02d}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{r['start']:.3f}", "-i", src,
                            "-vf", vf, "-r", fps_raw, "-frames:v", str(n), "-an",
                            "-c:v", "libx264", "-preset", "medium", "-crf", args.crf, "-pix_fmt", "yuv420p",
                            str(out)], check=True)
            parts.append(out)
            print(f"  seg {i:02d} {'fechado' if fechado else 'normal '} {z:.2f}×  rosto x={cx:.2f} "
                  f"topo={top:.2f} → cabeça em {(top - y0) / cw * 100:.0f}%  ({n} quadros)")
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        vid = tmp / "v.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", str(vid)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(base), "-map", "0:v:0",
                        "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart", str(edit / "cortado.mp4")],
                       check=True)
    print(f"→ {edit / 'cortado.mp4'} (sem zoom: {base.name})")


if __name__ == "__main__":
    main()
