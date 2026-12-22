"""WebGL engine: Three.js scenes as self-contained HTML pages, captured frame-exact or driven live in OBS.

Two ways to use the same page:
  1. Rendered: `evf visuals` opens the page headless in Chromium (Playwright), steps `EVF.render(t)` frame by frame
     (deterministic, any length, any fps) and pipes the frames into ffmpeg. No Playwright -> Manim fallback.
  2. Live: the page is also written to `<lesson>/recording/webgl/<scene>.html`. Add it in OBS as a Browser Source
     (the "Live WebGL + Face PiP" scene does it for you), right-click > Interact, and rotate/zoom it while you
     explain on camera. Real-time, so it is a genuine human-driven segment.

lesson.yaml:
  - type: webgl
    title: "Planets on their orbits"
    preset: orbit            # orbit | molecule | surface | bars | vectors | custom
    params: {planets: [{name: Earth, radius: 3, size: 0.35, color: "#4FA3FF", speed: 1.0}]}
    view: {distance: 12, height: 5, orbit_speed: 0.08}   # camera path (`camera:` is the face-cam layout)
    caption: "Inner planets move faster"
    # custom: `script: webgl/my_scene.js`  (export default ({THREE, scene, camera, params, colors, label}) => (t) => {})
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
from pathlib import Path

from ..util import LOG
from .engines import EngineUnavailable

THREE_VERSION = "0.170.0"
THREE_URL = f"https://unpkg.com/three@{THREE_VERSION}/build/three.module.js"
ADDONS_URL = f"https://unpkg.com/three@{THREE_VERSION}/examples/jsm/"
PRESETS = ("orbit", "molecule", "surface", "bars", "vectors", "custom")

DEFAULT_PARAMS = {
    "orbit": {"sun": {"name": "Sun", "size": 1.2, "color": "#FFC857"},
              "planets": [{"name": "Mercury", "radius": 2.2, "size": 0.18, "color": "#B8B8B8", "speed": 1.6},
                          {"name": "Venus", "radius": 3.1, "size": 0.3, "color": "#E8C07D", "speed": 1.2},
                          {"name": "Earth", "radius": 4.1, "size": 0.32, "color": "#4FA3FF", "speed": 1.0},
                          {"name": "Mars", "radius": 5.2, "size": 0.24, "color": "#E0603C", "speed": 0.8}]},
    "molecule": {"atoms": [{"el": "O", "pos": [0, 0, 0]}, {"el": "H", "pos": [0.96, 0.6, 0]}, {"el": "H", "pos": [-0.96, 0.6, 0]}],
                 "bonds": [[0, 1], [0, 2]], "scale": 2.0},
    "surface": {"expr": "Math.sin(x + t) * Math.cos(y - 0.5 * t) * Math.exp(-(x*x + y*y) / 18)", "range": 6, "height": 2.5},
    "bars": {"labels": ["A", "B", "C", "D"], "values": [3, 5, 2, 7], "grow": 0.4},
    "vectors": {"fx": "-y", "fy": "x", "range": 4, "step": 1},
}

PAGE = r"""<!doctype html>
<html><head><meta charset="utf-8"><title>__TITLE__ · edu-video-forge WebGL</title>
<style>
html,body{margin:0;height:100%;overflow:hidden;background:__INK__;font-family:Inter,"Segoe UI",-apple-system,sans-serif}
#hud{position:fixed;left:4vw;top:5vh;color:__TEXT__;pointer-events:none}
#hud .k{font:600 1.6vh "Geist Mono",monospace;letter-spacing:.12em;color:__ACCENT__;text-transform:uppercase}
#hud .t{font:700 4.4vh Geist,Inter,sans-serif;margin-top:.6vh}
#cap{position:fixed;left:50%;bottom:7vh;transform:translateX(-50%);color:__TEXT__;font:600 3vh Inter,sans-serif;
  background:#0009;padding:1vh 2vw;border-radius:1.2vh;border-left:.5vh solid __ACCENT__;pointer-events:none}
#cap:empty{display:none}
canvas{display:block}
</style>
<script type="importmap">{"imports":{"three":"__THREE__","three/addons/":"__ADDONS__"}}</script>
</head><body>
<div id="hud"><div class="k">__KICKER__</div><div class="t">__TITLE__</div></div><div id="cap">__CAPTION__</div>
<script id="evf-config" type="application/json">__CONFIG__</script>
<script type="module">
import * as THREE from "three";
const C = JSON.parse(document.getElementById("evf-config").textContent);
const capture = new URLSearchParams(location.search).has("capture");
const W = capture ? C.width : innerWidth, H = capture ? C.height : innerHeight;
const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(capture ? 1 : devicePixelRatio);
renderer.setSize(W, H);
renderer.setClearColor(C.colors.ink);
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.fog = new THREE.Fog(C.colors.ink, 30, 80);
const camera = new THREE.PerspectiveCamera(C.camera.fov || 45, W / H, 0.1, 500);
scene.add(new THREE.HemisphereLight(0xffffff, 0x202030, 0.9));
const key = new THREE.DirectionalLight(0xffffff, 1.6); key.position.set(6, 10, 8); scene.add(key);
const rim = new THREE.DirectionalLight(new THREE.Color(C.colors.accent), 0.8); rim.position.set(-8, 4, -6); scene.add(rim);

function label(text, color = C.colors.text, px = 48) {
  const c = document.createElement("canvas"), g = c.getContext("2d");
  g.font = "600 " + px + "px Inter, sans-serif";
  c.width = Math.ceil(g.measureText(text).width) + 24; c.height = px + 24;
  g.font = "600 " + px + "px Inter, sans-serif"; g.fillStyle = color; g.textBaseline = "middle"; g.fillText(text, 12, c.height / 2);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: new THREE.CanvasTexture(c), depthWrite: false}));
  s.scale.set(c.width / 100, c.height / 100, 1); return s;
}
const mat = (color, emissive = 0) => new THREE.MeshStandardMaterial({color, roughness: .45, metalness: .1,
  emissive: new THREE.Color(color), emissiveIntensity: emissive});
const fn = (args, expr) => new Function(...args, "with (Math) { return (" + expr + "); }");
const P = C.params, ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);

const builders = {
  orbit() {
    const sun = new THREE.Mesh(new THREE.SphereGeometry(P.sun.size, 48, 32), mat(P.sun.color, 1.2)); scene.add(sun);
    scene.add(new THREE.PointLight(P.sun.color, 60, 0, 1.6));
    const sl = label(P.sun.name); sl.position.set(0, P.sun.size + .6, 0); scene.add(sl);
    const ps = P.planets.map(p => {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(p.radius, .012, 8, 180), new THREE.MeshBasicMaterial({color: C.colors.muted}));
      ring.rotation.x = Math.PI / 2; scene.add(ring);
      const m = new THREE.Mesh(new THREE.SphereGeometry(p.size, 32, 24), mat(p.color, .15)); scene.add(m);
      const l = label(p.name, C.colors.text, 36); scene.add(l); return {p, m, l};
    });
    return t => ps.forEach(({p, m, l}) => { const a = t * p.speed * .6 + p.radius;
      m.position.set(Math.cos(a) * p.radius, 0, Math.sin(a) * p.radius); l.position.copy(m.position).add(new THREE.Vector3(0, p.size + .4, 0)); });
  },
  molecule() {
    const colors = {H: "#F3F6FB", O: "#FF5A5F", C: "#5A6270", N: "#4F7BFF", Cl: "#3DDC84", Na: "#B184FF"};
    const radii = {H: .28, O: .45, C: .42, N: .43, Cl: .5, Na: .55};
    const g = new THREE.Group(), s = P.scale || 1;
    const pos = P.atoms.map(a => new THREE.Vector3(...a.pos).multiplyScalar(s));
    P.atoms.forEach((a, i) => { const m = new THREE.Mesh(new THREE.SphereGeometry((radii[a.el] || .4) * s * .8, 40, 28), mat(colors[a.el] || C.colors.accent, .05));
      m.position.copy(pos[i]); g.add(m); const l = label(a.el, C.colors.text, 40); l.position.copy(pos[i]).add(new THREE.Vector3(0, 0, .9 * s)); g.add(l); });
    (P.bonds || []).forEach(([i, j]) => { const a = pos[i], b = pos[j], d = a.distanceTo(b);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(.08 * s, .08 * s, d, 16), mat(C.colors.soft));
      m.position.copy(a).add(b).multiplyScalar(.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); g.add(m); });
    scene.add(g); return t => { g.rotation.y = t * .5; g.rotation.x = Math.sin(t * .3) * .2; };
  },
  surface() {
    const f = fn(["x", "y", "t"], P.expr), R = P.range, n = 120;
    const geo = new THREE.PlaneGeometry(2 * R, 2 * R, n, n); geo.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({color: C.colors.accent, roughness: .35, side: THREE.DoubleSide, flatShading: false}));
    const wire = new THREE.LineSegments(new THREE.WireframeGeometry(geo), new THREE.LineBasicMaterial({color: C.colors.text, transparent: true, opacity: .12}));
    scene.add(m, wire); scene.add(new THREE.GridHelper(2 * R, 2 * R, C.colors.muted, C.colors.line));
    const p = geo.attributes.position;
    return t => { for (let i = 0; i < p.count; i++) p.setY(i, P.height * f(p.getX(i), p.getZ(i), t));
      p.needsUpdate = true; geo.computeVertexNormals(); wire.geometry.dispose(); wire.geometry = new THREE.WireframeGeometry(geo); };
  },
  bars() {
    const max = Math.max(...P.values), n = P.values.length, bars = [];
    P.values.forEach((v, i) => { const h = 6 * v / max, x = (i - (n - 1) / 2) * 1.6;
      const m = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), mat(i % 2 ? C.colors.accent : C.colors.soft, .08));
      m.position.x = x; scene.add(m); const l = label(P.labels[i] + "  " + v); l.position.set(x, -.6, .8); scene.add(l); bars.push({m, h}); });
    scene.add(new THREE.GridHelper(n * 2.2, n * 2, C.colors.muted, C.colors.line));
    return t => bars.forEach(({m, h}, i) => { const k = ease((t / (C.duration * P.grow)) - i * .08); m.scale.y = Math.max(.001, h * k); m.position.y = m.scale.y / 2; });
  },
  vectors() {
    const fx = fn(["x", "y", "t"], P.fx), fy = fn(["x", "y", "t"], P.fy), R = P.range, st = P.step, arrows = [];
    for (let x = -R; x <= R; x += st) for (let y = -R; y <= R; y += st) {
      const a = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(x, y, 0), .8, C.colors.accent, .25, .15);
      scene.add(a); arrows.push({a, x, y}); }
    return t => arrows.forEach(({a, x, y}) => { const v = new THREE.Vector3(fx(x, y, t), fy(x, y, t), 0); const L = v.length();
      if (L > 1e-6) { a.setDirection(v.normalize()); a.setLength(Math.min(.9, .25 + L * .2), .22, .14); } });
  },
};

let update;
if (C.preset === "custom") {
  const mod = await import(C.script);
  update = mod.default({THREE, scene, camera, params: P, colors: C.colors, label, duration: C.duration});
} else update = builders[C.preset]();
const cam = C.camera, look = new THREE.Vector3(...(cam.target || [0, 0, 0]));
let controls = null;
if (!capture && C.interactive) {
  const {OrbitControls} = await import("three/addons/controls/OrbitControls.js");
  controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.target.copy(look);
}
function place(t) {
  const a = (cam.start_angle || .6) + t * (cam.orbit_speed ?? .08) * 2 * Math.PI / 6;
  camera.position.set(Math.cos(a) * cam.distance, cam.height, Math.sin(a) * cam.distance); camera.lookAt(look);
}
function render(t) { if (!controls) place(t); update(t); renderer.render(scene, camera); }
window.EVF = {ready: true, render, duration: C.duration};
if (!capture) { place(0); const t0 = performance.now();
  const loop = () => { const t = (performance.now() - t0) / 1000; if (controls) controls.update(); update(t); renderer.render(scene, camera); requestAnimationFrame(loop); };
  loop(); }
</script></body></html>
"""


def config(scene_data: dict, title: str, colors: dict, W: int, H: int, dur: float) -> dict:
    preset = scene_data.get("preset") or ("custom" if scene_data.get("script") else "orbit")
    if preset not in PRESETS:
        raise ValueError(f"unknown webgl preset {preset!r}; one of {PRESETS}")
    cam = {"distance": 12, "height": 5, "orbit_speed": 0.08, "fov": 45, **(scene_data.get("view") or {})}
    return {"preset": preset, "params": {**DEFAULT_PARAMS.get(preset, {}), **(scene_data.get("params") or {})},
            "camera": cam, "width": W, "height": H, "duration": dur, "title": title,
            "interactive": scene_data.get("interactive", True),
            "script": f"./{Path(scene_data['script']).name}" if scene_data.get("script") else None,
            "colors": {k: colors.get(k, d) for k, d in (("ink", "#070C18"), ("accent", "#2EE8D0"), ("text", "#F3F6FB"),
                                                         ("muted", "#8A94A7"), ("soft", "#C4CCDA"), ("line", "#243044"))}}


def page(scene_data: dict, title: str, colors: dict, W: int = 1920, H: int = 1080, dur: float = 10.0,
         kicker: str = "", three_url: str | None = None, addons_url: str | None = None) -> str:
    """Self-contained HTML page (Three.js from a CDN by default; point visuals.webgl.three_url at a vendored copy
    for offline renders)."""
    c = config(scene_data, title, colors, W, H, dur)
    cfg_json = json.dumps(c).replace("</", "<\\/")
    rep = {"__TITLE__": html.escape(title), "__KICKER__": html.escape(kicker), "__CAPTION__": html.escape(scene_data.get("caption", "")),
           "__INK__": c["colors"]["ink"], "__TEXT__": c["colors"]["text"], "__ACCENT__": c["colors"]["accent"],
           "__THREE__": three_url or THREE_URL, "__ADDONS__": addons_url or ADDONS_URL, "__CONFIG__": cfg_json}
    out = PAGE
    for k, v in rep.items():
        out = out.replace(k, v)
    return out


def write_page(lesson, scene, cfg: dict, folder: Path, dur: float, colors: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    wc = (cfg.get("visuals") or {}).get("webgl") or {}
    W, H = cfg["video"]["width"], cfg["video"]["height"]
    kicker = lesson.course.title.split(":")[0] if lesson.course else lesson.title
    if scene.data.get("script"):
        sp = Path(lesson.dir) / scene.data["script"]
        if not sp.exists():
            raise FileNotFoundError(sp)
        shutil.copy2(sp, folder / sp.name)
    p = folder / f"{scene.id}.html"
    p.write_text(page(scene.data, scene.title, colors, W, H, dur, kicker, wc.get("three_url"), wc.get("addons_url")),
                 encoding="utf-8")
    return p


def chromium_args(gpu: str = "auto") -> list[str]:
    """auto: let Chromium pick (D3D11 on Windows/RTX, Metal on Apple Silicon); software: SwiftShader (CI / no GPU)."""
    base = ["--ignore-gpu-blocklist", "--enable-webgl", "--allow-file-access-from-files"]
    return base + (["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] if gpu == "software" else ["--enable-gpu-rasterization"])


def capture(html_path: Path, dur: float, fps: int, W: int, H: int, out: Path, gpu: str = "auto",
            timeout_ms: int = 60000) -> Path:
    """Frame-exact capture: open ?capture=1, call EVF.render(i / fps) per frame, screenshot, pipe PNGs to ffmpeg."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise EngineUnavailable("playwright not installed (uv sync --extra webgl; uv run playwright install chromium)") from e
    from ..util import ENV
    n = max(1, int(round(dur * fps)))
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png", "-i", "-",
           "-vf", f"scale={W}:{H},setsar=1", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out)]
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(args=chromium_args(gpu))
        except Exception as e:
            raise EngineUnavailable(f"chromium not available: {str(e)[:200]} (uv run playwright install chromium)") from e
        try:
            pg = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            pg.goto(Path(html_path).resolve().as_uri() + "?capture=1")
            pg.wait_for_function("window.EVF && window.EVF.ready === true", timeout=timeout_ms)
            ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, env=ENV)
            try:
                for i in range(n):
                    pg.evaluate("t => window.EVF.render(t)", i / fps)
                    ff.stdin.write(pg.screenshot(type="png"))
            finally:
                ff.stdin.close()
                rc = ff.wait()
            if rc:
                raise RuntimeError(f"ffmpeg exited {rc} while encoding WebGL frames")
        finally:
            browser.close()
    return out


def render(lesson, scene, cfg: dict, dur: float, out_dir: Path, W: int, H: int, fps: int, colors: dict) -> Path:
    """Write the live page for OBS (recording/webgl/) and the capture page (work), then capture it."""
    live = write_page(lesson, scene, cfg, Path(lesson.dir) / "recording" / "webgl", dur, colors)
    work_page = write_page(lesson, scene, cfg, out_dir / f"_{scene.id}_webgl", dur, colors)
    gpu = ((cfg.get("visuals") or {}).get("webgl") or {}).get("gpu", "auto")
    out = out_dir / f"{scene.id}_webgl.mp4"
    capture(work_page, dur, fps, W, H, out, gpu)
    LOG.info("%s: webgl live page for OBS Browser Source: %s", scene.id, live)
    return out
