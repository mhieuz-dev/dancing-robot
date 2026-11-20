// PCA9685 giả: ghi lại xung (us) gửi tới từng kênh.
#pragma once
#include <cstdint>
extern uint16_t g_us[16];
class Adafruit_PWMServoDriver {
 public:
  explicit Adafruit_PWMServoDriver(uint8_t) {}
  void begin() {}
  void setOscillatorFrequency(uint32_t) {}
  void setPWMFreq(float) {}
  void writeMicroseconds(uint8_t ch, uint16_t us) { g_us[ch] = us; }
};
