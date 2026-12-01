"""CLI for EduVideoForge.

  edu-video-forge generate script.md ...      original script -> video pipeline (unchanged)
  edu-video-forge <studio command> ...        course studio: doctor, brands, new-course, write, plan, prep, voice,
                                              visuals, render, review, package, all, course build
"""
import sys
from pathlib import Path

import typer
from rich.console import Console

from .pipeline import generate_video

app = typer.Typer(help="EduVideoForge - Generate educational videos from scripts")
console = Console()

# Course-studio commands (argparse, see edu_video_forge/studio/cli.py). Routed before Typer so `generate` keeps its
# exact behaviour and flags.
STUDIO_COMMANDS = {"doctor", "brands", "new-course", "write", "plan", "prep", "voice", "visuals", "render", "review",
                   "package", "all", "course", "studio"}


@app.command()
def generate(
    script: Path = typer.Argument(..., help="Path to script (.md or .json)"),
    output: Path = typer.Option("output.mp4", "--output", "-o", help="Output video path"),
    voice: str = typer.Option("en-US-AriaNeural", "--voice", help="edge-tts voice"),
    theme: str = typer.Option("chalkboard", "--theme", help="Visual theme"),
    quality: str = typer.Option("medium", "--quality", help="low/medium/high"),
    bg_music: Path = typer.Option(None, "--bg-music", help="Optional background music file (low volume mix)"),
    no_chapters: bool = typer.Option(False, "--no-chapters", help="Skip embedding chapter markers"),
):
    """Generate video from script."""
    try:
        result = generate_video(
            script,
            output,
            voice=voice,
            theme=theme,
            quality=quality,
            bg_music=bg_music,
            add_chapters=not no_chapters,
        )
        console.print(f"[green]Success:[/green] {result}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    i = 1 if args[:1] in (["-v"], ["--verbose"]) else 0
    if len(args) > i and args[i] in STUDIO_COMMANDS:
        from .studio.cli import main as studio_main
        if args[i] == "studio":            # `edu-video-forge studio <cmd>` alias
            args.pop(i)
        sys.exit(studio_main(args))
    # Typer treats a single-command app as that command, so the documented `edu-video-forge generate script.md`
    # used to fail ("generate" was taken as the script path). Accept both forms.
    if args[:1] == ["generate"]:
        args = args[1:]
    return app(args=args)


if __name__ == "__main__":
    main()
