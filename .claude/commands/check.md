---
description: 動画編集の準備ができているか確認する(ffmpeg など)
allowed-tools: Bash(python3 video-editor/scripts/doctor.py), Bash(python3:*), Read
---

`video-editor/scripts/doctor.py` を実行して、動画編集の準備状況を確認してください。

```bash
cd video-editor && python3 scripts/doctor.py
```

結果を見て、次のように日本語で分かりやすく報告してください:

- ✅ が全部そろっていたら「準備OKです」と伝え、次に打つコマンドの例を1つ示す
- ❌ があったら、**何が足りないか** と **どうすれば直るか** を小学生にも分かる言葉で説明する
  (OS が分からなければ Mac / Windows の両方の直し方を書く)
- ⚠️ は「無くても動くけれど、あると便利」という位置づけで説明する

専門用語を使うときは、かならず短い言い換えを添えてください。
