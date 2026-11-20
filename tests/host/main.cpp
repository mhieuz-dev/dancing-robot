// Chạy firmware trên laptop: bấm START lúc t = 0, in xung 4 servo tay mỗi 100 ms (CSV) tới khi hết bài.
#include "Arduino.h"
#include "Adafruit_PWMServoDriver.h"

uint32_t g_millis = 0;
int g_start_pin = 1;
uint16_t g_us[16];
SerialStub Serial;

#include "../../firmware/dancing_robot/dancing_robot.ino"

int main() {
  setup();
  g_start_pin = 0;                  // bấm nút
  loop();
  g_start_pin = 1;
  uint32_t t0 = tStart;
  printf("t_ms,ch8,ch9,ch10,ch11,legs_head_ok\n");
  while (dancing && g_millis - t0 < 400000) {
    uint32_t t = g_millis - t0;     // giờ firmware dùng trong lần loop() này (delay(10) ở cuối loop)
    loop();
    if (t % 100 == 0) {
      bool ok = true;
      for (int ch : {0, 1, 2, 3, 4, 5, 6, 7, 12}) ok = ok && g_us[ch] == 1500;
      printf("%u,%u,%u,%u,%u,%d\n", t, g_us[8], g_us[9], g_us[10], g_us[11], ok);
    }
  }
  printf("# ket thuc t=%u dancing=%d\n", g_millis - t0, dancing);
  return 0;
}
