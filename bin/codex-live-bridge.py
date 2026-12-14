#!/usr/bin/env python3
"""
Internal helper shared by codex-worker and codex-review to drive the native
interactive Codex CLI TUI inside tmux session `codex-live` and capture its
exact turn-complete result via Codex's built-in `notify` callback.
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

TMUX_SESSION = "codex-live"
RUNS_DIR = Path.home() / ".gemini" / "antigravity" / "codex_runs"


def find_tmux() -> str | None:
    return shutil.which("tmux") or (
        "/opt/homebrew/bin/tmux" if Path("/opt/homebrew/bin/tmux").is_file() else None
    )


def is_live_screen_open() -> bool:
    tmux = find_tmux()
    if not tmux:
        return False
    p = subprocess.run(
        [tmux, "has-session", "-t", TMUX_SESSION],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return p.returncode == 0


def ensure_live_screen() -> bool:
    """Create detached `codex-live` tmux session if not yet open so user can attach anytime."""
    if is_live_screen_open():
        return True
    tmux = find_tmux()
    if not tmux:
        return False
    p = subprocess.run(
        [tmux, "new-session", "-d", "-s", TMUX_SESSION, "-n", "Codex", "sleep 3600"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if p.returncode != 0:
        return False
    for opt in (
        ["mouse", "on"],
        ["history-limit", "10000"],
        ["status-style", "bg=colour236,fg=colour252"],
        ["status-left", " Codex 实时界面 "],
        ["status-right", " 鼠标滚轮可翻屏 "],
    ):
        subprocess.run(
            [tmux, "set-option", "-t", TMUX_SESSION, *opt],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return True


def run_in_live_screen(
    *,
    codex_bin: str,
    workdir: Path,
    sandbox: str,
    effort: str,
    prompt: str,
    model: str | None = None,
    resume_session_id: str | None = None,
    timeout_sec: int = 1800,
) -> tuple[int, str, str]:
    """
    Launch native interactive Codex CLI inside tmux session `codex-live` and
    block until Codex fires its `agent-turn-complete` notify hook.
    Returns: (exit_code, session_id, last_assistant_message)
    """
    tmux = find_tmux()
    if not tmux:
        raise RuntimeError("tmux is not installed.")
    if not ensure_live_screen():
        raise RuntimeError("Failed to prepare tmux session codex-live.")

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    run_tag = uuid.uuid4().hex[:10]
    prompt_file = RUNS_DIR / f"live-prompt-{run_tag}.txt"
    spec_file = RUNS_DIR / f"live-spec-{run_tag}.json"
    done_file = RUNS_DIR / f"live-done-{run_tag}.json"

    prompt_file.write_text(prompt, encoding="utf-8")

    bridge_path = str(Path(__file__).resolve())
    notify_toml = json.dumps(["python3", bridge_path, "--notify", str(done_file)])

    if resume_session_id:
        args = [
            "resume",
            "-a", "never",
            "-s", sandbox,
            "-C", str(workdir),
            "-c", f'model_reasoning_effort="{effort}"',
            "-c", f"notify={notify_toml}",
        ]
        if model:
            args.extend(["-m", model])
        args.append(resume_session_id)
    else:
        args = [
            "-a", "never",
            "-s", sandbox,
            "-C", str(workdir),
            "-c", f'model_reasoning_effort="{effort}"',
            "-c", f"notify={notify_toml}",
        ]
        if model:
            args.extend(["-m", model])

    spec = {
        "codex_bin": codex_bin,
        "args": args,
        "cwd": str(workdir),
        "prompt_file": str(prompt_file),
    }
    spec_file.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

    subprocess.run(
        [tmux, "set-option", "-t", TMUX_SESSION, "remain-on-exit", "on"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    launch_cmd = f"python3 {shlex.quote(bridge_path)} --exec {shlex.quote(str(spec_file))}"
    resp = subprocess.run(
        [tmux, "respawn-pane", "-k", "-t", f"{TMUX_SESSION}:0.0", launch_cmd],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if resp.returncode != 0:
        raise RuntimeError(f"tmux respawn-pane failed: {resp.stderr.strip()}")

    deadline = time.time() + timeout_sec
    try:
        while time.time() < deadline:
            if done_file.is_file() and done_file.stat().st_size > 0:
                raw = done_file.read_text(encoding="utf-8", errors="ignore").strip()
                try:
                    payload = json.loads(raw)
                except Exception:
                    time.sleep(0.2)
                    continue
                session_id = str(payload.get("thread-id") or resume_session_id or "")
                last_msg = str(payload.get("last-assistant-message") or "").strip()
                if last_msg.startswith('{"title":') and last_msg.endswith("}"):
                    try:
                        done_file.unlink()
                    except Exception:
                        pass
                    time.sleep(0.3)
                    continue
                return 0, session_id, last_msg

            # Check if Codex exited unexpectedly before firing notify
            pane_check = subprocess.run(
                [tmux, "display-message", "-p", "-t", f"{TMUX_SESSION}:0.0", "#{pane_dead}|#{pane_dead_status}"],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if pane_check.returncode == 0:
                parts = pane_check.stdout.strip().split("|")
                if parts and parts[0] == "1":
                    snap = subprocess.run(
                        [tmux, "capture-pane", "-t", f"{TMUX_SESSION}:0.0", "-p"],
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                    ).stdout.strip()
                    rc = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                    return (rc if rc != 0 else 1), (resume_session_id or ""), snap[-2000:]
            time.sleep(0.5)

        return 124, (resume_session_id or ""), "TIMEOUT: Codex did not finish within timeout."
    finally:
        for fp in (prompt_file, spec_file, done_file):
            try:
                if fp.exists():
                    fp.unlink()
            except Exception:
                pass


def _cli_exec(spec_path: str) -> None:
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    prompt_text = Path(spec["prompt_file"]).read_text(encoding="utf-8")
    os.chdir(spec["cwd"])
    argv = [spec["codex_bin"], *spec["args"], prompt_text]
    os.execvp(spec["codex_bin"], argv)


def _cli_notify(done_path: str, payload_json: str) -> None:
    target = Path(done_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(payload_json, encoding="utf-8")
    tmp.replace(target)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--exec":
        _cli_exec(sys.argv[2])
    elif len(sys.argv) >= 4 and sys.argv[1] == "--notify":
        _cli_notify(sys.argv[2], sys.argv[3])
    else:
        sys.stderr.write("Usage: codex-live-bridge.py (--exec <spec> | --notify <done> <json>)\n")
        sys.exit(2)
