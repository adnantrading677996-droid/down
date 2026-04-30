"""
VidSnap Backend — server.py
===========================
Run on Render.com (free tier) using Python + Flask + yt-dlp.

Setup:
  pip install flask flask-cors yt-dlp
  python server.py

Environment variables (set in Render dashboard):
  PORT  — Render sets this automatically
"""

import os
import json
import subprocess
import tempfile
import threading

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Allow your InfinityFree site to call this backend

# ------------------------------------------------------------------ #
#  Utility: run yt-dlp to get video info
# ------------------------------------------------------------------ #
def get_video_info(url: str) -> dict:
    """Returns video metadata dict or raises RuntimeError."""
    cmd = [
        "yt-dlp",
        "--dump-json",
        "--no-playlist",
        "--quiet",
        url
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "yt-dlp failed")
    return json.loads(result.stdout)


# ------------------------------------------------------------------ #
#  /api/download  — returns a direct stream URL
# ------------------------------------------------------------------ #
@app.route("/api/download", methods=["POST"])
def download():
    data = request.get_json(silent=True) or {}
    url  = (data.get("url") or "").strip()

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    # Basic domain check
    allowed = ("facebook.com", "fb.watch", "instagram.com", "instagr.am")
    if not any(d in url for d in allowed):
        return jsonify({"error": "Only Facebook and Instagram links are supported"}), 400

    try:
        info = get_video_info(url)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        return jsonify({"error": "Unexpected error: " + str(e)}), 500

    # Pick best format URL
    download_url = info.get("url") or ""
    if not download_url:
        # Try requested formats
        for fmt in (info.get("formats") or []):
            if fmt.get("url") and fmt.get("ext") in ("mp4", "m4v", "webm"):
                download_url = fmt["url"]
                break

    if not download_url:
        return jsonify({"error": "Could not extract video URL"}), 422

    return jsonify({
        "title":        info.get("title", "Video"),
        "thumbnail":    info.get("thumbnail", ""),
        "ext":          info.get("ext", "mp4"),
        "quality":      str(info.get("height", "")) + "p" if info.get("height") else "",
        "download_url": download_url
    })


# ------------------------------------------------------------------ #
#  Health check
# ------------------------------------------------------------------ #
@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "VidSnap backend running ✓"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
