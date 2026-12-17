"""Regression: real H.264 encodes, downscale, false-positive rejection, local ledger."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

import copyright_guard as cg


def scene(w, h, i):
    im = Image.new("RGB", (w, h), "#081522")
    d = ImageDraw.Draw(im)
    d.rectangle((w*.12, h*.12, w*.88, h*.79), fill="#aa8755", outline="#efd5a0", width=3)
    for k in range(10):
        x, y = int(w*(.12+.76*k/9)), int(h*(.12+.67*k/9))
        d.line((x, h*.12, x, h*.79), fill="#754d2a", width=3)
        d.line((w*.12, y, w*.88, y), fill="#754d2a", width=3)
        d.ellipse((x-20, y-20, x+20, y+20), fill="#e8ba73", outline="#9e2a0b", width=4)
    d.ellipse((w*.3+i*2, h*.43, w*.3+i*2+55, h*.43+55), fill="#db7142")
    d.text((w*.12, h*.84), "KY DAI PHONG VAN / AI DAU AI", fill="white")
    return im


def encode(path, w, h, raw=None):
    wm = cg.Watermark(raw, w, h) if raw else None
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
        "-video_size", f"{w}x{h}", "-framerate", "10", "-i", "-", "-c:v", "libx264", "-crf", "19",
        "-pix_fmt", "yuv420p", "-threads", "2", str(path)], stdin=subprocess.PIPE)
    try:
        for i in range(24):
            f = scene(w, h, i)
            p.stdin.write((wm.apply(f) if wm else f).tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError("FFmpeg")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


class CopyrightGuardTest(unittest.TestCase):
    def test_mark_and_transcode(self):
        # Fictional test identity only, not the private production configuration.
        raw = cg.packet("Chủ Phim Thử Nghiệm", "0000000000", 47)
        expected = cg.parse(raw)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for w,h in [(1280,720),(720,1280)]:
                with self.subTest(size=(w,h)):
                    f = scene(w,h,0)
                    marked = cg.Watermark(raw,w,h).apply(f)
                    err = np.asarray(f,dtype=float) - np.asarray(marked,dtype=float)
                    self.assertGreater(20*np.log10(255/np.sqrt(np.mean(err**2))), 40)
                    self.assertEqual(cg.decode_scores(cg.scores(marked)), expected)
                    a, b = tmp/f"{w}.mp4", tmp/f"{w}-small.mp4"
                    encode(a,w,h,raw)
                    self.assertEqual(cg.decode_video(a,9), expected)
                    subprocess.run(["ffmpeg","-y","-v","error","-i",str(a),"-vf",f"scale={w//2}:{h//2}",
                        "-c:v","libx264","-crf","28","-threads","2",str(b)],check=True)
                    self.assertEqual(cg.decode_video(b,9), expected)
            a=tmp/"clean.mp4"
            encode(a,1280,720)
            with self.assertRaises(ValueError):
                cg.decode_video(a,5)

    def test_registry_and_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            config = tmp / "private.json"
            config.write_text(json.dumps({"owner": "Test Owner", "phone": "0000000000"}))
            with patch.object(cg, "CONFIG", config), patch.object(cg, "REGISTRY", tmp / "registry.sqlite3"):
                self.assertEqual(cg.parse(cg.register("first"))["video_id"], "CV-00000001")
                a, b = tmp/"clean.mp4", tmp/"marked.mp4"
                encode(a,1280,720)
                original = cg.digest(a)
                evidence = cg.mark_file(a,b)
                self.assertEqual(evidence["video_id"], "CV-00000002")
                self.assertEqual(original, cg.digest(a))
                self.assertTrue(cg.compare(b)["byte_identical"])
                self.assertEqual(cg.verified_id(b), "CV-00000002")
                self.assertEqual(cg.digest(a), json.loads(b.with_suffix(".copyright.json").read_text())["source_sha256"])
                with self.assertRaises(ValueError):
                    cg.mark_file(a,b)


    def test_v2_finalize_with_cached_segment(self):
        from renderer import render as R
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root/"private.json"
            config.write_text(json.dumps({"owner":"Test Owner","phone":"0000000000"}))
            ep = root/"episode.json"
            ep.write_text(json.dumps({"id":"TEST", "duration":2.4,"fps":10}))
            seg_dir = root/"work"/"render"/"TEST"
            seg_dir.mkdir(parents=True)
            encode(seg_dir/"seg_00000.mp4",1280,720)
            out=root/"out"/"test.mp4"
            with patch.object(R,"ROOT",root), patch.object(R,"render_segment",return_value={"skipped":True}), patch.object(cg,"CONFIG",config), patch.object(cg,"REGISTRY",root/"registry.sqlite3"):
                rep=R.render(ep,out,None,workers=1)
                self.assertEqual(rep["copyright_video_id"],"CV-00000001")
                self.assertEqual(cg.verified_id(out),"CV-00000001")
                self.assertEqual(rep["frames"],24)
                with self.assertRaises(FileExistsError):
                    R.render(ep,out,None,workers=1)

    def test_v3_mux_keeps_audio_subtitle_and_frames(self):
        from cinematic_engine.v3_render import composite
        def packet_hashes(path, selector):
            return subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", selector,
                "-show_packets", "-show_data_hash", "sha256", "-show_entries", "packet=data_hash,pts_time,duration_time",
                "-of", "json", str(path)])
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            config = tmp / "private.json"
            config.write_text(json.dumps({"owner": "Test Owner", "phone": "0000000000"}))
            ui, battle = tmp/"ui.mp4", tmp/"battle.mp4"
            encode(ui,1280,720)
            encode(battle,720,1280)
            wav = tmp/"mix.wav"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:sample_rate=48000",
                "-t","2.4",str(wav)],check=True)
            srt=tmp/"subs.srt"
            srt.write_text("1\n00:00:00,000 --> 00:00:01,200\nTest subtitle\n\n",encoding="utf-8")
            # Compare before and after watermark independently of the overlay.
            source=tmp/"source.mp4"
            subprocess.run(["ffmpeg","-v","error","-i",str(ui),"-i",str(wav),"-i",str(srt),
                "-map","0:v:0","-map","1:a:0","-map","2:0","-c:v","copy","-c:a","aac","-c:s","mov_text",
                "-metadata:s:s:0","language=vie",str(source)],check=True)
            with patch.object(cg,"CONFIG",config), patch.object(cg,"REGISTRY",tmp/"registry.sqlite3"):
                marked=tmp/"marked.mp4"
                cg.mark_file(source,marked)
                for selector in ("a:0", "s:0"):
                    self.assertEqual(json.loads(packet_hashes(source,selector)),json.loads(packet_hashes(marked,selector)))
                self.assertEqual(cg.probe(source)[:3],cg.probe(marked)[:3])
                out=tmp/"v3.mp4"
                rep=composite(ui,battle,[16,16,224,512],wav,srt,out,2.4)
                self.assertEqual(rep["copyright_video_id"],"CV-00000002")
                self.assertEqual(cg.verified_id(out),"CV-00000002")
                self.assertEqual(cg.decode_video(out,9)["video_id"],"CV-00000002")
                for selector in ("a:0","s:0"):
                    self.assertTrue(json.loads(packet_hashes(out,selector))["packets"])
                with self.assertRaises(FileExistsError):
                    composite(ui,battle,[16,16,224,512],wav,srt,out,2.4)

if __name__ == "__main__":
    unittest.main()
