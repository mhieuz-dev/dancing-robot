"""Vẽ thử điệu nhảy trên laptop (nhìn robot từ phía trước), không cần robot.

    python tools/preview.py --gif preview/dance.gif                 # cả bài, 10 hình/giây
    python tools/preview.py --gif preview/k.gif --from 1:37 --to 1:45
    python tools/preview.py --compare video.mp4 --out preview/so_sanh.jpg   # đặt cạnh khung video cùng giờ

Nội suy giống hệt firmware: tới mỗi khung, tay đi thẳng sang góc mới trong MOVE_MS rồi đứng yên.
"""
import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_choreography import expand, load, parse_time  # noqa: E402

BODY = (235, 60, 50)
ARM = (240, 240, 240)
EDGE = (40, 40, 40)


def pose_at(frames, t_ms, move_ms):
    """4 góc tay ở thời điểm t_ms (tính từ lúc bắt đầu nhảy)."""
    if t_ms <= frames[0][0]:
        return list(frames[0][2])
    for i in range(len(frames) - 1, -1, -1):
        if frames[i][0] <= t_ms:
            break
    start = frames[i - 1][2] if i > 0 else frames[0][2]
    k = min(1.0, (t_ms - frames[i][0]) / move_ms)
    return [a + (b - a) * k for a, b in zip(start, frames[i][2])]


def arm_vector(pitch, roll, side):
    """Hướng tay (x sang ngoài, y ra trước, z lên). Servo roll gắn sau servo pitch: v = Rx(pitch) Ry(roll) (0,0,-1)."""
    p, r = math.radians(pitch), math.radians(roll)
    return (side * math.sin(r), math.cos(r) * math.sin(p), -math.cos(r) * math.cos(p))


def draw(angles, size=240, label=''):
    """Robot nhìn từ phía trước: thân đỏ, đầu và tay là hộp trắng như robot thật."""
    im = Image.new('RGB', (size, size), (25, 35, 90))
    d = ImageDraw.Draw(im)
    s = size / 240
    cx = size / 2
    sh_y = 95 * s                       # cao độ vai
    body = [cx - 28 * s, 85 * s, cx + 28 * s, 160 * s]
    d.rectangle([cx - 24 * s, 160 * s, cx - 6 * s, 215 * s], fill=(200, 160, 60), outline=EDGE)   # chân phải robot
    d.rectangle([cx + 6 * s, 160 * s, cx + 24 * s, 215 * s], fill=(200, 160, 60), outline=EDGE)   # chân trái
    d.rectangle(body, fill=BODY, outline=EDGE)
    d.rectangle([cx - 24 * s, 40 * s, cx + 24 * s, 85 * s], fill=ARM, outline=EDGE)               # đầu
    arm_len, w = 60 * s, 9 * s
    # tay phải robot nằm bên TRÁI hình (nhìn từ phía trước)
    for side, (pitch, roll), sx in ((-1, angles[0:2], cx - 30 * s), (1, angles[2:4], cx + 30 * s)):
        x, y, z = arm_vector(pitch, roll, side)
        ex, ey = sx + x * arm_len, sh_y - z * arm_len
        depth = y                         # >0: tay chĩa về phía người xem
        dx, dy = ex - sx, ey - sh_y
        n = math.hypot(dx, dy) or 1.0
        px, py = -dy / n * w, dx / n * w
        poly = [(sx + px, sh_y + py), (ex + px, ey + py), (ex - px, ey - py), (sx - px, sh_y - py)]
        d.polygon(poly, fill=ARM, outline=EDGE)
        if depth > 0.5:                   # nhìn thẳng vào đầu hộp: vẽ lỗ vuông như trong video
            r = w * 0.9
            d.rectangle([ex - r, ey - r, ex + r, ey + r], fill=ARM, outline=EDGE, width=max(1, int(2 * s)))
    if label:
        d.text((4, 4), label, fill=(255, 230, 0))
    return im


def fmt(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'


def make_gif(dance, out, t_from, t_to, fps):
    frames = expand(dance)
    t0 = parse_time(dance['start'])
    imgs = []
    n = int((t_to - t_from) * fps)
    for k in range(n):
        tv = t_from + k / fps
        imgs.append(draw(pose_at(frames, (tv - t0) * 1000, dance['move_ms']), label=fmt(tv)))
    out.parent.mkdir(parents=True, exist_ok=True)
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=int(1000 / fps), loop=0)
    print(f'Đã ghi {out}: {len(imgs)} hình')


def video_frame(video, t, crop, tmp):
    f = Path(tmp) / f'{t:.2f}.jpg'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', str(video), '-frames:v', '1',
                    '-vf', f'crop={crop},scale=240:240', str(f)], check=True)
    return Image.open(f).convert('RGB')


def make_compare(dance, video, out, times, crop, cols=4):
    frames = expand(dance)
    t0 = parse_time(dance['start'])
    tiles = []
    with tempfile.TemporaryDirectory() as tmp:
        for tv in times:
            pair = Image.new('RGB', (480, 240))
            pair.paste(video_frame(video, tv, crop, tmp), (0, 0))
            pair.paste(draw(pose_at(frames, (tv - t0) * 1000, dance['move_ms']), label=fmt(tv)), (240, 0))
            tiles.append(pair)
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new('RGB', (480 * cols, 240 * rows), 'black')
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % cols) * 480, (i // cols) * 240))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)
    print(f'Đã ghi {out}: {len(tiles)} cặp (trái: video, phải: bản dựng lại)')


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--gif', type=Path, help='ghi ảnh động GIF')
    ap.add_argument('--fps', type=float, default=10.0)
    ap.add_argument('--from', dest='t_from', help='giờ video bắt đầu (phút:giây), mặc định lúc robot bắt đầu nhảy')
    ap.add_argument('--to', dest='t_to', help='giờ video kết thúc (phút:giây)')
    ap.add_argument('--compare', type=Path, help='video thi, để đặt cạnh từng khung')
    ap.add_argument('--times', help='các giờ so sánh, cách nhau dấu phẩy (mặc định: giữa mỗi đoạn)')
    ap.add_argument('--crop', default='330:300:190:150', help='vùng cắt quanh robot trong video (w:h:x:y)')
    ap.add_argument('--out', type=Path, default=Path('preview/so_sanh.jpg'))
    args = ap.parse_args()
    dance = load()
    t_from = parse_time(args.t_from) if args.t_from else parse_time(dance['start'])
    t_to = parse_time(args.t_to) if args.t_to else parse_time(dance['end'])
    if args.gif:
        make_gif(dance, args.gif, t_from, t_to, args.fps)
    if args.compare:
        if args.times:
            times = [parse_time(x) for x in args.times.split(',')]
        else:
            times = [(parse_time(s['from']) + parse_time(s['to'])) / 2 for s in dance['sections']]
        make_compare(dance, args.compare, args.out, times, args.crop)
    if not args.gif and not args.compare:
        ap.print_help()


if __name__ == '__main__':
    main()
