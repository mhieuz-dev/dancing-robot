// Robot nhảy đội 30, Dancing Robot Competition 2024 (UEH).
// Bấm nút START (hoặc gửi 's' qua Serial 115200) cùng lúc bật nhạc: robot nhảy theo choreography.h,
// gửi 'x' để dừng giữa chừng. Hết bài robot buông tay, đứng yên.
//
// Thư viện: Adafruit PWM Servo Driver (cài trong Library Manager).

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

#include "config.h"
#include "choreography.h"

Adafruit_PWMServoDriver pwm(PCA9685_ADDR);

const uint8_t ARM_JOINTS[4] = {R_SHOULDER_PITCH, R_SHOULDER_ROLL, L_SHOULDER_PITCH, L_SHOULDER_ROLL};

float armNow[4];          // góc tay đang đặt
float armFrom[4];         // góc lúc bắt đầu chuyển sang khung hiện tại
bool dancing = false;
uint32_t tStart = 0;
uint16_t frame = 0;       // khung đang chạy

// Đặt góc khớp (độ) cho một servo, chặn trong [0, max_deg].
void setJoint(uint8_t j, float deg) {
  const ServoConfig &s = SERVOS[j];
  deg = constrain(deg, 0, s.max_deg);
  float us = s.zero_us + s.dir * deg * (SERVO_MAX_US - SERVO_MIN_US) / 180.0;
  pwm.writeMicroseconds(s.channel, (uint16_t)constrain(us, SERVO_MIN_US, SERVO_MAX_US));
}

Keyframe readFrame(uint16_t i) {
  Keyframe k;
  memcpy_P(&k, &KEYFRAMES[i], sizeof(Keyframe));
  return k;
}

// Chân và đầu về tư thế đứng (0 độ), tay về khung đầu tiên.
void standPose() {
  for (uint8_t j = 0; j < SERVO_COUNT; j++) setJoint(j, 0);
  Keyframe k = readFrame(0);
  for (uint8_t i = 0; i < 4; i++) {
    armNow[i] = armFrom[i] = k.arm[i];
    setJoint(ARM_JOINTS[i], armNow[i]);
  }
}

void startDance() {
  standPose();
  frame = 0;
  tStart = millis();
  dancing = true;
  digitalWrite(LED_PIN, HIGH);
  Serial.println(F("bat dau nhay"));
}

void stopDance(const __FlashStringHelper *why) {
  dancing = false;
  digitalWrite(LED_PIN, LOW);
  Keyframe last = readFrame(KEYFRAME_COUNT - 1);    // khung cuối là tư thế buông tay
  for (uint8_t i = 0; i < 4; i++) {
    armNow[i] = last.arm[i];
    setJoint(ARM_JOINTS[i], armNow[i]);
  }
  Serial.println(why);
}

void readCommands() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 's' && !dancing) startDance();
    if (c == 'x' && dancing) stopDance(F("dung giua chung"));
  }
  if (!dancing && digitalRead(START_PIN) == LOW) {
    delay(30);                                      // chống dội nút
    if (digitalRead(START_PIN) == LOW) startDance();
  }
}

// Mỗi vòng lặp: sang khung mới khi tới giờ, tay đi thẳng tới góc mới trong MOVE_MS rồi giữ yên.
void updateDance() {
  uint32_t t = millis() - tStart;
  while (frame + 1 < KEYFRAME_COUNT && readFrame(frame + 1).t_ms <= t) {
    frame++;
    for (uint8_t i = 0; i < 4; i++) armFrom[i] = armNow[i];
  }
  Keyframe k = readFrame(frame);
  float a = min(1.0f, (t - k.t_ms) / (float)MOVE_MS);
  for (uint8_t i = 0; i < 4; i++) {
    armNow[i] = armFrom[i] + (k.arm[i] - armFrom[i]) * a;
    setJoint(ARM_JOINTS[i], armNow[i]);
  }
  if (frame == KEYFRAME_COUNT - 1 && a >= 1.0f) stopDance(F("het bai"));
}

void setup() {
  Serial.begin(115200);
  pinMode(START_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(50);
  delay(10);
  standPose();
  Serial.print(F("san sang: "));
  Serial.print(KEYFRAME_COUNT);
  Serial.println(F(" khung. Bam START hoac gui 's'"));
}

void loop() {
  readCommands();
  if (dancing) updateDance();
  delay(10);    // cập nhật servo khoảng 100 lần/giây
}
