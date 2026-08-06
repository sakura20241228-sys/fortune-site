---
description: BGMを付ける(しゃべり中は自動で音量を下げる)
allowed-tools: Bash(python3:*), Read, Write, Edit, Glob
---

BGM を付けてください。ユーザーの指示: $ARGUMENTS

## 手順

1. `video-editor/assets/bgm/` の中身を `Glob` で確認する。
   空だったら、素材の入手先を案内して止まる:
   - DOVA-SYNDROME https://dova-s.jp/
   - 魔王魂 https://maou.audio/
   - YouTube オーディオ ライブラリ https://studio.youtube.com/
   あわせて「利用規約とクレジット表記の確認が必要」と一言添える。

2. カット済みの `cut.mp4` があるか確認する。無ければ先に `/cut` を勧める。

3. BGM を乗せる:

```bash
cd video-editor && python3 scripts/mix_audio.py projects/<名前>/cut.mp4 \
  -o projects/<名前>/final.mp4 --bgm assets/bgm/<曲>.mp3
```

   BGM は動画の長さぶん自動でループし、フェードイン/アウトが付きます。
   しゃべっている間は自動で BGM が下がります(ダッキング)。

4. 完成したら、次のことを日本語で伝える:
   - 保存先のパス
   - 今の BGM 音量(既定は `-18 dB`)
   - 「大きい / 小さい」と感じたら `--bgm-gain` で変えられること

## 音量の目安

| 感想 | 対応 |
|---|---|
| BGM がうるさい | `--bgm-gain -24` |
| BGM が聞こえない | `--bgm-gain -12` |
| しゃべり中に下がりすぎ | `config.json` の `bgm.duck.ratio` を `4` に |
| しゃべり中に下がらない | `config.json` の `bgm.duck.threshold` を `0.03` に |
| ダッキング自体が不要 | `--no-duck` |

## 注意

- `cut.mp4` は消さずに残す。BGM を差し替えるときは `cut.mp4` から作り直すのが速い
- 出力ファイル名を変えれば、複数の BGM 案を並べて聴き比べられる
