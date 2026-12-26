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

#include "samples_library/choir.h"  // семпл 1 — хор
#include "samples_library/bird.h"   // семпл 2 — птичка
#include "samples_library/chimes.h" // семпл 3 — музыка ветра

#define SAMPLE1_DATA       CHOIR_DATA
#define SAMPLE1_NUM_CELLS  CHOIR_NUM_CELLS
#define SAMPLE1_SAMPLERATE CHOIR_SAMPLERATE

#define SAMPLE2_DATA       BIRD_DATA
#define SAMPLE2_NUM_CELLS  BIRD_NUM_CELLS
#define SAMPLE2_SAMPLERATE BIRD_SAMPLERATE

#define SAMPLE3_DATA       CHIMES_DATA
#define SAMPLE3_NUM_CELLS  CHIMES_NUM_CELLS
#define SAMPLE3_SAMPLERATE CHIMES_SAMPLERATE

#endif /* SELECTED_SAMPLES_H_ */
