# YouTube 長編 自動編集ツール

長い動画の **カット / 効果音(SE) / BGM** を、コマンド1つで最後まで仕上げます。
ffmpeg だけで動くので、有料ソフトは要りません。

> 🔰 **はじめての人は [SETUP.md](SETUP.md) を読んでください。**
> 小学生向けに、1つずつ手順を書いてあります。

---

## できること

| 機能 | 中身 |
|---|---|
| 🔪 無音カット | 静かな部分を検出し、前後に自然な「間」を残して詰める |
| 🗑 つなぎ言葉カット | 「えーと」「あのー」を単語単位で削除(文字起こし使用時) |
| ✂️ 手動カット | `--remove 12:30-13:05` のように区間指定で削除 |
| 🔔 効果音 | JSON に書いた時刻へサンプル単位で配置。個別音量も指定可 |
| 🎵 BGM | 動画の長さぶん自動ループ + フェードイン/アウト |
| 🎚 ダッキング | しゃべっている間だけ BGM を自動で下げる(実測 約 −13 dB) |
| 🛡 音割れ防止 | 最終段にリミッターを通す |
| 📦 長編対応 | カットを 120 個ずつに分割処理し、無劣化で結合 |

---

## 使い方

### いちばん簡単(全部おまかせ)

```bash
python3 scripts/autoedit.py input.mp4 --name myvideo --bgm assets/bgm/calm.mp3
```

### 段階ごとに実行する

```bash
# 1. どこを切るか決める(まだ動画は作らない・何度でもやり直せる)
python3 scripts/detect_cuts.py input.mp4 -o projects/myvideo/edit_plan.json

# 2. 設計図どおりにカット
python3 scripts/render_cuts.py projects/myvideo/edit_plan.json -o projects/myvideo/cut.mp4

# 3. BGM と効果音を乗せる(映像は無劣化コピーなので速い)
python3 scripts/mix_audio.py projects/myvideo/cut.mp4 -o projects/myvideo/final.mp4 \
  --bgm assets/bgm/calm.mp3 --se-cues projects/myvideo/se_cues.json
```

`edit_plan.json` は人が読める JSON なので、**気に入らないカットだけ手で直せます**。

---

## スクリプト一覧

| ファイル | 役割 |
|---|---|
| `scripts/doctor.py` | 準備確認。困ったらまずこれ |
| `scripts/autoedit.py` | 全工程をまとめて実行 |
| `scripts/detect_cuts.py` | カット位置の検出 → `edit_plan.json` |
| `scripts/render_cuts.py` | 設計図どおりにカット → `cut.mp4` |
| `scripts/mix_audio.py` | BGM + SE のミックス → `final.mp4` |
| `scripts/transcribe.py` | 文字起こし(任意・faster-whisper) |
| `scripts/plan_se.py` | キーワードから SE を自動配置(任意) |
| `scripts/common.py` | 共通処理 |

---

## 効果音の指示書(`se_cues.json`)

```json
{
  "cues": [
    { "at": "0:15",   "file": "pop.mp3",    "note": "あいさつのあと" },
    { "at": "2:30.5", "file": "chime.mp3",  "gain_db": -14 },
    { "at": 602,      "file": "whoosh.mp3" }
  ]
}
```

- `at` … 秒(`602`)/ `分:秒`(`2:30.5`)/ `時:分:秒`(`1:02:30`)のどれでもOK
- `file` … `assets/se/` からの相対名、または絶対パス
- `gain_db` … 省略すると `config.json` の `se.gain_db` を使用
- 動画の長さを超える指定は警告を出して自動的にスキップ

> ⚠️ `at` は**カット後**の動画の時刻で書きます。先に `--cut-only` でカットし、
> できた `cut.mp4` を見ながら時刻をメモするのが確実です。

---

## よく使うオプション

| やりたいこと | オプション |
|---|---|
| 切りすぎるのを直す | `--silence-db -40` |
| もっと切りたい | `--silence-db -25` |
| 短い無音は切らない | `--min-silence 1.0` |
| 特定の区間を消す | `--remove 12:30-13:05` |
| BGM の音量 | `--bgm-gain -24` |
| 効果音の音量 | `--se-gain -6` |
| ダッキングを止める | `--no-duck` |
| カットだけして終わる | `--cut-only` |
| 「えーと」も消す | `--remove-fillers` |
| キーワードで SE 自動配置 | `--auto-se` |

---

## 設定ファイル

```bash
cp config.example.json config.json
```

書いた項目だけが初期設定を上書きします。全項目の説明は `config.example.json` の中にあります。

---

## 必要なもの

- **ffmpeg 6.0 以上**(`silencedetect` / `sidechaincompress` / `alimiter` を使用)
- **Python 3.9 以上**(標準ライブラリのみ)
- 文字起こし機能を使う場合のみ `pip install faster-whisper`

---

## 動作確認済みの内容

このツールは以下を実測で確認しています:

- 無音検出 → 30秒のテスト動画から 5 ブロックを正しく抽出
- チャンク分割レンダリング(120個ずつ)と単発レンダリングの結果が一致
- BGM が自分の長さ(10秒)を超えても正しくループし、動画長でちゃんと止まる
- ダッキングがしゃべり中に BGM を約 13.6 dB 下げ、無音部では元の音量に戻る
- 動画長を超える SE 指定のスキップ、パス解決、各種エラーメッセージ
