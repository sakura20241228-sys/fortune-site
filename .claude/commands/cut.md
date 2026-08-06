---
description: 動画の無音部分を自動カットする(例: /cut input.mp4)
allowed-tools: Bash(python3:*), Read, Write, Edit, Glob
---

動画のカット編集をしてください。対象: $ARGUMENTS

## 手順

1. 引数から動画ファイルのパスを読み取る。書かれていない、または見つからない場合は
   `Glob` で `*.mp4` `*.mov` `*.mkv` を探し、候補を示して確認する。

2. まず**設計図だけ**を作る(この段階では動画は作らない。速いのでやり直しが効く):

```bash
cd video-editor && python3 scripts/detect_cuts.py <動画> -o projects/<名前>/edit_plan.json
```

3. 結果を日本語で報告する。とくに **元の長さ / カット後の長さ / 何%カットされたか** を伝える。

4. カット率を見て、ユーザーに調整を提案する:
   - **70%以上カット** → 切りすぎの可能性。`--silence-db -40` を勧める
   - **10%未満**       → ほとんど切れていない。`--silence-db -25` を勧める
   - **カット数が非常に多い**(1分あたり20個以上)→ パカパカする可能性。`--min-silence 1.0` を勧める

5. ユーザーが納得したら、実際に書き出す:

```bash
cd video-editor && python3 scripts/render_cuts.py projects/<名前>/edit_plan.json -o projects/<名前>/cut.mp4
```

長編は時間がかかることを先に伝えてください(目安: 実時間の 0.3〜1倍)。

## 注意

- 消したい区間の指定があれば `--remove 12:30-13:05` を足す(複数回指定可)
- 「えーと」も消したいと言われたら `scripts/transcribe.py` で文字起こしをしてから
  `--transcript` を渡す。ただし `faster-whisper` のインストールが必要なことを先に伝える
- 元の動画ファイルは絶対に上書きしない
