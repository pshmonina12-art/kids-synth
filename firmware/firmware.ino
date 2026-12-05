/*
 * firmware.ino — детский световой синтезатор на Arduino Nano (ATmega328P).
 *
 * Три зацикленных семпла смешиваются потенциометром, свет включает звук
 * и меняет скорость воспроизведения. Звуки выбираются в selected_samples.h.
 * Светодиод на D5 повторяет громкость: вспыхивает на атаке и гаснет вместе
 * с затуханием звука.
 *
 * Подключение:
 *   A1 — фоторезистор-гейт. Свет на датчике включает звук, темнота глушит.
 *   A2 — фоторезистор высоты и скорости. Чем ярче, тем выше и быстрее.
 *   A3 — потенциометр кроссфейда (крайние выводы на GND и +5V, средний на A3).
 *   D5 — светодиод через резистор. Яркость — ШИМ, синхронно с громкостью.
 *   D9 — звук, режим Mozzi PWM. Между пином и динамиком нужен RC-фильтр
 *        из примеров Mozzi.
 *
 * Оба фоторезистора откалиброваны так: 850 — темнота, 1023 — яркий свет.
 *
 * Правила Mozzi:
 *   - в updateAudio() нет delay(), Serial и float: только целое смешивание;
 *   - датчики читаются через mozziAnalogRead() в updateControl();
 *   - частота семпла дробная, поэтому вместо setFreq(int) вызывается
 *     целочисленный setFreq_Q24n8() — тоже из updateControl().
 *   - D9 занимает Timer1. Светодиод сидит на D5 (OC0B, Timer0), таймеры не спорят.
 */

#include <MozziConfigValues.h>

// Эти настройки обязаны стоять ДО #include <Mozzi.h>.
#define MOZZI_AUDIO_MODE MOZZI_OUTPUT_PWM
#define MOZZI_AUDIO_PIN_1 9
// Если пин задан вручную, Mozzi не подставляет регистр таймера сам.
// На Nano D9 — это выход Timer1, канал A (OCR1A).
#define MOZZI_AUDIO_PIN_1_REGISTER OCR1A
#define MOZZI_ANALOG_READ_RESOLUTION 10

#include <Mozzi.h>
#include <Sample.h>
#include "selected_samples.h"

// ---------------------------------------------------------------------------
// Калибровка. Оба фоторезистора: 850 — темнота, 1023 — яркий свет.
// ---------------------------------------------------------------------------

const uint8_t PIN_GATE = A1;
const uint8_t PIN_PITCH = A2;
const uint8_t PIN_CROSSFADE = A3;
const uint8_t PIN_LED = 5;

// Края рабочего диапазона фоторезистора высоты (A2).
// MIN_LIGHT (темно) — скорость 0.5x, MAX_LIGHT (ярко) — скорость 2.0x.
const int MIN_LIGHT = 400;
const int MAX_LIGHT = 1023;

// Гейт на A1. Звук включается, когда на датчик попадает свет, то есть
// показание поднимается заметно выше уровня темноты (850).
// Открытие — выше порога на гистерезис, закрытие — ниже порога на него же,
// чтобы граница света и тени не щёлкала туда-сюда.
const int LIGHT_GATE_THRESHOLD = 500;
const int GATE_HYSTERESIS = 20;

const int GATE_OPEN_LEVEL = LIGHT_GATE_THRESHOLD + GATE_HYSTERESIS;   // 920
const int GATE_CLOSE_LEVEL = LIGHT_GATE_THRESHOLD - GATE_HYSTERESIS;  // 880

// Множитель скорости в формате Q8: младшие 8 бит — дробная часть.
// 0.5x = 128, 1.0x = 256, 2.0x = 512.
const uint16_t SPEED_MIN_Q8 = 128;
const uint16_t SPEED_MAX_Q8 = 512;

static_assert(MAX_LIGHT > MIN_LIGHT, "MAX_LIGHT должен быть больше MIN_LIGHT");
static_assert(LIGHT_GATE_THRESHOLD > GATE_HYSTERESIS,
              "Порог гейта должен быть больше гистерезиса");
static_assert(GATE_CLOSE_LEVEL > MIN_LIGHT,
              "Уровень выключения должен оставаться выше темноты");

// ---------------------------------------------------------------------------
// Семплы. Интерполяция выключена (INTERP_NONE по умолчанию), чтобы три
// next() успевали считаться на частоте звука.
// ---------------------------------------------------------------------------

Sample<SAMPLE1_NUM_CELLS, MOZZI_AUDIO_RATE> sample1(SAMPLE1_DATA);
Sample<SAMPLE2_NUM_CELLS, MOZZI_AUDIO_RATE> sample2(SAMPLE2_DATA);
Sample<SAMPLE3_NUM_CELLS, MOZZI_AUDIO_RATE> sample3(SAMPLE3_DATA);

// Базовая частота одного прохода семпла в Q24n8 (Гц * 256):
//   f = SAMPLERATE / NUM_CELLS
// При 1.0x семпл звучит так, как был записан.
const uint32_t SAMPLE1_BASE_Q24N8 =
    ((uint32_t)SAMPLE1_SAMPLERATE << 8) / SAMPLE1_NUM_CELLS;
const uint32_t SAMPLE2_BASE_Q24N8 =
    ((uint32_t)SAMPLE2_SAMPLERATE << 8) / SAMPLE2_NUM_CELLS;
const uint32_t SAMPLE3_BASE_Q24N8 =
    ((uint32_t)SAMPLE3_SAMPLERATE << 8) / SAMPLE3_NUM_CELLS;

// Коэффициенты кроссфейда, 0..255. Сумма двух активных равна 255, третий — 0.
volatile uint8_t gain1 = 255;
volatile uint8_t gain2 = 0;
volatile uint8_t gain3 = 0;

// 1 — звук слышен, 0 — на A1 темно. До первого замера света молчим.
volatile uint8_t gate_open = 0;

// Огибающая громкости для светодиода, 0..около 32512.
// Пишем её только из updateAudio(), поэтому volatile не нужен.
uint16_t led_env = 0;

// speed_q8: 128 = 0.5x, 256 = 1.0x, 512 = 2.0x от базовой частоты каждого семпла.
void setPlaybackSpeed(uint32_t speed_q8) {
  sample1.setFreq_Q24n8((SAMPLE1_BASE_Q24N8 * speed_q8) >> 8);
  sample2.setFreq_Q24n8((SAMPLE2_BASE_Q24N8 * speed_q8) >> 8);
  sample3.setFreq_Q24n8((SAMPLE3_BASE_Q24N8 * speed_q8) >> 8);
}

// A2: 850 (темно) -> 0.5x, 1023 (ярко) -> 2.0x. Ярче — выше и быстрее.
uint32_t speedFromLight(uint16_t light) {
  if (light < (uint16_t)MIN_LIGHT) {
    light = (uint16_t)MIN_LIGHT;
  } else if (light > (uint16_t)MAX_LIGHT) {
    light = (uint16_t)MAX_LIGHT;
  }

  const uint32_t span = (uint32_t)(MAX_LIGHT - MIN_LIGHT);
  const uint32_t rise = (uint32_t)(SPEED_MAX_Q8 - SPEED_MIN_Q8);
  return SPEED_MIN_Q8 +
         ((uint32_t)(light - (uint16_t)MIN_LIGHT) * rise) / span;
}

// Потенциометр A3, диапазон 0..1023, логика прежняя:
//   0..511    — семпл 1 растворяется в семпле 2;
//   512..1023 — семпл 2 растворяется в семпле 3.
// На стыке 511/512 звучит только семпл 2.
void updateCrossfade(uint16_t pot) {
  uint8_t g1;
  uint8_t g2;
  uint8_t g3;

  if (pot > 1023) {
    pot = 1023;
  }

  if (pot < 512) {
    g1 = (uint8_t)((511 - pot) >> 1);
    g2 = (uint8_t)(pot >> 1);
    g3 = 0;
  } else {
    uint16_t toward3 = pot - 512;  // 0..511
    g1 = 0;
    g2 = (uint8_t)((511 - toward3) >> 1);
    g3 = (uint8_t)(toward3 >> 1);
  }

  noInterrupts();
  gain1 = g1;
  gain2 = g2;
  gain3 = g3;
  interrupts();
}

// A1: свет выше порога включает звук, возврат к темноте выключает.
void updateGate(uint16_t light) {
  uint8_t open = gate_open;

  if (open) {
    if (light < (uint16_t)GATE_CLOSE_LEVEL) {
      open = 0;
    }
  } else if (light > (uint16_t)GATE_OPEN_LEVEL) {
    open = 1;
  }

  gate_open = open;
}

// Включает ШИМ Timer0 на D5 и оставляет светодиод погашенным.
// analogWrite(5, 0) так делать нельзя: при 0 и 255 Arduino отключает ШИМ.
void startLedPwm() {
  pinMode(PIN_LED, OUTPUT);
  TCCR0A |= _BV(COM0B1);
  OCR0B = 0;
}

// Громкость текущего отсчёта превращает в яркость.
// Атака мгновенная: вспышка совпадает с ударом.
// Затухание экспоненциальное, постоянная времени около 15 мс (сдвиг на 8
// при частоте звука 16384 Гц), поэтому светодиод мерцает и гаснет вслед
// за огибающей, а не за каждым периодом волны.
void followVolume(int16_t sample) {
  uint16_t amp = sample < 0 ? (uint16_t)(-sample) : (uint16_t)sample;
  if (amp > 127) {
    amp = 127;
  }
  amp <<= 8;

  if (amp > led_env) {
    led_env = amp;
  } else {
    uint16_t drop = led_env >> 8;
    led_env = drop ? (uint16_t)(led_env - drop) : 0;
  }

  OCR0B = (uint8_t)(led_env >> 7);
}

void setup() {
  sample1.setLoopingOn();
  sample2.setLoopingOn();
  sample3.setLoopingOn();

  sample1.rangeWholeSample();
  sample2.rangeWholeSample();
  sample3.rangeWholeSample();

  sample1.start();
  sample2.start();
  sample3.start();

  // Пока updateControl() не прочитал A2, играем с записанной скоростью.
  setPlaybackSpeed(256);
  startLedPwm();

  startMozzi();
}

void updateControl() {
  updateGate(mozziAnalogRead(PIN_GATE));
  setPlaybackSpeed(speedFromLight(mozziAnalogRead(PIN_PITCH)));
  updateCrossfade(mozziAnalogRead(PIN_CROSSFADE));
}

AudioOutput updateAudio() {
  int8_t s1 = sample1.next();
  int8_t s2 = sample2.next();
  int8_t s3 = sample3.next();

  uint8_t g1 = gain1;
  uint8_t g2 = gain2;
  uint8_t g3 = gain3;

  // Коэффициенты в сумме дают 255, сдвиг на 8 заменяет деление на 256.
  int16_t mixed =
      (int16_t)(((int16_t)s1 * g1 + (int16_t)s2 * g2 + (int16_t)s3 * g3) >> 8);

  mixed = (int16_t)(mixed * gate_open);
  followVolume(mixed);

  return MonoOutput::from8Bit((int8_t)mixed);
}

void loop() {
  audioHook();
}
