#!/usr/bin/env python3
"""Editor de criativos no estilo da Spectus (v3).
Uso: python3 editar.py spec.json
spec: {
 "src": "brutos/041b.mov", "tr": "tr/041b.json", "out": "out/CC_VID_041.mp4",
 "segs": [[ini, fim], ...,                          # trechos do bruto (segundos), em ordem de montagem
          {"ins": "brutos/ney.mp4", "ss": 6, "d": 5}],  # inserção de outro vídeo, com o som dele, sem acelerar
 "speed": 1.15,
 "headline": "TEXTO DA TARJA", "headline_dur": 3.5,
 "enfase": ["competência", "medo do julgamento", "vitrine#2"],  # frases faladas que viram destaque (saem da legenda)
 "split": [{"src": "brutos/ney.mp4", "seg": 0, "crop": "360:320:0:90", "ss": 0}],  # tela dividida (vídeo em cima)
 "img": [{"src": "x.png", "seg": 2, "crop": "..."}],   # tela dividida (imagem em cima)
 "pb": [3],                                             # trechos em preto e branco (só frase de pensamento)
 "fixos": [{"texto": "...", "seg": 1, "estilo": "Msg"}]  # texto fixo durante um trecho
}
"""
import json, sys, subprocess, re, os

S = json.load(open(sys.argv[1]))
SPEED = S.get("speed", 1.15)
W, H = 1080, 1920
END = 3.6

words = []
for seg in json.load(open(S["tr"])):
    for w in seg.get("words", []):
        words.append((w["start"], w["end"], w["word"].strip()))

segs = S["segs"]
for x in segs:
    if isinstance(x, dict) and "reacao" in x: x["d"] = x["reacao"][1] - x["reacao"][0]; x["ins"] = x["top"]
def is_ins(i): return isinstance(segs[i], dict)
def raw_len(i): return segs[i]["d"] * SPEED if is_ins(i) else segs[i][1] - segs[i][0]

offs, acc = [], 0.0
for i in range(len(segs)):
    offs.append(acc); acc += raw_len(i)
total = acc / SPEED

def map_t(t, i):
    return (offs[i] + (t - segs[i][0])) / SPEED
def seg_ini(i): return offs[i] / SPEED
def seg_fim(i): return (offs[i] + raw_len(i)) / SPEED

# palavras dentro dos trechos
kept = []
for i in range(len(segs)):
    if is_ins(i): continue
    a, b = segs[i]
    for ws, we, tx in words:
        if a <= (ws + we) / 2 <= b:
            kept.append([map_t(max(ws, a), i), map_t(min(we, b), i), tx, i])

# correções de transcrição
_fix = {"sirle": "Sirlei", "terezina": "Teresina", "seba": "Saiba", "sabá": "Saiba", "toquem": "toque em", "oratório": "oratória", "guaira": "Guaíra"}
def base_of(t): return re.sub(r"[.,!?;:…]", "", t).lower()
_k2 = []
for j, w in enumerate(kept):
    base = base_of(w[2])
    nxt = base_of(kept[j+1][2]) if j + 1 < len(kept) else ""
    prv = base_of(kept[j-1][2]) if j > 0 else ""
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

hl = S.get("headline")
hl_end = S.get("headline_dur", 3.5) if hl else 0

# ênfases: frases faladas -> destaque grande; as palavras saem da legenda
enf_events, hidden = [], set()
for item in S.get("enfase", []):
    if isinstance(item, list): item, show = item
    else: show = None
    frase, _, nth = item.partition("#"); nth = int(nth or 1)
    alvo = frase.lower().split(); cnt = 0
    for j in range(len(kept) - len(alvo) + 1):
        if [limpa(kept[j + q][2]) for q in range(len(alvo))] == alvo and kept[j][0] >= hl_end:
            cnt += 1
            if cnt < nth: continue
            ini, fim = kept[j][0], kept[j + len(alvo) - 1][1]
            enf_events.append([ini, max(fim + 0.35, ini + 0.9), show, kept[j][3], frase])
            hidden.update(range(j, j + len(alvo)))
            break
    else:
        print("ênfase não encontrada:", item)

# blocos de legenda: até 3 palavras / 18 caracteres, quebra em pontuação, pausa, troca de trecho ou ênfase
chunks, cur = [], []
for k, w in enumerate(kept):
    if k in hidden:
        if cur: chunks.append([cur[0][0], cur[-1][1], " ".join(limpa(x[2]) for x in cur), cur[0][3]]); cur = []
        continue
    cur.append(w)
    txt = " ".join(limpa(x[2]) for x in cur)
    nxt = kept[k + 1] if k + 1 < len(kept) else None
    quebra = (len(cur) >= 3 or len(txt) >= 18 or re.search(r"[.,!?…:]$", w[2])
              or nxt is None or nxt[0] - w[1] > 0.25 or nxt[3] != w[3] or (k + 1) in hidden)
    if quebra:
        chunks.append([cur[0][0], cur[-1][1], txt, cur[0][3]]); cur = []
# junta pedaços muito curtos ao anterior
_m = []
for c in chunks:
    if _m and c[1] - c[0] < 0.35 and c[3] == _m[-1][3] and c[0] - _m[-1][1] < 0.3 and len(_m[-1][2]) + len(c[2]) < 24:
        _m[-1][1] = c[1]; _m[-1][2] += " " + c[2]
    else:
        _m.append(c)
chunks = _m
for j in range(len(chunks) - 1):
    if chunks[j + 1][0] - chunks[j][1] < 0.35:
        chunks[j][1] = chunks[j + 1][0]
# destaque e legenda nunca ao mesmo tempo
for e in enf_events:
    nxt = [c[0] for c in chunks if c[0] >= e[0] + 0.05]
    if nxt: e[1] = max(e[0] + 0.55, min(e[1], nxt[0]))
for c in chunks:
    for e in enf_events:
        if c[0] < e[0] < c[1]: c[1] = e[0]
        if e[0] <= c[0] < e[1]: c[0] = e[1]

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

LEG_Y = S.get("leg_y", 1600)    # base da legenda
TARJA_Y = S.get("tarja_y", 1130)  # topo da tarja
ass = [
"[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
"[V4+ Styles]",
"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
f"Style: Leg,Poppins SemiBold,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,2.2,3,2,80,80,{H-LEG_Y},1",
f"Style: Tarja,Poppins,78,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,14,0,8,90,90,{TARJA_Y},1",
"Style: EnfS,Playfair Display,128,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,-1,-1,0,0,100,100,0,0,1,0,5,2,70,70,0,1",
"Style: EnfB,Poppins ExtraBold,110,&H00FFFFFF,&H00FFFFFF,&H00000000,&H8C000000,0,0,0,0,100,100,3,0,1,0,5,2,60,60,0,1",
"Style: EnfM,Poppins ExtraBold,100,&H00161616,&H00161616,&H0072C6E8,&H00000000,0,0,0,0,100,100,1,0,3,16,0,2,60,60,0,1",
f"Style: Msg,Poppins SemiBold,58,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,3,22,0,8,110,110,{S.get('msg_y', 1130)},1",
"Style: Fim,Poppins SemiBold,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,120,120,0,1",
"", "[Events]",
"Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]
split_segs = {x["seg"] for x in S.get("split", [])} | {x["seg"] for x in S.get("img", [])}
msg_segs = {fx["seg"] for fx in S.get("fixos", []) if fx.get("estilo", "Msg") == "Msg"}
msg_segs |= {c["seg"] for c in S.get("cards", [])}
if S.get("chat"):
    _cs = [m[0] for m in S["chat"]["msgs"]]
    msg_segs |= set(range(min(_cs), max(_cs) + 1))
for c in chunks:
    if c[1] - c[0] < 0.05 or c[3] in msg_segs: continue
    pos = f"\\pos(540,{S.get('leg_split_y', 995)})" if c[3] in split_segs else ""
    ass.append(f"Dialogue: 1,{ts(c[0])},{ts(c[1])},Leg,,0,0,0,,{{{pos}}}{c[2]}")
# destaques: três estilos que se alternam (serifa itálica em foco, caixa alta abrindo o espaçamento, marca-texto dourado)
estilos = S.get("enf_estilos", ["S", "B", "M"])
for n_e, e in enumerate(sorted(enf_events)):
    y = S.get('leg_split_y', 995) + 20 if e[3] in split_segs else LEG_Y
    st = estilos[n_e % len(estilos)]
    if st == "S":
        txt = e[2] or e[4]
        tag = f"\\an2\\move(540,{y+22},540,{y},0,300)\\fad(220,140)\\blur10\\t(0,300,\\blur0)"
    elif st == "B":
        txt = (e[2] or e[4]).upper()
        tag = f"\\an2\\pos(540,{y})\\fad(200,140)\\fsp24\\t(0,380,0.5,\\fsp3)"
    else:
        txt = (e[2] or e[4]).upper()
        tag = f"\\an2\\pos(540,{y-10})\\fad(80,140)\\clip(0,0,60,1920)\\t(0,300,0.6,\\clip(0,0,1080,1920))"
    ass.append(f"Dialogue: 3,{ts(e[0])},{ts(e[1])},Enf{st},,0,0,0,,{{{tag}}}{txt}")
if hl:
    ass.append(f"Dialogue: 2,{ts(0)},{ts(hl_end)},Tarja,,0,0,0,,{{\\fad(0,250)}}{hl}")
for fx in S.get("fixos", []):
    i = fx["seg"]
    ass.append(f"Dialogue: 3,{ts(seg_ini(i))},{ts(seg_fim(i))},{fx.get('estilo','Msg')},,0,0,0,,{{\\fad(120,80)}}{fx['texto']}")
fim_txt = S.get("fim", "Clique agora em saiba mais e assista a aula gratuita antes que ela saia do ar")
n = len(fim_txt)
for k in range(1, n + 1):
    t0 = total + k * (2.2 / n)
    t1 = total + (k + 1) * (2.2 / n) if k < n else total + END
    ass.append(f"Dialogue: 4,{ts(t0)},{ts(t1)},Fim,,0,0,0,,{fim_txt[:k]}{{\\alpha&HFF&}}{fim_txt[k:]}")

os.makedirs("ass", exist_ok=True)
assf = "ass/" + os.path.basename(S["out"]).replace(".mp4", ".ass")
open(assf, "w").write("\n".join(ass) + "\n")

# ---------- vídeo (v3: cor viva, zoom gradual, transições entre takes, conversas e cartões) ----------
def is_hlg(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().strip(",").strip()
    return r in ("arib-std-b67", "smpte2084")
TONEMAP = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=contrast=1.12:saturation=1.2:brightness=0.03:gamma=1.05")
TR = S.get("trans_dur", 0.23)          # duração da transição (tempo do bruto)
TRANS = S.get("trans", ["fade"])
def _txt(i):
    return " ".join(w[2] for w in kept if w[3] == i)
if "trans_em" in S:
    TRANS_EM = set(S["trans_em"])
else:  # heurística: só depois de frase concluída e pausa longa no bruto (mudança de assunto)
    TRANS_EM, last = set(), -9
    for i in range(1, len(segs)):
        if is_ins(i) or is_ins(i - 1): continue
        gap = segs[i][0] - segs[i - 1][1]
        if gap >= 1.2 and re.search(r"[.?!]$", _txt(i - 1).strip()) and i - last >= 3:
            TRANS_EM.add(i); last = i
print("transições em", sorted(TRANS_EM), flush=True)
if os.environ.get("SO_TRANS"): sys.exit()

def norm(label_in, path):
    if is_hlg(path): return f"{label_in}{TONEMAP}"
    return f"{label_in}scale=in_range=auto:out_range=tv,format=yuv420p"

def zoom(w, h, zexpr, yf=0.35):
    """zoom suave variando por quadro; zexpr em função de t (segundos do trecho)"""
    return (f"scale=w='2*trunc({w}*({zexpr})/2)':h='2*trunc({h}*({zexpr})/2)':eval=frame,"
            f"crop={w}:{h}:(iw-{w})/2:(ih-{h})*{yf}")

def ease(t0, dur=0.35):
    c = f"clip((t-{t0:.3f})/{dur},0,1)"
    return f"({c}*{c}*(3-2*{c}))"

# destaques dentro de cada trecho (para o "empurrão" de câmera)
enf_by_seg = {}
for e in enf_events:
    i = e[3]; enf_by_seg.setdefault(i, []).append(e[0] * SPEED - offs[i])

FPS = 30
KTR = round(TR * FPS)                     # quadros de transição
G = [round(o * FPS) for o in offs] + [round(acc * FPS)]   # quadro global onde começa cada trecho
tmpd = "tmp_" + os.path.basename(S["out"]).replace(".mp4", "")
os.makedirs(tmpd, exist_ok=True)
INTER = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-an"]
def run(cmd):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + cmd)
    if r.returncode: print("ERRO em", cmd[-1]); sys.exit(1)

pb = set(S.get("pb", []))
splitmap = {x["seg"]: x for x in S.get("split", [])}
imgmap = {x["seg"]: x for x in S.get("img", [])}
ZR = S.get("zoom_rate", 0.010)  # quanto aproxima por segundo
bloco, bini, b = [], [], 0
for i in range(len(segs)):
    if i in TRANS_EM: b += 1
    bloco.append(b)
ini_bloco = {}
for i in range(len(segs)): ini_bloco.setdefault(bloco[i], offs[i])
enf_by_seg = {}
for e in enf_events:
    i = e[3]; enf_by_seg.setdefault(i, []).append(e[0] * SPEED - offs[i])

# 1) cada trecho vira um arquivo (com um rabo extra de KTR quadros para a transição)
NSEG = len(segs)
nfr = []
for i in range(NSEG):
    tail = KTR if (i + 1) in TRANS_EM else 0
    n = G[i + 1] - G[i] + tail; nfr.append(n)
    L = n / FPS
    ins, k_extra = [], 1
    if is_ins(i) and "reacao" in segs[i]:
        x = segs[i]; a0 = x["reacao"][0]
        ins += ["-ss", f"{a0:.3f}", "-t", f"{L / SPEED + 0.3:.3f}", "-an", "-i", S["src"],
                "-ss", f"{x['ss']:.3f}", "-t", f"{L / SPEED + 0.3:.3f}", "-an", "-i", x["top"]]
        v = (norm("[0:v]", S["src"]) + f",setpts=PTS-STARTPTS,fps=30,crop={W}:{H//2}:0:{S.get('face_y', 300)},setsar=1[bot];"
             + norm("[1:v]", x["top"]) + f",setpts=PTS-STARTPTS,fps=30,crop={x['crop']},scale={W}:{H//2}:force_original_aspect_ratio=increase,crop={W}:{H//2},setsar=1,format=yuv420p[top];"
             f"[top][bot]vstack,setpts=PTS*{SPEED},fps=30,tpad=stop_mode=clone:stop_duration=1")
    elif is_ins(i):
        x = segs[i]
        ins += ["-ss", f"{x['ss']:.3f}", "-t", f"{L / SPEED + 0.3:.3f}", "-an", "-i", x["ins"]]
        v = norm("[0:v]", x["ins"]) + ",setpts=PTS-STARTPTS,fps=30"
        if "crop" in x: v += f",crop={x['crop']}"
        v += f",scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1," + zoom(W, H, "1+0.012*t", 0.5)
        v += f",setpts=PTS*{SPEED},fps=30,tpad=stop_mode=clone:stop_duration=1"
    else:
        a0, b0 = segs[i]
        ins += ["-ss", f"{a0:.3f}", "-t", f"{L + 0.3:.3f}", "-an", "-i", S["src"]]
        t_bl = offs[i] - ini_bloco[bloco[i]]
        z = f"min(1+{ZR}*(t+{t_bl:.3f}),1.10)" if bloco[i] % 2 == 1 or S.get("zoom_sempre") else "1"
        v = norm("[0:v]", S["src"]) + ",setpts=PTS-STARTPTS,fps=30,tpad=stop_mode=clone:stop_duration=1"
        if i in splitmap or i in imgmap:
            v += f",crop={W}:{H//2}:0:{S.get('face_y', 300)}"
        else:
            v += ("," + zoom(W, H, z, S.get("zoom_y", 0.30))) if z != "1" else ""
        if i in pb: v += ",hue=s=0"
        v += f",trim=end_frame={n},setpts=PTS-STARTPTS,setsar=1,format=yuv420p"
        if i in splitmap:
            x = splitmap[i]; ins += ["-an", "-i", x["src"]]
            v += (f"[bot];" + norm("[1:v]", x["src"]) + f",trim={x.get('ss',0)}:{x.get('ss',0)+L+0.2},setpts=PTS-STARTPTS,fps=30,"
                  f"crop={x['crop']},scale={W}:{H//2}:force_original_aspect_ratio=increase,crop={W}:{H//2},setsar=1,"
                  + f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={n},format=yuv420p[top];[top][bot]vstack")
        if i in imgmap:
            x = imgmap[i]; ins += ["-loop", "1", "-t", f"{L + 0.3:.3f}", "-i", x["src"]]
            v += (f"[bot];" + norm("[1:v]", x["src"]) + f",fps=30,trim=end_frame={n},setpts=PTS-STARTPTS,"
                  f"{('crop='+x['crop']+',') if 'crop' in x else ''}scale={W}:{H//2}:force_original_aspect_ratio=increase,crop={W}:{H//2},setsar=1,"
                  + zoom(W, H // 2, "1+0.03*t", 0.5) + f",format=yuv420p[top];[top][bot]vstack")
    v += f",trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p[v]"
    run(ins + ["-filter_complex", v, "-map", "[v]", "-frames:v", str(n), "-r", "30"] + INTER + [f"{tmpd}/p{i:02d}.mp4"])

# 2) transições (rabo do trecho anterior se fundindo com o começo do próximo) e miolos; o áudio segue com corte seco, sem defasar
lista = []
for i in range(NSEG):
    if i in TRANS_EM:
        tr = TRANS[(i - 1) % len(TRANS)]
        if is_ins(i) or is_ins(i - 1): tr = "fade"
        run(["-i", f"{tmpd}/p{i-1:02d}.mp4", "-i", f"{tmpd}/p{i:02d}.mp4", "-filter_complex",
             f"[0:v]trim=start_frame={nfr[i-1]-KTR},setpts=PTS-STARTPTS[a];[1:v]trim=end_frame={KTR},setpts=PTS-STARTPTS[b];"
             f"[a][b]xfade=transition={tr}:duration={KTR/FPS:.4f}:offset=0,trim=end_frame={KTR},format=yuv420p[v]",
             "-map", "[v]", "-frames:v", str(KTR), "-r", "30"] + INTER + [f"{tmpd}/t{i:02d}.mp4"])
        lista.append(f"t{i:02d}.mp4")
    ini = KTR if i in TRANS_EM else 0
    fim = nfr[i] - (KTR if (i + 1) in TRANS_EM else 0)
    run(["-i", f"{tmpd}/p{i:02d}.mp4", "-vf", f"trim=start_frame={ini}:end_frame={fim},setpts=PTS-STARTPTS",
         "-frames:v", str(fim - ini), "-r", "30"] + INTER + [f"{tmpd}/m{i:02d}.mp4"])
    lista.append(f"m{i:02d}.mp4")
open(f"{tmpd}/lista.txt", "w").write("".join(f"file '{x}'\n" for x in lista))

# 3) montagem final: vídeo emendado + áudio dos trechos + legendas, conversas, música
inputs = ["-f", "concat", "-safe", "0", "-i", f"{tmpd}/lista.txt"]
fc, extra = [], {}
for i in range(NSEG):
    if is_ins(i):
        x = segs[i]; inputs += ["-ss", f"{x['ss']:.3f}", "-t", f"{x['d']:.3f}", "-vn", "-i", x["ins"]]
    else:
        a0, b0 = segs[i]; inputs += ["-ss", f"{a0:.3f}", "-t", f"{b0 - a0:.3f}", "-vn", "-i", S["src"]]
NBASE = NSEG + 1
def add_input(path, loop=False, dur=None):
    key = (path, dur)
    if key not in extra:
        inputs.extend((["-loop", "1"] if loop else []) + (["-t", f"{dur:.3f}"] if dur else []) + ["-i", path])
        extra[key] = len(extra) + NBASE
    return extra[key]
for i in range(NSEG):
    if is_ins(i):
        x = segs[i]; d = x["d"]
        fc.append(f"[{i+1}:a]asetpts=PTS-STARTPTS,aresample=48000,atempo={1/SPEED:.6f},volume={x.get('vol', 0.6)},afade=t=in:d=0.15,afade=t=out:st={d*SPEED-0.3:.3f}:d=0.3[a{i}]")
    else:
        d = segs[i][1] - segs[i][0]
        fc.append(f"[{i+1}:a]asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.012,afade=t=out:st={max(0,d-0.02)}:d=0.02[a{i}]")
fc.append("".join(f"[a{i}]" for i in range(NSEG)) + f"concat=n={NSEG}:v=0:a=1[ac]")
fc.append(f"[0:v]setpts=N/{FPS}/TB/{SPEED},fps=30,tpad=stop_mode=add:stop_duration={END}:color=black[vs]")
fc.append(f"[ac]atempo={SPEED},highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5:LRA=7,apad=pad_dur={END}[voz]")
fc.append(f"[vs]subtitles={assf}:fontsdir=fonts[vsub]")

# conversas (Direct / WhatsApp) e cartões, renderizados como imagem
import cards
os.makedirs("cards", exist_ok=True)
base = os.path.basename(S["out"]).replace(".mp4", "")
ovs = []  # (png, t0, t1, entra_deslizando)
if S.get("chat"):
    ch = S["chat"]; ms = ch["msgs"]
    for k in range(len(ms)):
        p = f"cards/{base}_chat{k}.png"
        horas = ["09:14", "21:47", "13:02", "18:26", "07:58"]
        cards.chat(ch.get("tipo", "insta"), [ms[k][1]], p, hora=horas[k % 5], seed=k * 3 + 1)
        t0 = seg_ini(ms[k][0]); t1 = seg_fim(ms[k][0])
        ovs.append((p, t0, t1, True, True))
for n_c, c in enumerate(S.get("cards", [])):
    p = f"cards/{base}_card{n_c}.png"
    cards.card(c["tipo"], c["texto"], p, c.get("n"))
    ovs.append((p, seg_ini(c["seg"]), seg_fim(c.get("ate", c["seg"])), True, True))
cur = "[vsub]"
CY = S.get("card_y", 1010)
for n_o, (p, t0, t1, desliza, sai) in enumerate(ovs):
    k = add_input(p, loop=True, dur=t1 - t0 + 0.1)
    fi = "fade=in:st=0:d=0.25:alpha=1" if desliza else "fade=in:st=0:d=0.18:alpha=1"
    fo = f",fade=out:st={t1-t0-0.22:.3f}:d=0.22:alpha=1" if sai else ""
    fc.append(f"[{k}:v]format=rgba,fps=30,{fi}{fo},setpts=PTS-STARTPTS+{t0:.3f}/TB[ov{n_o}]")
    yexp = f"{CY}+50*(1-min(1,(t-{t0:.3f})/0.3))^2" if desliza else f"{CY}"
    fc.append(f"{cur}[ov{n_o}]overlay=x=(W-w)/2:y='{yexp}':enable='between(t,{t0:.3f},{t1:.3f})':eof_action=pass[ovo{n_o}]")
    cur = f"[ovo{n_o}]"

k = add_input("fonts/mao.png", loop=True)
fc.append(f"[{k}:v]format=rgba,trim=0:{END},setpts=PTS-STARTPTS+{total+2.4}/TB[mao]")
fc.append(f"{cur}[mao]overlay=x=W/2-55:y=H/2+120+12*sin(2*PI*t*2.2):enable='gte(t,{total+2.4})':eof_action=pass,format=yuv420p[vout]")
mus = S.get("musica", "musica/trilha_propria.m4a")
if mus and os.path.exists(mus):
    km = len(extra) + NBASE
    inputs.extend(["-stream_loop", "-1", "-i", mus])
    duck = "+".join(f"between(t,{seg_ini(i):.2f},{seg_fim(i):.2f})" for i in range(len(segs)) if is_ins(i)) or "0"
    fc.append(f"[{km}:a]aresample=48000,volume='if({duck},0.15,{S.get('mus_vol', 1.0)})':eval=frame,afade=t=in:d=0.6,afade=t=out:st={total+END-0.8}:d=0.8[mus]")
    fc.append("[voz][mus]amix=inputs=2:duration=first:normalize=0[aout]")
else:
    fc.append("[voz]anull[aout]")
cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
       "-t", f"{total+END:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
       "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", S["out"]]
os.makedirs(os.path.dirname(S["out"]), exist_ok=True)
if os.environ.get("DRY"): open("_fc.txt", "w").write(";\n".join(fc)); sys.exit()
r = subprocess.run(cmd)
if r.returncode == 0:
    import shutil; shutil.rmtree(tmpd)
print(S["out"], f"{total+END:.1f}s", "OK" if r.returncode == 0 else "ERRO")
