#!/usr/bin/env python3
"""Editor de criativos no estilo da Spectus.
Uso: python3 editar.py spec.json
spec: {
 "src": "brutos/041b.mov", "tr": "tr/041b.json", "out": "out/CC_VID_041.mp4",
 "segs": [[ini, fim], ...]            # trechos do bruto (segundos), em ordem de montagem
 "speed": 1.15,
 "headline": "TEXTO DA TARJA",        # aparece no gancho
 "headline_dur": 3.5,
 "enfase": {"competência": "COMPETÊNCIA"},   # palavra do bruto -> texto em destaque
 "split": [{"src": "brutos/ney.mp4", "seg": 0, "crop": "360:300:0:0", "ss": 0}],  # tela dividida em segmentos (índice)
 "pb": [3, 4],                         # segmentos em preto e branco
 "img": [{"src": "x.png", "seg": 2}],  # imagem na metade de cima
 "fixos": [{"texto": "...", "seg": 1}] # texto grande fixo num segmento
}
"""
import json, sys, subprocess, re, os

S = json.load(open(sys.argv[1]))
SPEED = S.get("speed", 1.15)
W, H = 1080, 1920
PRE, POS = 0.06, 0.12  # folga antes/depois de cada trecho

words = []
for seg in json.load(open(S["tr"])):
    for w in seg.get("words", []):
        words.append((w["start"], w["end"], w["word"].strip()))

segs = S["segs"]
# timeline de saída (antes da aceleração)
offs, acc = [], 0.0
for a, b in segs:
    offs.append(acc)
    acc += (b - a)
total = acc / SPEED

def map_t(t, i):
    a, b = segs[i]
    return (offs[i] + (t - a)) / SPEED

# palavras dentro dos trechos
kept = []
for i, (a, b) in enumerate(segs):
    for ws, we, tx in words:
        mid = (ws + we) / 2
        if a <= mid <= b:
            kept.append([map_t(max(ws, a), i), map_t(min(we, b), i), tx, i])

# correções de transcrição
_fix = {"sirle": "Sirlei", "terezina": "Teresina", "seba": "Saiba", "sabá": "Saiba", "toquem": "toque em", "oratório": "oratória"}
_k2 = []
for j, w in enumerate(kept):
    base = re.sub(r"[.,!?;:…]", "", w[2]).lower()
    nxt = re.sub(r"[.,!?;:…]", "", kept[j+1][2]).lower() if j + 1 < len(kept) else ""
    prv = re.sub(r"[.,!?;:…]", "", kept[j-1][2]).lower() if j > 0 else ""
    if base == "lei" and prv == "sir":
        _k2[-1][1] = w[1]; _k2[-1][2] = "Sirlei" + w[2][3:]; continue
    if base in _fix:
        rep = "toque" if (base == "toquem" and nxt == "em") else _fix[base]
        w = [w[0], w[1], w[2].lower().replace(base, rep), w[3]]
    if base == "saber" and nxt == "mais":
        w = [w[0], w[1], "saiba", w[3]]
    _k2.append(list(w))
kept = _k2

def limpa(t):
    return re.sub(r"[.,!?;:…\"“”]", "", t).lower()

# blocos de legenda: até 3 palavras / 20 caracteres, quebra em pontuação ou pausa
chunks, cur = [], []
for k, w in enumerate(kept):
    cur.append(w)
    txt = " ".join(limpa(x[2]) for x in cur)
    nxt = kept[k + 1] if k + 1 < len(kept) else None
    quebra = (len(cur) >= 3 or len(txt) >= 18 or re.search(r"[.,!?…:]$", w[2])
              or nxt is None or nxt[0] - w[1] > 0.25 or nxt[3] != w[3])
    if quebra:
        chunks.append([cur[0][0], cur[-1][1], txt, cur[0][3]])
        cur = []
for j in range(len(chunks) - 1):
    if chunks[j + 1][0] - chunks[j][1] < 0.35:
        chunks[j][1] = chunks[j + 1][0]

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ass = [
"[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
"[V4+ Styles]",
"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
"Style: Leg,Poppins SemiBold,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,2.2,3,2,80,80,450,1",
f"Style: Tarja,Poppins,84,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,14,0,8,90,90,{S.get('tarja_y', 1020)},1",
"Style: Enf,Poppins ExtraBold,130,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,3,4,2,60,60,540,1",
"Style: Msg,Poppins SemiBold,60,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,3,22,0,8,110,110,1000,1",
"Style: Fim,Poppins SemiBold,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,120,120,0,1",
"", "[Events]",
"Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]
hl = S.get("headline")
hl_end = S.get("headline_dur", 3.5) if hl else 0
split_segs = {x["seg"] for x in S.get("split", [])} | {x["seg"] for x in S.get("img", [])}
for c in chunks:
    pos = "\\pos(540,1800)" if c[3] in split_segs else ""
    ass.append(f"Dialogue: 1,{ts(c[0])},{ts(c[1])},Leg,,0,0,0,,{{{pos}\\fad(40,0)\\t(0,90,\\fscx106\\fscy106)\\t(90,160,\\fscx100\\fscy100)}}{c[2]}")
if hl:
    ass.append(f"Dialogue: 2,{ts(0)},{ts(hl_end)},Tarja,,0,0,0,,{hl}")
# ênfases
for src_word, show in S.get("enfase", {}).items():
    src_word, _, nth = src_word.partition("#"); nth = int(nth or 1); cnt = 0
    for w in kept:
        if limpa(w[2]) == src_word.lower() and w[0] > hl_end:
            cnt += 1
            if cnt < nth: continue
            ass.append(f"Dialogue: 3,{ts(w[0])},{ts(w[0]+1.1)},Enf,,0,0,0,,{{\\fad(60,80)\\fscx70\\fscy70\\t(0,120,\\fscx100\\fscy100)}}{show}")
            break
for fx in S.get("fixos", []):
    i = fx["seg"]; a, b = segs[i]
    est = fx.get("estilo", "Enf"); tag = "{\\fad(80,80)\\fs84}" if est == "Enf" else "{\\fad(120,80)\\fscx85\\fscy85\\t(0,150,\\fscx100\\fscy100)}"
    ass.append(f"Dialogue: 3,{ts(map_t(a,i))},{ts(map_t(b,i))},{est},,0,0,0,,{tag}{fx['texto']}")

# tela final (cartela preta digitando)
END = 3.6
fim_txt = S.get("fim", "Clique agora em saiba mais e assista a aula gratuita antes que ela saia do ar")
n = len(fim_txt)
for k in range(1, n + 1):
    t0 = total + k * (2.2 / n)
    t1 = total + (k + 1) * (2.2 / n) if k < n else total + END
    ass.append(f"Dialogue: 4,{ts(t0)},{ts(t1)},Fim,,0,0,0,,{fim_txt[:k]}{{\\alpha&HFF&}}{fim_txt[k:]}")

os.makedirs("ass", exist_ok=True)
assf = "ass/" + os.path.basename(S["out"]).replace(".mp4", ".ass")
open(assf, "w").write("\n".join(ass) + "\n")

# ---------- filtro ----------
inputs = []
for a, b in S["segs"]:
    inputs += ["-ss", f"{a:.3f}", "-t", f"{b-a:.3f}", "-i", S["src"]]
NSEG = len(S["segs"])
fc = []
extra = {}
def add_input(path, loop=False):
    if path not in extra:
        if loop:
            inputs.extend(["-loop", "1", "-i", path])
        else:
            inputs.extend(["-i", path])
        extra[path] = len(extra) + NSEG
    return extra[path]

pb = set(S.get("pb", []))
splitmap = {x["seg"]: x for x in S.get("split", [])}
imgmap = {x["seg"]: x for x in S.get("img", [])}
zoom_pat = S.get("zoom", None)
vlabels, alabels = [], []
for i, (a, b) in enumerate(segs):
    d = b - a
    z = (zoom_pat[i] if zoom_pat else (1.0 if i % 2 == 0 else 1.13))
    v = f"[{i}:v]setpts=PTS-STARTPTS,fps=30"
    if i in splitmap or i in imgmap:
        # metade de baixo: ela, recortada no rosto
        v += f",crop={W}:{H//2}:0:{S.get('face_y', 180)}"
    elif z != 1.0:
        cw, ch = int(W / z) // 2 * 2, int(H / z) // 2 * 2
        v += f",crop={cw}:{ch}:(iw-{cw})/2:{S.get('zoom_y', 0.30)}*(ih-{ch}),scale={W}:{H}"
    if i in pb:
        v += ",hue=s=0"
    v += ",setsar=1"
    if i in splitmap:
        x = splitmap[i]; k = add_input(x["src"])
        v += f"[bot{i}];[{k}:v]trim={x.get('ss',0)}:{x.get('ss',0)+d},setpts=PTS-STARTPTS,fps=30,crop={x['crop']},scale={W}:{H//2}:force_original_aspect_ratio=increase,crop={W}:{H//2},setsar=1[top{i}];[top{i}][bot{i}]vstack"
    if i in imgmap:
        x = imgmap[i]; k = add_input(x["src"], loop=True)
        v += f"[bot{i}];[{k}:v]trim=0:{d},setpts=PTS-STARTPTS,fps=30,{('crop='+x['crop']+',') if 'crop' in x else ''}scale={W}:{H//2}:force_original_aspect_ratio=increase,crop={W}:{H//2},setsar=1,format=yuv420p[top{i}];[top{i}][bot{i}]vstack"
    fc.append(v + f",format=yuv420p[v{i}]")
    fc.append(f"[{i}:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0,d-0.02)}:d=0.02[a{i}]")
    vlabels.append(f"[v{i}][a{i}]")
fc.append("".join(vlabels) + f"concat=n={len(segs)}:v=1:a=1[vc][ac]")
fc.append(f"[vc]setpts=PTS/{SPEED},tpad=stop_mode=add:stop_duration={END}:color=black[vs]")
fc.append(f"[ac]atempo={SPEED},highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5:LRA=7,apad=pad_dur={END}[voz]")
k = add_input("fonts/mao.png", loop=True)
fc.append(f"[vs]subtitles={assf}:fontsdir=fonts[vsub]")
fc.append(f"[{k}:v]format=rgba,trim=0:{END},setpts=PTS-STARTPTS+{total+2.4}/TB[mao]")
fc.append(f"[vsub][mao]overlay=x=W/2-55:y=H/2+120+12*sin(2*PI*t*2.2):enable='gte(t,{total+2.4})':eof_action=pass,format=yuv420p[vout]")
mus = S.get("musica", "musica/trilha.wav")
if os.path.exists(mus):
    km = len(extra) + NSEG
    inputs.extend(["-stream_loop", "-1", "-i", mus])
    fc.append(f"[{km}:a]volume={S.get('mus_vol', 1.0)},afade=t=in:d=0.5,afade=t=out:st={total+END-0.8}:d=0.8[mus]")
    fc.append(f"[voz][mus]amix=inputs=2:duration=first:normalize=0[aout]")
else:
    fc.append("[voz]anull[aout]")
cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
       "-t", f"{total+END:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", S["out"]]
os.makedirs(os.path.dirname(S["out"]), exist_ok=True)
r = subprocess.run(cmd)
print(S["out"], f"{total+END:.1f}s", "OK" if r.returncode == 0 else "ERRO")
