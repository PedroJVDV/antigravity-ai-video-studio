"""Converte uma imagem estatica pura em MP4 com musica catolica (SEM zoom).

Mantem a imagem 100% estatica e nitida desde o primeiro frame (como um post
de imagem real com musica) para publicacao via Meta Graph API no Instagram
Feed, Instagram Stories, Facebook Feed e Facebook Stories.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def build_video(
    image_path: Path,
    music_path: Path,
    output_path: Path,
    duration: float = 12.0,
    fps: int = 30,
    fmt: str = "story",
    music_start: float = 0.0,
) -> Path:
    if not image_path.exists():
        raise FileNotFoundError(f"Imagem nao encontrada: {image_path}")
    if not music_path.exists():
        raise FileNotFoundError(f"Musica nao encontrada: {music_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    width, height = (1080, 1920) if fmt == "story" else (1080, 1350)

    # Imagem 100% estatica, sem zoom e sem fade preto
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"format=yuv420p"
    )

    fade_out_audio = max(duration - 1.2, 0.5)
    af = (
        f"atrim=start={music_start:.2f}:duration={duration:.2f},"
        f"asetpts=PTS-STARTPTS,"
        f"loudnorm=I=-14:TP=-1.5:LRA=11,"
        f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_audio:.2f}:d=1.2"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-framerate", str(fps),
        "-i", str(image_path),
        "-stream_loop", "-1",
        "-i", str(music_path),
        "-vf", vf,
        "-af", af,
        "-t", f"{duration:.2f}",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level", "4.0",
        "-g", "30",
        "-keyint_min", "30",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-movflags", "+faststart",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"FFmpeg falhou ao gerar {output_path}")

    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Imagem Estatica + Musica Catolica -> MP4")
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--music", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--duration", type=float, default=12.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--format", choices=["story", "feed"], default="story")
    parser.add_argument("--music-start", type=float, default=0.0)
    args = parser.parse_args()

    out = build_video(
        image_path=args.image,
        music_path=args.music,
        output_path=args.output,
        duration=args.duration,
        fps=args.fps,
        fmt=args.format,
        music_start=args.music_start,
    )
    print(f"OK! Post estatico com musica gerado: {out}")


if __name__ == "__main__":
    main()
