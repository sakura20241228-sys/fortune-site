---
description: 効果音(SE)を指定の時刻に入れる(例: /se 3分20秒にpop.mp3)
allowed-tools: Bash(python3:*), Read, Write, Edit, Glob
---

効果音を入れてください。ユーザーの指示: $ARGUMENTS

## 手順

1. `video-editor/assets/se/` にどんな効果音があるか `Glob` で確認する。
   空だったら、素材の入手先を案内して止まる:
   - 効果音ラボ https://soundeffect-lab.info/
   - 魔王魂 https://maou.audio/
   - DOVA-SYNDROME https://dova-s.jp/

2. ユーザーの言葉から「時刻」と「使う効果音」を読み取り、`se_cues.json` を作る/更新する:

```json
{
  "cues": [
    { "at": "3:20", "file": "pop.mp3", "note": "ユーザー指定" }
  ]
}
```

   - `at` は 秒 / `分:秒` / `時:分:秒` のどれでもよい
   - 音量を個別に変えたいときだけ `gain_db` を足す(例: `-14` で小さめ)

3. **重要な確認**: `at` は必ず「**カット後**の動画」の時刻です。
   まだカットしていない場合は、先に `/cut` をするよう伝えてください。
   カット前の時刻で書くと、効果音の位置が大きくズレます。

4. ミックスして書き出す:

```bash
cd video-editor && python3 scripts/mix_audio.py projects/<名前>/cut.mp4 \
  -o projects/<名前>/final.mp4 --se-cues projects/<名前>/se_cues.json
```

   BGM も一緒に入れるなら `--bgm assets/bgm/<曲>.mp3` を足す。

5. 入れた効果音の一覧(時刻とファイル名)を日本語の表で報告する。

## 注意

- 既存の `se_cues.json` がある場合は、**上書きせず追記**する
- 効果音が大きすぎると言われたら `--se-gain -14` のように下げる
- キーワードから自動で入れたいと言われたら、`config.json` の `se.keywords` を設定し、
  `scripts/transcribe.py` → `scripts/plan_se.py` の順に実行する
