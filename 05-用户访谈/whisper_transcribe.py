# -*- coding: utf-8 -*-
"""访谈录音批量转写（faster-whisper）。

用法：
    pip install faster-whisper
    python whisper_transcribe.py audio/            # 目录下所有 m4a/mp3/wav
    python whisper_transcribe.py audio/u1.m4a --model small

说明：
- 中文访谈用 small 模型足够，medium 更准但慢 3 倍；跑在 CPU 上 int8 量化即可。
- `vad_filter=True` 会把长静音切掉，访谈录音里大量思考停顿，开了能省一半时间。
- 输出带时间戳的 Markdown，方便回听核对引述。
- 说话人分离（谁说的）不在本脚本范围：访谈通常 1 对 1，按问答节奏人工切分即可；
  多人圆桌建议先用 pyannote 做 diarization，再喂进来。
"""
import argparse
import sys
from pathlib import Path


def transcribe_one(model, audio: Path, language="zh"):
    segments, info = model.transcribe(
        str(audio),
        language=language,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 600},
        initial_prompt="以下是普通话访谈，请使用简体中文并加标点。",
    )
    lines = [f"# {audio.stem}", ""]
    for seg in segments:
        ts = f"[{seg.start:6.1f}s → {seg.end:6.1f}s]"
        lines.append(f"{ts} {seg.text.strip()}")
    return "\n".join(lines), info.duration


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="音频文件或目录")
    ap.add_argument("--model", default="small", choices=["tiny", "base", "small", "medium"])
    ap.add_argument("--out", default="transcripts")
    args = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("缺少依赖：pip install faster-whisper")

    target = Path(args.path)
    files = [target] if target.is_file() else sorted(
        p for p in target.iterdir() if p.suffix.lower() in {".m4a", ".mp3", ".wav", ".aac", ".flac"}
    )
    if not files:
        sys.exit(f"{target} 下没有找到音频文件")

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)

    for f in files:
        text, dur = transcribe_one(model, f)
        dst = out_dir / f"{f.stem}.md"
        dst.write_text(text, encoding="utf-8")
        print(f"{f.name}: {dur / 60:.1f} 分钟 -> {dst}")


if __name__ == "__main__":
    main()