// Cấu hình phần cứng: 13 servo qua mạch PCA9685 (I2C, địa chỉ 0x40), Arduino Uno/Nano.
// Mỗi chân 4 servo, mỗi tay 2, đầu 1. Đổi kênh / chiều / điểm 0 ở đây cho khớp robot thật.
#pragma once
#include <Arduino.h>

const uint8_t PCA9685_ADDR = 0x40;
const uint8_t START_PIN = 2;          // nút bấm nối xuống GND: bấm = bắt đầu nhảy (cùng lúc bật nhạc)
const uint8_t LED_PIN = LED_BUILTIN;  // sáng khi đang nhảy

const uint16_t SERVO_MIN_US = 500;    // xung ứng với 0 độ của servo (SG90/MG90S: 500-2500 us cho 180 độ)
const uint16_t SERVO_MAX_US = 2500;

enum Joint {
  R_HIP_ROLL, R_HIP_PITCH, R_KNEE, R_ANKLE,      // chân phải
  L_HIP_ROLL, L_HIP_PITCH, L_KNEE, L_ANKLE,      // chân trái
  R_SHOULDER_PITCH, R_SHOULDER_ROLL,             // tay phải
  L_SHOULDER_PITCH, L_SHOULDER_ROLL,             // tay trái
  HEAD_YAW,
  SERVO_COUNT
};

struct ServoConfig {
  uint8_t channel;    // kênh trên PCA9685
  uint16_t zero_us;   // xung khi khớp ở 0 độ (đứng thẳng, tay buông)
  int8_t dir;         // +1 / -1: servo bên trái lắp ngược chiều bên phải
  uint8_t max_deg;    // góc khớp lớn nhất cho phép, chặn lại để không bẻ gãy vỏ
};

// Tay: 0 độ ở đầu hành trình servo vì tay chỉ quay một phía (pitch 0..180, roll 0..160).
// Chân, đầu: 0 độ ở giữa hành trình (1500 us), suốt bài giữ nguyên tư thế đứng.
const ServoConfig SERVOS[SERVO_COUNT] = {
  {0, 1500, +1, 0},  {1, 1500, +1, 0},  {2, 1500, +1, 0},  {3, 1500, +1, 0},
  {4, 1500, -1, 0},  {5, 1500, -1, 0},  {6, 1500, -1, 0},  {7, 1500, -1, 0},
  {8, 500, +1, 180}, {9, 500, +1, 160},
  {10, 2500, -1, 180}, {11, 2500, -1, 160},
  {12, 1500, +1, 0},
};
