"""Tải các đoạn hình đã dựng trên GitHub, giải mã, ghép, lồng tiếng, kiểm và vẽ ảnh bìa.

python3 ghep.py PST050 [PST073 ...] [--lai] [--nen] [--day]
Cần: PST_KHOA = đường dẫn khóa riêng (không để trong repo), gh đã đăng nhập, work/pst/<MA>/tieng.wav từ tron_tieng.py.
Ra: work/pst/<MA>/<MA>.mp4, <MA>.jpg (bìa), xem.jpg (mỗi câu một khung); tap/<MA>/qa.json. Phim không vào repo."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent; G = D.parents[1]; W = G / "work/pst"; KHO = "thuexemayhanoi/covua-clip"; FPS = 24
sys.path.insert(0, str(D))
from kiem_tap import rong_chu

def chay(*a, **k):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, errors="replace", **k)
    if r.returncode: raise SystemExit(f"Hỏng: {' '.join(map(str, a))[:200]}\n{r.stderr[-800:]}")
    return r.stdout

def doan(ma):
    """Các đoạn mới nhất của một tập: [(số, id, lượt chạy)]; chỉ nhận khi đủ đoạn từ cùng một lượt chạy."""
    n, ds = 1, []
    while True:
        j = json.loads(chay("gh", "api", f"repos/{KHO}/actions/artifacts?name={ma}-{n}&per_page=30"))["artifacts"]
        j = [a for a in j if not a["expired"]]
        if not j: break
        ds.append({a["workflow_run"]["id"]: (n, a["id"]) for a in sorted(j, key=lambda a: a["created_at"])}); n += 1
    if not ds: return []
    bo = {int(x.split(':')[1]) for x in os.environ.get('PST_BO', '').split() if x.startswith(ma + ':')}  # lượt chạy bỏ qua, dạng PST098:53180388044
    for luot in sorted(ds[0], reverse=True):
        if luot in bo: continue
        d = [x[luot] for x in ds if luot in x]
        if [k for k, _ in d] == list(range(1, len(d) + 1)): return [(k, i, luot) for k, i in d]
    return []

def so_khung(f): return int(chay("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", f).strip().strip(","))

def xuong_dong(s, co, rong):
    d = [[]]
    for w in s.split():
        if d[-1] and rong_chu(" ".join(d[-1] + [w]), co) > rong: d.append([])
        d[-1].append(w)
    return [" ".join(x) for x in d]

def tep_chu(tl):
    """Chữ lớn và phụ đề đúng như phim.js vẽ, để kiem_tap đo bề rộng."""
    ra = []
    for i, c in enumerate(tl["cau"]):
        if c.get("to") and not (c.get("ban") or c.get("hoi") or c.get("dk")):
            n = len(c["to"]); co = 230 if n <= 6 else 170 if n <= 11 else 128 if n <= 22 else 104; d = xuong_dong(c["to"], co, 940)
            if len(d) > 3: print(f"CẢNH BÁO {tl['ma']} câu {i+1}: chữ lớn quá ba dòng, bị cắt: {c['to']}")
            ra += [dict(s=x, co=co, rong=960) for x in d[:3]]
    return ra

def ghep(ma, lai=False, nen=False, day=False):
    t = W / ma; tl = json.loads((D.parent / f"tap/{ma}/tl.json").read_text(encoding="utf-8")); can = round(tl["dai"] * FPS); phim = t / f"{ma}.mp4"
    if phim.exists() and not lai: print(ma, "đã có"); return True
    P = sorted((t / "day").glob("*.mp4"), key=lambda p: int(p.stem)) if day else []  # đoạn dựng ở máy này
    ds = [] if day else doan(ma)
    if not ds and not P: print(ma, "chưa dựng xong"); return False
    tam = Path(tempfile.mkdtemp(prefix=ma, dir=t))
    try:
        khoa = os.environ.get("PST_KHOA", "")
        for k, i, _ in ds:
            z = tam / f"{k}.zip"
            with open(z, "wb") as f: subprocess.run(["gh", "api", f"repos/{KHO}/actions/artifacts/{i}/zip"], stdout=f, check=True)
            zipfile.ZipFile(z).extractall(tam / str(k)); z.unlink(); e = tam / str(k)
            chay("openssl", "pkeyutl", "-decrypt", "-inkey", khoa, "-in", e / "doan.key", "-out", e / "k"); chay("openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-pass", f"file:{e/'k'}", "-in", e / "doan.enc", "-out", e / "d.mp4"); P.append(e / "d.mp4")
        co = sum(map(so_khung, P))
        if co != can: print(f"{ma}: {co} khung, cần {can} (đoạn cũ hoặc thiếu)"); return False
        (tam / "ds.txt").write_text("".join(f"file '{p}'\n" for p in P))
        hinh = ["-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-g", "48", "-profile:v", "high"] if nen else ["-c:v", "copy"]
        chay("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", tam / "ds.txt", "-i", t / "tieng.wav", "-map", "0:v", "-map", "1:a", *hinh, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{can / FPS:.4f}", "-movflags", "+faststart", "-metadata", "title=", phim)
    finally: shutil.rmtree(tam, ignore_errors=True)
    return kiem_phim(ma, tl)

def kiem_phim(ma, tl):
    t = W / ma; phim = t / f"{ma}.mp4"; can = round(tl["dai"] * FPS)
    (t / "chu.json").write_text(json.dumps(tep_chu(tl), ensure_ascii=False))
    kiem = lambda: subprocess.run([sys.executable, D / "kiem_tap.py", phim, "--chu", t / "chu.json", "--dai", "150", "170", "--ra", D.parent / f"tap/{ma}/qa.json"], capture_output=True, text=True)
    r = kiem()
    if re.search(r"hỏng\s+Đỉnh không quá", r.stdout):  # AAC đôi khi đội đỉnh cao hơn bản WAV: hạ trần rồi nén lại tiếng, đo lại
        moi = t / "tam-dinh.mp4"; chay("ffmpeg", "-v", "error", "-y", "-i", phim, "-i", t / "tieng.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "alimiter=limit=0.72:attack=3:release=60:level=disabled", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{can / FPS:.4f}", "-movflags", "+faststart", "-metadata", "title=", moi); moi.replace(phim); r = kiem()
    hong = [x for x in r.stdout.splitlines() if x.startswith(("hỏng", "chưa đo", "HỎNG"))]; xem(ma, tl, phim, t / "xem.jpg"); bia(ma)
    print(f"{ma}: {can/FPS:.1f} s, {phim.stat().st_size/1e6:.0f} MB, {r.stdout.splitlines()[-1] if r.stdout else r.stderr[-300:]}", *hong, sep="\n  " if hong else " "); return True

def xem(ma, tl, phim, ra, c=12, w=176, h=313):
    S = tl["canh"] + [tl["dai"]]; F = [int((S[i] + (S[i + 1] - S[i]) * .62) * FPS) for i in range(len(tl["cau"]))]
    chay("ffmpeg", "-v", "error", "-y", "-i", phim, "-vf", f"select='{'+'.join(f'eq(n,{f})' for f in F)}',scale={w}:{h}:flags=area,tile={c}x{-(-len(F)//c)}", "-fps_mode", "passthrough", "-frames:v", "1", "-q:v", "3", ra)
    a = Image.open(ra).convert("RGB"); d = ImageDraw.Draw(a); [d.text(((i % c) * w + 3, (i // c) * h + 3), str(i + 1), fill="yellow") for i in range(len(F))]; a.save(ra, quality=86)

def bia(ma):
    t = W / ma; e = dict(os.environ, CHROME_ARGS="--use-gl=angle --use-angle=gl-egl --ignore-gpu-blocklist --no-sandbox --in-process-gpu", LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe", EGL_PLATFORM="surfaceless")
    chay("node", "quay.mjs", "1080", "1920", "8", t / "bia", "0", "--bia", f"--tap={ma}", cwd=D, env=e); shutil.move(t / "bia/bia.jpg", t / f"{ma}.jpg")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("ma", nargs="+"); p.add_argument("--lai", action="store_true"); p.add_argument("--nen", action="store_true", help="nén lại hình (đoạn dựng trước 02/01/2027 còn dải màu đầy đủ)"); p.add_argument("--bia", action="store_true"); p.add_argument("--day", action="store_true", help="ghép các đoạn work/pst/<MA>/day/1.mp4, 2.mp4… dựng ở máy này"); o = p.parse_args()
    for m in o.ma: bia(m) if o.bia else ghep(m, o.lai, o.nen, o.day)
