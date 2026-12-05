#ifndef SELECTED_SAMPLES_H_
#define SELECTED_SAMPLES_H_

/*
 * selected_samples.h
 *
 * Единственное место, где выбираются три звука синтезатора.
 * firmware.ino подключает только этот файл и работает с именами
 * SAMPLE1_*, SAMPLE2_* и SAMPLE3_*. Чтобы сменить тембр, замените
 * три #include и три блока #define ниже — скетч трогать не нужно.
 *
 * У каждого семпла в samples_library/ одна и та же тройка символов:
 *   ИМЯ_DATA        — массив int8_t в PROGMEM
 *   ИМЯ_NUM_CELLS   — длина массива (обязательно макрос, не const:
 *                     Sample<NUM_CELLS, ...> требует константу компиляции)
 *   ИМЯ_SAMPLERATE  — частота, на которой семпл был записан
 *
 * Сейчас доступны: bell, rain, laser, robot, organ, bass, ufo, water, arcade.
 */

#include "samples_library/bell.h"   // семпл 1 — колокол
#include "samples_library/rain.h"   // семпл 2 — дождь
#include "samples_library/laser.h"  // семпл 3 — лазер

#define SAMPLE1_DATA       BELL_DATA
#define SAMPLE1_NUM_CELLS  BELL_NUM_CELLS
#define SAMPLE1_SAMPLERATE BELL_SAMPLERATE

#define SAMPLE2_DATA       RAIN_DATA
#define SAMPLE2_NUM_CELLS  RAIN_NUM_CELLS
#define SAMPLE2_SAMPLERATE RAIN_SAMPLERATE

#define SAMPLE3_DATA       LASER_DATA
#define SAMPLE3_NUM_CELLS  LASER_NUM_CELLS
#define SAMPLE3_SAMPLERATE LASER_SAMPLERATE

#endif /* SELECTED_SAMPLES_H_ */
