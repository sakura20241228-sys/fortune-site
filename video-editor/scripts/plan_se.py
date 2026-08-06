"""おまけ: 字幕データから、効果音を置く場所を自動で決める。

config.json の se.keywords に
  { "すごい": "pop.mp3", "ポイント": "chime.mp3" }
のように書いておくと、その言葉をしゃべった時刻に効果音を置いた
se_cues.json を作ります。

※ 必ず「カット後の動画」の字幕データを使ってください。
   カット前の時刻でやると、効果音の位置がズレます。

使い方:
  python scripts/transcribe.py cut.mp4 -o transcript.json
  python scripts/plan_se.py transcript.json -o se_cues.json
"""

from __future__ import annotations

import argparse
from pathlib import Path

from common import (
    ToolError,
    die,
    fmt_time,
    info,
    load_config,
    load_json,
    save_json,
    step,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="字幕データから効果音の指示書を作る")
    parser.add_argument("transcript", help="transcript.json(カット後の動画のもの)")
    parser.add_argument("-o", "--output", default="se_cues.json", help="保存先")
    parser.add_argument("-c", "--config", help="config.json のパス")
    parser.add_argument("--merge", help="既存の se_cues.json に追記する")
    parser.add_argument("--min-gap", type=float, default=3.0,
                        help="同じ効果音を続けて置かない間隔(秒)")
    args = parser.parse_args()

    config = load_config(args.config)
    keywords = config["se"].get("keywords") or {}
    if not keywords:
        die(
            "config.json の se.keywords が空です。\n"
            '  例:  "keywords": { "すごい": "pop.mp3", "ポイント": "chime.mp3" }'
        )

    transcript = load_json(args.transcript)
    segments = transcript.get("segments") or []
    words = transcript.get("words") or []
    if not segments and not words:
        die("字幕データが空です。")

    step(f"キーワード {len(keywords)} 個を探しています…")

    cues: list[dict] = []
    last_used: dict[str, float] = {}

    # 単語ごとの時刻があればそちらを優先(位置が正確)
    haystack = (
        [{"start": w["start"], "text": str(w.get("word", ""))} for w in words]
        if words else
        [{"start": s["start"], "text": str(s.get("text", ""))} for s in segments]
    )

    for entry in haystack:
        text = entry["text"]
        for keyword, se_file in keywords.items():
            if keyword not in text:
                continue
            at = float(entry["start"])
            previous = last_used.get(keyword)
            if previous is not None and at - previous < args.min_gap:
                continue
            last_used[keyword] = at
            cues.append({
                "at": round(at, 3),
                "at_hms": fmt_time(at),
                "file": se_file,
                "note": f"キーワード: {keyword}",
            })

    if args.merge and Path(args.merge).is_file():
        existing = load_json(args.merge)
        existing_cues = existing["cues"] if isinstance(existing, dict) else existing
        cues.extend(existing_cues)
        info(f"既存の指示書に追記しました: {len(existing_cues)} 個")

    cues.sort(key=lambda cue: cue["at"])
    save_json(args.output, {"cues": cues})

    step("できあがり(効果音の指示書)")
    info(f"効果音: {len(cues)} 個")
    for cue in cues[:10]:
        info(f"  {cue['at_hms']}  {cue['file']}  {cue['note']}")
    if len(cues) > 10:
        info(f"  … ほか {len(cues) - 10} 個")
    info(f"保存しました: {args.output}")
    info("※ 中身を見て、いらないものは消してから使うときれいに仕上がります。")


if __name__ == "__main__":
    try:
        main()
    except ToolError as exc:
        die(str(exc))
