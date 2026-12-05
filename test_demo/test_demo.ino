/*
  test_demo.ino — проверка звука на Arduino Nano (ATmega328P) без датчиков.

  Нужен только аудиовыход Mozzi: ШИМ на пин D9 (Timer1, режим MOZZI_OUTPUT_PWM).
  Фоторезисторы и потенциометр не читаются.

  Три семпла берутся из firmware/selected_samples.h:
  SAMPLE1_*, SAMPLE2_*, SAMPLE3_*. Чтобы сменить звуки, правьте только тот файл.

  Каждые 2 секунды EventDelay в updateControl() по кругу меняет активный семпл
  и переключает встроенный светодиод (LED_BUILTIN, пин 13).
  delay() и Serial не используются.
*/

#include <Mozzi.h>
#include <Sample.h>
#include <EventDelay.h>
#include "../selected_samples.h"

// Sample <длина таблицы, частота обновления>. Данные лежат в PROGMEM.
Sample<SAMPLE1_NUM_CELLS, MOZZI_AUDIO_RATE> sample1(SAMPLE1_DATA);
Sample<SAMPLE2_NUM_CELLS, MOZZI_AUDIO_RATE> sample2(SAMPLE2_DATA);
Sample<SAMPLE3_NUM_CELLS, MOZZI_AUDIO_RATE> sample3(SAMPLE3_DATA);

const unsigned int SAMPLE_SWITCH_MS = 2000;
EventDelay sampleSwitch(SAMPLE_SWITCH_MS);

// 0 — семпл 1, 1 — семпл 2, 2 — семпл 3.
uint8_t activeSample = 0;
bool ledOn = true;

void playAtRecordedSpeed() {
  // Частота проигрывания всей таблицы (Гц) = частота записи / число ячеек.
  // float допустим здесь и в updateControl(), но не в updateAudio().
  sample1.setFreq((float)SAMPLE1_SAMPLERATE / (float)SAMPLE1_NUM_CELLS);
  sample2.setFreq((float)SAMPLE2_SAMPLERATE / (float)SAMPLE2_NUM_CELLS);
  sample3.setFreq((float)SAMPLE3_SAMPLERATE / (float)SAMPLE3_NUM_CELLS);
}

void startActiveSample() {
  if (activeSample == 0) {
    sample1.start();
  } else if (activeSample == 1) {
    sample2.start();
  } else {
    sample3.start();
  }
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, HIGH);

  sample1.setLoopingOn();
  sample2.setLoopingOn();
  sample3.setLoopingOn();

  playAtRecordedSpeed();
  startActiveSample();

  // На ATmega328P Mozzi по умолчанию выводит моно-ШИМ на D9.
  startMozzi();

  // Отсчёт после startMozzi(), чтобы семпл 1 звучал полные первые 2 секунды.
  sampleSwitch.start();
}

void updateControl() {
  if (sampleSwitch.ready()) {
    activeSample++;
    if (activeSample > 2) {
      activeSample = 0;
    }

    startActiveSample();

    ledOn = !ledOn;
    digitalWrite(LED_BUILTIN, ledOn ? HIGH : LOW);

    sampleSwitch.start();
  }
}

AudioOutput updateAudio() {
  int8_t out;

  // Только активный семпл. Никакого delay(), Serial и float.
  switch (activeSample) {
    case 0:
      out = sample1.next();
      break;
    case 1:
      out = sample2.next();
      break;
    default:
      out = sample3.next();
      break;
  }

  return MonoOutput::from8Bit(out);
}

void loop() {
  audioHook();
}
