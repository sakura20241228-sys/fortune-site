---
description: カット・効果音・BGMをまとめて実行して完成させる(例: /finish input.mp4)
allowed-tools: Bash(python3:*), Read, Write, Edit, Glob
---

動画を最後まで仕上げてください。対象: $ARGUMENTS

## 手順

1. **先に準備確認**をする:

```bash
cd video-editor && python3 scripts/doctor.py
```

   ❌ があったら、直し方を説明してここで止まる。

2. 足りない情報をユーザーに1回だけまとめて聞く(何度も聞かない):
   - 動画ファイル(引数に無ければ `Glob` で候補を出す)
   - 使う BGM(`assets/bgm/` の一覧から選んでもらう)
   - 効果音を入れるか(入れるなら時刻とファイル)
   - 「えーと」を消すか(`faster-whisper` が必要なことを伝える)

3. 実行する:

```bash
cd video-editor && python3 scripts/autoedit.py <動画> --name <名前> --bgm assets/bgm/<曲>.mp3
```

   状況に応じて足すオプション:
   - `--se-cues projects/<名前>/se_cues.json` … 効果音
   - `--remove-fillers` … 「えーと」も消す
   - `--auto-se` … キーワードから効果音を自動配置
   - `--remove 12:30-13:05` … 手動で消す区間

   **長編は時間がかかることを、実行前に必ず伝えてください**(目安: 実時間の 0.3〜1倍)。

4. 完成したら、日本語で次のように報告する:

   - ✅ 完成品の場所: `projects/<名前>/final.mp4`
   - 元の長さ → カット後の長さ(何分短くなったか)
   - 入れた BGM と効果音
   - 直したいときの方法:
     - カットが気に入らない → `edit_plan.json` を直して `render_cuts.py` から
     - BGM だけ変えたい → `cut.mp4` から `mix_audio.py` を実行(速い)

## 注意

- 元の動画は絶対に上書きしない
- 途中で失敗したら、エラーの原因を小学生にも分かる言葉で説明し、直し方を1つ提案する
- 成功していないのに「できました」と言わない
