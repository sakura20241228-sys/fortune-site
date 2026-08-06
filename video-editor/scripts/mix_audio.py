"""ステップ3: BGM と 効果音(SE)を乗せて完成させる。

やっていること:
  - BGM を動画の長さぶんループさせて、フェードイン/アウトを付ける
  - しゃべっている間は BGM を自動で小さくする(ダッキング)
  - se_cues.json に書いた時刻に、効果音を1つずつ置く
  - 全部を混ぜて、音が割れないようにリミッターを通す

映像は一切さわらない(無劣化コピー)ので速いです。

使い方:
  python scripts/mix_audio.py cut.mp4 -o final.mp4 \
      --bgm assets/bgm/calm.mp3 --se-cues projects/myvideo/se_cues.json
"""

from __future__ import annotations

import argparse
from pathlib import Path

from common import (
    FFMPEG,
    ROOT,
    ToolError,
    die,
    fmt_time,
    info,
    load_config,
    load_json,
    parse_time,
    probe_duration,
    require_tools,
    run,
    step,
)

AFORMAT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"


def resolve_se_path(raw: str, cues_path: Path | None) -> Path:
    """効果音ファイルの置き場所を、いくつかの候補から探す。"""
    candidates = [Path(raw)]
    if cues_path is not None:
        candidates.append(cues_path.parent / raw)
    candidates.append(ROOT / "assets" / "se" / raw)
    candidates.append(ROOT / raw)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ToolError(
        f"効果音ファイルが見つかりません: {raw}\n"
        f"  → {ROOT / 'assets' / 'se'} に置くか、フルパスで書いてください。"
    )


def load_cues(cues_path: Path | None, duration: float) -> list[dict]:
    """se_cues.json を読んで、使える形にそろえる。"""
    if cues_path is None:
        return []
    data = load_json(cues_path)
    raw_cues = data["cues"] if isinstance(data, dict) else data
    if not isinstance(raw_cues, list):
        raise ToolError("se_cues.json は [{...}, {...}] の形か {\"cues\": [...]} で書いてください。")

    cues = []
    for entry in raw_cues:
        if not isinstance(entry, dict):
            raise ToolError(f"効果音の指定が読めません: {entry!r}")
        at = parse_time(entry.get("at", entry.get("time", 0)))
        file_raw = entry.get("file") or entry.get("se")
        if not file_raw:
            raise ToolError(f"効果音の file が指定されていません: {entry!r}")
        if at >= duration:
            info(f"⚠ 動画より後ろなので飛ばします: {fmt_time(at)} {file_raw}")
            continue
        cues.append({
            "at": max(0.0, at),
            "path": resolve_se_path(str(file_raw), cues_path),
            "gain_db": entry.get("gain_db"),
            "note": entry.get("note", ""),
        })
    cues.sort(key=lambda cue: cue["at"])
    return cues


def build_filter(
    duration: float,
    use_bgm: bool,
    bgm_index: int,
    bgm_config: dict,
    cues: list[dict],
    se_start_index: int,
    se_gain_db: float,
    voice_gain_db: float,
) -> str:
    """ffmpeg に渡す音のレシピを組み立てる。"""
    duck = bgm_config.get("duck", {})
    ducking = bool(use_bgm and duck.get("enabled", True))

    parts: list[str] = []
    mix_labels: list[str] = []

    # --- 声(元の動画の音) ---
    voice_chain = f"[0:a]{AFORMAT}"
    if abs(voice_gain_db) > 0.01:
        voice_chain += f",volume={voice_gain_db}dB"
    if ducking:
        parts.append(f"{voice_chain},asplit=2[voice][sc];")
    else:
        parts.append(f"{voice_chain}[voice];")
    mix_labels.append("[voice]")

    # --- BGM ---
    if use_bgm:
        fade_in = float(bgm_config.get("fade_in", 0) or 0)
        fade_out = float(bgm_config.get("fade_out", 0) or 0)
        chain = (
            f"[{bgm_index}:a]{AFORMAT},"
            f"atrim=start=0:end={duration:.3f},asetpts=N/SR/TB,"
            f"volume={bgm_config['gain_db']}dB"
        )
        if fade_in > 0:
            chain += f",afade=t=in:st=0:d={fade_in}"
        if fade_out > 0 and duration > fade_out:
            chain += f",afade=t=out:st={duration - fade_out:.3f}:d={fade_out}"
        parts.append(chain + "[bgm_pre];")

        if ducking:
            parts.append(
                "[bgm_pre][sc]sidechaincompress="
                f"threshold={duck.get('threshold', 0.06)}:"
                f"ratio={duck.get('ratio', 12)}:"
                f"attack={duck.get('attack', 15)}:"
                f"release={duck.get('release', 350)}[bgm];"
            )
        else:
            parts.append("[bgm_pre]anull[bgm];")
        mix_labels.append("[bgm]")

    # --- 効果音 ---
    if cues:
        se_labels = []
        for offset, cue in enumerate(cues):
            index = se_start_index + offset
            gain = se_gain_db if cue["gain_db"] is None else float(cue["gain_db"])
            delay_ms = int(round(cue["at"] * 1000))
            label = f"se{offset}"
            parts.append(
                f"[{index}:a]{AFORMAT},volume={gain}dB,"
                f"adelay=delays={delay_ms}:all=1[{label}];"
            )
            se_labels.append(f"[{label}]")

        if len(se_labels) == 1:
            parts.append(f"{se_labels[0]}anull[semix];")
        else:
            parts.append(
                "".join(se_labels)
                + f"amix=inputs={len(se_labels)}:normalize=0:duration=longest[semix];"
            )
        mix_labels.append("[semix]")

    # --- 全部まぜる ---
    if len(mix_labels) == 1:
        parts.append("[voice]alimiter=limit=0.97[outa]")
    else:
        parts.append(
            "".join(mix_labels)
            + f"amix=inputs={len(mix_labels)}:normalize=0:duration=first,"
            "alimiter=limit=0.97[outa]"
        )

    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description="BGM と効果音を乗せて動画を完成させる")
    parser.add_argument("video", help="カット済みの動画(cut.mp4)")
    parser.add_argument("-o", "--output", default="final.mp4", help="完成品のファイル名")
    parser.add_argument("-c", "--config", help="config.json のパス")
    parser.add_argument("--bgm", help="BGM の音声ファイル")
    parser.add_argument("--se-cues", help="効果音の指示書(se_cues.json)")
    parser.add_argument("--bgm-gain", type=float, help="BGM の音量(dB。例: -20)")
    parser.add_argument("--se-gain", type=float, help="効果音の音量(dB。例: -6)")
    parser.add_argument("--voice-gain", type=float, default=0.0, help="声の音量(dB)")
    parser.add_argument("--no-duck", action="store_true", help="しゃべり中の BGM 自動下げをやめる")
    args = parser.parse_args()

    require_tools()
    config = load_config(args.config)
    bgm_config = dict(config["bgm"])
    bgm_config["duck"] = dict(bgm_config.get("duck", {}))
    if args.bgm_gain is not None:
        bgm_config["gain_db"] = args.bgm_gain
    if args.no_duck:
        bgm_config["duck"]["enabled"] = False

    se_gain_db = args.se_gain if args.se_gain is not None else config["se"]["gain_db"]

    video = Path(args.video)
    if not video.is_file():
        die(f"動画が見つかりません: {video}")

    duration = probe_duration(video)
    step(f"仕上げる動画: {video.name}({fmt_time(duration)})")

    bgm_path = Path(args.bgm) if args.bgm else None
    if bgm_path is not None and not bgm_path.is_file():
        alt = ROOT / "assets" / "bgm" / bgm_path.name
        if alt.is_file():
            bgm_path = alt
        else:
            die(f"BGM が見つかりません: {args.bgm}")

    cues_path = Path(args.se_cues) if args.se_cues else None
    if cues_path is not None and not cues_path.is_file():
        die(f"効果音の指示書が見つかりません: {cues_path}")
    cues = load_cues(cues_path, duration)

    if bgm_path is None and not cues:
        die("BGM も効果音も指定されていません。--bgm か --se-cues のどちらかを指定してください。")

    # --- 入力の並び順を決める(0:動画, 1:BGM, 2以降:効果音) ---
    inputs: list[str] = ["-i", str(video)]
    next_index = 1
    bgm_index = -1
    if bgm_path is not None:
        inputs += ["-stream_loop", "-1", "-i", str(bgm_path)]
        bgm_index = next_index
        next_index += 1
    se_start_index = next_index
    for cue in cues:
        inputs += ["-i", str(cue["path"])]
        next_index += 1

    if len(cues) > 80:
        info(f"⚠ 効果音が {len(cues)} 個あります。多すぎると処理が重くなります。")

    filter_text = build_filter(
        duration=duration,
        use_bgm=bgm_path is not None,
        bgm_index=bgm_index,
        bgm_config=bgm_config,
        cues=cues,
        se_start_index=se_start_index,
        se_gain_db=se_gain_db,
        voice_gain_db=args.voice_gain,
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    script_path = output.parent / f".{output.stem}.mixfilter.txt"
    script_path.write_text(filter_text, encoding="utf-8")

    if bgm_path is not None:
        info(f"BGM      : {bgm_path.name}({bgm_config['gain_db']} dB"
             + (", ダッキングON)" if bgm_config['duck'].get('enabled', True) else ")"))
    if cues:
        info(f"効果音   : {len(cues)} 個")
        for cue in cues[:8]:
            info(f"  {fmt_time(cue['at'])}  {cue['path'].name}  {cue['note']}")
        if len(cues) > 8:
            info(f"  … ほか {len(cues) - 8} 個")

    step("音をまぜています…")
    try:
        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-stats",
            *inputs,
            "-filter_complex_script", str(script_path),
            "-map", "0:v", "-map", "[outa]",
            "-c:v", "copy",
            "-c:a", config["render"]["audio_codec"],
            "-b:a", str(config["render"]["audio_bitrate"]),
            "-ar", "48000",
            "-shortest",
            "-movflags", "+faststart",
            str(output),
        ])
    finally:
        script_path.unlink(missing_ok=True)

    step("できあがり(完成品)")
    info(f"保存しました: {output}")


if __name__ == "__main__":
    try:
        main()
    except ToolError as exc:
        die(str(exc))
