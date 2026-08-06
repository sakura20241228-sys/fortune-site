"""ぜんぶまとめて実行する係(いちばんよく使うやつ)。

  カット → (文字起こし) → 効果音の配置 → BGM とミックス → 完成

使い方(いちばん簡単):
  python scripts/autoedit.py 動画.mp4 --name myvideo --bgm assets/bgm/calm.mp3

作られるファイルは projects/<name>/ の中に全部入ります:
  edit_plan.json  … どこを切るかの設計図
  cut.mp4         … カットだけ終わった動画
  transcript.json … しゃべった内容(--auto-se のときだけ)
  se_cues.json    … 効果音の指示書
  final.mp4       … 完成品 ★これをYouTubeに上げる
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from common import ROOT, die, info, step

SCRIPTS = Path(__file__).resolve().parent


def call(script: str, *cli_args: str) -> None:
    """他のスクリプトを順番に呼ぶ。画面の表示はそのまま流す。"""
    cmd = [sys.executable, str(SCRIPTS / script), *cli_args]
    result = subprocess.run(cmd)
    if result.returncode != 0:
        die(f"{script} が失敗しました。上のメッセージを見てください。")


def main() -> None:
    parser = argparse.ArgumentParser(description="カット・効果音・BGM をまとめて実行する")
    parser.add_argument("source", help="元の動画ファイル")
    parser.add_argument("--name", help="プロジェクト名(省略すると動画のファイル名)")
    parser.add_argument("--outdir", help="出力先フォルダ(省略すると projects/<name>)")
    parser.add_argument("-c", "--config", help="config.json のパス")
    parser.add_argument("--bgm", help="BGM の音声ファイル")
    parser.add_argument("--se-cues", help="効果音の指示書(自分で書いたもの)")
    parser.add_argument("--auto-se", action="store_true",
                        help="文字起こしして、キーワードから効果音を自動配置する")
    parser.add_argument("--remove-fillers", action="store_true",
                        help="「えーと」などのつなぎ言葉も消す(文字起こしが必要)")
    parser.add_argument("--remove", action="append", default=[],
                        help="手動で消す区間。例: --remove 1:20-1:35")
    parser.add_argument("--silence-db", type=float, help="無音とみなす音量(dB)")
    parser.add_argument("--min-silence", type=float, help="この秒数より長い無音を切る")
    parser.add_argument("--cut-only", action="store_true", help="カットだけして終わる")
    args = parser.parse_args()

    source = Path(args.source)
    if not source.is_file():
        die(f"動画が見つかりません: {source}")

    name = args.name or source.stem
    outdir = Path(args.outdir) if args.outdir else (ROOT / "projects" / name)
    outdir.mkdir(parents=True, exist_ok=True)

    plan_path = outdir / "edit_plan.json"
    cut_path = outdir / "cut.mp4"
    final_path = outdir / "final.mp4"

    config_args = ["-c", args.config] if args.config else []

    print(f"\n===== 自動編集スタート: {name} =====")
    info(f"作業フォルダ: {outdir}")

    # --- 0. つなぎ言葉を消すなら、先に元動画を文字起こし ---
    source_transcript = None
    if args.remove_fillers:
        source_transcript = outdir / "transcript_source.json"
        print("\n----- 0. 元動画の文字起こし -----")
        call("transcribe.py", str(source), "-o", str(source_transcript), *config_args)

    # --- 1. カットする場所を決める ---
    print("\n----- 1. カットする場所をさがす -----")
    detect_args = [str(source), "-o", str(plan_path), *config_args]
    if source_transcript is not None:
        detect_args += ["--transcript", str(source_transcript)]
    for span in args.remove:
        detect_args += ["--remove", span]
    if args.silence_db is not None:
        detect_args += ["--silence-db", str(args.silence_db)]
    if args.min_silence is not None:
        detect_args += ["--min-silence", str(args.min_silence)]
    call("detect_cuts.py", *detect_args)

    # --- 2. 実際にカットする ---
    print("\n----- 2. 動画をカットしてつなげる -----")
    call("render_cuts.py", str(plan_path), "-o", str(cut_path), *config_args)

    if args.cut_only:
        print("\n===== 完了(カットのみ) =====")
        info(f"できたファイル: {cut_path}")
        return

    # --- 3. 効果音の指示書を用意する ---
    se_cues = Path(args.se_cues) if args.se_cues else None
    if args.auto_se:
        cut_transcript = outdir / "transcript.json"
        auto_cues = outdir / "se_cues.json"
        print("\n----- 3. カット後の文字起こし → 効果音の自動配置 -----")
        call("transcribe.py", str(cut_path), "-o", str(cut_transcript), *config_args)
        plan_args = [str(cut_transcript), "-o", str(auto_cues), *config_args]
        if se_cues is not None and se_cues.is_file():
            plan_args += ["--merge", str(se_cues)]
        call("plan_se.py", *plan_args)
        se_cues = auto_cues

    # --- 4. BGM と効果音をまぜる ---
    if se_cues is None and not args.bgm:
        print("\n===== 完了(BGM も効果音も指定なし) =====")
        info(f"できたファイル: {cut_path}")
        info("BGM を付けるときは --bgm assets/bgm/○○.mp3 を足してください。")
        return

    print("\n----- 4. BGM と効果音をまぜる -----")
    mix_args = [str(cut_path), "-o", str(final_path), *config_args]
    if args.bgm:
        mix_args += ["--bgm", args.bgm]
    if se_cues is not None:
        mix_args += ["--se-cues", str(se_cues)]
    call("mix_audio.py", *mix_args)

    print("\n===== ぜんぶ完了! =====")
    info(f"完成品: {final_path}")
    info("これを YouTube にアップロードできます。")


if __name__ == "__main__":
    main()
