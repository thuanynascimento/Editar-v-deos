"""Montagem editorial "Réveillon Luz da Lua" — ffmpeg puro, timeline declarada aqui.

python videos/luz-da-lua/edit/montagem.py [--draft] [--musica piano|jazz]
"""
import json, subprocess, sys, argparse
from pathlib import Path
import numpy as np
import scipy.io.wavfile as wav

P = Path(__file__).resolve().parent.parent  # videos/luz-da-lua
E = P / "edit"
ap = argparse.ArgumentParser()
ap.add_argument("--draft", action="store_true")
ap.add_argument("--musica", default="piano")
ap.add_argument("-o", default=str(E / "final.mp4"))
args = ap.parse_args()

FPS = 30
X_OP, X_SP, X_END, X_LOGO = 0.25, 0.4, 0.6, 1.0   # durações dos fades cruzados
XI = 0.4                                          # fade das inserções

# abertura: (arquivo, inicio, duracao)
OPEN = [("8130", 0.0, 1.0), ("8140", 0.5, 1.0), ("8138", 4.4, 1.0), ("8131", 0.2, 1.25)]
edl = json.load(open(E / "edl.json"))
RANGES = [(r["start"], r["end"]) for r in edl["ranges"]]
RANGES[-1] = (RANGES[-1][0], 86.75)  # respiro depois de "bolsas também" antes do plano final
END = ("8137", 0.0, 3.35)
LOGO_HOLD = 1.3

op_len = sum(d for _, _, d in OPEN) - X_OP * (len(OPEN) - 1)
sp_start = op_len - X_SP
sp_len = sum(b - a for a, b in RANGES)
end_start = sp_start + sp_len - X_END
logo_start = end_start + END[2] - X_LOGO
logo_len = LOGO_HOLD + 1.1667
total = logo_start + logo_len

def src2out(t):
    acc = sp_start
    for a, b in RANGES:
        if a <= t <= b:
            return acc + (t - a)
        acc += b - a
    raise ValueError(t)

# inserções: (arquivo, inicio no take, duracao, momento na saída)
INSERTS = [
    ("8142", 0.5, 2.0, src2out(12.40)),   # "coleção especial"
    ("8141", 0.3, 2.0, src2out(56.20)),   # "rasteira"
    ("8135", 0.5, 2.2, src2out(61.70)),   # "salto ... festa mais glamourosa"
    ("8134", 1.0, 2.2, src2out(69.90)),   # "fechados e baixinhos" (cobre o corte seco)
    ("8128", 2.6, 2.2, src2out(79.00)),   # "não se limitam apenas aos calçados"
]
print(f"abertura {op_len:.2f}s | fala {sp_start:.2f}–{sp_start+sp_len:.2f} | final {end_start:.2f} | "
      f"logo {logo_start:.2f} | total {total:.2f}s")
for f, s, d, t in INSERTS:
    print(f"  inserção {f}: {t:.2f}–{t+d:.2f}")

GRADE = ("colorbalance=rs=0.012:gs=0.004:bs=-0.03:rm=0.018:gm=0.004:bm=-0.03:rh=0.01:gh=0.004:bh=-0.02,"
         "eq=contrast=0.93:saturation=0.9:gamma=1.02,"
         "curves=master='0/0.03 0.25/0.255 0.75/0.75 1/0.955',"
         "vignette=angle=PI/5.5,noise=alls=5:allf=t")
NORM = f"scale=1080:1920:flags=lanczos,setsar=1,fps={FPS},format=yuv420p,settb=1/{FPS}"

inp, fc = [], []
def add(path, ss=None, t=None, loop=False):
    a = []
    if loop: a += ["-loop", "1"]
    if ss is not None: a += ["-ss", f"{ss:.3f}"]
    if t is not None: a += ["-t", f"{t:.3f}"]
    inp.extend(a + ["-i", str(path)])
    return len(inp_idx) if False else None

idx = 0
def I(path, **kw):
    global idx
    add(path, **kw); idx += 1
    return idx - 1

px = P / "px"
# abertura
ops = []
for k, (f, s, d) in enumerate(OPEN):
    i = I(px / f"{f}.mp4", ss=s, t=d)
    fc.append(f"[{i}:v]{NORM}[op{k}]"); ops.append(f"op{k}")
cur, off = ops[0], 0.0
for k in range(1, len(ops)):
    off += OPEN[k - 1][2] - X_OP
    fc.append(f"[{cur}][{ops[k]}]xfade=transition=fade:duration={X_OP}:offset={off:.3f}[opx{k}]")
    cur = f"opx{k}"
op_out = cur
# falas
ib = I(P / "bruto.mp4")
segs = []
fc.append(f"[{ib}:v]split={len(RANGES)}" + "".join(f"[b{k}]" for k in range(len(RANGES))))
for k, (a, b) in enumerate(RANGES):
    fc.append(f"[b{k}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,{NORM}[s{k}]"); segs.append(f"[s{k}]")
fc.append("".join(segs) + f"concat=n={len(segs)}:v=1:a=0,settb=1/{FPS}[sp]")
# plano final
ie = I(px / f"{END[0]}.mp4", ss=END[1], t=END[2])
fc.append(f"[{ie}:v]{NORM}[end]")
fc.append(f"[{op_out}][sp]xfade=transition=fade:duration={X_SP}:offset={sp_start:.3f}[m1]")
fc.append(f"[m1][end]xfade=transition=fade:duration={X_END}:offset={end_start:.3f}[m2]")
# inserções por cima (fade cruzado de opacidade)
cur = "m2"
for k, (f, s, d, t) in enumerate(INSERTS):
    i = I(px / f"{f}.mp4", ss=s, t=d)
    fc.append(f"[{i}:v]{NORM},format=yuva420p,fade=t=in:st=0:d={XI}:alpha=1,"
              f"fade=t=out:st={d-XI:.3f}:d={XI}:alpha=1,setpts=PTS-STARTPTS+{t:.3f}/TB[in{k}]")
    fc.append(f"[{cur}][in{k}]overlay=eof_action=pass:format=auto[ov{k}]"); cur = f"ov{k}"
fc.append(f"[{cur}]{GRADE},format=yuv420p[g]")
# headline
HL = E / "headline"
isc = I(HL / "scrim.png", loop=True, t=3.4)
iti = I(HL / "titulo.png", loop=True, t=3.4)
isu = I(HL / "sub.png", loop=True, t=3.4)
fc.append(f"[{isc}:v]format=rgba,fps={FPS},fade=t=in:st=0.1:d=0.6:alpha=1,fade=t=out:st=2.5:d=0.7:alpha=1[sc]")
fc.append(f"[{iti}:v]format=rgba,fps={FPS},fade=t=in:st=0.35:d=0.8:alpha=1,fade=t=out:st=2.4:d=0.65:alpha=1[ti]")
fc.append(f"[{isu}:v]format=rgba,fps={FPS},fade=t=in:st=0.65:d=0.8:alpha=1,fade=t=out:st=2.45:d=0.6:alpha=1[su]")
fc.append("[g][sc]overlay=0:0:eof_action=pass[h1]")
fc.append("[h1][ti]overlay=x=0:y='740+18*pow(1-min(1,max(0,(t-0.35)/0.9)),2)':eval=frame:eof_action=pass[h2]")
fc.append("[h2][su]overlay=x=0:y='960+14*pow(1-min(1,max(0,(t-0.65)/0.9)),2)':eval=frame:eof_action=pass[h3]")
# logo (sem grade)
il = I(P / "raw" / "logo.mov")
fc.append(f"[{il}:v]{NORM},tpad=start_mode=clone:start_duration={LOGO_HOLD}[logo]")
fc.append(f"[h3][logo]xfade=transition=fade:duration={X_LOGO}:offset={logo_start:.3f},format=yuv420p[vout]")

# ---------- áudio (numpy) ----------
SR = 48000
def readwav(p):
    sr, x = wav.read(p)
    x = x.astype(np.float32) / (32768 if x.dtype == np.int16 else 1)
    if x.ndim > 1: x = x.mean(1)
    assert sr == SR, sr
    return x
voz_src = E / "audio_limpo.wav"
if not voz_src.exists():
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(P / "bruto.mp4"), "-ac", "1", "-ar", str(SR), str(E / "voz_src.wav")], check=True)
    voz_src = E / "voz_src.wav"
else:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voz_src), "-ac", "1", "-ar", str(SR), str(E / "voz_src.wav")], check=True)
    voz_src = E / "voz_src.wav"
v = readwav(voz_src)
N = int(total * SR) + SR
voz = np.zeros(N, np.float32)
pos = int(sp_start * SR)
fade = int(0.02 * SR)
speech_mask = np.zeros(N, np.float32)
for a, b in RANGES:
    seg = v[int(a * SR):int(b * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    voz[pos:pos + len(seg)] += seg; pos += len(seg)
speech_mask[int(sp_start * SR):int((sp_start + sp_len - 0.4) * SR)] = 1  # trilha baixa enquanto ela fala

# música: loop com crossfade até cobrir o total
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(E / "musicas" / f"{args.musica}.wav"), "-ac", "1", "-ar", str(SR),
                str(E / "musica_48k.wav")], check=True)
m = readwav(E / "musica_48k.wav")
m = m[: int(len(m) - 0.5 * SR)]  # descarta o finalzinho (o MusicGen às vezes encerra torto)
xf = int(3.0 * SR)
bed = m.copy()
while len(bed) < N:
    r = np.linspace(0, 1, xf)
    bed = np.concatenate([bed[:-xf], bed[-xf:] * np.sqrt(1 - r) + m[:xf] * np.sqrt(r), m[xf:]])
bed = bed[:N]
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-9)
v_rms = rms(voz[speech_mask > 0][np.abs(voz[speech_mask > 0]) > 0.01])
bed *= v_rms / rms(bed)
# envoltória: -18 dB sob a voz, -7 dB fora; rampas de 0.6 s
k = int(0.6 * SR)
env_db = np.where(speech_mask > 0, -18.0, -7.0)
env_db = np.convolve(np.pad(env_db, (k, k), mode="edge"), np.ones(k) / k, mode="same")[k:-k]
env = 10 ** (env_db / 20)
env[: int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR))
tail = int(2.2 * SR); tend = int(total * SR)
env[tend - tail:tend] *= np.linspace(1, 0, tail) ** 1.5
env[tend:] = 0
mix = voz + bed * env
mix = mix[:tend]
wav.write(E / "mix_pre.wav", SR, (mix / max(1e-9, np.abs(mix).max()) * 0.7).astype(np.float32))

fc_str = ";".join(fc)
(E / "filter.txt").write_text(fc_str)
ia = idx
cmd = ["ffmpeg", "-v", "error", "-stats", "-y"] + inp + ["-i", str(E / "mix_pre.wav"),
       "-filter_complex_script", str(E / "filter.txt"),
       "-map", "[vout]", "-map", f"{ia}:a",
       "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
       "-c:v", "libx264", "-preset", "veryfast" if args.draft else "slow", "-crf", "23" if args.draft else "16",
       "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
       "-t", f"{total:.3f}", "-movflags", "+faststart", args.o]
subprocess.run(cmd, check=True)
print("→", args.o)
