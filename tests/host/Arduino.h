// Arduino giả để biên dịch firmware trên laptop và chạy thử bằng test (tests/test_firmware.py).
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <algorithm>

#define PROGMEM
#define F(s) (reinterpret_cast<const __FlashStringHelper *>(s))
#define LED_BUILTIN 13
#define HIGH 1
#define LOW 0
#define INPUT_PULLUP 2
#define OUTPUT 1
class __FlashStringHelper;
inline void *memcpy_P(void *d, const void *s, size_t n) { return memcpy(d, s, n); }
template <class T, class L, class H> T constrain(T x, L lo, H hi) { return x < lo ? lo : (x > hi ? hi : x); }
using std::min;

extern uint32_t g_millis;
extern int g_start_pin;
inline uint32_t millis() { return g_millis; }
inline void delay(uint32_t ms) { g_millis += ms; }
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}
inline int digitalRead(int) { return g_start_pin; }

struct SerialStub {
  void begin(long) {}
  int available() { return 0; }
  int read() { return -1; }
  template <class T> void print(T) {}
  template <class T> void println(T) {}
};
extern SerialStub Serial;
