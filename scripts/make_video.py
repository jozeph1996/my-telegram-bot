#!/usr/bin/env python3
import argparse
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image
import cv2
import numpy as np

# Простая команда для преобразования различных форматов в mp4, обрезки до 9:16,
# поворота по глазам, наложения логотипа и склейки аудио.

parser = argparse.ArgumentParser(description="Make video for reels/story")
parser.add_argument("--input", required=True)
parser.add_argument("--audio", required=False)
parser.add_argument("--mode", required=True, choices=["Make short reel","Make music reel","Make story"]) 
parser.add_argument("--out", required=True)
parser.add_argument("--track", required=False)
args = parser.parse_args()

IN = args.input
OUT = args.out
AUDIO = args.audio
MODE = args.mode
TRACK = args.track

# Ensure ffmpeg exists
if not shutil.which("ffmpeg"):
    print("ffmpeg not found", file=sys.stderr)
    sys.exit(2)

# Create a working copy
work = Path(OUT).parent
work.mkdir(parents=True, exist_ok=True)

# Convert HEIC to JPG if needed
if IN.lower().endswith('.heic') or IN.lower().endswith('.heif'):
    jpg = work / 'converted.jpg'
    try:
        im = Image.open(IN)
        im.save(jpg)
        IN = str(jpg)
    except Exception as e:
        print("HEIC conversion failed:", e, file=sys.stderr)

# Convert input to mp4 with ffmpeg
tmp_mp4 = work / 'tmp_in.mp4'
cmd = ["ffmpeg", "-y", "-i", IN, "-c:v", "libx264", "-preset", "fast", "-crf", "23", str(tmp_mp4)]
print(' '.join(cmd))
ret = subprocess.run(cmd, capture_output=True)
if ret.returncode != 0:
    print(ret.stderr.decode(), file=sys.stderr)
    sys.exit(3)

# Use OpenCV to detect eyes and rotate/align
cap = cv2.VideoCapture(str(tmp_mp4))
ret, frame = cap.read()
cap.release()
if not ret:
    print("Failed to read tmp_mp4", file=sys.stderr)
    sys.exit(4)

# detect face/eyes
gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
eyes_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
faces = face_cascade.detectMultiScale(gray, 1.1, 4)
left_eye_center = None
if len(faces) > 0:
    (x,y,w,h) = faces[0]
    roi_gray = gray[y:y+h, x:x+w]
    eyes = eyes_cascade.detectMultiScale(roi_gray)
    if len(eyes) >= 2:
        # choose two eyes with largest width
        eyes = sorted(eyes, key=lambda e: e[2], reverse=True)[:2]
        eye_centers = []
        for (ex,ey,ew,eh) in eyes:
            cx = x + ex + ew//2
            cy = y + ey + eh//2
            eye_centers.append((cx,cy))
        # sort by x => left eye is first
        eye_centers = sorted(eye_centers, key=lambda p: p[0])
        left_eye_center = eye_centers[0]
        right_eye_center = eye_centers[1]

# If eyes found, compute rotation angle
angle = 0
if left_eye_center:
    dx = right_eye_center[0] - left_eye_center[0]
    dy = right_eye_center[1] - left_eye_center[1]
    angle = np.degrees(np.arctan2(dy, dx))

# Rotate video using ffmpeg transpose is not precise; use a filter
rot_mp4 = work / 'rot.mp4'
if abs(angle) > 1:
    cmd = ["ffmpeg", "-y", "-i", str(tmp_mp4), "-vf", f"rotate={-np.deg2rad(angle)}:bilinear=1", "-c:a", "copy", str(rot_mp4)]
    subprocess.run(cmd)
else:
    rot_mp4 = tmp_mp4

# Crop/scale to 9:16
final_mp4 = work / 'final.mp4'
# get resolution
cap = cv2.VideoCapture(str(rot_mp4))
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
cap.release()

target_w = 1080
target_h = 1920
# compute crop box centered on left_eye if available
if left_eye_center:
    lx, ly = left_eye_center
    # map left_eye_center from original frame to rotated frame? approximate by using same coords
    cx = lx
    cy = ly
else:
    cx = w // 2
    cy = h // 2

# compute crop x,y
crop_x = max(0, cx - target_w//3)
crop_y = max(0, cy - target_h//3)
# ensure within bounds
crop_x = min(crop_x, w - target_w)
crop_y = min(crop_y, h - target_h)

crop_filter = f"crop={target_w}:{target_h}:{crop_x}:{crop_y},scale={target_w}:{target_h}"
# add denoise and sharpen filters
vf = f"{crop_filter},hqdn3d=1.5:1.5:6:6,unsharp=5:5:0.8"
cmd = ["ffmpeg", "-y", "-i", str(rot_mp4), "-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "23"]
if AUDIO:
    cmd.extend(["-i", AUDIO, "-map", "0:v:0", "-map", "1:a:0", "-shortest"])
else:
    cmd.extend(["-c:a", "aac", "-b:a", "192k"])
cmd.append(str(final_mp4))
print(' '.join(cmd))
ret = subprocess.run(cmd, capture_output=True)
if ret.returncode != 0:
    print(ret.stderr.decode(), file=sys.stderr)
    sys.exit(5)

# Overlay logo if exists
logo = Path('assets/logo.png')
if logo.exists():
    logo_out = work / 'with_logo.mp4'
    # position: right bottom with 10px margin, with alpha via overlay
    cmd = ["ffmpeg", "-y", "-i", str(final_mp4), "-i", str(logo), "-filter_complex", "[1]format=rgba,colorchannelmixer=aa=0.6[logo];[0][logo]overlay=W-w-10:H-h-10", "-c:a", "copy", str(logo_out)]
    subprocess.run(cmd)
    final_file = logo_out
else:
    final_file = final_mp4

# If track name provided, add text as opening frame overlay
if TRACK:
    titled = work / 'titled.mp4'
    # drawtext on top for first 2 seconds
    cmd = ["ffmpeg", "-y", "-i", str(final_file), "-vf", f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{TRACK}':fontcolor=white:fontsize=64:box=1:boxcolor=black@0.5:boxborderw=10:x=(w-text_w)/2:y=h-200:enable='lt(t,2)'", "-c:a", "copy", str(titled)]
    subprocess.run(cmd)
    final_file = titled

# Move to OUT
os.replace(str(final_file), OUT)
print('OK')
