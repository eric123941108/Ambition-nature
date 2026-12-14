# Ambient Nature

把生態與天氣的現象，轉成聽得到的環境音樂的 LED 燈板樂器。

- **手機控制頁：** https://eric123941108.github.io/Ambition-nature/ （根目錄 `index.html`）
- **觀眾拋擲頁：** https://eric123941108.github.io/Ambition-nature/throw.html#房間碼 （只能拋擲，現場多人用）
- **專案介紹頁：** https://eric123941108.github.io/Ambition-nature/project/
- **瀏覽器試玩原型：** https://eric123941108.github.io/Ambition-nature/project/prototype/

![爆炸圖](project/media/exploded.png)

## 結構

```
index.html                     手機控制頁（完整）
throw.html                     觀眾拋擲頁（只能拋擲）
REQUIREMENTS-audience-mode.md  十人同時拋擲的聲音／畫面上限需求
project/index.html             專案介紹頁
project/prototype/             八個世界的網頁原型
project/media/                 影片、截圖、爆炸圖
project/hardware/enclosure-stl/  3D 列印檔（外殼、背蓋、旋鈕、固定塊）
project/firmware/              燈板與 EC11 測試程式（ESP32-S3）
```
