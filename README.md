# Astra × Blender：用程式碼蓋一座台北 101，再放一場跨年煙火

由 **GPT-6.3 Astra**（Codex CLI）在背景操作 **Blender**，從空資料夾開始，用 Python 把台北 101、信義區和整場煙火做出來。沒有手動拉模型，也沒有使用現成的模型、貼圖或實拍畫面。

最後的成品是一支 19 秒、1080p 的一鏡到底短片：開頭像從遠方樓頂拍的轉播畫面，煙火停住後，鏡頭拉近、繞過塔身，最後鑽進其中一根光條的亮頭。

*GPT-6.3 Astra, an AI coding agent, drove headless Blender to build Taipei 101, the Xinyi district and a New Year fireworks show entirely from Python code, with no hand modelling, downloaded models or footage. The result is a 19-second single-take 1080p film.*

[![台北 101 煙火](docs/opening.jpg)](../../releases/latest)

**[下載兩支 1080p 有聲影片與 Blender 檔](../../releases/latest)**

## Blender 模型

| 素模 | 日景 | 塔冠 |
|---|---|---|
| ![](docs/tower_clay_corner.jpg) | ![](docs/tower_day_corner.jpg) | ![](docs/tower_day_crown.jpg) |

| 古錢素模 | 古錢與玻璃帷幕 | 如意與挑簷 |
|---|---|---|
| ![](docs/tower_clay_close.jpg) | ![](docs/tower_day_close.jpg) | ![](docs/tower_day_balcony.jpg) |

- 塔身約 37.5 萬個多邊形面，含街區的整個場景約 168 萬個面、1,229 個物件。
- 玻璃後面有隔間、燈具和窗簾，如意、百葉、欄杆都是真的幾何，不是貼圖。
- 1 單位等於 1 公尺，樓層高度參考公開的工程文獻。

`taipei101.blend` 可以直接用 Blender 5.2 打開，裡面有三個時刻的場景。展開 `101 · Tower` 能分別檢查基座、古錢、八節塔身和塔冠。這個檔案是靜態圖階段的場景，影片的鏡頭和新煙火編排由程式產生，不在檔案裡。

## Astra 怎麼做的

| 階段 | 內容 |
|---|---|
| 第一輪，3 小時 | 從空資料夾開始，建塔、建街區、寫煙火與煙霧，完成靜態圖和 `.blend` |
| 第二輪，3 小時 | 設計一鏡到底的鏡頭、亮頭近拍、可中斷續算的影片流程，完成 720p 全片 |
| 後續調整 | 依作者回饋，由 Claude Code 修改節奏、煙火編排、亮頭樣式，並加上聲音 |

Astra 會自己寫程式、在背景啟動 Blender 算圖、看結果再修改。構想、方向和取捨由作者決定。

| 第一輪的全景 | 第一輪的近景 |
|---|---|
| ![](docs/wide_shot3.jpg) | ![](docs/hero_shot2.jpg) |

## 成品

| 暫停的瞬間 | 繞過塔角 | 光條的亮頭 |
|---|---|---|
| ![](docs/freeze.jpg) | ![](docs/orbit.jpg) | ![](docs/star.jpg) |

### 影片結構

| 秒數 | 內容 |
|---|---|
| 0–2.3 | 琥珀色長條配藍色光點 |
| 2.3–5 | 粉紅扇形配綠色小花，一層層往上爬 |
| 5–7 | 金色長條配青檸色小花，最後白金齊發 |
| 7–8.5 | 畫面和聲音完全停住 |
| 8.5–14 | 拉近、繞塔，煙火懸在空中 |
| 14–17.5 | 靠近一根光條的亮頭，慢慢恢復時間 |
| 17.5–19 | 亮頭掠過鏡頭，煙火繼續 |

## 只改參數

同一個場景、同一個鏡頭、同一瞬間，只改程式的參數再重新算圖。這支 18.9 秒的短片 `taipei101_breakdown_1080p.mp4` 把過程排在一起：先換煙火，再一層層拆到線框，最後裝回去。

| 改煙火 | 逐層拆開 |
|---|---|
| ![](docs/variants.jpg) | ![](docs/layers.jpg) |

參數在 [`src/variant.py`](src/variant.py)，用環境變數 `TAIPEI101_VARIANT` 傳入 JSON。不設定時就是原片。

| 參數 | 預設 | 作用 |
|---|---|---|
| `tint` | `null` | 長條煙火的顏色（linear RGB），雲和煙的顏色會跟著變 |
| `kind` | `"bar"` | 改成 `"sphere"` 時，長條換成圓球煙火 |
| `dense` | `1` | 長條的密度，影片用 `3` |
| `sections` | `8` | 塔身節數，每節 8 層樓，煙火和燈光會跟著增加 |
| `trails`、`smoke`、`fireworks` | `true` | 關掉光條、煙霧，或整場煙火 |
| `look` | `"film"` | `"clay"` 是素模，`"wire"` 是線框 |

例如把暫停的那一格改成紫色，結果在 `.work/film/violet/0204.png`：

```powershell
$env:TAIPEI101_VARIANT = '{"tint":[0.42,0.10,1.0]}'
python -B src/film.py study --tag violet -w 1920 -s 42 --pick 204
Remove-Item Env:TAIPEI101_VARIANT
```

重做整支短片（開頭沿用原片畫格，所以要先算完原片）：

```powershell
python -B breakdown/make_video.py    # 1080p，約 30 分鐘
python -B breakdown/make_sound.py
ffmpeg -i out/breakdown_1920.mp4 -i out/breakdown.wav -c:v copy -c:a aac -b:a 256k out/taipei101_breakdown_1080p.mp4
```

字幕、轉場的白線和淡出是後製疊加，其餘畫面都是算圖結果。拆開與裝回的順序是為了展示而編排的，不是實際的建模順序。參數層和這支短片由 Claude Code 製作。

## 製作方式

| 部分 | 做法 | 程式 |
|---|---|---|
| 塔身、玻璃、塔冠 | Blender 程式化建模，Cycles 算圖 | `src/tower*.py` |
| 信義區街廓與天際線 | Blender 程式化建模 | `src/city*.py`、`src/film_district.py`、`src/film_grid.py`、`src/film_skyline.py` |
| 煙火編排與光條 | 同一份事件表驅動畫面、燈光、倒影與聲音 | `src/film_sparks.py` |
| 煙霧 | OpenCL 體積算圖 | `src/smoke.py`、`src/volume_shader.py`、`src/wakes.py` |
| 亮頭近拍 | OpenCL 光線步進 | `src/pellet.py`、`src/pellet_shader.py` |
| 鏡頭路徑與時間控制 | 影片時間與煙火時間分開計算 | `src/film_flight.py` |
| 景深、光暈、顆粒 | NumPy / OpenCV | `src/film_lens.py`、`src/film_optics.py` |
| 聲音 | 交響樂錄音、現場錄音與合成音效 | `sound/make_sound.py` |

## 重新算圖

測試環境是 Windows 11、Blender 5.2.2 LTS、Python 3.12 和 Radeon RX 9070 XT，另需 PATH 中有 FFmpeg（含 libx264）。

```powershell
pip install -r requirements.txt
python -B src/build.py preview     # 720p 預覽，約 33 分鐘
python -B src/build.py film        # 1080p 正式版，約 1 小時
python -B sound/make_sound.py      # out/film/sound.wav
ffmpeg -i out/film/taipei101_film.mp4 -i out/film/sound.wav -c:v copy -c:a aac -b:a 256k out/film/taipei101_film_sound.mp4
```

- 算圖可以中斷，重跑同一行指令會接著算。修改任何 `src/*.py` 會讓已算好的畫格失效。
- Blender 不在預設安裝路徑時，用環境變數 `BLENDER_EXE` 指定。
- 算圖裝置寫死為 AMD 顯示卡（Cycles HIP 與 AMD OpenCL）。其他顯示卡要修改 `src/scene.py` 的 `enable_gpu` 和 `src/compute.py` 的 `CL`，目前沒有測試過。
- 想快速看幾格：`python -B src/film.py study --tag test -w 960 -s 16 --pick 0,60,168,280,380`，結果在 `.work/film/test/`。

常改的地方：開場與暫停秒數是 `src/film_flight.py` 的 `OPENING`、`PAUSE`，煙火編排是 `src/film_sparks.py` 的 `WAVES`、`CROWNS`，亮頭樣式是 `src/pellet.py` 的 `LOOK`。

## 說明與限制

- 這是個人創作，和台北 101 及煙火主辦單位無關。煙火編排是自訂的，不是任何一年的實際演出。
- 樓層高度參考公開的工程文獻，寬度與裝飾細節由照片估計，不是精確的測量模型。
- 煙霧是體積近似，不是完整的流體模擬。

## 授權

程式碼採 [MIT](LICENSE)。`reference/audio/` 的錄音是 CC0 或公有領域，來源列在 [sound/CREDITS.md](sound/CREDITS.md)。
