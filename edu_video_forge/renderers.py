"""Render different scene types to video clips."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Any
import json
import shutil
import subprocess
import sys
import tempfile
import time


def render_scene(scene: Dict[str, Any], output: Path, theme: str = "chalkboard", quality: str = "medium", work_dir: Path = None):
    scene_type = scene.get("type", "chalkboard")
    bound = {
        "hook": "HookScene",
        "slides": "SlideScene",
        "ide": "IdeScene",
        "code": "IdeScene",
        "diff": "DiffScene",
        "class-diagram": "ClassScene",
        "uml": "ClassScene",
        "diagram": "FlowScene",
        "architecture": "FlowScene",
    }
    if scene_type in bound:
        _render_bound(scene, output, quality, bound[scene_type])
    elif scene_type == "chalkboard":
        _render_chalkboard(scene, output, theme, quality)
    elif scene_type == "whiteboard":
        _render_whiteboard(scene, output, theme, quality)
    elif scene_type == "sequence":
        _render_sequence(scene, output, theme, quality)
    elif scene_type == "metrics" or scene_type == "chart":
        _render_metrics(scene, output, theme, quality)
    elif scene_type == "mermaid":
        _render_mermaid(scene, output, theme, quality, work_dir)
    elif scene_type == "terminal":
        _render_terminal(scene, output, theme, quality)
    elif scene_type == "webgl":
        _render_webgl(scene, output, work_dir)
    elif scene_type == "manim":
        _render_manim(scene, output, quality)
    else:
        _render_bound(scene, output, quality, "SlideScene")


def _render_chalkboard(scene: Dict, output: Path, theme: str, quality: str):
    """Chalkboard-style Write animation (best for students).

    Each content line is drawn on its own row: ``$$...$$`` / ``\\[...\\]`` lines become ``MathTex``,
    lines with inline ``$...$`` become ``Tex`` (text + math), the rest ``Text``. Dollar delimiters are
    never shown. Without a LaTeX install (or if a formula fails to compile) the line falls back to
    plain ``Text`` and a warning is printed. See edu_video_forge/latex.py for the expected format.
    """
    from .latex import classify_line, latex_available, strip_math_delimiters

    bg = "#1a1a1a" if theme == "chalkboard" else "#ffffff"
    text_color = "WHITE" if theme == "chalkboard" else "BLACK"
    raw = scene.get("content", "Hello World")[:500]
    rows = [classify_line(ln.strip()) + (strip_math_delimiters(ln.strip()),)
            for ln in raw.splitlines() if ln.strip()] or [("text", "Hello World", "Hello World")]
    use_tex = latex_available()
    if not use_tex and any(k != "text" for k, _, _ in rows):
        print("Warning: LaTeX (latex + dvisvgm) not found - math is drawn as plain text. "
              "Install MiKTeX / MacTeX / TeX Live for proper formulas.")

    manim_code = f'''
from manim import *

ROWS = {rows!r}
USE_TEX = {use_tex!r}


def make_row(kind, payload, plain):
    if USE_TEX and kind in ("math", "mixed"):
        try:
            mob = MathTex(payload, color={text_color}) if kind == "math" else Tex(payload, color={text_color})
            return mob.scale(1.1 if kind == "math" else 0.9)
        except Exception as e:  # LaTeX error -> readable text instead of a failed render
            print(f"Warning: LaTeX failed for {{payload!r}} ({{e}}); using plain text")
    return Text(plain if kind != "text" else payload, color={text_color}, font_size=32)


class ChalkboardScene(Scene):
    def construct(self):
        self.camera.background_color = "{bg}"
        group = VGroup(*[make_row(*r) for r in ROWS]).arrange(DOWN, buff=0.45)
        if group.width > config.frame_width - 1:
            group.scale_to_fit_width(config.frame_width - 1)
        if group.height > config.frame_height - 1:
            group.scale_to_fit_height(config.frame_height - 1)
        self.play(Write(group), run_time=3)
        self.wait(1)
'''
    _run_manim(manim_code, output, quality)


def _render_whiteboard(scene: Dict, output: Path, theme: str, quality: str):
    """Clean professional whiteboard style for experienced developers."""
    content = scene.get("content", "Concept")[:150]
    manim_code = f'''
from manim import *

class WhiteboardScene(Scene):
    def construct(self):
        self.camera.background_color = "#f8f9fa"
        title = Text("Whiteboard", font_size=28, color=DARK_BLUE).to_edge(UP)
        text = Text("{content}", font_size=36, color=BLACK)
        self.play(FadeIn(title))
        self.play(Write(text))
        self.wait(1.5)
'''
    _run_manim(manim_code, output, quality)


def _render_slides(scene: Dict, output: Path, theme: str, quality: str):
    """Professional slide-style scene (title + bullets / content)."""
    content = scene.get("content", "Key Point").replace("\n", "\\n")
    manim_code = f'''
from manim import *

class SlideScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"  # GitHub dark
        title = Text("Professional Slide", font_size=40, color=WHITE).to_edge(UP)
        body = Text("{content}", font_size=28, color=GREY_A, line_spacing=1.2)
        body.next_to(title, DOWN, buff=0.8)
        self.play(FadeIn(title))
        self.play(Write(body))
        self.wait(2)
'''
    _run_manim(manim_code, output, quality)


def _render_diagram(scene: Dict, output: Path, theme: str, quality: str):
    """Architecture / system diagram with boxes and arrows."""
    content = scene.get("content", "")
    # Basic content-driven labels if provided
    lines = [l.strip() for l in content.splitlines() if l.strip()][:3]
    labels = lines or ["Client", "API Gateway", "Database"]
    while len(labels) < 3:
        labels.append(labels[-1])

    manim_code = f'''
from manim import *

class DiagramScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"
        client = Rectangle(width=2.5, height=1.2, color=BLUE).shift(LEFT*3)
        api = Rectangle(width=2.5, height=1.2, color=GREEN).shift(ORIGIN)
        db = Rectangle(width=2.5, height=1.2, color=ORANGE).shift(RIGHT*3)
        t1 = Text("{labels[0]}", font_size=24).move_to(client)
        t2 = Text("{labels[1]}", font_size=24).move_to(api)
        t3 = Text("{labels[2]}", font_size=24).move_to(db)
        arrow1 = Arrow(client.get_right(), api.get_left(), buff=0.1)
        arrow2 = Arrow(api.get_right(), db.get_left(), buff=0.1)
        self.play(Create(client), Write(t1))
        self.play(Create(arrow1))
        self.play(Create(api), Write(t2))
        self.play(Create(arrow2))
        self.play(Create(db), Write(t3))
        self.wait(1.5)
'''
    _run_manim(manim_code, output, quality)


def _render_sequence(scene: Dict, output: Path, theme: str, quality: str):
    """Animated sequence-style diagram (actors + messages). Content-driven labels."""
    content = scene.get("content", "")
    lines = [l.strip() for l in content.splitlines() if l.strip()]
    actors = [l.split("->")[0].strip() for l in lines if "->" in l] or ["Client", "API Gateway", "Service"]
    # Simple: take first few unique
    unique = []
    for a in actors:
        if a not in unique:
            unique.append(a)
    actors = (unique + ["Actor"] * 3)[:3]

    manim_code = f'''
from manim import *

class SequenceScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"
        client = Text("{actors[0]}", font_size=28).shift(LEFT*4 + UP*2)
        gateway = Text("{actors[1]}", font_size=28).shift(ORIGIN + UP*2)
        service = Text("{actors[2]}", font_size=28).shift(RIGHT*4 + UP*2)
        line1 = Line(client.get_bottom(), client.get_bottom() + DOWN*3, color=GREY)
        line2 = Line(gateway.get_bottom(), gateway.get_bottom() + DOWN*3, color=GREY)
        line3 = Line(service.get_bottom(), service.get_bottom() + DOWN*3, color=GREY)
        msg1 = Arrow(client.get_bottom() + DOWN*0.5, gateway.get_bottom() + DOWN*0.5, color=YELLOW)
        msg2 = Arrow(gateway.get_bottom() + DOWN*1.5, service.get_bottom() + DOWN*1.5, color=GREEN)
        self.play(Write(client), Write(gateway), Write(service))
        self.play(Create(line1), Create(line2), Create(line3))
        self.play(Create(msg1))
        self.play(Create(msg2))
        self.wait(1.5)
'''
    _run_manim(manim_code, output, quality)


def _render_metrics(scene: Dict, output: Path, theme: str, quality: str):
    """Animated metrics / bar chart growth."""
    manim_code = '''
from manim import *

class MetricsScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"
        chart = BarChart(
            values=[10, 20, 30, 40],
            bar_names=["Q1", "Q2", "Q3", "Q4"],
            y_range=[0, 50, 10],
            y_length=5,
            x_length=8,
        )
        self.play(Create(chart))
        self.wait(0.5)
        self.play(chart.animate.change_bar_values([15, 35, 45, 50]), run_time=2)
        labels = chart.get_bar_labels(font_size=24)
        self.play(Create(labels))
        self.wait(1)
'''
    _run_manim(manim_code, output, quality)


def _render_mermaid(scene: Dict, output: Path, theme: str, quality: str, work_dir: Path):
    """Mermaid diagram support: save .mmd and approximate with Manim diagram."""
    content = scene.get("content", "graph TD; A-->B; B-->C;")
    mmd_path = (work_dir or Path(".")) / "diagram.mmd"
    mmd_path.write_text(content)
    print(f"Mermaid source saved to {mmd_path} (render with mermaid-cli or online)")
    # Fallback to architecture diagram animation
    _render_diagram(scene, output, theme, quality)


def _render_terminal(scene: Dict, output: Path, theme: str, quality: str):
    """Animated terminal / CLI session."""
    content = scene.get("content", "$ git status\nOn branch main").replace("\n", "\\n")
    manim_code = f'''
from manim import *

class TerminalScene(Scene):
    def construct(self):
        self.camera.background_color = "#1e1e1e"
        terminal = Rectangle(width=10, height=5, color=GREY, fill_opacity=0.9)
        prompt = Text("{content}", font="Monospace", font_size=22, color=GREEN).scale(0.8)
        prompt.move_to(terminal)
        self.play(Create(terminal))
        self.play(AddTextLetterByLetter(prompt), run_time=3)
        self.wait(1)
'''
    _run_manim(manim_code, output, quality)


def _render_diff(scene: Dict, output: Path, theme: str, quality: str):
    """Before/After code comparison (side-by-side)."""
    manim_code = '''
from manim import *

class DiffScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"
        before = Code(code="def old():\n    return 1", language="python", font_size=20).shift(LEFT*2.5)
        after = Code(code="def new():\n    return 2", language="python", font_size=20).shift(RIGHT*2.5)
        label1 = Text("Before", color=RED).next_to(before, UP)
        label2 = Text("After", color=GREEN).next_to(after, UP)
        self.play(FadeIn(label1), Create(before))
        self.play(FadeIn(label2), Create(after))
        self.wait(2)
'''
    _run_manim(manim_code, output, quality)


def _render_class_diagram(scene: Dict, output: Path, theme: str, quality: str):
    """UML-style class diagram for Design Patterns (inheritance, composition). Content can supply class names."""
    content = scene.get("content", "")
    # Very light parsing: look for known pattern keywords or use defaults
    title = "Strategy Pattern" if "strategy" in content.lower() else "Class Diagram"

    manim_code = f'''
from manim import *

class ClassDiagramScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"
        title = Text("{title}", font_size=36, color=WHITE).to_edge(UP)
        self.play(FadeIn(title))

        # Context / Strategy interface
        context = VGroup(
            Rectangle(width=3.2, height=2.2, color=BLUE, fill_opacity=0.1),
            Text("Context", font_size=28, color=WHITE).shift(UP*0.6),
            Text("strategy: Strategy", font_size=20, color=GREY_A).shift(DOWN*0.1),
            Text("+execute()", font_size=20, color=GREY_A).shift(DOWN*0.6),
        ).shift(LEFT*3.5 + DOWN*0.5)

        strategy = VGroup(
            Rectangle(width=3.2, height=1.8, color=GREEN, fill_opacity=0.1),
            Text("<<interface>>", font_size=18, color=YELLOW).shift(UP*0.5),
            Text("Strategy", font_size=28, color=WHITE),
            Text("+execute()", font_size=20, color=GREY_A).shift(DOWN*0.5),
        ).shift(RIGHT*0.5 + UP*0.7)

        concrete_a = VGroup(
            Rectangle(width=2.8, height=1.6, color=ORANGE, fill_opacity=0.1),
            Text("ConcreteA", font_size=24, color=WHITE).shift(UP*0.3),
            Text("+execute()", font_size=18, color=GREY_A).shift(DOWN*0.4),
        ).shift(RIGHT*3.8 + DOWN*1.3)

        concrete_b = VGroup(
            Rectangle(width=2.8, height=1.6, color=PURPLE, fill_opacity=0.1),
            Text("ConcreteB", font_size=24, color=WHITE).shift(UP*0.3),
            Text("+execute()", font_size=18, color=GREY_A).shift(DOWN*0.4),
        ).shift(RIGHT*3.8 + DOWN*3.3)

        # Inheritance arrows (hollow triangle)
        arrow_a = Arrow(concrete_a.get_top(), strategy.get_bottom() + RIGHT*1.2, color=WHITE, buff=0.15, tip_length=0.2)
        arrow_b = Arrow(concrete_b.get_top(), strategy.get_bottom() + RIGHT*0.4, color=WHITE, buff=0.15, tip_length=0.2)

        # Composition
        comp_arrow = Arrow(context.get_right(), strategy.get_left(), color=YELLOW, buff=0.2)

        self.play(FadeIn(context))
        self.play(FadeIn(strategy))
        self.play(Create(comp_arrow))
        self.play(FadeIn(concrete_a), FadeIn(concrete_b))
        self.play(Create(arrow_a), Create(arrow_b))
        self.wait(2)
'''
    _run_manim(manim_code, output, quality)


def _render_code(scene: Dict, output: Path, theme: str, quality: str):
    code = scene.get("content", "print('hello')")
    manim_code = f'''
from manim import *

class CodeScene(Scene):
    def construct(self):
        self.camera.background_color = "#0d1117"
        code = Code(
            code="""{code}""",
            language="python",
            font="Monospace",
            font_size=22,
            background="window",
        )
        self.play(Create(code), run_time=2)
        self.wait(1.5)
'''
    _run_manim(manim_code, output, quality)


def _render_webgl(scene: Dict, output: Path, work_dir: Path):
    """Generate Three.js HTML for interactive-style concept explanations."""
    html = '''<!DOCTYPE html>
<html>
<head><title>WebGL Concept</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
</head>
<body style="margin:0;background:#111">
<script>
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(75, window.innerWidth/window.innerHeight, 0.1, 1000);
const renderer = new THREE.WebGLRenderer();
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);
const geometry = new THREE.BoxGeometry();
const material = new THREE.MeshBasicMaterial({color: 0x00ff00});
const cube = new THREE.Mesh(geometry, material);
scene.add(cube);
camera.position.z = 5;
function animate() {
  requestAnimationFrame(animate);
  cube.rotation.x += 0.01;
  cube.rotation.y += 0.01;
  renderer.render(scene, camera);
}
animate();
</script>
</body>
</html>'''
    html_path = (work_dir or Path(".")) / "webgl_scene.html"
    html_path.write_text(html)
    print(f"WebGL HTML generated at {html_path}")


def _render_manim(scene: Dict, output: Path, quality: str):
    code = scene.get("content", "")
    if "class" not in code:
        code = f"from manim import *\n\nclass CustomScene(Scene):\n    def construct(self):\n        {code}"
    _run_manim(code, output, quality)


def _render_bound(scene: Dict, output: Path, quality: str, class_name: str):
    """Render a payload-driven scene. The driver defines the Scene subclass itself.

    Manim only picks classes defined in the file it is given, so the renderer
    function is called from a local subclass. The lesson text stays in JSON.
    """
    payload = {
        "type": scene.get("type"),
        "title": scene.get("title") or "",
        "kicker": scene.get("kicker") or "",
        "file": scene.get("file") or "Main.java",
        "language": scene.get("language") or "java",
        "content": scene.get("content") or "",
        "duration": float(scene.get("duration") or 0),
    }
    payload_path = output.with_suffix(".payload.json")
    payload_path.parent.mkdir(parents=True, exist_ok=True)
    payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    forge_root = str(Path(__file__).resolve().parents[1])
    code = f"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, {forge_root!r})
os.environ["EDU_FORGE_PAYLOAD"] = {str(payload_path.resolve())!r}
from manim import Scene
from edu_video_forge.scenes_manim import RENDERERS

class {class_name}(Scene):
    def construct(self):
        payload = json.loads(Path(os.environ["EDU_FORGE_PAYLOAD"]).read_text(encoding="utf-8"))
        RENDERERS[{class_name!r}](self, payload)
"""
    _run_manim(code, output, quality)


def _run_manim(code: str, output: Path, quality: str, max_retries: int = 2):
    """Run Manim with simple retry on failure."""
    qflag = {"low": "-ql", "medium": "-qm", "high": "-qh"}.get(quality, "-qm")
    for attempt in range(max_retries + 1):
        with tempfile.TemporaryDirectory() as tmp:
            py_file = Path(tmp) / "scene.py"
            py_file.write_text(code, encoding="utf-8")
            try:
                subprocess.run(
                    [sys.executable, "-m", "manim", qflag, "--disable_caching", str(py_file), "-o", str(output.stem)],
                    cwd=tmp, check=True, capture_output=True, text=True
                )
                media = list(Path(tmp).rglob("*.mp4"))
                if media:
                    shutil.move(str(media[0]), str(output))  # works across filesystems (/tmp vs project)
                    return
                raise RuntimeError("Manim finished without an mp4")
            except subprocess.CalledProcessError as e:
                err = (e.stderr or str(e))[-1500:]
                print(f"Manim attempt {attempt+1} failed: {err}")
                if attempt == max_retries:
                    raise RuntimeError(err) from e
                time.sleep(1)
            except Exception:
                if attempt == max_retries:
                    raise
                time.sleep(1)
