"""Zoom alternado a cada corte (estilo "Editorial de Autoridade").

Cada trecho do edl.json vira um plano: normal (1,18×) e fechado (1,40×), alternando, sem
transição (corte seco). O recorte é feito direto do ARQUIVO ORIGINAL (4K) e só depois reduzido
para 1080×1920, então o plano fechado continua nítido.

O enquadramento usa o centro do rosto (--cx, fração da largura) e o topo da cabeça (--head,
fração da altura) medidos no original: a cabeça fica em ~--head-target da altura (29–32%).
Meça num frame:  ffmpeg -ss 10 -i bruto.mov -frames:v 1 -vf scale=540:-1 f.jpg

Saída: edit/cortado_zoom.mp4 (mesmos tempos do cortado.mp4, áudio do cortado.mp4).

Uso:
    python tools/zoom_cut.py videos/proj/edit --cx 0.54 --head 0.21
    python tools/zoom_cut.py videos/proj/edit --zooms 1.18,1.40 --first fechado
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def probe_dur(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nw=1:nk=1", str(p)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def count_frames(p: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True)
    return int(out.stdout.strip())


def probe_size(p: Path) -> tuple[int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation", "-of", "json", str(p)],
                         capture_output=True, text=True, check=True)
    s = json.loads(out.stdout)["streams"][0]
    w, h = s["width"], s["height"]
    rot = next((sd.get("rotation") for sd in s.get("side_data_list", []) if "rotation" in sd), 0)
    if int(round(float(rot or 0))) % 180:
        w, h = h, w
    return w, h


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edit_dir", type=Path)
    ap.add_argument("--zooms", default="1.18,1.40", help="zoom normal,fechado")
    ap.add_argument("--first", default="normal", choices=["normal", "fechado"])
    ap.add_argument("--cx", type=float, default=0.5, help="centro do rosto no original (fração da largura)")
    ap.add_argument("--head", type=float, default=0.22, help="topo da cabeça no original (fração da altura)")
    ap.add_argument("--head-target", type=float, default=0.31, help="onde a cabeça deve ficar no quadro final")
    ap.add_argument("--fps", default="24")
    ap.add_argument("--crf", default="17")
    ap.add_argument("-o", "--output", type=Path, default=None)
    args = ap.parse_args()

    ed = args.edit_dir.resolve()
    edl = json.loads((ed / "edl.json").read_text())
    segs = sorted((ed / "clips_graded").glob("seg_*.mp4"))
    if len(segs) != len(edl["ranges"]):
        raise SystemExit("rode o render do video-use antes (precisa de clips_graded/ e cortado.mp4)")
    grade = edl.get("grade") or ""
    grade = "" if grade in ("none", "auto") else grade
    z_norm, z_close = (float(v) for v in args.zooms.split(","))
    out_dir = ed / "clips_zoom"
    out_dir.mkdir(exist_ok=True)
    order = [z_norm, z_close] if args.first == "normal" else [z_close, z_norm]

    plan = []
    for i, (r, seg) in enumerate(zip(edl["ranges"], segs)):
        src = Path(edl["sources"][r["source"]])
        W, H = probe_size(src)
        z = order[i % 2]
        cw, ch = W / z, H / z
        cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
        x = min(max(args.cx * W - cw / 2, 0), W - cw)
        y = min(max(args.head * H - args.head_target * ch, 0), H - ch)
        head_final = (args.head * H - y) / ch
        dur = probe_dur(seg)
        nfr = count_frames(seg)  # mesmo nº de quadros do segmento do video-use → sincronia exata
        vf = f"crop={cw}:{ch}:{int(x)}:{int(y)},scale=1080:1920:flags=lanczos"
        if grade:
            vf += "," + grade
        vf += ",format=yuv420p"
        out = out_dir / f"z_{i:02d}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{r['start']:.3f}", "-i", str(src),
                        "-t", f"{dur + 0.2:.3f}", "-vf", vf, "-frames:v", str(nfr), "-an", "-c:v", "libx264", "-preset", "medium",
                        "-crf", args.crf, "-r", args.fps, str(out)], check=True)
        plan.append(out)
        print(f"  [{i:02d}] {r['start']:6.2f}-{r['end']:6.2f}  zoom {z:.2f}×  cabeça em {head_final * 100:.0f}%")

    lst = out_dir / "concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in plan))
    out = args.output or (ed / "cortado_zoom.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-i", str(ed / "cortado.mp4"), "-map", "0:v", "-map", "1:a", "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    print(f"→ {out}  ({probe_dur(out):.2f}s; cortado.mp4 {probe_dur(ed / 'cortado.mp4'):.2f}s)")


if __name__ == "__main__":
    main()
