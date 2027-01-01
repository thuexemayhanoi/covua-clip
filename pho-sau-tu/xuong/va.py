"""Dựng lại vài đoạn khung của một tập đã ghép rồi vá vào, khỏi dựng lại cả phim.
python3 va.py PST094 cau:59 | 3261-3307 [thêm đoạn...]   (cau:N = trọn câu thứ N)
Cắt ở khung khóa (không nén lại phần còn lại), giữ nguyên tiếng, đo lại bằng kiem_tap. Cần work/pst/<MA>/<MA>.mp4."""
import json, os, shutil, subprocess, sys
from pathlib import Path
from ghep import D, W, FPS, chay, so_khung, kiem_phim
E_ = dict(os.environ, CHROME_ARGS="--use-gl=angle --use-angle=gl-egl --ignore-gpu-blocklist --no-sandbox --in-process-gpu", LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe", EGL_PLATFORM="surfaceless")
ma, *ds = sys.argv[1:]; t = W / ma; phim = t / f"{ma}.mp4"; tl = json.loads((D.parent / f"tap/{ma}/tl.json").read_text(encoding="utf-8")); S = tl["canh"] + [tl["dai"]]; N = so_khung(phim)
k = sorted(round(float(x.strip(",")) * FPS) for x in chay("ffprobe", "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey", "-show_entries", "frame=pts_time", "-of", "csv=p=0", phim).split())
doan = []
for d in ds:
    a, b = (round(S[int(d[4:]) - 1] * FPS) - 1, round(S[int(d[4:])] * FPS) + 1) if d.startswith("cau:") else map(int, d.split("-"))
    a, b = max([x for x in k if x <= max(0, a)]), min([x for x in k if x > b] + [N]) - 1
    if doan and a <= doan[-1][1] + 1: doan[-1][1] = max(b, doan[-1][1])
    else: doan.append([a, b])
v = t / "va"; shutil.rmtree(v, ignore_errors=True); v.mkdir(); P = []; truoc = 0
def cat(a, b):  # giữ nguyên khung a..b-1
    if b > a: o = v / f"g{a}.mp4"; chay("ffmpeg", "-v", "error", "-y", *(["-ss", f"{(a + .5) / FPS:.5f}"] if a else []), "-i", phim, "-map", "0:v", "-c", "copy", "-frames:v", b - a, "-video_track_timescale", "24000", "-avoid_negative_ts", "make_zero", o); P.append((o, b - a))
for a, b in doan:
    cat(truoc, a); h, c = v / f"h{a}", v / f"c{a}"
    chay("node", "quay.mjs", "720", "1280", "4", h, f"{a}-{b}", f"--tap={ma}", cwd=D, env=E_); chay("node", "quay.mjs", "64", "64", "1", c, f"{a}-{b}", "--chu", f"--tap={ma}", cwd=D, env=E_)
    o = v / f"m{a}.mp4"; chay("ffmpeg", "-v", "error", "-y", "-framerate", "24", "-start_number", a, "-i", h / "%04d.jpg", "-framerate", "24", "-start_number", a, "-i", c / "%04d.png", "-filter_complex", "[0]scale=1080:1920:flags=lanczos,unsharp=5:5:0.35,format=gbrp[a];[a][1]overlay=format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-g", "48", "-profile:v", "high", "-level", "4.2", "-video_track_timescale", "24000", "-an", o); P.append((o, b - a + 1)); truoc = b + 1
cat(truoc, N)
for o, n in P: assert so_khung(o) == n, (o.name, so_khung(o), n)
(v / "ds.txt").write_text("".join(f"file '{o}'\n" for o, _ in P)); moi = v / "moi.mp4"
chay("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", v / "ds.txt", "-i", phim, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", "-metadata", "title=", moi)
assert so_khung(moi) == N, (so_khung(moi), N); moi.replace(phim); shutil.rmtree(v); print("vá", doan, end="; "); kiem_phim(ma, tl)
