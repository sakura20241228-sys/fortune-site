# はじめてのせってい(小学生でも分かる版)

YouTube の長い動画を、**カット → 効果音(SE) → BGM** まで
パソコンに自動でやってもらうための準備です。

じゅんばんに、上から順にやっていけば必ずできます。
**とちゅうで分からなくなったら、Claude Code に「準備確認して」と言えば教えてくれます。**

---

## 🍰 これは何をしてくれるの?

きみが 60分 しゃべった動画があるとします。

| だれが | なにをする |
|---|---|
| 🤖 パソコン | だまっている所を全部さがして、チョキチョキ切る(→ 40分になる) |
| 🤖 パソコン | 「えーと」「あのー」も切る |
| 🤖 パソコン | 決めた場所に「ポン!」という効果音を入れる |
| 🤖 パソコン | BGM を流して、**きみがしゃべっている間だけ BGM を小さくする** |
| 😀 きみ | できあがった動画を YouTube に上げるだけ |

手で編集すると 3時間 かかるところが、**コマンド1つ**で終わります。

---

## 🧰 用意するもの

- パソコン(Windows か Mac)
- 編集したい動画ファイル(`.mp4` など)
- BGM の音楽ファイル(`.mp3` など)
- 効果音のファイル(`.mp3` や `.wav`)

音楽と効果音は、無料でもらえるサイトがあります(あとで説明します)。

---

## ステップ1️⃣ 「ffmpeg」を入れる

`ffmpeg`(エフエフエムペグ)は、**動画をさわる魔法の道具**です。
これが無いと何もはじまりません。1回だけ入れれば、ずっと使えます。

### 🍎 Mac の人

1. `アプリケーション` → `ユーティリティ` → **ターミナル** を開く
   (黒い画面が出てきます。こわくないです)
2. 下の呪文をコピーして貼り付けて、Enter キーを押す

```bash
brew install ffmpeg
```

> 「`brew` なんて知らない」と言われたら、先にこれを実行してください:
> ```bash
> /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
> ```
> 終わったら、もう一度 `brew install ffmpeg` をやります。

### 🪟 Windows の人

1. スタートボタン → `powershell` と打って **PowerShell** を開く
2. 下の呪文を貼り付けて Enter

```powershell
winget install Gyan.FFmpeg
```

3. **終わったら PowerShell を1回閉じて、開きなおしてください。**
   (これをしないと「見つかりません」と言われます)

### 🐧 Linux の人

```bash
sudo apt install ffmpeg
```

---

## ステップ2️⃣ Python があるか確かめる

ターミナル(黒い画面)に、こう打ってください:

```bash
python3 --version
```

`Python 3.11.5` のように**数字が出れば OK**です。
`3.9` より小さい数字だったり、何も出ないときは
https://www.python.org/downloads/ から新しいものを入れてください。

> Windows では `python3` ではなく `python` と打つ必要があるかもしれません。

---

## ステップ3️⃣ このフォルダに移動する

ターミナルで、この `video-editor` フォルダに移動します。

```bash
cd video-editor
```

> **かんたんなやり方**: ターミナルに `cd ` と打ってから(最後にスペース!)、
> `video-editor` フォルダをマウスでドラッグして黒い画面に落とすと、
> 場所が自動で入ります。そのまま Enter。

---

## ステップ4️⃣ じゅんび確認をする ⭐️ここ大事

```bash
python3 scripts/doctor.py
```

こんなふうに出れば準備OKです:

```
✅ Python 3.11.15
✅ ffmpeg  7.0.2
✅ ffprobe
✅ ffmpeg の必要な機能はそろっています
🎉 準備OK! さっそく編集できます。
```

**❌ が出たら、その下に「どうすれば直るか」が書いてあります。**
そのとおりにして、もう一度このコマンドを実行してください。

---

## ステップ5️⃣ BGM と効果音を入れる

もらってきた音のファイルを、この2つのフォルダに入れます:

```
video-editor/assets/bgm/   ← BGM(長い音楽)をここに
video-editor/assets/se/    ← 効果音(ポン!ピコン!)をここに
```

### 無料(むりょう)でもらえるサイト

| サイト | なにがある |
|---|---|
| [DOVA-SYNDROME](https://dova-s.jp/) | BGM・効果音 どちらも。YouTube OK |
| [魔王魂](https://maou.audio/) | BGM・効果音。使いやすい |
| [効果音ラボ](https://soundeffect-lab.info/) | 効果音がすごく多い |
| [YouTube オーディオ ライブラリ](https://studio.youtube.com/) | YouTube 公式。安心 |

> ⚠️ **やくそく**: 音楽には「使っていいルール」があります。
> ダウンロードするページに書いてある注意書きを必ず読んでね。
> 「クレジット表記が必要」と書いてあったら、動画の説明欄に書きます。

---

## 🎬 いよいよ編集!

動画を切って、BGM を付けるところまで、**これ1行**です:

```bash
python3 scripts/autoedit.py わたしの動画.mp4 --name test1 --bgm assets/bgm/しずかな曲.mp3
```

- `わたしの動画.mp4` … きみの動画ファイル(ドラッグして入れてOK)
- `--name test1` … おなまえ。なんでもいい
- `--bgm ...` … 使いたい BGM

しばらく待つと(長い動画だと 10〜30分くらい)、こうなります:

```
===== ぜんぶ完了! =====
  完成品: projects/test1/final.mp4
```

`projects/test1/final.mp4` が**完成品**です。これを YouTube に上げます 🎉

---

## 🔊 効果音も入れたいとき

`projects/test1/se_cues.json` というファイルを作って、こう書きます:

```json
{
  "cues": [
    { "at": "0:15",   "file": "pop.mp3",   "note": "あいさつのあと" },
    { "at": "2:30.5", "file": "chime.mp3", "note": "大事なところ" },
    { "at": "10:02",  "file": "whoosh.mp3" }
  ]
}
```

- `at` … 効果音を鳴らす時間(`分:秒`。`0:15` なら 15秒のところ)
- `file` … `assets/se/` に入れたファイルの名前
- `note` … メモ(書かなくてもいい)

そして、さっきのコマンドに `--se-cues` を足します:

```bash
python3 scripts/autoedit.py わたしの動画.mp4 --name test1 \
  --bgm assets/bgm/しずかな曲.mp3 \
  --se-cues projects/test1/se_cues.json
```

> ⚠️ **注意**: `at` の時間は「**カットしたあと**の動画」の時間で書きます。
> 先に `--cut-only` でカットだけして、できた `cut.mp4` を見ながら
> 「ここ!」という時間をメモするのがおすすめです。

---

## 🗣️ Claude Code に話しかけるだけでやる方法

コマンドを覚えるのが大変なら、Claude Code にこう言うだけでOKです:

```
/check                       ← 準備できてる?
/cut わたしの動画.mp4          ← カットして
/bgm しずかな曲.mp3            ← BGM 付けて
/finish わたしの動画.mp4       ← ぜんぶまとめてやって
```

ふつうの言葉でも通じます:

- 「`わたしの動画.mp4` をカットして、BGM は `calm.mp3` にして」
- 「もっとテンポよく切って」
- 「BGM が大きすぎるから小さくして」
- 「3分20秒のところに `pop.mp3` を入れて」

---

## 😵 うまくいかないとき

| こまったこと | なおしかた |
|---|---|
| `ffmpeg: command not found` | ステップ1をやり直す。Windows は**ターミナルを開き直す** |
| `python3: command not found` | Windows では `python` と打つ |
| **切りすぎ**て言葉のあたまが消える | `--silence-db -40` を足す(きびしくなくなる) |
| **ぜんぜん切れない** | `--silence-db -25` を足す(きびしくなる) |
| 切り替わりが**パカパカ**して落ち着かない | `--min-silence 1.0` を足す(長い無音だけ切る) |
| BGM が**大きすぎる** | `--bgm-gain -24` を足す(数字を小さくするほど静かに) |
| BGM が**小さすぎる** | `--bgm-gain -12` を足す |
| しゃべり中に BGM が下がらない | `config.json` の `bgm.duck.threshold` を `0.03` にする |
| 効果音の位置がズレている | **カット後**の動画の時間で `at` を書き直す |
| とちゅうで止まった | `python3 scripts/doctor.py` を実行してみる |

**どうしても分からなかったら、エラーの赤い字をそのまま Claude Code に貼り付けてください。**

---

## ⚙️ 細かく設定を変えたい人へ

```bash
cp config.example.json config.json
```

でコピーして、`config.json` の数字を書きかえます。
`config.example.json` の中に「この数字は何か」の説明が全部書いてあります。

よく変えるところ:

| 設定 | いみ | 目安 |
|---|---|---|
| `cut.silence_db` | どれくらい静かなら「無音」とするか | `-40`(ゆるい)〜 `-25`(きびしい) |
| `cut.min_silence` | 何秒だまったら切るか | `0.4`(テンポよく)〜 `1.0`(ゆったり) |
| `cut.pad_start` / `pad_end` | 前後に残す「間」 | `0.1`〜`0.3` |
| `bgm.gain_db` | BGM の音量 | `-24`(静か)〜 `-12`(はっきり) |
| `bgm.duck.ratio` | しゃべり中に BGM をどれだけ下げるか | `4`(やさしく)〜 `12`(しっかり) |
| `render.crf` | 画質 | `18`(高画質)〜 `23`(軽い) |

---

## 🎁 おまけ:「えーと」を自動で消す

しゃべった内容を文字にする機能を使うと、
「えーと」「あのー」まで自動で消せます。

1回だけインストール:

```bash
pip install faster-whisper
```

そのあと `--remove-fillers` を足すだけ:

```bash
python3 scripts/autoedit.py わたしの動画.mp4 --name test1 \
  --bgm assets/bgm/しずかな曲.mp3 --remove-fillers
```

> はじめて動かすときは、AI のデータをダウンロードするので数分かかります。
> 2回目からは速いです。

---

## 📁 できあがるファイル

```
projects/test1/
├── edit_plan.json   … どこを切るかのメモ(直せば切りかたを変えられる)
├── cut.mp4          … カットだけ終わった動画
├── se_cues.json     … 効果音の場所のメモ
└── final.mp4        … ★完成品!これを YouTube へ★
```

とちゅうのファイルが残るので、**やり直したいところだけやり直せます**。
「BGM だけ変えたい」なら、`cut.mp4` から作りなおせば速いです:

```bash
python3 scripts/mix_audio.py projects/test1/cut.mp4 \
  -o projects/test1/final2.mp4 --bgm assets/bgm/べつの曲.mp3
```
