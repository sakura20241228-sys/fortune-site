"""おまけ: しゃべった内容を文字にする(字幕データを作る)。

これは「無くても動く」機能です。あると次の2つができます:
  - 「えーと」などのつなぎ言葉を自動で消す(detect_cuts.py --transcript)
  - しゃべった言葉に合わせて効果音を自動で置く(plan_se.py)

初回だけインストールが必要:
  pip install faster-whisper

使い方:
  python scripts/transcribe.py cut.mp4 -o projects/myvideo/transcript.json
"""

from __future__ import annotations

import argparse
from pathlib import Path

from common import ToolError, die, info, load_config, require_tools, save_json, step


def main() -> None:
    parser = argparse.ArgumentParser(description="しゃべった内容を文字にする")
    parser.add_argument("media", help="動画または音声ファイル")
    parser.add_argument("-o", "--output", default="transcript.json", help="保存先")
    parser.add_argument("-c", "--config", help="config.json のパス")
    parser.add_argument("--model", help="モデルの大きさ: tiny / base / small / medium / large-v3")
    parser.add_argument("--language", help="言語(日本語は ja)")
    args = parser.parse_args()

    require_tools()
    config = load_config(args.config)["transcribe"]
    model_size = args.model or config["model"]
    language = args.language or config["language"]

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        die(
            "faster-whisper が入っていません。\n"
            "  → 次のコマンドを1回だけ実行してください:\n"
            "     pip install faster-whisper"
        )

    media = Path(args.media)
    if not media.is_file():
        die(f"ファイルが見つかりません: {media}")

    step(f"文字起こし中…(モデル: {model_size} / 言語: {language})")
    info("初回はモデルのダウンロードで数分かかります。")

    model = WhisperModel(model_size, device="auto", compute_type="int8")
    segments_iter, _ = model.transcribe(
        str(media),
        language=language,
        word_timestamps=True,
        vad_filter=True,
    )

    segments = []
    words = []
    for segment in segments_iter:
        segments.append({
            "start": round(segment.start, 3),
            "end": round(segment.end, 3),
            "text": segment.text.strip(),
        })
        for word in (segment.words or []):
            words.append({
                "start": round(word.start, 3),
                "end": round(word.end, 3),
                "word": word.word.strip(),
            })

    save_json(args.output, {
        "source": str(media),
        "language": language,
        "model": model_size,
        "segments": segments,
        "words": words,
    })

    step("できあがり(字幕データ)")
    info(f"文の数    : {len(segments)}")
    info(f"単語の数  : {len(words)}")
    info(f"保存しました: {args.output}")


if __name__ == "__main__":
    try:
        main()
    except ToolError as exc:
        die(str(exc))
