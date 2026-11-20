# Dancing robot (Arduino, 13 servos)

Firmware and choreography for the small humanoid robot our team (team 30) brought to the **Dancing Robot Competition 2024**, organised by the UEH College of Technology and Design and the Institute of Intelligent and Interactive Technologies at the University of Economics Ho Chi Minh City. The robot placed 3rd.

**This is a reconstruction.** The original 2024 code was kept in personal notes and is lost. In 2026 I rebuilt the dance from the 3-minute video of our performance: the timing of every move was measured on the video, and the firmware was written again from scratch to play it back.

![Video of the performance (left of each pair) next to the rebuilt choreography (right)](media/video-vs-rebuild.jpg)

<sub>Left of each pair: the robot on stage. Right: the rebuilt choreography at the same moment, drawn by `tools/preview.py` with the same interpolation the firmware uses.</sub>

## How the dance was rebuilt

| Step | What was done |
|---|---|
| Frames | The robot was cropped out of the video at 2 frames per second, 345 frames from 0:08 to 3:00 |
| Sections | The dance splits into 18 sections (both arms forward, right-arm wave, T-pose, a repeated 8-step pattern...), each written down with its start and end time |
| Timing | The repeated pattern from 1:37 to 2:05 has a period of exactly 4.0 s over 7 repetitions, which is 8 steps of 500 ms. The music is 128 BPM (469 ms per beat), so the original code changed pose on its own 500 ms clock rather than on the beat. The rebuild keeps the 500 ms step |
| Angles | Each pose was estimated from the video by eye, so angles are approximate (about ±15°) |
| Check | `tools/preview.py --compare` puts each rebuilt pose next to the video frame at the same time, as in the image above |

All 13 servos are driven, but only the 4 arm servos move during the dance. In the video the legs keep the standing pose and the head keeps facing forward, so the rebuild does the same instead of inventing moves that cannot be checked.

## Hardware

| Part | Notes |
|---|---|
| Arduino Uno or Nano | Any AVR board works; the dance (203 keyframes, 1.6 KB) is stored in flash with `PROGMEM` |
| PCA9685 16-channel servo driver | I2C at 0x40. The Arduino `Servo` library drives at most 12 servos on an Uno, so 13 servos point to a driver board like this one |
| 13 micro servos (SG90 / MG90S class) | 4 per leg (hip roll, hip pitch, knee, ankle), 2 per arm (shoulder pitch, shoulder roll), 1 for the head |
| Push button on pin 2 to GND | Press it at the same moment the music starts |
| 5-6 V supply for the servos | Separate from the Arduino's 5 V pin |

From memory: the robot used an Arduino and 13 servos laid out as above, and the music was played separately and started at the same time as the robot. The PCA9685 and the exact leg joint layout are reasonable assumptions, not recollections. Channels, directions and limits are all in [`firmware/dancing_robot/config.h`](firmware/dancing_robot/config.h).

| PCA9685 channel | 0-3 | 4-7 | 8, 9 | 10, 11 | 12 |
|---|---|---|---|---|---|
| Joint | right leg | left leg | right shoulder pitch, roll | left shoulder pitch, roll | head |

## Run it on the robot

1. Install the **Adafruit PWM Servo Driver** library from the Arduino Library Manager.
2. Open `firmware/dancing_robot/dancing_robot.ino`, upload it, and check that every servo is at its zero position (`zero_us` in `config.h`) before mounting the arms.
3. Press the button (or send `s` over serial at 115200 baud) when the music starts. Send `x` to stop.

The music is not included in this repository.

## Edit the dance

The dance lives in [`choreography/dance.yaml`](choreography/dance.yaml): named poses, then sections that repeat a sequence of poses between two video times. After editing it:

```bash
uv venv .venv --python 3.10 && uv pip install -r requirements.txt   # or: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python tools/build_choreography.py          # regenerate firmware/dancing_robot/choreography.h
.venv/bin/python tools/preview.py --gif preview/dance.gif                                       # animated preview
.venv/bin/python tools/preview.py --compare path/to/video.mp4 --out preview/compare.jpg        # side by side with a video
.venv/bin/python -m pytest -q                                                                  # 7 tests
```

The tests check the YAML (no gaps between sections, angles within the servo limits), that `choreography.h` is up to date, and that the 4.0 s repeated pattern is kept. One test compiles the firmware on the laptop with stub Arduino headers (`tests/host/`), presses start, and checks that the servo pulses match the preview to within 1 µs for the whole 169.5 s dance.

## Repository layout

```
dancing-robot/
├── choreography/dance.yaml       poses and the 18 sections, with times from the video
├── firmware/dancing_robot/       Arduino sketch, config.h (servo channels and limits), choreography.h (generated)
├── tools/build_choreography.py   dance.yaml -> choreography.h, with checks
├── tools/preview.py              front-view drawing of the dance, GIF or side by side with the video
├── tests/                        tests, and stub Arduino headers to run the firmware on a laptop
└── media/                        the comparison image above
```

Code comments are in Vietnamese. File, function and variable names are in English.

## Limits

- Angles were estimated from a 480p phone video and are approximate. The structure and timing of the dance are much more reliable than the exact angles.
- The video stops at 3:00 while the robot is still dancing, so the real ending is unknown. The rebuild ends there and lowers the arms.
- The rebuilt firmware has not been run on a real robot yet.

## License

[MIT](LICENSE)
