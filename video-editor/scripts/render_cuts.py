"""ステップ2: 設計図どおりに動画を切って、1本につなげる。

detect_cuts.py が作った edit_plan.json を読んで、
「残す区間」だけを取り出して順番につなぎます。

長編でカットが何百個にもなると ffmpeg が苦しくなるので、
120個ずつ(config.json の render.chunk_size)に小分けして書き出し、
最後にそれを無劣化でつなぎ合わせます。

使い方:
  python scripts/render_cuts.py projects/myvideo/edit_plan.json -o projects/myvideo/cut.mp4
"""

from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

from common import (
    FFMPEG,
    ToolError,
    die,
    fmt_time,
    info,
    load_config,
    load_json,
    require_tools,
    run,
    step,
)


def build_filter_script(segments: list[tuple[float, float]]) -> str:
    """ffmpeg に渡す「切って つなげる」命令書を作る。"""
    lines = []
    for index, (start, end) in enumerate(segments):
        lines.append(
            f"[0:v]trim=start={start:.4f}:end={end:.4f},setpts=PTS-STARTPTS[v{index}];"
        )
        lines.append(
            f"[0:a]atrim=start={start:.4f}:end={end:.4f},asetpts=PTS-STARTPTS[a{index}];"
        )
    labels = "".join(f"[v{i}][a{i}]" for i in range(len(segments)))
    lines.append(f"{labels}concat=n={len(segments)}:v=1:a=1[outv][outa]")
    return "\n".join(lines)


def render_chunk(
    source: Path,
    segments: list[tuple[float, float]],
    output: Path,
    render_config: dict,
    workdir: Path,
    label: str,
) -> None:
    """カット数個〜百数十個ぶんをまとめて1ファイルに書き出す。"""
    script_path = workdir / f"{output.stem}.filter.txt"
    script_path.write_text(build_filter_script(segments), encoding="utf-8")

    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-stats",
        "-i", str(source),
        "-filter_complex_script", str(script_path),
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", render_config["video_codec"],
        "-preset", str(render_config["preset"]),
        "-crf", str(render_config["crf"]),
        "-pix_fmt", "yuv420p",
        "-c:a", render_config["audio_codec"],
        "-b:a", str(render_config["audio_bitrate"]),
        "-ar", "48000",
        "-video_track_timescale", "90000",
        "-movflags", "+faststart",
        str(output),
    ]
    info(f"{label} を書き出し中…")
    run(cmd, capture=True)


def concat_files(parts: list[Path], output: Path, workdir: Path) -> None:
    """小分けにしたファイルを、無劣化でつなぎ合わせる。"""
    list_path = workdir / "concat_list.txt"
    list_path.write_text(
        "\n".join(f"file '{part.as_posix()}'" for part in parts) + "\n",
        encoding="utf-8",
    )
    run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-stats",
        "-f", "concat", "-safe", "0",
        "-i", str(list_path),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="設計図どおりに動画をカットしてつなげる")
    parser.add_argument("plan", help="edit_plan.json")
    parser.add_argument("-o", "--output", default="cut.mp4", help="書き出すファイル名")
    parser.add_argument("-c", "--config", help="config.json のパス")
    parser.add_argument("--source", help="元動画を差し替えたいとき")
    parser.add_argument("--chunk-size", type=int, help="一度に処理するカット数")
    parser.add_argument("--keep-temp", action="store_true", help="途中ファイルを消さない(調査用)")
    args = parser.parse_args()

    require_tools()
    config = load_config(args.config)
    render_config = config["render"]
    if args.chunk_size:
        render_config["chunk_size"] = args.chunk_size

    plan = load_json(args.plan)
    source = Path(args.source or plan["source"])
    if not source.is_file():
        die(f"元の動画が見つかりません: {source}\n--source で場所を教えてください。")

    segments = [(float(s["start"]), float(s["end"])) for s in plan["segments"]]
    segments = [(a, b) for a, b in segments if b > a]
    if not segments:
        die("設計図に残す場面がありません。")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    chunk_size = max(1, int(render_config["chunk_size"]))
    chunks = [segments[i:i + chunk_size] for i in range(0, len(segments), chunk_size)]

    step(f"カット {len(segments)} 個を {len(chunks)} 回に分けて書き出します")

    workdir = Path(tempfile.mkdtemp(prefix="cutrender_", dir=str(output.parent)))
    try:
        if len(chunks) == 1:
            render_chunk(source, chunks[0], output, render_config, workdir, "動画")
        else:
            parts = []
            for index, chunk in enumerate(chunks, start=1):
                part = workdir / f"part{index:03d}.mp4"
                render_chunk(
                    source, chunk, part, render_config, workdir,
                    f"パート {index}/{len(chunks)}",
                )
                parts.append(part)
            step("パートをつなぎ合わせています…")
            concat_files(parts, output, workdir)
    finally:
        if not args.keep_temp:
            shutil.rmtree(workdir, ignore_errors=True)
        else:
            info(f"途中ファイル: {workdir}")

    step("できあがり(カット済み動画)")
    info(f"保存しました: {output}")
    info(f"長さ        : {fmt_time(plan.get('result_duration', 0))}")


if __name__ == "__main__":
    try:
        main()
    except ToolError as exc:
        die(str(exc))
