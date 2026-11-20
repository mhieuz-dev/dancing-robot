"""Kiểm choreography/dance.yaml, file .h sinh ra và firmware (biên dịch trên laptop với Arduino giả)."""
import csv
import io
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_choreography import HEADER, expand, load, parse_time, render_header, validate  # noqa: E402
from preview import pose_at  # noqa: E402


@pytest.fixture(scope='module')
def dance():
    return load()


@pytest.fixture(scope='module')
def frames(dance):
    return expand(dance)


def test_parse_time():
    assert parse_time('1:37.5') == 97.5
    assert parse_time('0:11') == 11.0


def test_yaml_hop_le(dance, frames):
    assert validate(dance, frames) == []


def test_file_h_khop_voi_yaml(dance, frames):
    assert HEADER.read_text(encoding='utf-8') == render_header(dance, frames), \
        'chạy lại: python tools/build_choreography.py'


def test_do_dai_bai(dance, frames):
    assert frames[0][0] == 0
    assert frames[-1][0] == 169_500                  # 0:11.0 -> 3:00.5
    assert frames[-1][1] == 'rest'


def test_chuoi_8_buoc_chu_ky_4_giay(dance, frames):
    """Đoạn 1:37-2:05 trong video lặp đúng mỗi 4,0 s: 8 bước x 500 ms."""
    t0 = parse_time(dance['start'])
    a, b = (parse_time('1:37.0') - t0) * 1000, (parse_time('2:05.0') - t0) * 1000
    seen = [(t, n) for t, n, _ in frames if a <= t < b]
    starts = [t for t, n in seen if n == 'k_r_fwd' and (t - a) % 4000 == 0]
    assert len(starts) == 7
    assert all(y - x == 4000 for x, y in zip(starts, starts[1:]))


def test_noi_suy_dung_move_ms(dance, frames):
    t, _, target = frames[5]
    prev = frames[4][2]
    half = pose_at(frames, t + dance['move_ms'] / 2, dance['move_ms'])
    assert half == pytest.approx([(p + q) / 2 for p, q in zip(prev, target)])
    assert pose_at(frames, t + dance['move_ms'], dance['move_ms']) == pytest.approx(target)


def us(deg, zero, direction):
    return zero + direction * deg * 2000 / 180


@pytest.mark.skipif(shutil.which('g++') is None, reason='cần g++ để biên dịch firmware trên laptop')
def test_firmware_chay_giong_ban_xem_truoc(dance, frames, tmp_path):
    """Biên dịch firmware với Arduino giả, bấm START, so xung 4 servo tay với preview.pose_at mỗi 100 ms."""
    exe = tmp_path / 'fw'
    host = ROOT / 'tests' / 'host'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', f'-I{host}', '-x', 'c++',
                    str(host / 'main.cpp'), '-o', str(exe)], check=True)
    out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
    rows = list(csv.DictReader(io.StringIO(''.join(l + '\n' for l in out.splitlines() if not l.startswith('#')))))
    assert out.strip().endswith('dancing=0'), 'firmware phải tự dừng khi hết bài'
    assert int(rows[-1]['t_ms']) >= frames[-1][0]
    servos = [(8, 500, 1), (9, 500, 1), (10, 2500, -1), (11, 2500, -1)]
    worst = 0.0
    for r in rows:
        t = int(r['t_ms'])
        assert r['legs_head_ok'] == '1', f'chân / đầu rời tư thế đứng lúc {t} ms'
        want = pose_at(frames, t, dance['move_ms'])
        for (ch, zero, d), deg in zip(servos, want):
            worst = max(worst, abs(int(r[f'ch{ch}']) - us(deg, zero, d)))
    assert worst <= 1.0, f'firmware lệch bản xem trước tới {worst:.1f} us'
