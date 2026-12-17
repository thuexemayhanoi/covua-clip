"""Blind, experimental CPU video watermark and local copyright evidence registry.

No model/API needed. The detector reads pixel signals, not metadata.
Only mark footage you own or have permission to mark.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import struct
import subprocess
import zlib
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

MAGIC = b"CVW1"
NAME_BYTES = 32
SIZE = 4 + 1 + NAME_BYTES + 4 + 4 + 4
BITS = SIZE * 8
STEP = 9.0
ROOT = Path(__file__).resolve().parent
CONFIG = Path(os.environ.get("CV_COPYRIGHT_CONFIG", ROOT / "copyright-owner.local.json"))
REGISTRY = Path(os.environ.get("CV_COPYRIGHT_REGISTRY", ROOT / "out/copyright-chess/registry.sqlite3"))


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def load_owner():
    if not CONFIG.is_file():
        raise RuntimeError("Thiếu copyright-owner.local.json (xem COPYRIGHT-GUARD.md)")
    o = json.loads(CONFIG.read_text(encoding="utf-8"))
    packet(o["owner"], o["phone"], 1)  # validate before rendering
    return o["owner"], o["phone"]


def packet(owner, phone, number):
    name = owner.encode("utf-8")
    if not 0 < len(name) <= NAME_BYTES:
        raise ValueError("Tên chủ sở hữu tối đa 32 byte UTF-8")
    if len(phone) != 10 or not phone.isascii() or not phone.isdigit() or not phone.startswith("0"):
        raise ValueError("Cần số điện thoại Việt Nam 10 chữ số bắt đầu bằng 0")
    if not 0 < number <= 0xFFFFFFFF:
        raise ValueError("Mã số ngoài phạm vi")
    body = MAGIC + bytes([len(name)]) + name.ljust(NAME_BYTES, b"\0") + struct.pack(">II", int(phone), number)
    return body + struct.pack(">I", zlib.crc32(body))


def parse(raw):
    if len(raw) != SIZE or raw[:4] != MAGIC or zlib.crc32(raw[:-4]) != struct.unpack(">I", raw[-4:])[0]:
        raise ValueError("Không có watermark hợp lệ/CRC sai")
    count = raw[4]
    if not 0 < count <= NAME_BYTES:
        raise ValueError("Tên lỗi")
    owner = raw[5:5+count].decode("utf-8")
    phone, number = struct.unpack(">II", raw[5+NAME_BYTES:-4])
    if phone >= 10**9 or not number:
        raise ValueError("Dữ liệu lỗi")
    return {"owner": owner, "phone": f"{phone:010d}", "video_id": f"CV-{number:08d}"}


def layout(width, height):
    return (48, 27) if width >= height else (27, 48)


def permutation(nx, ny):
    # Entire payload repeated over a deterministic, interleaved cell grid.
    # Public algorithm by design; the evidence registry is the independent record.
    rng = np.random.default_rng(831425 + nx)
    order = rng.permutation(nx * ny)
    index = np.empty(nx * ny, dtype=np.int32)
    index[order] = np.arange(nx * ny) % BITS
    return index.reshape(ny, nx)


def basis(n):
    t = (np.arange(n, dtype=np.float32) + 0.5) / n
    x = np.cos(2 * np.pi * t) * np.sin(np.pi * t)
    x -= x.mean()
    y = np.sin(np.pi * t)
    p = y[:, None] * x[None, :]
    return p.astype(np.float32) / np.max(np.abs(p))


def project(gray, nx, ny, block=20):
    a = np.asarray(gray.resize((nx * block, ny * block), Image.Resampling.BILINEAR), dtype=np.float32)
    p = basis(block)
    a = a.reshape(ny, block, nx, block)
    return np.einsum("aibj,ij->ab", a, p, optimize=True) / np.sum(p * p)


class Watermark:
    def __init__(self, raw, width, height):
        self.nx, self.ny = layout(width, height)
        self.width, self.height = width, height
        self.indices = permutation(self.nx, self.ny)
        self.target = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[self.indices].astype(np.float32)
        self.pattern = basis(20)

    def apply(self, im):
        if im.size != (self.width, self.height):
            raise ValueError("Kích thước frame thay đổi")
        gray = im.convert("L")
        coefficient = project(gray, self.nx, self.ny)
        quantized = STEP * (2 * np.rint((coefficient / STEP - self.target) / 2) + self.target)
        delta = quantized - coefficient
        mask = (delta[:, :, None, None] * self.pattern[None, None, :, :]).transpose(0, 2, 1, 3)
        mask = mask.reshape(self.ny * 20, self.nx * 20)
        correction = np.asarray(Image.fromarray(mask).resize(im.size, Image.Resampling.BILINEAR))
        rgb = np.asarray(im, dtype=np.int16)
        RGB = np.clip(rgb + np.rint(correction).astype(np.int16)[:, :, None], 0, 255).astype(np.uint8)
        return Image.fromarray(RGB)


def scores(im):
    nx, ny = layout(*im.size)
    coefficient = project(im.convert("L"), nx, ny)
    # Positive means bit 1, negative means bit 0. Soft combine across spatial replicas and frames.
    confidence = -np.cos(np.pi * coefficient / STEP)
    idx = permutation(nx, ny).ravel()
    return np.bincount(idx, weights=confidence.ravel(), minlength=BITS) / np.bincount(idx, minlength=BITS)


def decode_scores(s):
    return parse(np.packbits(np.asarray(s) > 0).tobytes())


def command(args):
    return subprocess.check_output(args, stderr=subprocess.PIPE)


def probe(path):
    obj = json.loads(command(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams",
                              "-show_format", "-of", "json", str(path)]))
    stream = obj["streams"][0]
    duration = float(stream.get("duration") or obj["format"].get("duration") or 0)
    return int(stream["width"]), int(stream["height"]), duration, stream["avg_frame_rate"]


def frame_at(path, t, nx, ny):
    w, h = nx * 20, ny * 20
    data = command(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1",
                    "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-threads", "1", "-"])
    if len(data) != w * h:
        raise ValueError("Không đọc được khung hình")
    return Image.frombytes("L", (w, h), data)


def decode_video(path, samples=15):
    w, h, duration, _ = probe(path)
    nx, ny = layout(w, h)
    results = []
    for t in np.linspace(0, max(0, duration - 0.15), samples):
        results.append(scores(frame_at(path, float(t), nx, ny)))
    # Global average is usually strongest; median and groups allow shortened/edited clips.
    pool = [np.mean(results, axis=0), np.median(results, axis=0)]
    pool.extend(np.mean(results[i:i+5], axis=0) for i in range(0, len(results), 5))
    valid = {}
    for s in pool:
        try:
            d = decode_scores(s)
            valid[d["video_id"]] = d
        except (ValueError, UnicodeError):
            pass
    if len(valid) != 1:
        raise ValueError("Không xác nhận được một watermark duy nhất; không kết luận vi phạm")
    return next(iter(valid.values()))


def database():
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(REGISTRY, timeout=30)
    db.execute("""CREATE TABLE IF NOT EXISTS videos(
        number INTEGER PRIMARY KEY AUTOINCREMENT, episode TEXT NOT NULL, registered_utc TEXT NOT NULL,
        owner TEXT NOT NULL, phone TEXT NOT NULL, sha256 TEXT, evidence TEXT)""")
    return db


def register(episode):
    owner, phone = load_owner()
    with closing(database()) as db, db:
        cur = db.execute("INSERT INTO videos(episode,registered_utc,owner,phone) VALUES(?,?,?,?)",
                         (str(episode), utc(), owner, phone))
        number = cur.lastrowid
    return packet(owner, phone, number)


def fingerprint(path, count=12):
    w, h, duration, _ = probe(path)
    # Perceptual dHash sequence; supporting similarity only, not an ownership verdict.
    output = []
    for t in np.linspace(0, max(0, duration - 0.15), count):
        im = frame_at(path, float(t), *layout(w, h)).resize((9, 8), Image.Resampling.LANCZOS)
        a = np.asarray(im)
        output.append(np.packbits((a[:, 1:] > a[:, :-1]).flatten()).tobytes().hex())
    return output


def seal(path, raw, episode, source_sha256=None):
    expected = parse(raw)
    observed = decode_video(path)
    if observed != expected:
        raise ValueError("Watermark không khớp; không cho qua QA")
    evidence = dict(expected, episode=str(episode), sha256=digest(path),
                    verified_utc=utc(), watermark="CVW1", frame_dhash=fingerprint(path))
    if source_sha256 is not None:
        evidence["source_sha256"] = source_sha256
    with closing(database()) as db, db:
        num = int(expected["video_id"].split("-")[1])
        cur = db.execute("UPDATE videos SET sha256=?, evidence=? WHERE number=? AND sha256 IS NULL",
                         (evidence["sha256"], json.dumps(evidence, ensure_ascii=False), num))
        if cur.rowcount != 1:
            raise RuntimeError("Không lưu được hồ sơ hoặc mã đã dùng")
    return evidence


def write_evidence(path, evidence):
    path.with_suffix(".copyright.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")


def mark_file(source, target, episode=None):
    """Make a new watermarked CFR MP4 from an already-rendered local video, leave source intact."""
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve() or target.exists() or target.with_suffix(".copyright.json").exists():
        raise ValueError("Chọn MP4 mới; không ghi đè")
    w, h, _, rate = probe(source)
    from fractions import Fraction
    if w % 2 or h % 2 or not 0 < Fraction(rate) <= 120:
        raise ValueError("Chỉ nhận khung chẵn và CFR hợp lệ")
    # Validate video timestamps are CFR (small container rounding allowed).
    stamps = json.loads(command(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_frames", "-show_entries", "frame=best_effort_timestamp_time",
        "-of", "json", str(source)]))["frames"]
    ts = [float(x["best_effort_timestamp_time"]) for x in stamps]
    expect = float(1 / Fraction(rate))
    if len(ts) < 2 or abs(ts[0]) > .005 or any(abs(b - a - expect) > .003 for a, b in zip(ts, ts[1:])):
        raise ValueError("Video không CFR từ timestamp 0; không tự đổi timeline")
    episode = episode or source.name
    raw = register(episode)
    wm = Watermark(raw, w, h)
    target.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory(dir=target.parent) as dirname:
        tmp = Path(dirname) / "marked.mp4"
        reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(source), "-map", "0:v:0",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-threads", "1", "-"], stdout=subprocess.PIPE)
        writer = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-video_size", f"{w}x{h}", "-framerate", rate, "-i", "-", "-i", str(source),
            "-map", "0:v:0", "-map", "1:a?", "-map", "1:s?", "-map_metadata", "1", "-map_chapters", "1",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-threads", "4",
            "-vf", "scale=out_color_matrix=bt709", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "copy", "-c:s", "copy", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
        try:
            size = w * h * 3
            while True:
                frame = reader.stdout.read(size)
                if not frame:
                    break
                if len(frame) != size:
                    raise ValueError("Khung hình chưa đủ")
                writer.stdin.write(wm.apply(Image.frombytes("RGB", (w, h), frame)).tobytes())
            writer.stdin.close()
            reader_rc, writer_rc = reader.wait(), writer.wait()
            if reader_rc or writer_rc:
                raise RuntimeError("Lỗi FFmpeg")
            evidence = seal(tmp, raw, episode, source_sha256=digest(source))
            # A hard link fails rather than silently overwriting a concurrent output.
            os.link(tmp, target)
            write_evidence(target, evidence)
        finally:
            for proc in (reader, writer):
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
            reader.stdout.close()
            if not writer.stdin.closed:
                writer.stdin.close()
    return evidence


def preflight(path):
    """Call before a production render; never silently overwrite published or older MP4s."""
    load_owner()
    path = Path(path)
    if path.exists() or path.with_suffix(".copyright.json").exists():
        raise FileExistsError("Đầu ra đã tồn tại; dùng tên mới, không ghi đè bản cũ")
    if path.suffix.lower() != ".mp4":
        raise ValueError("Chỉ hỗ trợ đầu ra MP4")


def verified_id(path):
    """Verify local file against its sealed sidecar + durable ledger. No phone in returned value."""
    path = Path(path)
    proof = path.with_suffix(".copyright.json")
    if not proof.is_file():
        raise ValueError("MP4 chưa có hồ sơ CVW1; giữ nguyên bản cũ và dùng mark sang MP4 mới")
    evidence = json.loads(proof.read_text(encoding="utf-8"))
    if evidence.get("watermark") != "CVW1" or evidence.get("sha256") != digest(path):
        raise ValueError("MP4 hoặc hồ sơ đã thay đổi; không qua cổng bản quyền")
    video_id = evidence["video_id"]
    number = int(video_id.removeprefix("CV-"))
    with closing(database()) as db, db:
        row = db.execute("SELECT evidence FROM videos WHERE number=?", (number,)).fetchone()
    if not row or not row[0] or json.loads(row[0]) != evidence:
        raise ValueError("Hồ sơ không khớp registry bền vững")
    return video_id


def finalize_mux(command_args, out, episode=None):
    """Run existing ffmpeg mux into scratch, mark, verify and publish only to local output path."""
    import tempfile
    out = Path(out)
    preflight(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        unsigned = Path(td) / "unmarked.mp4"
        subprocess.run([*command_args, str(unsigned)], check=True)
        evidence = mark_file(unsigned, out, episode=episode or out.stem)
    return evidence["video_id"]


def compare(path):
    """Report decoded identity, independent ledger evidence, and content similarity."""
    observed = decode_video(path)
    number = int(observed["video_id"].split("-")[1])
    with closing(database()) as db, db:
        row = db.execute("SELECT evidence FROM videos WHERE number=?", (number,)).fetchone()
    result = {"decoded": observed, "registry_match": False, "candidate_sha256": digest(path)}
    if row and row[0]:
        record = json.loads(row[0])
        result["registry_match"] = all(record[k] == observed[k] for k in ("owner", "phone", "video_id"))
        result["registered_sha256"] = record["sha256"]
        result["byte_identical"] = record["sha256"] == result["candidate_sha256"]
        if result["registry_match"]:
            current = fingerprint(path)
            original = record["frame_dhash"]
            distances = [(int(x, 16) ^ int(y, 16)).bit_count() for x, y in zip(current, original)]
            result["aligned_dhash_similarity"] = round(1 - sum(distances) / (64 * len(distances)), 4)
    result["note"] = "Chỉ là dấu hiệu hỗ trợ đối chiếu; phải xem nguồn, thời điểm và quyền sử dụng."
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["decode", "lookup", "compare", "mark"])
    parser.add_argument("value")
    parser.add_argument("output", nargs="?")
    args = parser.parse_args()
    if args.action == "decode":
        print(json.dumps(decode_video(Path(args.value)), ensure_ascii=False, indent=2))
    elif args.action == "mark":
        if not args.output:
            parser.error("mark cần đường dẫn MP4 đích")
        print(json.dumps(mark_file(args.value, args.output), ensure_ascii=False, indent=2))
    elif args.action == "compare":
        print(json.dumps(compare(Path(args.value)), ensure_ascii=False, indent=2))
    else:
        number = int(args.value.removeprefix("CV-"))
        with closing(database()) as db, db:
            row = db.execute("SELECT evidence FROM videos WHERE number=?", (number,)).fetchone()
        if not row or not row[0]:
            raise SystemExit("Không có hồ sơ hoàn tất")
        print(json.dumps(json.loads(row[0]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
