"""Main video generation pipeline."""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Tuple

import edge_tts
from rich.console import Console

from .parser import parse_script
from .renderers import render_scene

console = Console()


def generate_video(
    script_path: str | Path,
    output_path: str | Path,
    voice: str = "en-US-AriaNeural",
    theme: str = "chalkboard",
    quality: str = "medium",
    work_dir: str | Path | None = None,
    bg_music: str | Path | None = None,
    add_chapters: bool = True,
    rate: str | None = None,
) -> Path:
    """Generate a complete educational video from a script."""
    script_path = Path(script_path)
    output_path = Path(output_path)
    work_dir = Path(work_dir or output_path.parent / f"{output_path.stem}_work")
    work_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"[bold green]Parsing[/bold green] {script_path}")
    scenes = parse_script(script_path)

    audio_files: List[Path] = []
    video_clips: List[Path] = []
    srt_segments: List[Tuple[Path, float]] = []
    chapter_info: List[Tuple[float, str]] = []  # (start_time, title)
    current_time = 0.0

    for i, scene in enumerate(scenes):
        scene_type = scene.get("type", "unknown")
        console.print(f"[bold]Scene {i+1}/{len(scenes)}[/bold]: {scene_type}")
        audio_path = work_dir / f"scene_{i:03d}.mp3"
        srt_path = work_dir / f"scene_{i:03d}.srt"
        asyncio.run(_generate_tts(scene.get("narration", ""), voice, audio_path, srt_path, rate))
        audio_files.append(audio_path)

        duration = _get_audio_duration(audio_path)
        scene["duration"] = duration

        # Chapter title prefers the on-screen title, then the spoken line.
        title = (scene.get("title") or scene.get("narration") or scene_type).strip()[:60]
        chapter_info.append((current_time, title or f"Scene {i+1}"))

        clip_path = work_dir / f"scene_{i:03d}.mp4"
        render_scene(scene, clip_path, theme=theme, quality=quality, work_dir=work_dir)
        video_clips.append(clip_path)

        if srt_path.exists():
            srt_segments.append((srt_path, current_time))
        current_time += duration

    console.print("[bold green]Composing final video...[/bold green]")
    temp_output = work_dir / "composed.mp4"
    _compose_video(video_clips, audio_files, temp_output, work_dir)

    # Optional background music
    if bg_music and Path(bg_music).exists():
        console.print("[bold]Mixing background music...[/bold]")
        mixed = work_dir / "mixed.mp4"
        _mix_bg_music(temp_output, Path(bg_music), mixed)
        temp_output = mixed

    # Chapter markers
    if add_chapters and chapter_info:
        console.print("[bold]Adding chapter markers...[/bold]")
        final_with_chapters = work_dir / "final_chapters.mp4"
        _add_chapters(temp_output, chapter_info, current_time, final_with_chapters)
        final_with_chapters.replace(output_path)
    else:
        temp_output.replace(output_path)

    if srt_segments:
        final_srt = output_path.with_suffix(".srt")
        _merge_srts(srt_segments, final_srt)

    console.print(f"[bold green]Done![/bold green] Video saved to {output_path}")
    return output_path


async def _generate_tts(text: str, voice: str, audio_path: Path, srt_path: Path, rate: str | None = None):
    if not text.strip():
        text = " "
    communicate = edge_tts.Communicate(text, voice, rate=rate or "+0%")
    submaker = edge_tts.SubMaker()
    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(submaker.get_srt())


def _get_audio_duration(path: Path) -> float:
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, check=True
        )
        return float(result.stdout.strip())
    except Exception:
        return 5.0


def _run_ffmpeg(args: list[str]) -> None:
    try:
        subprocess.run(args, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        err = (exc.stderr or str(exc))[-2000:]
        raise RuntimeError(err) from exc


def _compose_video(videos: List[Path], audios: List[Path], output: Path, work_dir: Path):
    """Mux each scene to its narration, then join scenes with a short fade."""
    muxed = []
    for i, (v, a) in enumerate(zip(videos, audios)):
        if not v.exists() or v.stat().st_size < 1000:
            raise RuntimeError(f"Scene video missing or empty: {v}")
        muxed_path = work_dir / f"muxed_{i:03d}.mp4"
        # Hold the last frame so a short animation stays up for the whole narration.
        _run_ffmpeg([
            "ffmpeg", "-y",
            "-i", str(v),
            "-i", str(a),
            "-filter_complex", "[0:v]tpad=stop_mode=clone:stop_duration=600,format=yuv420p[v]",
            "-map", "[v]",
            "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest",
            str(muxed_path),
        ])
        muxed.append(muxed_path)

    _join_with_transitions(muxed, output, fade=0.35)


def _join_with_transitions(clips: List[Path], output: Path, fade: float = 0.35) -> None:
    """Crossfade scene clips. Falls back to a hard cut if a clip is too short."""
    if len(clips) == 1:
        clips[0].replace(output)
        return
    durations = [_get_audio_duration(clip) for clip in clips]
    if any(duration <= fade + 0.2 for duration in durations):
        _concat_copy(clips, output)
        return

    transitions = ["fade", "smoothleft", "fade", "wipeleft"]
    args = ["ffmpeg", "-y"]
    for clip in clips:
        args.extend(["-i", str(clip)])
    filters = []
    last = len(clips) - 1
    for index in range(1, len(clips)):
        video_in = "[0:v]" if index == 1 else f"[v{index - 1}]"
        audio_in = "[0:a]" if index == 1 else f"[a{index - 1}]"
        video_out = "[vout]" if index == last else f"[v{index}]"
        audio_out = "[aout]" if index == last else f"[a{index}]"
        offset = sum(durations[:index]) - index * fade
        transition = transitions[(index - 1) % len(transitions)]
        filters.append(
            f"{video_in}[{index}:v]xfade=transition={transition}:duration={fade:.3f}:offset={offset:.3f}{video_out}"
        )
        filters.append(f"{audio_in}[{index}:a]acrossfade=d={fade:.3f}{audio_out}")
    args.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        str(output),
    ])
    _run_ffmpeg(args)


def _concat_copy(clips: List[Path], output: Path) -> None:
    concat_file = output.parent / "concat.txt"
    with open(concat_file, "w", encoding="utf-8") as handle:
        for clip in clips:
            handle.write(f"file '{clip.resolve().as_posix()}'\n")
    _run_ffmpeg([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c", "copy", str(output),
    ])


def _mix_bg_music(video: Path, music: Path, output: Path):
    """Mix a looping low-volume bed under the narration."""
    _run_ffmpeg([
        "ffmpeg", "-y",
        "-i", str(video),
        "-stream_loop", "-1", "-i", str(music),
        "-filter_complex",
        "[1:a]volume=0.12,aformat=sample_rates=48000:channel_layouts=stereo[a1];"
        "[0:a][a1]amix=inputs=2:duration=first:dropout_transition=2[a]",
        "-map", "0:v",
        "-map", "[a]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        str(output),
    ])


def _add_chapters(video: Path, chapters: List[Tuple[float, str]], total_duration: float, output: Path):
    """Add chapter markers via FFmpeg metadata."""
    meta_path = video.parent / "chapters.txt"
    lines = [";FFMETADATA1\n"]
    for i, (start, title) in enumerate(chapters):
        end = chapters[i+1][0] if i + 1 < len(chapters) else total_duration
        # TIMEBASE=1/1000 means milliseconds
        start_ms = int(start * 1000)
        end_ms = int(end * 1000)
        lines.append(
            f"[CHAPTER]\n"
            f"TIMEBASE=1/1000\n"
            f"START={start_ms}\n"
            f"END={end_ms}\n"
            f"title={title}\n"
        )
    meta_path.write_text("".join(lines), encoding="utf-8")

    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(video),
        "-i", str(meta_path),
        "-map_metadata", "1",
        "-codec", "copy",
        str(output)
    ], check=True, capture_output=True)


def _merge_srts(segments: List[Tuple[Path, float]], output: Path):
    """Merge per-scene SRTs with time offsets."""
    def parse_time(t: str) -> float:
        h, m, s = t.replace(",", ".").split(":")
        return int(h)*3600 + int(m)*60 + float(s)

    def format_time(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = seconds % 60
        return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")

    index = 1
    lines = []
    for srt_path, offset in segments:
        if not srt_path.exists():
            continue
        content = srt_path.read_text(encoding="utf-8")
        blocks = content.strip().split("\n\n")
        for block in blocks:
            parts = block.split("\n")
            if len(parts) < 3:
                continue
            times = parts[1].split(" --> ")
            if len(times) != 2:
                continue
            start = parse_time(times[0]) + offset
            end = parse_time(times[1]) + offset
            text = "\n".join(parts[2:])
            lines.append(f"{index}\n{format_time(start)} --> {format_time(end)}\n{text}\n")
            index += 1

    output.write_text("\n".join(lines), encoding="utf-8")
