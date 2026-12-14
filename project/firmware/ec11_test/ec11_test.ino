// Ambient Nature — 第二步：EC11 旋鈕測試
// 接線：+ → 3V3、GND → GND、CLK → IO45、DT → IO46、SW → BOOT 鍵（IO0）
// 轉動旋鈕：燈板上的光條會變長或變短，序列埠印出數值
// 按下旋鈕：光條換顏色
// 燒錄失敗的話：先拔掉 EC11 的線，燒完再接回去

#include <ESP32-HUB75-MatrixPanel-I2S-DMA.h>

// ── EC11 腳位 ──
#define ENC_A 45   // CLK
#define ENC_B 46   // DT
#define ENC_SW 0   // 與 BOOT 鍵並聯

// ── 燈板腳位（同 panel_test）──
#define PANEL_W 64
#define PANEL_H 32
MatrixPanel_I2S_DMA *panel = nullptr;

// ── 旋鈕解碼 ──
volatile int32_t rawCount = 0;     // 每個狀態變化 +1 / -1
volatile uint8_t lastState = 0;
const int8_t QDEC[16] = { 0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0 };
const int STEPS_PER_DETENT = 4;    // 轉一格跳 2 格或 4 格的話，改成 2

void IRAM_ATTR onEncoder() {
  uint8_t s = (digitalRead(ENC_A) << 1) | digitalRead(ENC_B);
  rawCount += QDEC[(lastState << 2) | s];
  lastState = s;
}

int32_t detents() {
  noInterrupts();
  int32_t r = rawCount;
  interrupts();
  return r / STEPS_PER_DETENT;
}

// ── 按鍵（去彈跳）──
bool lastBtn = false;
uint32_t btnChangedAt = 0;
int colorIdx = 0;
const uint8_t COLORS[][3] = { {111, 211, 255}, {255, 160, 60}, {120, 255, 140}, {255, 110, 200} };

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("Ambient Nature EC11 測試開始");

  pinMode(ENC_A, INPUT_PULLUP);
  pinMode(ENC_B, INPUT_PULLUP);
  pinMode(ENC_SW, INPUT_PULLUP);
  lastState = (digitalRead(ENC_A) << 1) | digitalRead(ENC_B);
  attachInterrupt(digitalPinToInterrupt(ENC_A), onEncoder, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_B), onEncoder, CHANGE);

  HUB75_I2S_CFG::i2s_pins pins = {4, 5, 6, 7, 15, 16, 18, 8, 3, 42, 9, 40, 2, 41};
  HUB75_I2S_CFG cfg(PANEL_W, PANEL_H, 1, pins);
  panel = new MatrixPanel_I2S_DMA(cfg);
  if (!panel->begin()) Serial.println("燈板初始化失敗（旋鈕仍可從序列埠測）");
  else { panel->setBrightness8(60); panel->clearScreen(); }
}

void loop() {
  static int32_t lastShown = INT32_MIN;
  static int lastColor = -1;

  // 按鍵：按下（變成 LOW）時換顏色
  bool pressed = digitalRead(ENC_SW) == LOW;
  if (pressed != lastBtn && millis() - btnChangedAt > 30) {
    btnChangedAt = millis();
    lastBtn = pressed;
    if (pressed) {
      colorIdx = (colorIdx + 1) % 4;
      Serial.println("按下");
    }
  }

  int32_t v = detents();
  if (v != lastShown || colorIdx != lastColor) {
    if (v != lastShown) Serial.printf("旋鈕：%ld\n", (long)v);
    lastShown = v;
    lastColor = colorIdx;
    if (panel) {
      int len = ((v % 64) + 64) % 64;           // 0–63，轉一圈回到開頭
      const uint8_t *c = COLORS[colorIdx];
      panel->clearScreen();
      for (int x = 0; x <= len; x++)
        for (int y = 13; y < 19; y++)
          panel->drawPixelRGB888(x, y, c[0], c[1], c[2]);
      panel->setTextColor(panel->color565(200, 200, 200));
      panel->setCursor(1, 1);
      panel->print(v);
    }
  }
  delay(2);
}
