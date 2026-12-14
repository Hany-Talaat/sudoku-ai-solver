"""Build the captioned Phase 7 demo video from real application screenshots.

Run from the project root after generating narration.wav:
    python tools/build_demo_video.py
"""
from __future__ import annotations

import re
import subprocess
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "docs" / "report" / "demo_script.md"
AUDIO = ROOT / "docs" / "report" / "narration.wav"
OUTPUT = ROOT / "docs" / "report" / "demo_video.mp4"
WIDTH, HEIGHT = 1280, 720

CAPTIONS = [
    ("SELF-SOLVING SUDOKU AI", "A visual walkthrough of classical search and constraint reasoning"),
    ("PUZZLE AND CONTROLS", "Choose board size, difficulty, algorithm, strategy and heuristic"),
    ("CELL SELECTION", "First-empty strategy highlights the next cell and its candidates"),
    ("EVENT-DRIVEN REPLAY", "Step through choices, placements and search statistics"),
    ("DEAD-END EXPLANATION", "Red marks a cell with no candidates; outlines show the blockers"),
    ("BACKTRACKING", "Orange marks the undo as the solver explores another branch"),
    ("SOLVED BOARD", "Inspect the final state and search statistics"),
    ("FIRST-EMPTY VS MRV", "MRV chooses the cell with the fewest legal candidates"),
    ("SAFE SEARCH LIMITS", "Long searches stop cleanly when the configured node limit is reached"),
    ("HUMAN MODE AND HINTS", "Invalid entries are explained; the solver can suggest a safe move"),
    ("4×4 AND EXPERIMENTS", "Small-board traces, measured benchmarks and charts support analysis"),
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def rows_from_script() -> list[tuple[str, str]]:
    rows = []
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        if not re.match(r"\|\s*\d:\d\d", line):
            continue
        columns = [part.strip() for part in line.strip().strip("|").split("|")]
        match = re.search(r"`([^`]+\.png)`", columns[1])
        if match:
            rows.append((match.group(1), columns[2]))
    if len(rows) != len(CAPTIONS):
        raise RuntimeError(f"Expected {len(CAPTIONS)} demo scenes; found {len(rows)} in {SCRIPT}")
    return rows


def create_frame(screenshot: Path, title: str, subtitle: str, destination: Path) -> None:
    source = Image.open(screenshot).convert("RGB")
    frame = Image.new("RGB", (WIDTH, HEIGHT), "#f0f3f9")
    # Preserve the complete real application frame, including its statistics strip.
    image_box = (40, 18, WIDTH - 40, HEIGHT - 92)
    box_w, box_h = image_box[2] - image_box[0], image_box[3] - image_box[1]
    source.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    x = (WIDTH - source.width) // 2
    y = image_box[1] + (box_h - source.height) // 2
    frame.paste(source, (x, y))
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, HEIGHT - 92, WIDTH, HEIGHT), fill="#14233d")
    draw.text((48, HEIGHT - 79), title, font=load_font(22, True), fill="#7eafff")
    draw.text((48, HEIGHT - 46), subtitle, font=load_font(20), fill="#ffffff")
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame.save(destination)


def main() -> None:
    if not AUDIO.is_file():
        raise SystemExit(f"Narration audio not found: {AUDIO}")
    rows = rows_from_script()
    with wave.open(str(AUDIO), "rb") as source:
        duration = source.getnframes() / source.getframerate()
    words = [max(1, len(re.findall(r"\b[\w'-]+\b", narration))) for _, narration in rows]
    total_words = sum(words)

    with tempfile.TemporaryDirectory(prefix="sudoku_demo_") as temp:
        tempdir = Path(temp)
        concat = tempdir / "frames.txt"
        lines = []
        for i, ((filename, _), (title, subtitle), word_count) in enumerate(zip(rows, CAPTIONS, words), 1):
            image = ROOT / "docs" / "screenshots" / filename
            if not image.is_file():
                raise SystemExit(f"Screenshot not found: {image}")
            frame = tempdir / f"scene_{i:02d}.png"
            create_frame(image, title, subtitle, frame)
            scene_duration = duration * word_count / total_words
            escaped = str(frame).replace("'", "'\\''")
            lines.extend((f"file '{escaped}'", f"duration {scene_duration:.6f}"))
        lines.append(lines[-2])  # concat demuxer needs the final still repeated
        concat.write_text("\n".join(lines) + "\n", encoding="utf-8")
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(concat),
                "-i", str(AUDIO), "-vf", "fps=30,format=yuv420p",
                "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                "-c:a", "aac", "-b:a", "128k", "-shortest", str(OUTPUT),
            ],
            check=True,
        )
    print(f"Wrote {OUTPUT} ({duration:.1f} seconds, {total_words} narration words, 11 real UI states)")


if __name__ == "__main__":
    main()
