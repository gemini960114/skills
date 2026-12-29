---
name: gemini-tts
description: 用 Gemini 3.8 Flash TTS 把文字轉成語音（wav/mp3），聲音可選、預設 Kira，可列出能用的聲音，並可把配音加到現有影片上。當使用者提到 Gemini 配音、Gemini TTS、列出聲音、有哪些聲音、換聲音、Kira、「把這段唸出來」、「幫影片加解說」且不需要重做畫面時使用。要做含動畫場景的完整解說影片改用 explainer-video；台語改用 taigi-tts。
---

# Gemini 3.8 Flash TTS

| 項目 | 值 |
|---|---|
| 語音模型 | `gemini-3.8-flash-tts` |
| 聲音 | 可任選；沒指定時用 Kira（`en-us-kira`：女聲、中音、沉穩自信） |
| 套件 | `google-genai>=2.0,<3` |
| API key | 只從環境變數 `GEMINI_API_KEY` 讀 |

## 產生語音

需要 `uv`、`python3` 和 `ffmpeg`（輸出 mp3、合成影片用）。`SKILL` 是本檔案所在的目錄，請依安裝位置改：Claude Code 專案安裝是 `.claude/skills/gemini-tts`，Antigravity 是 `.agents/skills/gemini-tts`，全域安裝則在家目錄下。`KEYFILE` 是只放 API key 的檔案。

```bash
SKILL=.claude/skills/gemini-tts
KEYFILE=/path/to/apikey
# 家目錄空間不足時：export UV_CACHE_DIR=/其他磁碟/uv-cache
GEMINI_API_KEY="$(tr -d '\r\n ' < "$KEYFILE")" \
  uv run --no-project --with 'google-genai>=2.0,<3' python "$SKILL/scripts/tts.py" \
  narration.mp3 -f script.txt
```

- 短句可用 `--text "..."` 代替 `-f`。
- 中文語氣可加：`--style "沉穩自信的主持人口吻，親切、不誇張"`。
- 換聲音：`--voice ID`，例如 `--voice kore`。打錯會回 400 錯誤。
- 使用者沒指定聲音就用預設，不必先問。

## 列出聲音

使用者要求列出或挑選聲音時，執行下面的指令，**把結果整理成表格寫在回覆裡**（使用者不一定看得到指令輸出）。清單是即時向 API 查的，不要憑記憶列。

```bash
GEMINI_API_KEY="$(tr -d '\r\n ' < "$KEYFILE")" python3 "$SKILL/scripts/list_voices.py"
```

- 不加條件：總數、各語言數量、預設聲音和 30 個經典聲音。
- 篩選：`--lang en-US`（可只給前綴，如 `zh`）、`--gender female|male|neutral`、`--pitch low|medium|high`、`--search 關鍵字`（比對英文描述），`--limit 0` 全部列出。
- 總數上千，不要整份貼給使用者；先依語言、性別、音高篩選。
- 顯示名稱有重複，合成時一律用 `id` 欄位。
- 要試聽：用同一句話、各聲音各產生一個檔案（會用掉每日 TTS 次數，一次 3–4 個）。

## 加到影片上

先用 `ffprobe` 比對影片和配音長度。配音比影片長時，超出的部分會被切掉。

取代原本的聲音（影片沒有聲音也用這個）：

```bash
ffmpeg -i in.mp4 -i narration.mp3 -filter_complex "[1:a]apad[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest out_v1.mp4
```

保留原聲並壓低（原片必須有音軌）：

```bash
ffmpeg -i in.mp4 -i narration.mp3 \
  -filter_complex "[0:a]volume=0.2[bg];[1:a]apad[n];[bg][n]amix=inputs=2:duration=first:normalize=0[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k out_v1.mp4
```

解說要在特定秒數開始時，在 `[1:a]` 後接 `adelay=5000:all=1,`（5000 = 第 5 秒），再接 `apad`。

## 注意

- 語氣指示放 `speech_metadata.style`，寫在稿子裡會被唸出來。TTS 模型不接受 `system_instruction`。
- 整篇稿子一次產生，音色和語速才一致；分段各自產生容易忽快忽慢。
- 英文縮寫和易念錯的字，在稿子裡直接寫成念法（例如 `G P U`）。
- 產生後要聽一次：人名、數字、多音字可能念錯，也可能整段重複。
- TTS 有每日次數上限。遇到 per-day 429 就停止，不要重試。
- API key 不可印出、寫進檔案或 commit。
- 輸出一律用新檔名，不覆蓋原片。
