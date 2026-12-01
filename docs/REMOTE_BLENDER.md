# Remote Blender: render 3D scenes on the Mac Studio from the Windows laptop

The laptop's RTX 3050 (4 GB) handles EEVEE logo stings and light 2D/3D clips fine. Heavy Cycles shots (lots of
geometry, volumetrics, 4K) are much faster on the Mac Studio. With the remote backend, `edu-video-forge` ships the
Blender job to the Mac over SSH, renders it there headless, and copies the frames back. Everything else (Manim,
audio, NVENC encode) stays on the laptop.

```
laptop (Windows)                                   Mac Studio (same LAN)
visuals stage ─ build job (params.json, _common.py,
                main.py or scene/x.blend + assets)
              ─ ssh: mkdir ~/evf-remote-render/<hash>   ─►
              ─ scp job.tar                              ─►  tar xf; blender -b ... (Cycles Metal / EEVEE)
              ◄─ scp frames.tar                          ◄─  tar cf frames.tar frames
              ─ ffmpeg frames -> clip, cache by <hash>
```

* **Content-hash cache:** the job key is a hash of the render settings, the script/.blend and every shipped asset.
  The finished clip is cached in `work/_cache/blender/<hash>.mp4` on the laptop (and the scene cache skips it on
  re-runs), so an unchanged scene never goes to the Mac twice.
* **Automatic fallback:** if the Mac is asleep/unreachable, SSH auth fails, Blender is missing there, or the remote
  render errors, the scene renders locally on the laptop GPU (OptiX/CUDA) instead; the build never stops.
* **No repo needed on the Mac:** the job carries its own scripts, so plain Blender is enough. (edu-mac-forge being
  there is fine but not required.)
* Uses the OpenSSH client that ships with Windows 10/11 (`ssh`, `scp`); no rsync or extra software on the laptop.

## 1. Mac Studio (once)

1. **Turn on Remote Login:** System Settings > General > Sharing > Remote Login: on. Allow access for your user.
   (Terminal alternative: `sudo systemsetup -setremotelogin on`.)
2. **Install Blender** (if not yet): `brew install --cask blender`. Path used by default:
   `/Applications/Blender.app/Contents/MacOS/Blender`.
3. **Find the address and user:** `scutil --get LocalHostName` (use `<name>.local`) or the IP in System Settings >
   Wi-Fi/Ethernet > Details; `whoami` for the user name.
4. **Keep it awake while rendering:** System Settings > Energy > "Prevent automatic sleeping when the display is
   off" (or run `caffeinate -s` during a session).
5. Optional: a fixed IP reservation for the Mac in your router so the address never changes.

See also `scripts/enable_remote_render.md` in the edu-mac-forge repo (same steps, Mac side).

## 2. Windows laptop (once)

```powershell
# OpenSSH client is built in; check:
ssh -V
# if missing (admin PowerShell):  Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0

# key pair for password-less login (press Enter for the defaults)
ssh-keygen -t ed25519 -C "laptop->mac-studio"

# copy the public key to the Mac (asks for the Mac password once)
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh you@mac-studio.local "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"

# must print the Blender version with NO password prompt
ssh you@mac-studio.local "/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --version"
```

Then in `studio.yaml` (or a course's `defaults:`):

```yaml
blender:
  backend: auto              # auto = Mac when reachable, else laptop GPU; `remote` = prefer Mac, warn on fallback
  remote:
    host: mac-studio.local   # or the Mac's IP
    user: you                # Mac short user name
    blender: /Applications/Blender.app/Contents/MacOS/Blender
    engine: CYCLES           # optional: use Cycles (Metal) on the Mac even if the lesson asks for EEVEE
```

Check it: `uv run edu-video-forge doctor --remote` (row `remote blender`).

Per run: `--blender-backend remote|auto|local`. Per scene: `backend: local` in the scene's YAML.

## What gets shipped

| scene uses | shipped |
|---|---|
| `script: logo_sting` (bundled) or your `.py` | the script + `_common.py` + params (+ `assets:` you list) |
| `blend: blender/intro.blend` | the .blend + everything in its folder (textures referenced as `//tex/...`), or exactly the `assets:` list |

Tip: in Blender use File > External Data > Pack Resources before saving, so a single .blend carries its textures.

## Alternative: Flamenco

For a bigger setup (several machines, a queue, a web UI, frame-chunking across computers) Blender's official
render manager **Flamenco** (https://flamenco.blender.org) is the standard tool: run the Manager on the Mac, Workers
on the Mac and laptop, submit from Blender's Flamenco add-on. The built-in SSH backend here is deliberately smaller:
no server to run, works from the pipeline headless, and falls back automatically.
