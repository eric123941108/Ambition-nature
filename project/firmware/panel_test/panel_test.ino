// Ambient Nature — 第一步：燈板測試
// 板子：Waveshare ESP32-S3-RGB-Matrix + 64x32 HUB75
// 函式庫：ESP32 HUB75 LED MATRIX PANEL DMA Display（mrfaptastic，在程式庫管理員搜尋 "HUB75"）
// 依序顯示：紅 → 綠 → 藍 → 白 → 漸層 → 文字 → 跑動的點，重複循環

#include <ESP32-HUB75-MatrixPanel-I2S-DMA.h>

#define PANEL_W 64
#define PANEL_H 32

// 腳位（依 Waveshare 電路圖）
#define R1 4
#define G1 5
#define B1 6
#define R2 7
#define G2 15
#define B2 16
#define PA 18
#define PB 8
#define PC 3
#define PD 42
#define PE 9
#define LAT 40
#define OE 2
#define CLK 41

MatrixPanel_I2S_DMA *panel = nullptr;

void fill(uint8_t r, uint8_t g, uint8_t b, const char *name) {
  Serial.printf("顏色：%s\n", name);
  panel->fillScreenRGB888(r, g, b);
  delay(1000);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("Ambient Nature 燈板測試開始");

  HUB75_I2S_CFG::i2s_pins pins = {R1, G1, B1, R2, G2, B2, PA, PB, PC, PD, PE, LAT, OE, CLK};
  HUB75_I2S_CFG cfg(PANEL_W, PANEL_H, 1, pins);
  cfg.clkphase = false;  // 若畫面錯位或閃爍，改成 true 試試

  panel = new MatrixPanel_I2S_DMA(cfg);
  if (!panel->begin()) {
    Serial.println("燈板初始化失敗");
    while (true) delay(1000);
  }
  panel->setBrightness8(60);  // 先用低亮度（0–255），確認沒問題再調高
  panel->clearScreen();
}

void loop() {
  fill(255, 0, 0, "紅");
  fill(0, 255, 0, "綠");
  fill(0, 0, 255, "藍");
  fill(255, 255, 255, "白");

  // 漸層：檢查每一行、每一列都有亮
  Serial.println("漸層");
  for (int y = 0; y < PANEL_H; y++)
    for (int x = 0; x < PANEL_W; x++)
      panel->drawPixelRGB888(x, y, x * 4, y * 8, 255 - x * 4);
  delay(2000);

  // 文字：檢查方向對不對
  Serial.println("文字");
  panel->clearScreen();
  panel->setTextColor(panel->color565(111, 211, 255));
  panel->setCursor(2, 4);
  panel->print("AMBIENT");
  panel->setCursor(2, 16);
  panel->print("NATURE");
  delay(2000);

  // 跑動的點：從左上走到右下，檢查座標順序
  Serial.println("跑點");
  panel->clearScreen();
  for (int y = 0; y < PANEL_H; y += 4) {
    for (int x = 0; x < PANEL_W; x++) {
      panel->drawPixelRGB888(x, y, 255, 180, 60);
      delay(4);
    }
  }
  delay(500);
}
