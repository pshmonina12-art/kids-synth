/*
 * firmware.ino — детский световой синтезатор на Arduino Nano (ATmega328P).
 *
 * Три зацикленных семпла смешиваются потенциометром (честный 3-точечный
 * кроссфейд). Синтезатор сам «играет»: арпеджиатор перебирает ноты мажорной
 * пентатоники (До, Ре, Ми, Соль, Ля и обратно), и каждая нота — свежий удар
 * семпла. Даже если ребёнок держит ладонь неподвижно, звук не гудит
 * монотонно, а переливается мелодией.
 * Звуки выбираются в selected_samples.h.
 * Светодиод на D5 повторяет громкость: вспыхивает на атаке и гаснет вместе
 * с затуханием звука.
 *
 * Подключение:
 *   A1 — фоторезистор громкости и темпа. Темнота — тишина, свет — плавно
 *        громче и быстрее перебор нот арпеджиатора.
 *   A2 — фоторезистор высоты. Сдвигает всю мелодию: от 0.75x в тени до
 *        1.5x на свету.
 *   A3 — потенциометр кроссфейда (крайние выводы на GND и +5V, средний на A3).
 *   D5 — светодиод через резистор. Яркость — ШИМ, синхронно с громкостью.
 *   D9 — звук, режим Mozzi PWM. Между пином и динамиком нужен RC-фильтр
 *        из примеров Mozzi.
 *
 * Границы освещённости (VOL_MIN_LIGHT / VOL_MAX_LIGHT, MIN_LIGHT / MAX_LIGHT)
 * зависят от конкретных фоторезисторов и резисторов-делителей. Если звук
 * не гаснет в темноте или не доходит до полной громкости, подберите их
 * по реальным показаниям датчиков.
 *
 * Правила Mozzi:
 *   - в updateAudio() нет delay(), Serial и float: только целое смешивание
 *     (int16_t и сдвиг >> 8);
 *   - датчики читаются через mozziAnalogRead() в updateControl();
 *   - скорость семпла дробная: её задаёт целочисленный LoopPlayer::setSpeed_Q8()
 *     (формат Q8, 256 = 1.0x);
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
#include <EventDelay.h>
#include "selected_samples.h"

// ---------------------------------------------------------------------------
// Пины
// ---------------------------------------------------------------------------

const uint8_t PIN_VOLUME = A1;     // фоторезистор громкости и темпа
const uint8_t PIN_PITCH = A2;      // фоторезистор высоты
const uint8_t PIN_CROSSFADE = A3;  // потенциометр кроссфейда
const uint8_t PIN_LED = 5;

// ---------------------------------------------------------------------------
// Калибровка
// ---------------------------------------------------------------------------

// A1 — громкость и темп. Ниже VOL_MIN_LIGHT — полная тишина (master_gain = 0),
// выше VOL_MAX_LIGHT — полная громкость (master_gain = 255),
// между ними громкость растёт линейно вместе со светом.
// Тот же диапазон задаёт темп арпеджиатора (см. ARP_PERIOD_*).
const int VOL_MIN_LIGHT = 450;
const int VOL_MAX_LIGHT = 800;

// A2 — высота. Края рабочего диапазона фоторезистора:
// MIN_LIGHT (темно) — BASE_SPEED_MIN_Q8, MAX_LIGHT (ярко) — BASE_SPEED_MAX_Q8.
const int MIN_LIGHT = 400;
const int MAX_LIGHT = 1023;

// Множитель скорости в формате Q8: младшие 8 бит — дробная часть.
// Базовая высота всей мелодии, её двигает A2: 0.75x = 192 ... 1.5x = 384.
const uint16_t BASE_SPEED_MIN_Q8 = 192;
const uint16_t BASE_SPEED_MAX_Q8 = 384;
const uint16_t SPEED_NORMAL_Q8 = 256;

// Итоговая скорость = базовая * ступень арпеджиатора. Верхняя нота (Ля, 1.68x)
// на самом ярком свету даёт около 2.5x. Потолок защищает от переполнения
// и от того, что ещё выше семпл звенит и «осыпается» алиасингом.
const uint16_t SPEED_MIN_Q8 = 192;
const uint16_t SPEED_MAX_Q8 = 648;

// Арпеджиатор: ступени мажорной пентатоники как множители скорости Q8.
// До, Ре, Ми, Соль, Ля и обратно: 256 (1.00x), 287 (1.12x), 323 (1.26x),
// 384 (1.50x), 431 (1.68x), затем вниз 384, 323, 287 и по кругу.
const uint8_t ARP_STEP_COUNT = 8;
const uint16_t ARP_STEPS_Q8[ARP_STEP_COUNT] = {256, 287, 323, 384, 431, 384, 323, 287};

// Темп: время одной ноты. В полутени (VOL_MIN_LIGHT) — медленный плавный
// перебор, на ярком свету (VOL_MAX_LIGHT) — быстрый весёлый.
// updateControl() работает 64 раза в секунду, поэтому время округляется
// примерно до 16 мс.
const uint16_t ARP_PERIOD_SLOW_MS = 480;
const uint16_t ARP_PERIOD_FAST_MS = 110;

// «Мягкий» перезапуск семплов на каждой ноте: громкость за RETRIG_FALL_STEP
// отсчётов нажимается в ноль, в нуле семплы стартуют заново с новой высотой,
// и громкость за RETRIG_RISE_STEP отсчётов возвращается.
// Шаг 16 из 255 — около 1 мс при 16384 Гц: щелчка нет, а нота остаётся ударной.
const uint8_t RETRIG_FALL_STEP = 16;
const uint8_t RETRIG_RISE_STEP = 16;

// A3 — кроссфейд. Положение потенциометра 0..1023, три «чистые» зоны
// и две зоны линейного смешивания между ними:
//
//   0 ........ 32 ........ 480 ..... 544 ........ 991 ........ 1023
//   [ семпл 1 ][ 1 -> 2    ][ семпл 2 ][ 2 -> 3    ][ семпл 3 ]
//
// Мёртвые зоны убирают примеси от дрожания ручки и контактов.
const uint16_t XF_LEFT_DEAD = 32;      // 0..32 — строго семпл 1
const uint16_t XF_CENTER_LOW = 480;    // 480..544 — строго семпл 2
const uint16_t XF_CENTER_HIGH = 544;
const uint16_t XF_RIGHT_DEAD = 991;    // 991..1023 — строго семпл 3

// Сглаживание датчиков (EMA). Новое значение = старое + (вход - старое) / 2^сдвиг.
// Чем больше сдвиг, тем спокойнее показания, но тем медленнее отклик.
// updateControl() вызывается 64 раза в секунду.
const uint8_t EMA_SHIFT_VOLUME = 3;     // постоянная времени около 125 мс
const uint8_t EMA_SHIFT_PITCH = 3;
const uint8_t EMA_SHIFT_CROSSFADE = 2;  // около 60 мс: ручка должна отзываться живее

static_assert(VOL_MAX_LIGHT > VOL_MIN_LIGHT, "VOL_MAX_LIGHT должен быть больше VOL_MIN_LIGHT");
static_assert(MAX_LIGHT > MIN_LIGHT, "MAX_LIGHT должен быть больше MIN_LIGHT");
static_assert(BASE_SPEED_MAX_Q8 > BASE_SPEED_MIN_Q8, "BASE_SPEED_MAX_Q8 должен быть больше BASE_SPEED_MIN_Q8");
static_assert(SPEED_MIN_Q8 > 0, "Скорость не может быть нулевой");
static_assert(SPEED_MAX_Q8 > SPEED_MIN_Q8, "SPEED_MAX_Q8 должен быть больше SPEED_MIN_Q8");
static_assert(ARP_PERIOD_SLOW_MS > ARP_PERIOD_FAST_MS, "Медленный темп должен быть длиннее быстрого");
static_assert(ARP_PERIOD_FAST_MS >= 32, "Нота короче двух тактов управления не успеет прозвучать");
static_assert(RETRIG_FALL_STEP > 0 && RETRIG_RISE_STEP > 0, "Шаги перезапуска должны быть больше нуля");
static_assert(XF_LEFT_DEAD < XF_CENTER_LOW, "Левая мёртвая зона должна кончаться раньше центра");
static_assert(XF_CENTER_LOW < XF_CENTER_HIGH, "Центр должен быть непустым");
static_assert(XF_CENTER_HIGH < XF_RIGHT_DEAD, "Правая мёртвая зона должна начинаться после центра");
static_assert(XF_RIGHT_DEAD <= 1023, "Правая мёртвая зона не может выходить за 1023");
static_assert(SAMPLE1_NUM_CELLS > 0 && SAMPLE2_NUM_CELLS > 0 && SAMPLE3_NUM_CELLS > 0,
              "Длина семпла должна быть больше нуля");

// ---------------------------------------------------------------------------
// Проигрыватель зацикленного семпла с линейной интерполяцией.
//
// Почему не Sample из Mozzi с INTERP_LINEAR: у него два дефекта.
//   1. На последней ячейке он читает ещё и table[NUM_CELLS] — ячейку за концом
//      массива, то есть случайные байты флеша. Это щелчок на каждом проходе
//      петли (около 2.5 раза в секунду при скорости 1.0x).
//   2. Разность соседних отсчётов он хранит в int8_t. Если отсчёты отличаются
//      больше чем на 127 (сверчки, дождь, костёр), результат переполняется
//      и в звук попадает хруст.
// Здесь следующая ячейка после последней — нулевая (петля замыкается честно),
// а вся арифметика идёт в int16_t без переполнения.
// ---------------------------------------------------------------------------

template <uint16_t NUM_CELLS, uint16_t SAMPLE_RATE>
class LoopPlayer {
 public:
  explicit LoopPlayer(const int8_t *data) : table(data) {}

  // Позиция хранится в формате 16.16: старшие 16 бит — номер ячейки,
  // младшие 16 — дробная часть. start() возвращает семпл к началу.
  void start() { phase = 0; }

  // speed_q8: 256 = 1.0x. Шаг за один отсчёт звука, формат 16.16:
  //   шаг = SAMPLE_RATE / MOZZI_AUDIO_RATE * speed
  // Нулевой шаг остановил бы семпл и дал хрип, поэтому минимум — 1.
  void setSpeed_Q8(uint16_t speed_q8) {
    uint32_t step =
        (((uint32_t)SAMPLE_RATE * speed_q8) << 8) / (uint32_t)MOZZI_AUDIO_RATE;
    if (step == 0) {
      step = 1;
    }
    phase_step = step;
  }

  int8_t next() {
    const uint16_t index = (uint16_t)(phase >> 16);
    // Доля между ячейками в 7 битах: (b - a) в пределах +-255, умножение
    // на 0..127 не превышает 32385 и помещается в int16_t.
    const int16_t frac = (int16_t)((phase >> 9) & 0x7F);

    const int16_t a = (int8_t)pgm_read_byte_near(table + index);
    const uint16_t next_index = (index + 1 >= NUM_CELLS) ? 0 : index + 1;
    const int16_t b = (int8_t)pgm_read_byte_near(table + next_index);

    const int16_t out = a + (int16_t)(((b - a) * frac) >> 7);

    phase += phase_step;
    if (phase >= END) {
      phase -= END;  // шаг меньше длины семпла, одного вычитания достаточно
    }
    return (int8_t)out;
  }

 private:
  static const uint32_t END = (uint32_t)NUM_CELLS << 16;
  const int8_t *table;
  uint32_t phase = 0;
  uint32_t phase_step = 1UL << 16;
};

LoopPlayer<SAMPLE1_NUM_CELLS, SAMPLE1_SAMPLERATE> sample1(SAMPLE1_DATA);
LoopPlayer<SAMPLE2_NUM_CELLS, SAMPLE2_SAMPLERATE> sample2(SAMPLE2_DATA);
LoopPlayer<SAMPLE3_NUM_CELLS, SAMPLE3_SAMPLERATE> sample3(SAMPLE3_DATA);

// Позиция 16.16 в uint32_t: длина семпла плюс шаг должны уместиться в 32 бита,
// а шаг при максимальной скорости (SPEED_MAX_Q8) не должен переполняться.
static_assert(SAMPLE1_NUM_CELLS < 30000 && SAMPLE2_NUM_CELLS < 30000 &&
                  SAMPLE3_NUM_CELLS < 30000,
              "Семпл слишком длинный для позиции формата 16.16");
static_assert((uint64_t)SAMPLE1_SAMPLERATE * SPEED_MAX_Q8 * 256ULL < 4294967296ULL &&
                  (uint64_t)SAMPLE2_SAMPLERATE * SPEED_MAX_Q8 * 256ULL < 4294967296ULL &&
                  (uint64_t)SAMPLE3_SAMPLERATE * SPEED_MAX_Q8 * 256ULL < 4294967296ULL,
              "Шаг воспроизведения переполняет 32 бита");

// ---------------------------------------------------------------------------
// Общее состояние между updateControl() и updateAudio()
// (Mozzi вызывает обе функции из audioHook() в loop(), одновременно они
// не выполняются.)
// ---------------------------------------------------------------------------

// Коэффициенты кроссфейда, 0..255. Сумма двух активных равна 255, третий — 0.
volatile uint8_t gain1 = 255;
volatile uint8_t gain2 = 0;
volatile uint8_t gain3 = 0;

// Целевая общая громкость, 0..255, из освещённости на A1.
// До первого замера света молчим.
volatile uint8_t master_gain = 0;

// Текущая громкость, которая на каждом отсчёте на 1 приближается к master_gain.
// Полный ход 0..255 занимает около 16 мс (255 / 16384 Гц), поэтому
// ступеньки управления не щёлкают. Пишем только из updateAudio().
uint8_t master_now = 0;

// Огибающая громкости для светодиода, 0..около 32512.
// Пишем её только из updateAudio(), поэтому volatile не нужен.
uint16_t led_env = 0;

// Арпеджиатор.
EventDelay arp_timer;                          // отсчитывает время до следующей ноты
uint8_t arp_index = 0;                         // номер текущей ступени в ARP_STEPS_Q8
volatile uint16_t arp_base_q8 = SPEED_NORMAL_Q8;   // базовая высота от A2
volatile uint16_t arp_mult_q8 = ARP_STEPS_Q8[0];   // ступень, которая звучит сейчас
volatile uint16_t arp_pending_q8 = ARP_STEPS_Q8[0];  // ступень, ждущая перезапуска
volatile bool retrigger_request = false;       // updateControl просит новую ноту

// Мягкий перезапуск (автомат в updateAudio): покой -> спад -> старт -> подъём.
enum RetrigState : uint8_t { RETRIG_IDLE, RETRIG_FALL, RETRIG_RISE };
RetrigState retrig_state = RETRIG_IDLE;
uint8_t retrig_env = 255;  // 0..255, множитель громкости на время перезапуска

// ---------------------------------------------------------------------------
// Сглаживание аналоговых входов
// ---------------------------------------------------------------------------

// Состояние EMA-фильтра. Значение хранится с запасом в 4 бита (умножено на 16),
// чтобы фильтр не «залипал» из-за целочисленного округления.
struct EmaFilter {
  int16_t scaled;  // сглаженное значение * 16, максимум 1023 * 16 = 16368
  bool ready;      // false до первого замера
};

EmaFilter emaVolume = {0, false};
EmaFilter emaPitch = {0, false};
EmaFilter emaCrossfade = {0, false};

// Пропускает очередной замер через фильтр и возвращает сглаженное 0..1023.
uint16_t smoothRead(EmaFilter &filter, int raw, uint8_t shift) {
  if (raw < 0) {
    raw = 0;
  } else if (raw > 1023) {
    raw = 1023;
  }
  const int16_t target = (int16_t)(raw << 4);

  if (!filter.ready) {
    // Первый замер берём как есть: фильтр не должен плавно ползти от нуля.
    filter.scaled = target;
    filter.ready = true;
  } else {
    const int16_t diff = target - filter.scaled;
    // Прибавка половины шага даёт честное округление в обе стороны.
    filter.scaled += (int16_t)((diff + (1 << (shift - 1))) >> shift);
  }
  return (uint16_t)((filter.scaled + 8) >> 4);
}

// ---------------------------------------------------------------------------
// Скорость воспроизведения: базовая высота (A2) * ступень арпеджиатора
// ---------------------------------------------------------------------------

// speed_q8: 192 = 0.75x, 256 = 1.0x. Значение жёстко ограничивается рамками
// SPEED_MIN_Q8..SPEED_MAX_Q8, а шаг воспроизведения никогда не бывает нулевым
// (защита внутри LoopPlayer::setSpeed_Q8).
void setPlaybackSpeed(uint32_t speed_q8) {
  if (speed_q8 < SPEED_MIN_Q8) {
    speed_q8 = SPEED_MIN_Q8;
  } else if (speed_q8 > SPEED_MAX_Q8) {
    speed_q8 = SPEED_MAX_Q8;
  }

  sample1.setSpeed_Q8((uint16_t)speed_q8);
  sample2.setSpeed_Q8((uint16_t)speed_q8);
  sample3.setSpeed_Q8((uint16_t)speed_q8);
}

// Итоговая скорость текущей ноты: базовая высота умножается на ступень.
// Оба множителя в Q8, поэтому сдвиг на 8 возвращает результат в Q8.
void applySpeed() {
  setPlaybackSpeed(((uint32_t)arp_base_q8 * arp_mult_q8) >> 8);
}

// A2: MIN_LIGHT (темно) -> 0.75x, MAX_LIGHT (ярко) -> 1.5x. Ярче — выше вся мелодия.
uint16_t baseSpeedFromLight(uint16_t light) {
  if (light < (uint16_t)MIN_LIGHT) {
    light = (uint16_t)MIN_LIGHT;
  } else if (light > (uint16_t)MAX_LIGHT) {
    light = (uint16_t)MAX_LIGHT;
  }

  const uint32_t span = (uint32_t)(MAX_LIGHT - MIN_LIGHT);
  if (span == 0) {
    return SPEED_NORMAL_Q8;  // защита от деления на ноль при неверной калибровке
  }
  const uint32_t rise = (uint32_t)(BASE_SPEED_MAX_Q8 - BASE_SPEED_MIN_Q8);
  return (uint16_t)(BASE_SPEED_MIN_Q8 +
                    ((uint32_t)(light - (uint16_t)MIN_LIGHT) * rise) / span);
}

// ---------------------------------------------------------------------------
// Громкость и темп (A1)
// ---------------------------------------------------------------------------

// A1: темнее VOL_MIN_LIGHT — 0, ярче VOL_MAX_LIGHT — 255, между ними линейно.
void updateMasterGain(uint16_t light) {
  uint8_t value;

  if (light <= (uint16_t)VOL_MIN_LIGHT) {
    value = 0;
  } else if (light >= (uint16_t)VOL_MAX_LIGHT) {
    value = 255;
  } else {
    const uint32_t span = (uint32_t)(VOL_MAX_LIGHT - VOL_MIN_LIGHT);  // > 0, см. static_assert
    value = (uint8_t)(((uint32_t)(light - (uint16_t)VOL_MIN_LIGHT) * 255UL) / span);
  }

  master_gain = value;
}

// A1: время одной ноты арпеджиатора в миллисекундах.
// Темнее VOL_MIN_LIGHT — ARP_PERIOD_SLOW_MS, ярче VOL_MAX_LIGHT — ARP_PERIOD_FAST_MS,
// между ними период линейно сокращается.
uint16_t arpPeriodFromLight(uint16_t light) {
  if (light <= (uint16_t)VOL_MIN_LIGHT) {
    return ARP_PERIOD_SLOW_MS;
  }
  if (light >= (uint16_t)VOL_MAX_LIGHT) {
    return ARP_PERIOD_FAST_MS;
  }
  const uint32_t span = (uint32_t)(VOL_MAX_LIGHT - VOL_MIN_LIGHT);  // > 0, см. static_assert
  const uint32_t shrink = (uint32_t)(ARP_PERIOD_SLOW_MS - ARP_PERIOD_FAST_MS);
  return (uint16_t)(ARP_PERIOD_SLOW_MS -
                    ((uint32_t)(light - (uint16_t)VOL_MIN_LIGHT) * shrink) / span);
}

// ---------------------------------------------------------------------------
// Арпеджиатор
// ---------------------------------------------------------------------------

// Следующая ступень по кругу. Сам перезапуск семплов делает updateAudio()
// в момент, когда громкость нажата в ноль: так нота стартует чисто.
void stepArpeggiator() {
  arp_index++;
  if (arp_index >= ARP_STEP_COUNT) {
    arp_index = 0;
  }
  arp_pending_q8 = ARP_STEPS_Q8[arp_index];
  retrigger_request = true;
}

// Вызывается из updateAudio() в нулевой точке громкости.
// Новая нота получает новую высоту и все три семпла стартуют с начала.
void restartNote() {
  retrigger_request = false;
  arp_mult_q8 = arp_pending_q8;
  applySpeed();
  sample1.start();
  sample2.start();
  sample3.start();
}

// Один шаг автомата перезапуска на каждый отсчёт звука. Возвращает множитель
// громкости 0..255, который нужно применить к этому отсчёту.
uint8_t retriggerEnvelope() {
  switch (retrig_state) {
    case RETRIG_IDLE:
      if (retrigger_request) {
        retrig_state = RETRIG_FALL;
      }
      break;

    case RETRIG_FALL:
      if (retrig_env <= RETRIG_FALL_STEP) {
        retrig_env = 0;
        restartNote();  // в тишине: фаза прыгает, а щелчка нет
        retrig_state = RETRIG_RISE;
      } else {
        retrig_env -= RETRIG_FALL_STEP;
      }
      break;

    case RETRIG_RISE:
      if (retrig_env >= 255 - RETRIG_RISE_STEP) {
        retrig_env = 255;
        retrig_state = RETRIG_IDLE;
      } else {
        retrig_env += RETRIG_RISE_STEP;
      }
      break;
  }
  return retrig_env;
}

// ---------------------------------------------------------------------------
// Кроссфейд (A3)
// ---------------------------------------------------------------------------

// Потенциометр A3, диапазон 0..1023 (см. схему у констант XF_*):
//   0 .. XF_LEFT_DEAD                 — 100% семпл 1;
//   XF_LEFT_DEAD .. XF_CENTER_LOW     — семпл 1 линейно переходит в семпл 2;
//   XF_CENTER_LOW .. XF_CENTER_HIGH   — 100% семпл 2, без примесей;
//   XF_CENTER_HIGH .. XF_RIGHT_DEAD   — семпл 2 линейно переходит в семпл 3;
//   XF_RIGHT_DEAD .. 1023             — 100% семпл 3.
// В каждой точке сумма коэффициентов равна ровно 255, поэтому
// громкость при смешивании не проваливается и не растёт.
void updateCrossfade(uint16_t pot) {
  uint8_t g1;
  uint8_t g2;
  uint8_t g3;

  if (pot <= XF_LEFT_DEAD) {
    g1 = 255;
    g2 = 0;
    g3 = 0;
  } else if (pot < XF_CENTER_LOW) {
    // Левая рампа: g2 растёт 0 -> 255, g1 падает 255 -> 0.
    const uint32_t span = (uint32_t)(XF_CENTER_LOW - XF_LEFT_DEAD);
    g2 = (uint8_t)(((uint32_t)(pot - XF_LEFT_DEAD) * 255UL) / span);
    g1 = (uint8_t)(255 - g2);
    g3 = 0;
  } else if (pot <= XF_CENTER_HIGH) {
    g1 = 0;
    g2 = 255;
    g3 = 0;
  } else if (pot < XF_RIGHT_DEAD) {
    // Правая рампа: g3 растёт 0 -> 255, g2 падает 255 -> 0.
    const uint32_t span = (uint32_t)(XF_RIGHT_DEAD - XF_CENTER_HIGH);
    g3 = (uint8_t)(((uint32_t)(pot - XF_CENTER_HIGH) * 255UL) / span);
    g2 = (uint8_t)(255 - g3);
    g1 = 0;
  } else {
    g1 = 0;
    g2 = 0;
    g3 = 255;
  }

  // Три байта пишутся без прерывания звука, чтобы updateAudio()
  // не увидел набор коэффициентов от двух разных положений ручки.
  noInterrupts();
  gain1 = g1;
  gain2 = g2;
  gain3 = g3;
  interrupts();
}

// ---------------------------------------------------------------------------
// Светодиод
// ---------------------------------------------------------------------------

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

// ---------------------------------------------------------------------------
// Mozzi
// ---------------------------------------------------------------------------

void setup() {
  // Петля у LoopPlayer включена всегда: после последней ячейки идёт нулевая.
  sample1.start();
  sample2.start();
  sample3.start();

  // Пока updateControl() не прочитал A2, играем с записанной скоростью.
  setPlaybackSpeed(SPEED_NORMAL_Q8);
  startLedPwm();

  startMozzi();

  // Первая нота звучит с самого начала, дальше арпеджиатор идёт сам.
  arp_timer.start(ARP_PERIOD_SLOW_MS);
}

void updateControl() {
  // Каждый датчик сначала проходит EMA-сглаживание: так пропадают электрический
  // шум и дребезг проводов, из-за которых прыгали громкость и высота.
  const uint16_t volume_light =
      smoothRead(emaVolume, mozziAnalogRead(PIN_VOLUME), EMA_SHIFT_VOLUME);
  const uint16_t pitch_light =
      smoothRead(emaPitch, mozziAnalogRead(PIN_PITCH), EMA_SHIFT_PITCH);
  const uint16_t pot =
      smoothRead(emaCrossfade, mozziAnalogRead(PIN_CROSSFADE), EMA_SHIFT_CROSSFADE);

  updateMasterGain(volume_light);
  updateCrossfade(pot);

  // A2 сдвигает высоту всей мелодии; применяем её к ноте, которая звучит сейчас.
  arp_base_q8 = baseSpeedFromLight(pitch_light);
  applySpeed();

  // A1 задаёт темп: когда время ноты вышло, идём на следующую ступень
  // и заводим таймер уже с учётом текущего освещения.
  if (arp_timer.ready()) {
    stepArpeggiator();
    arp_timer.start(arpPeriodFromLight(volume_light));
  }
}

AudioOutput updateAudio() {
  const uint8_t g1 = gain1;
  const uint8_t g2 = gain2;
  const uint8_t g3 = gain3;

  // Автомат мягкого перезапуска: при смене ноты нажимает громкость в ноль,
  // перезапускает семплы и возвращает громкость.
  const uint8_t retrig = retriggerEnvelope();

  // next() вызываем только у слышимых семплов: неслышный не тратит такты.
  // Пока семпл молчит, его позиция стоит на месте и продолжится с того же
  // места при следующем появлении. Это не щёлкает, потому что семпл
  // всегда возвращается с нулевого коэффициента.
  // Коэффициенты активных семплов в сумме дают 255, поэтому сумма
  // произведений не превышает 127 * 255 = 32385 и помещается в int16_t.
  int16_t mixed = 0;
  if (g1) {
    mixed += (int16_t)sample1.next() * g1;
  }
  if (g2) {
    mixed += (int16_t)sample2.next() * g2;
  }
  if (g3) {
    mixed += (int16_t)sample3.next() * g3;
  }
  mixed >>= 8;  // деление на 256 вместо деления на сумму 255

  // Громкость догоняет цель на 1 за отсчёт: плавный уход в тишину и плавный рост.
  const uint8_t target = master_gain;
  if (master_now < target) {
    master_now++;
  } else if (master_now > target) {
    master_now--;
  }

  // Общая громкость = плавная громкость от света * огибающая перезапуска.
  // 255 * 255 = 65025 помещается в uint16_t, после сдвига остаётся 0..254.
  const int16_t volume = (int16_t)(((uint16_t)master_now * retrig) >> 8);

  // |mixed| <= 127, volume <= 254: произведение не больше 32258, int16_t хватает.
  mixed = (int16_t)((mixed * volume) >> 8);
  followVolume(mixed);

  return MonoOutput::from8Bit((int8_t)mixed);
}

void loop() {
  audioHook();
}
