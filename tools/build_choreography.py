"""Đọc choreography/dance.yaml, trải các đoạn thành danh sách khung (giờ, 4 góc tay) rồi ghi
firmware/dancing_robot/choreography.h cho Arduino.

    python tools/build_choreography.py            # ghi file .h
    python tools/build_choreography.py --check    # chỉ kiểm, báo lỗi nếu file .h đang lệch với yaml
"""
import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DANCE = ROOT / 'choreography' / 'dance.yaml'
HEADER = ROOT / 'firmware' / 'dancing_robot' / 'choreography.h'

ARM_LIMITS = {'pitch': (0, 180), 'roll': (0, 160)}     # phải khớp max_deg của servo tay trong firmware/dancing_robot/config.h


def parse_time(s):
    """'1:37.5' -> 97.5 giây."""
    m, sec = str(s).split(':')
    return int(m) * 60 + float(sec)


def load(path=DANCE):
    return yaml.safe_load(Path(path).read_text(encoding='utf-8'))


def arm_angles(pose):
    """Tư thế -> [pitch phải, roll phải, pitch trái, roll trái]."""
    return [*pose['right'], *pose['left']]


def expand(dance):
    """Trải các đoạn thành danh sách (t_ms tính từ lúc bắt đầu nhảy, tên tư thế, 4 góc), mỗi bước step_ms.

    Bước liền nhau cùng tư thế được gộp lại, nên chỉ còn các khung có đổi tư thế."""
    step = dance['step_ms']
    t0 = parse_time(dance['start'])
    poses = dance['poses']
    frames = []
    for sec in dance['sections']:
        a, b = parse_time(sec['from']), parse_time(sec['to'])
        n_steps = round((b - a) * 1000 / step)
        seq = []
        for item in sec['seq']:
            (name, count), = item.items()
            seq += [name] * count
        for i in range(n_steps):
            name = seq[i % len(seq)]
            t_ms = round((a - t0) * 1000) + i * step
            if not frames or frames[-1][1] != name:
                frames.append((t_ms, name, arm_angles(poses[name])))
    end_ms = round((parse_time(dance['end']) - t0) * 1000)
    frames.append((end_ms, 'rest', arm_angles(poses['rest'])))   # hết bài: buông tay
    return frames


def validate(dance, frames):
    """Trả danh sách lỗi (rỗng = ổn)."""
    errors = []
    t0 = parse_time(dance['start'])
    secs = dance['sections']
    if parse_time(secs[0]['from']) != t0:
        errors.append('đoạn đầu phải bắt đầu đúng lúc start')
    for prev, cur in zip(secs, secs[1:]):
        if parse_time(prev['to']) != parse_time(cur['from']):
            errors.append(f"hở hoặc chồng giữa '{prev['name']}' và '{cur['name']}' ({prev['to']} / {cur['from']})")
    if parse_time(secs[-1]['to']) != parse_time(dance['end']):
        errors.append('đoạn cuối phải kết thúc đúng lúc end')
    for sec in secs:
        span = (parse_time(sec['to']) - parse_time(sec['from'])) * 1000
        if span % dance['step_ms']:
            errors.append(f"đoạn '{sec['name']}' dài {span:.0f} ms, không chia hết cho step_ms")
        for item in sec['seq']:
            (name, _), = item.items()
            if name not in dance['poses']:
                errors.append(f"đoạn '{sec['name']}' dùng tư thế '{name}' chưa khai báo")
    for name, pose in dance['poses'].items():
        for side in ('right', 'left'):
            pitch, roll = pose[side]
            for joint, v in (('pitch', pitch), ('roll', roll)):
                lo, hi = ARM_LIMITS[joint]
                if not lo <= v <= hi:
                    errors.append(f'tư thế {name}: {side} {joint} = {v} ngoài [{lo}, {hi}]')
    times = [t for t, _, _ in frames]
    if times != sorted(set(times)):
        errors.append('giờ các khung phải tăng dần')
    if dance['move_ms'] >= dance['step_ms']:
        errors.append('move_ms phải nhỏ hơn step_ms')
    return errors


def render_header(dance, frames):
    lines = [
        '// File sinh tự động từ choreography/dance.yaml bằng tools/build_choreography.py. Đừng sửa tay.',
        '#pragma once',
        '#include <Arduino.h>',
        '',
        f"const uint16_t MOVE_MS = {dance['move_ms']};       // thời gian chuyển giữa 2 tư thế",
        f'const uint16_t KEYFRAME_COUNT = {len(frames)};',
        '',
        '// Một khung: giờ tính từ lúc bắt đầu nhảy (ms) và 4 góc tay (độ):',
        '// pitch phải, roll phải, pitch trái, roll trái.',
        'struct Keyframe {',
        '  uint32_t t_ms;',
        '  uint8_t arm[4];',
        '};',
        '',
        'const Keyframe KEYFRAMES[KEYFRAME_COUNT] PROGMEM = {',
    ]
    for t, name, a in frames:
        lines.append(f'  {{{t:6d}, {{{a[0]:3d}, {a[1]:3d}, {a[2]:3d}, {a[3]:3d}}}}},  // {name}')
    lines += ['};', '']
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--check', action='store_true', help='không ghi, chỉ báo lệch')
    args = ap.parse_args()
    dance = load()
    frames = expand(dance)
    errors = validate(dance, frames)
    if errors:
        print('\n'.join('LỖI: ' + e for e in errors))
        sys.exit(1)
    text = render_header(dance, frames)
    if args.check:
        if not HEADER.exists() or HEADER.read_text(encoding='utf-8') != text:
            print(f'{HEADER.relative_to(ROOT)} lệch với dance.yaml: chạy lại tools/build_choreography.py')
            sys.exit(1)
        print(f'OK: {len(frames)} khung khớp với dance.yaml')
        return
    HEADER.write_text(text, encoding='utf-8')
    dur = frames[-1][0] / 1000
    print(f'Đã ghi {HEADER.relative_to(ROOT)}: {len(frames)} khung, dài {dur:.1f} s')


if __name__ == '__main__':
    main()
