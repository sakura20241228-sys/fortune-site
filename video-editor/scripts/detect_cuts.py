"""ステップ1: どこを切るかを決める(まだ動画は作らない)。

やっていること:
  1. ffmpeg に「静かなところ」を探してもらう
  2. 静かなところ以外(= しゃべっているところ)を「残す区間」にする
  3. 前後に少しだけ「間」を足して、自然な感じにする
  4. 短すぎる切れ端を捨てて、近すぎる区間はくっつける
  5. (字幕データがあれば)「えーと」などのつなぎ言葉も消す

結果は edit_plan.json という「設計図」に書き出します。
動画そのものはまだ作らないので、何度でもやり直せます。

使い方:
  python scripts/detect_cuts.py input.mp4 -o projects/myvideo/edit_plan.json
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from common import (
    FFMPEG,
    ToolError,
    die,
    fmt_time,
    has_audio,
    info,
    load_config,
    load_json,
    merge_intervals,
    parse_time,
    probe_duration,
    require_tools,
    run,
    save_json,
    step,
    subtract_intervals,
)

SILENCE_START_RE = re.compile(r"silence_start:\s*(-?[\d.]+)")
SILENCE_END_RE = re.compile(r"silence_end:\s*(-?[\d.]+)")


def detect_silences(source: Path, noise_db: float, min_silence: float, duration: float) -> list[list[float]]:
    """ffmpeg の silencedetect を使って「無音の区間」を全部拾う。"""
    proc = run([
        FFMPEG, "-hide_banner", "-nostats",
        "-i", str(source),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f", "null", "-",
    ])
    log = (proc.stderr or "")

    silences: list[list[float]] = []
    pending_start: float | None = None
    for line in log.splitlines():
        start_match = SILENCE_START_RE.search(line)
        if start_match:
            pending_start = max(0.0, float(start_match.group(1)))
            continue
        end_match = SILENCE_END_RE.search(line)
        if end_match and pending_start is not None:
            end = min(duration, float(end_match.group(1)))
            if end > pending_start:
                silences.append([pending_start, end])
            pending_start = None

    # 動画の最後まで無音が続いて終わった場合
    if pending_start is not None and duration > pending_start:
        silences.append([pending_start, duration])

    return merge_intervals(silences)


def invert(silences: list[list[float]], duration: float) -> list[list[float]]:
    """無音の区間を裏返して「しゃべっている区間」にする。"""
    keeps: list[list[float]] = []
    cursor = 0.0
    for start, end in silences:
        if start > cursor:
            keeps.append([cursor, start])
        cursor = max(cursor, end)
    if cursor < duration:
        keeps.append([cursor, duration])
    return keeps


def pad_and_clean(
    keeps: list[list[float]],
    duration: float,
    pad_start: float,
    pad_end: float,
    merge_gap: float,
    min_keep: float,
) -> list[list[float]]:
    """前後に「間」を足す → くっつける → 短すぎるものを捨てる。"""
    padded = [
        [max(0.0, start - pad_start), min(duration, end + pad_end)]
        for start, end in keeps
    ]
    merged = merge_intervals(padded, gap=merge_gap)
    return [iv for iv in merged if (iv[1] - iv[0]) >= min_keep]


def filler_intervals(transcript: dict, fillers: list[str]) -> list[list[float]]:
    """字幕データから「えーと」などの単語の時間を探す。

    単語ごとの時刻(words)がある場合だけ働きます。
    無い場合は空リストを返し、つなぎ言葉の削除はスキップされます。
    """
    words = transcript.get("words") or []
    if not words:
        return []

    normalized = [f.strip() for f in fillers if f.strip()]
    hits: list[list[float]] = []
    for word in words:
        text = str(word.get("word", word.get("text", ""))).strip()
        if not text:
            continue
        stripped = re.sub(r"[、。,.\s]", "", text)
        if not stripped:
            continue
        if any(stripped == f or stripped == f.rstrip("、") for f in normalized):
            try:
                start = float(word["start"])
                end = float(word["end"])
            except (KeyError, TypeError, ValueError):
                continue
            if end > start:
                hits.append([start, end])
    return merge_intervals(hits)


def manual_intervals(values: list[str]) -> list[list[float]]:
    """--remove 1:20-1:35 のような手動指定を区間に直す。"""
    result = []
    for raw in values:
        if "-" not in raw:
            raise ToolError(f"--remove の書き方が違います: {raw!r}(例: 1:20-1:35)")
        left, right = raw.rsplit("-", 1)
        start, end = parse_time(left), parse_time(right)
        if end <= start:
            raise ToolError(f"--remove の終わりが始まりより前です: {raw!r}")
        result.append([start, end])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="カットする場所を自動で見つけて設計図を作る")
    parser.add_argument("source", help="元の動画ファイル")
    parser.add_argument("-o", "--output", default="edit_plan.json", help="設計図の保存先")
    parser.add_argument("-c", "--config", help="config.json のパス")
    parser.add_argument("--transcript", help="字幕データ(transcript.json)。つなぎ言葉の削除に使う")
    parser.add_argument("--remove", action="append", default=[],
                        help="手動で消したい区間。例: --remove 1:20-1:35(何回でも指定可)")
    parser.add_argument("--silence-db", type=float, help="無音とみなす音量(dB)")
    parser.add_argument("--min-silence", type=float, help="この秒数より長い無音を切る")
    parser.add_argument("--keep-fillers", action="store_true", help="つなぎ言葉を消さない")
    args = parser.parse_args()

    require_tools()
    config = load_config(args.config)
    cut_config = config["cut"]

    if args.silence_db is not None:
        cut_config["silence_db"] = args.silence_db
    if args.min_silence is not None:
        cut_config["min_silence"] = args.min_silence

    source = Path(args.source)
    if not source.is_file():
        die(f"動画が見つかりません: {source}")
    if not has_audio(source):
        die(f"この動画には音声が入っていません: {source}")

    duration = probe_duration(source)
    step(f"元の動画: {source.name}({fmt_time(duration)})")

    step("無音のところを探しています…")
    silences = detect_silences(
        source,
        noise_db=cut_config["silence_db"],
        min_silence=cut_config["min_silence"],
        duration=duration,
    )
    info(f"無音の区間: {len(silences)} か所")

    keeps = invert(silences, duration)
    if not keeps:
        die("しゃべっているところが見つかりませんでした。--silence-db を -40 くらいに下げて試してください。")

    keeps = pad_and_clean(
        keeps,
        duration=duration,
        pad_start=cut_config["pad_start"],
        pad_end=cut_config["pad_end"],
        merge_gap=cut_config["merge_gap"],
        min_keep=cut_config["min_keep"],
    )

    removals: list[list[float]] = []
    if args.remove:
        manual = manual_intervals(args.remove)
        removals.extend(manual)
        info(f"手動で消す区間: {len(manual)} か所")

    remove_fillers = cut_config["remove_fillers"] and not args.keep_fillers
    if remove_fillers and args.transcript:
        transcript = load_json(args.transcript)
        fillers = filler_intervals(transcript, cut_config["fillers"])
        if fillers:
            removals.extend(fillers)
            info(f"つなぎ言葉(えーと 等): {len(fillers)} か所")
        else:
            info("つなぎ言葉は見つかりませんでした(単語ごとの時刻が無い字幕かもしれません)")

    if removals:
        keeps = subtract_intervals(keeps, removals)
        keeps = [iv for iv in keeps if (iv[1] - iv[0]) >= cut_config["min_keep"]]
        keeps = merge_intervals(keeps, gap=0.0)

    if not keeps:
        die("残る場面がゼロになりました。設定が厳しすぎます。")

    kept = sum(end - start for start, end in keeps)
    plan = {
        "source": str(source),
        "source_duration": round(duration, 3),
        "result_duration": round(kept, 3),
        "removed_duration": round(duration - kept, 3),
        "segment_count": len(keeps),
        "settings": cut_config,
        "segments": [
            {"start": round(start, 3), "end": round(end, 3),
             "start_hms": fmt_time(start), "end_hms": fmt_time(end)}
            for start, end in keeps
        ],
    }
    save_json(args.output, plan)

    step("できあがり(設計図)")
    info(f"残す場面    : {len(keeps)} 個")
    info(f"元の長さ    : {fmt_time(duration)}")
    info(f"カット後    : {fmt_time(kept)}")
    info(f"減った時間  : {fmt_time(duration - kept)}({(1 - kept / duration) * 100:.1f}% カット)")
    info(f"保存しました: {args.output}")


if __name__ == "__main__":
    try:
        main()
    except ToolError as exc:
        die(str(exc))
