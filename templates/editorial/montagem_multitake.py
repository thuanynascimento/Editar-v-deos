"""Montagem editorial "Réveillon Luz da Lua" — v2 (ffmpeg puro, timeline declarada aqui).

v2: abertura = vídeo pronto da cliente (px/abertura.mp4, com o som dele, sem grade);
headline 5 s por cima dele; sem trilha; salto em câmera lenta (px/glam_lento.mp4) e
sequência de variedade (px/variedade_seq.mp4).

python videos/luz-da-lua/edit/montagem.py [--draft] [-o saida.mp4]
"""
import json, subprocess, argparse
from pathlib import Path
import numpy as np
import scipy.io.wavfile as wav

P = Path(__file__).resolve().parent.parent  # videos/luz-da-lua
E = P / "edit"
px = P / "px"
ap = argparse.ArgumentParser()
ap.add_argument("--draft", action="store_true")
ap.add_argument("-o", default=str(E / "final.mp4"))
ap.add_argument("--headline", choices=["reveillon", "colecao", "nenhuma"], default="reveillon")
args = ap.parse_args()

FPS = 30
X_SP, X_END, X_LOGO = 0.4, 0.6, 1.0   # fades cruzados: abertura→fala, fala→final, final→logo
HL_DUR = 5.0                           # headline por cima da abertura

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).decode())

OPEN = px / "abertura.mp4"
edl = json.load(open(E / "edl.json"))
RANGES = [(r["start"], r["end"]) for r in edl["ranges"]]
RANGES[-1] = (RANGES[-1][0], 86.75)  # respiro depois de "bolsas também" antes do plano final
END = ("final_seq", 0.0, 9.5)   # 8142 → 8129 → 8138 → 8137 em câmera lenta
LOGO_HOLD = 1.3

op_len = dur(OPEN)
sp_start = op_len - X_SP
sp_len = sum(b - a for a, b in RANGES)
end_rel = sp_len - X_END                 # início do plano final, relativo ao início da fala
logo_start = sp_start + end_rel + END[2] - X_LOGO
total = logo_start + LOGO_HOLD + 1.1667

def src2rel(t):
    """tempo da fonte (bruto) → tempo relativo ao início da fala"""
    acc = 0.0
    for a, b in RANGES:
        if a <= t <= b:
            return acc + (t - a)
        acc += b - a
    raise ValueError(t)

# inserções: (arquivo, inicio no take, duracao, tempo da fonte onde entra, fade)
INSERTS = [
    ("8142", 0.5, 2.0, 12.40, 0.4),            # "coleção especial"
    ("8141", 0.3, 1.9, 55.90, 0.4),            # "rasteira"
    ("glam_lento", 0.0, 4.4, 59.00, 0.7),      # "para quem também quer usar salto ou vai numa festa mais glamourosa" (câmera lenta, camada suave)
    ("variedade_seq", 0.0, 4.5, 76.70, 0.4),   # "Então são várias opções que não se limitam apenas aos calçados"
]
print(f"abertura 0–{op_len:.2f}s | fala {sp_start:.2f}–{sp_start+sp_len:.2f} | final {sp_start+end_rel:.2f} | "
      f"logo {logo_start:.2f} | total {total:.2f}s")
for f, s, d, t, x in INSERTS:
    o = sp_start + src2rel(t)
    print(f"  inserção {f}: {o:.2f}–{o+d:.2f}")

GRADE = ("colorbalance=rs=0.012:gs=0.004:bs=-0.03:rm=0.018:gm=0.004:bm=-0.03:rh=0.01:gh=0.004:bh=-0.02,"
         "eq=contrast=0.93:saturation=0.9:gamma=1.02,"
         "curves=master='0/0.03 0.25/0.255 0.75/0.75 1/0.955',"
         "vignette=angle=PI/5.5,noise=alls=5:allf=t")
NORM = f"scale=1080:1920:flags=lanczos,setsar=1,fps={FPS},format=yuv420p,settb=1/{FPS}"

inp, fc = [], []
idx = 0
def I(path, ss=None, t=None, loop=False):
    global idx
    a = []
    if loop: a += ["-loop", "1"]
    if ss is not None: a += ["-ss", f"{ss:.3f}"]
    if t is not None: a += ["-t", f"{t:.3f}"]
    inp.extend(a + ["-i", str(path)])
    idx += 1
    return idx - 1

# fala (cortes do EDL) + plano final — tudo isso recebe o grade
ib = I(P / "bruto.mp4")
fc.append(f"[{ib}:v]split={len(RANGES)}" + "".join(f"[b{k}]" for k in range(len(RANGES))))
segs = []
for k, (a, b) in enumerate(RANGES):
    fc.append(f"[b{k}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,{NORM}[s{k}]"); segs.append(f"[s{k}]")
fc.append("".join(segs) + f"concat=n={len(segs)}:v=1:a=0,settb=1/{FPS}[sp]")
ie = I(px / f"{END[0]}.mp4", ss=END[1], t=END[2])
fc.append(f"[{ie}:v]{NORM}[end]")
fc.append(f"[sp][end]xfade=transition=fade:duration={X_END}:offset={end_rel:.3f}[m]")
cur = "m"
for k, (f, s, d, t, x) in enumerate(INSERTS):
    i = I(px / f"{f}.mp4", ss=s, t=d)
    rel = src2rel(t)
    fc.append(f"[{i}:v]{NORM},format=yuva420p,fade=t=in:st=0:d={x}:alpha=1,"
              f"fade=t=out:st={d-x:.3f}:d={x}:alpha=1,setpts=PTS-STARTPTS+{rel:.3f}/TB[in{k}]")
    fc.append(f"[{cur}][in{k}]overlay=eof_action=pass:format=auto[ov{k}]"); cur = f"ov{k}"
fc.append(f"[{cur}]{GRADE},format=yuv420p,settb=1/{FPS}[g]")

# abertura da cliente (sem grade) → fala
io = I(OPEN)
fc.append(f"[{io}:v]{NORM}[op]")
fc.append(f"[op][g]xfade=transition=fade:duration={X_SP}:offset={sp_start:.3f}[m1]")

# headline por cima da abertura (5 s)
HL = E / "headline"
L = HL_DUR + 0.2
if args.headline == "nenhuma":
    fc.append("[m1]null[h3]")
else:
    tit, ty, sy = {"reveillon": ("titulo.png", 740, 960), "colecao": ("titulo_colecao.png", 650, 975)}[args.headline]
    isc = I(HL / "scrim.png", loop=True, t=L)
    iti = I(HL / tit, loop=True, t=L)
    isu = I(HL / "sub.png", loop=True, t=L)
    fo = HL_DUR - 0.7
    fc.append(f"[{isc}:v]format=rgba,fps={FPS},fade=t=in:st=0.1:d=0.6:alpha=1,fade=t=out:st={fo:.2f}:d=0.7:alpha=1[sc]")
    fc.append(f"[{iti}:v]format=rgba,fps={FPS},fade=t=in:st=0.35:d=0.8:alpha=1,fade=t=out:st={fo-0.1:.2f}:d=0.7:alpha=1[ti]")
    fc.append(f"[{isu}:v]format=rgba,fps={FPS},fade=t=in:st=0.65:d=0.8:alpha=1,fade=t=out:st={fo-0.05:.2f}:d=0.7:alpha=1[su]")
    fc.append("[m1][sc]overlay=0:0:eof_action=pass[h1]")
    fc.append(f"[h1][ti]overlay=x=0:y='{ty}+18*pow(1-min(1,max(0,(t-0.35)/0.9)),2)':eval=frame:eof_action=pass[h2]")
    fc.append(f"[h2][su]overlay=x=0:y='{sy}+14*pow(1-min(1,max(0,(t-0.65)/0.9)),2)':eval=frame:eof_action=pass[h3]")

# logo (sem grade)
il = I(P / "raw" / "logo.mov")
fc.append(f"[{il}:v]{NORM},tpad=start_mode=clone:start_duration={LOGO_HOLD}[logo]")
fc.append(f"[h3][logo]xfade=transition=fade:duration={X_LOGO}:offset={logo_start:.3f},format=yuv420p[vout]")

# ---------- áudio: som da abertura + voz (sem trilha) ----------
SR = 48000
def readwav(p):
    sr, x = wav.read(p)
    x = x.astype(np.float32) / (32768 if x.dtype == np.int16 else 1)
    if x.ndim > 1: x = x.mean(1)
    assert sr == SR, sr
    return x
def towav(src, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", str(SR), str(dst)], check=True)
    return readwav(dst)
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-9)

vsrc = E / "audio_limpo.wav" if (E / "audio_limpo.wav").exists() else P / "bruto.mp4"
v = towav(vsrc, E / "voz_src.wav")
N = int(total * SR) + SR
voz = np.zeros(N, np.float32)
pos = int(sp_start * SR)
fade = int(0.02 * SR)
for a, b in RANGES:
    seg = v[int(a * SR):int(b * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    voz[pos:pos + len(seg)] += seg; pos += len(seg)
speech = voz[int(sp_start * SR):pos]
v_rms = rms(speech[np.abs(speech) > 0.01])

ab = towav(OPEN, E / "abertura_audio.wav")
ab = ab[: int(op_len * SR)]
ab *= (v_rms * 10 ** (-3 / 20)) / rms(ab)            # som da abertura ~3 dB abaixo da voz
fo_n = int(0.6 * SR)                                   # sai suave quando a Ana começa
ab[-fo_n:] *= np.linspace(1, 0, fo_n)
mix = voz.copy()
mix[: len(ab)] += ab
tend = int(total * SR)
mix = mix[:tend]
wav.write(E / "mix_pre.wav", SR, (mix / max(1e-9, np.abs(mix).max()) * 0.7).astype(np.float32))

(E / "filter.txt").write_text(";".join(fc))
ia = idx
cmd = ["ffmpeg", "-v", "error", "-stats", "-y"] + inp + ["-i", str(E / "mix_pre.wav"),
       "-filter_complex_script", str(E / "filter.txt"),
       "-map", "[vout]", "-map", f"{ia}:a",
       "-c:v", "libx264", "-preset", "veryfast" if args.draft else "slow", "-crf", "23" if args.draft else "18",
       "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "pcm_s16le" if not args.o.endswith(".mp4") else "aac",
       "-b:a", "256k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", args.o]
subprocess.run(cmd, check=True)
print("→", args.o)
