"""共通の道具箱。

ほかのスクリプトから使う「よく使う関数」をここにまとめています。
ffmpeg / ffprobe を呼ぶところ、時間の書き方を直すところ、
設定ファイル(config.json)を読むところ、の3つが中心です。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE_BIN", "ffprobe")

ROOT = Path(__file__).resolve().parent.parent


class ToolError(RuntimeError):
    """ffmpeg が無い、コマンドが失敗した、などのエラー。"""


# --------------------------------------------------------------------------
# 設定
# --------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "cut": {
        # これより静かなところを「無音」とみなす(dB。数字が小さいほど厳しい)
        "silence_db": -32,
        # この秒数より長く無音が続いたらカット候補にする
        "min_silence": 0.55,
        # しゃべり出しの手前に残す「間」
        "pad_start": 0.12,
        # しゃべり終わりの後ろに残す「間」
        "pad_end": 0.22,
        # これより短い切れ端は捨てる(パカパカ切り替わるのを防ぐ)
        "min_keep": 0.30,
        # 残す部分どうしの隙間がこれ以下なら、くっつけて1つにする
        "merge_gap": 0.20,
        # 「えーと」などのつなぎ言葉も消すか(字幕データがあるときだけ有効)
        "remove_fillers": True,
        "fillers": [
            "えー", "えーと", "えっと", "えーっと", "あのー", "あのう",
            "そのー", "うーん", "んー", "まあ", "なんか", "ええと",
            "um", "uh", "erm",
        ],
    },
    "render": {
        "video_codec": "libx264",
        "audio_codec": "aac",
        "crf": 18,
        "preset": "medium",
        "audio_bitrate": "192k",
        # 一度に処理するカット数。長編はここで小分けにして安全に処理する
        "chunk_size": 120,
    },
    "bgm": {
        # BGM の音量(dB。マイナスが大きいほど小さい)
        "gain_db": -18,
        # しゃべっている間だけ BGM を自動で下げる設定(ダッキング)
        "duck": {
            "enabled": True,
            "threshold": 0.06,
            "ratio": 12,
            "attack": 15,
            "release": 350,
        },
        "fade_in": 2.0,
        "fade_out": 3.0,
    },
    "se": {
        # 効果音の音量(dB)
        "gain_db": -8,
        # 字幕の言葉 → 効果音ファイル の対応表。/se で自動挿入するときに使う
        "keywords": {},
    },
    "transcribe": {
        "model": "small",
        "language": "ja",
    },
}


def _deep_merge(base: dict, override: dict) -> dict:
    """辞書を再帰的に上書きする(設定ファイルは書いた項目だけ効く)。"""
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config(path: str | os.PathLike | None = None) -> dict:
    """config.json を読む。無ければ初期設定をそのまま使う。"""
    candidates = []
    if path:
        candidates.append(Path(path))
    else:
        candidates.append(Path.cwd() / "config.json")
        candidates.append(ROOT / "config.json")

    for candidate in candidates:
        if candidate.is_file():
            with candidate.open(encoding="utf-8") as fh:
                user_config = json.load(fh)
            return _deep_merge(DEFAULT_CONFIG, user_config)

    if path:
        raise ToolError(f"設定ファイルが見つかりません: {path}")
    return json.loads(json.dumps(DEFAULT_CONFIG))


# --------------------------------------------------------------------------
# 外部コマンド
# --------------------------------------------------------------------------

def require_tools(*tools: str) -> None:
    """ffmpeg などが入っているか確認する。無ければ分かりやすく怒る。"""
    missing = [tool for tool in (tools or (FFMPEG, FFPROBE)) if shutil.which(tool) is None]
    if missing:
        raise ToolError(
            "次のプログラムが見つかりません: " + ", ".join(missing) + "\n"
            "→ ffmpeg をインストールしてください。\n"
            "   Mac:     brew install ffmpeg\n"
            "   Windows: winget install Gyan.FFmpeg\n"
            "   Linux:   sudo apt install ffmpeg"
        )


def run(cmd: list[str], *, capture: bool = True, check: bool = True) -> subprocess.CompletedProcess:
    """コマンドを実行する。失敗したら中身を見せて止まる。"""
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        tail = (proc.stderr or "").strip().splitlines()[-25:]
        raise ToolError(
            "コマンドが失敗しました:\n  "
            + " ".join(cmd[:6])
            + " ...\n"
            + "\n".join(tail)
        )
    return proc


def probe_duration(path: str | os.PathLike) -> float:
    """動画・音声の長さ(秒)を調べる。"""
    proc = run([
        FFPROBE, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ])
    text = (proc.stdout or "").strip()
    try:
        return float(text)
    except ValueError as exc:
        raise ToolError(f"長さを取得できませんでした: {path}") from exc


def has_audio(path: str | os.PathLike) -> bool:
    """音声トラックがあるか確認する。"""
    proc = run([
        FFPROBE, "-v", "error",
        "-select_streams", "a",
        "-show_entries", "stream=index",
        "-of", "csv=p=0",
        str(path),
    ])
    return bool((proc.stdout or "").strip())


# --------------------------------------------------------------------------
# 時間の書き方
# --------------------------------------------------------------------------

_TIME_RE = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{1,2}(?:\.\d+)?)\s*$")


def parse_time(value) -> float:
    """"1:23.5" でも "83.5" でも 83.5 でも、秒(float)にして返す。"""
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    match = _TIME_RE.match(text)
    if match:
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2))
        seconds = float(match.group(3))
        return hours * 3600 + minutes * 60 + seconds
    try:
        return float(text)
    except ValueError as exc:
        raise ToolError(f"時間の書き方が分かりません: {value!r}(例: 90 / 1:30 / 00:01:30.5)") from exc


def fmt_time(seconds: float) -> str:
    """83.5 → '00:01:23.500'。人が読む用。"""
    seconds = max(0.0, float(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{int(hours):02d}:{int(minutes):02d}:{secs:06.3f}"


# --------------------------------------------------------------------------
# 区間(start, end)の計算
# --------------------------------------------------------------------------

def merge_intervals(intervals: list[list[float]], gap: float = 0.0) -> list[list[float]]:
    """重なった区間・近すぎる区間をくっつける。"""
    if not intervals:
        return []
    ordered = sorted([list(iv) for iv in intervals], key=lambda iv: iv[0])
    merged = [ordered[0]]
    for start, end in ordered[1:]:
        last = merged[-1]
        if start - last[1] <= gap:
            last[1] = max(last[1], end)
        else:
            merged.append([start, end])
    return merged


def subtract_intervals(keeps: list[list[float]], removals: list[list[float]]) -> list[list[float]]:
    """残す区間から、消したい区間を引き算する。"""
    if not removals:
        return [list(iv) for iv in keeps]
    removals = merge_intervals(removals)
    result: list[list[float]] = []
    for start, end in keeps:
        pieces = [[start, end]]
        for r_start, r_end in removals:
            next_pieces = []
            for p_start, p_end in pieces:
                if r_end <= p_start or r_start >= p_end:
                    next_pieces.append([p_start, p_end])
                    continue
                if r_start > p_start:
                    next_pieces.append([p_start, r_start])
                if r_end < p_end:
                    next_pieces.append([r_end, p_end])
            pieces = next_pieces
        result.extend(pieces)
    return result


# --------------------------------------------------------------------------
# JSON
# --------------------------------------------------------------------------

def load_json(path: str | os.PathLike):
    with Path(path).open(encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path: str | os.PathLike, data) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def info(message: str) -> None:
    print(f"  {message}", flush=True)


def step(message: str) -> None:
    print(f"\n▶ {message}", flush=True)


def die(message: str) -> "NoReturn":  # type: ignore[valid-type]
    print(f"\n✖ {message}\n", file=sys.stderr)
    raise SystemExit(1)
