"""じゅんび確認(お医者さんチェック)。

「ちゃんと使える状態か?」を調べて、足りないものを教えてくれます。
困ったら、まずこれを実行してください。

  python scripts/doctor.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from common import FFMPEG, FFPROBE, ROOT, load_config

OK = "✅"
NG = "❌"
WARN = "⚠️ "


def check_python() -> bool:
    version = sys.version_info
    ok = version >= (3, 9)
    mark = OK if ok else NG
    print(f"{mark} Python {version.major}.{version.minor}.{version.micro}")
    if not ok:
        print("   → Python 3.9 以上を入れてください: https://www.python.org/downloads/")
    return ok


def check_ffmpeg() -> bool:
    path = shutil.which(FFMPEG)
    if not path:
        print(f"{NG} ffmpeg が見つかりません")
        print("   → Mac:     brew install ffmpeg")
        print("   → Windows: winget install Gyan.FFmpeg")
        print("   → Linux:   sudo apt install ffmpeg")
        return False
    try:
        out = subprocess.run([FFMPEG, "-version"], capture_output=True, text=True).stdout
        version = out.splitlines()[0].replace("ffmpeg version ", "")
    except Exception:
        version = "(バージョン不明)"
    print(f"{OK} ffmpeg  {version}")
    print(f"   場所: {path}")
    return True


def check_ffprobe() -> bool:
    path = shutil.which(FFPROBE)
    if not path:
        print(f"{NG} ffprobe が見つかりません(ffmpeg と一緒に入ります)")
        return False
    print(f"{OK} ffprobe")
    return True


def check_filters() -> bool:
    """使う予定の ffmpeg 機能がそろっているか確認する。"""
    needed = ["silencedetect", "sidechaincompress", "adelay", "amix", "alimiter", "afade"]
    try:
        out = subprocess.run([FFMPEG, "-hide_banner", "-filters"],
                             capture_output=True, text=True).stdout
    except Exception:
        print(f"{WARN}ffmpeg の機能一覧を取得できませんでした")
        return False
    missing = [name for name in needed if f" {name} " not in out]
    if missing:
        print(f"{NG} ffmpeg に足りない機能: {', '.join(missing)}")
        print("   → ffmpeg を新しいものに入れ直してください(6.0 以上を推奨)")
        return False
    print(f"{OK} ffmpeg の必要な機能はそろっています")
    return True


def check_whisper() -> None:
    try:
        import faster_whisper  # noqa: F401
        print(f"{OK} faster-whisper(文字起こし)")
    except ImportError:
        print(f"{WARN}faster-whisper が未インストール(なくてもカット・BGM・SEは動きます)")
        print("   → 使いたいときだけ: pip install faster-whisper")


def check_assets() -> None:
    for label, folder in (("BGM", ROOT / "assets" / "bgm"), ("効果音", ROOT / "assets" / "se")):
        files = [
            p for p in folder.glob("*")
            if p.is_file() and p.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
        ]
        if files:
            print(f"{OK} {label}フォルダ: {len(files)} 個")
            for f in files[:5]:
                print(f"   - {f.name}")
        else:
            print(f"{WARN}{label}フォルダが空です: {folder}")
            print(f"   → 音源ファイルをここに入れてください")


def check_config() -> None:
    config_path = ROOT / "config.json"
    if config_path.is_file():
        try:
            load_config(config_path)
            print(f"{OK} config.json を読み込めました")
        except Exception as exc:
            print(f"{NG} config.json が壊れています: {exc}")
    else:
        print(f"{WARN}config.json がありません(初期設定で動きます)")
        print(f"   → 変えたいときは config.example.json をコピーしてください")


def main() -> None:
    print("\n===== じゅんび確認 =====\n")
    results = [check_python(), check_ffmpeg(), check_ffprobe()]
    if results[1]:
        results.append(check_filters())
    check_whisper()
    print()
    check_config()
    check_assets()

    print("\n=======================")
    if all(results):
        print("🎉 準備OK! さっそく編集できます。\n")
        print("   python scripts/autoedit.py 動画.mp4 --name test --bgm assets/bgm/○○.mp3\n")
    else:
        print("上の ❌ を直してから、もう一度このコマンドを実行してください。\n")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
