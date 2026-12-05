#!/usr/bin/env python3
"""gpt-image 图生图（中转站 /v1/images/edits，multipart）。用法：python3 edit.py 参考图.png "提示词" --out 目录 [--size 1536x1024] [--model gpt-image-2.6]"""
import argparse, base64, json, os, sys, time, uuid, urllib.request
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("image"); ap.add_argument("prompt")
ap.add_argument("--out", default="out"); ap.add_argument("--size", default="1536x1024"); ap.add_argument("--model", default="gpt-image-2.6")
a = ap.parse_args(); key = os.environ.get("APIKEYLINK_KEY") or sys.exit("请先 export APIKEYLINK_KEY")
B = uuid.uuid4().hex; parts = []
for k, v in (("model", a.model), ("prompt", a.prompt), ("size", a.size), ("n", "1")):
    parts.append(f'--{B}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
img = Path(a.image).read_bytes()
parts.append(f'--{B}\r\nContent-Disposition: form-data; name="image"; filename="ref.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + img + b"\r\n")
body = b"".join(parts) + f"--{B}--\r\n".encode()
req = urllib.request.Request(os.environ.get("APIKEYLINK_BASE", "https://www.apikeylink.com/v1") + "/images/edits", data=body,
    headers={"Authorization": f"Bearer {key}", "Content-Type": f"multipart/form-data; boundary={B}", "User-Agent": "curl/8.7.1"})
t = time.time()
try:
    d = json.load(urllib.request.urlopen(req, timeout=400))
except urllib.error.HTTPError as e:
    sys.exit(f"HTTP {e.code}: {e.read().decode()[:400]}")
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
for i, it in enumerate(d.get("data", [])):
    p = out / f"{time.strftime('%Y%m%d-%H%M%S')}-{i}.png"; p.write_bytes(base64.b64decode(it["b64_json"])); print(p)
print(f"耗时 {time.time()-t:.0f}s")
