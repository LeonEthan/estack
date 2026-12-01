#!/usr/bin/env python3
"""Behavior tests for estack-runner, pr-wait, and install.sh through their CLI boundaries."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNNER_PATH = REPO_ROOT / "skills" / "setup-estack" / "scripts" / "estack-runner"
PR_WAIT_PATH = REPO_ROOT / "skills" / "babysit-pr" / "scripts" / "pr-wait"
INSTALL_SH = REPO_ROOT / "scripts" / "install.sh"


def _write_exe(directory: Path, name: str, body: str) -> Path:
    path = directory / name
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _make_fake_cli_env(root: Path, *, pi_error: bool = False, pi_sleep: float = 0.0, mutate_file: bool = False) -> dict[str, str]:
    bin_dir = root / "bin"
    bin_dir.mkdir(exist_ok=True)
    codex_home = root / "codex-home"
    codex_home.mkdir(exist_ok=True)
    (codex_home / "config.toml").write_text('model = "gpt-6.1-terra"\nmodel_reasoning_effort = "high"\n', encoding="utf-8")

    _write_exe(
        bin_dir,
        "claude",
        f"""
import json, sys
from pathlib import Path
if sys.argv[1:3] == ["auth", "status"]:
    print(json.dumps({{"loggedIn": True, "authMethod": "claude.ai"}}))
    sys.exit(0)
assert "--permission-mode" in sys.argv and "plan" in sys.argv
assert "--permission-prompts" in sys.argv and "none" in sys.argv
assert "--no-session-persistence" in sys.argv
if {mutate_file!r}:
    Path("mutated.txt").write_text("oops")
print(json.dumps({{
    "is_error": False,
    "result": "Score: 8/10\\nVERDICT: APPROVE",
    "modelUsage": {{"claude-opus-5-5": {{"costUSD": 0.05}}}},
    "usage": {{"input_tokens": 10, "output_tokens": 5}},
    "total_cost_usd": 0.05,
}}))
""",
    )

    _write_exe(
        bin_dir,
        "codex",
        """
import json, sys
from pathlib import Path
if sys.argv[1:3] == ["login", "status"]:
    print("Logged in using ChatGPT")
    sys.exit(0)
assert "-s" in sys.argv and "read-only" in sys.argv
assert "--ephemeral" in sys.argv
assert 'model_reasoning_effort="xhigh"' in sys.argv or 'model_reasoning_effort="high"' in sys.argv
out_idx = sys.argv.index("-o") + 1
Path(sys.argv[out_idx]).write_text("VERDICT: CHANGES\\nS1 [blocker] calc.py:4 wrong op.", encoding="utf-8")
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 20, "output_tokens": 10}}))
""",
    )

    _write_exe(
        bin_dir,
        "pi",
        f"""
import json, sys, time
if "--list-models" in sys.argv:
    print("provider                   model          context  max-out  thinking")
    print("openai-codex               gpt-6.1-sol    272K     128K     yes")
    print("openai-codex               gpt-6.2-sol    500K     128K     yes")
    print("cc-switch-kimi-for-coding  k3             262K     32K      yes")
    sys.exit(0)
if sys.argv[1:3] == ["auth", "check"]:
    assert "--no-refresh" in sys.argv
    prov = sys.argv[sys.argv.index("--provider") + 1]
    print(json.dumps({{"status": "ready", "provider": prov}}))
    sys.exit(0)
assert "--no-session" in sys.argv
assert "read,grep,find,ls" in sys.argv
if {pi_sleep!r} > 0:
    time.sleep({pi_sleep!r})
if {pi_error!r}:
    print(json.dumps({{
        "type": "agent_end",
        "messages": [{{"role": "assistant", "model": "k3", "stopReason": "error", "errorMessage": "401: api_key_expired", "content": []}}],
    }}))
    sys.exit(0)
print(json.dumps({{
    "type": "message_end",
    "message": {{"role": "assistant", "model": "k3", "content": [{{"type": "text", "text": "9/10 looks good"}}]}},
}}))
""",
    )

    _write_exe(
        bin_dir,
        "opencode",
        """
import sys
if sys.argv[1:3] == ["providers", "list"]:
    print("\\x1b[32m●\\x1b[0m  GitHub Copilot oauth")
    sys.exit(0)
if sys.argv[1:2] == ["models"]:
    print("\\x1b[0mgithub-copilot/gpt-5\\x1b[0m")
    sys.exit(0)
sys.exit(1)
""",
    )

    _write_exe(bin_dir, "gh", "import sys\nsys.exit(0)\n")

    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"
    env["CODEX_HOME"] = str(codex_home)
    return env


def _run_runner(args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RUNNER_PATH), *args],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )


class RunnerCliBehaviorTests(unittest.TestCase):
    def test_detect_reports_all_backends_and_strips_ansi(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = _make_fake_cli_env(Path(tmp))
            proc = _run_runner(["detect", "--json"], env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["backends"]["claude"]["authenticated"])
            self.assertEqual(data["backends"]["codex"]["default_model"], "gpt-6.1-terra")
            self.assertEqual(data["backends"]["pi"]["ready_providers"], ["cc-switch-kimi-for-coding", "openai-codex"])
            self.assertEqual(data["backends"]["opencode"]["configured_providers"], ["GitHub Copilot"])
            self.assertEqual(data["backends"]["opencode"]["models"], ["github-copilot/gpt-5"])

    def test_validate_and_resolve_enforce_strict_provider_and_schema_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _make_fake_cli_env(root)

            cfg_ok = root / "ok.md"
            cfg_ok.write_text(
                "# schema: 2\n"
                "reviewer: openai / latest Sol / xhigh\n"
                "council: claude: anthropic / latest Opus / high; pi: cc-switch-kimi-for-coding / pin: k3 / high; google / latest Gemini Neon / high (non-blocking)\n"
                "gating_bots: none\n",
                encoding="utf-8",
            )
            val_cli = _run_runner(["validate", "--mode", "cli", "--config", str(cfg_ok), "--json"], env)
            self.assertEqual(val_cli.returncode, 0, val_cli.stdout + val_cli.stderr)
            payload = json.loads(val_cli.stdout)
            self.assertEqual(payload["resolved"]["reviewer"]["backend"], "pi")
            self.assertEqual(payload["resolved"]["reviewer"]["model"], "openai-codex/gpt-6.2-sol")

            val_t3 = _run_runner(["validate", "--mode", "t3", "--config", str(cfg_ok), "--json"], env)
            self.assertEqual(val_t3.returncode, 0)
            t3_payload = json.loads(val_t3.stdout)
            self.assertEqual(t3_payload["resolved"]["reviewer"]["backend"], "t3")
            self.assertEqual(t3_payload["resolved"]["council"][0]["backend"], "claude")

            bad_cross_provider = _run_runner(["resolve", "--role", "reviewer", "--member", "pi: missing-vendor / pin: k3 / high", "--json"], env)
            self.assertEqual(bad_cross_provider.returncode, 1)

            bad_codex_sub = _run_runner(["resolve", "--role", "reviewer", "--member", "codex: openai / latest Sol / high", "--json"], env)
            self.assertEqual(bad_codex_sub.returncode, 1)

            cfg_bad = root / "bad.md"
            cfg_bad.write_text("council: inherit-parent\ngating_bots: github-actions\n", encoding="utf-8")
            val_bad = _run_runner(["validate", "--mode", "cli", "--config", str(cfg_bad), "--json"], env)
            self.assertEqual(val_bad.returncode, 1)
            self.assertEqual(len(json.loads(val_bad.stdout)["errors"]), 2)

    def test_run_reviewer_and_council_behaviors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
            env = _make_fake_cli_env(root)

            rev = _run_runner(
                ["run", "--role", "reviewer", "--repo", str(repo), "--member", "codex: openai / pin: gpt-6.1-terra / max", "--prompt", "review", "--json"],
                env,
            )
            self.assertEqual(rev.returncode, 0, rev.stdout + rev.stderr)
            rev_data = json.loads(rev.stdout)
            self.assertTrue(rev_data["ok"])
            self.assertEqual(rev_data["results"][0]["effort"], "xhigh")
            self.assertEqual(rev_data["results"][0]["verdict"], "CHANGES")

            env_err = _make_fake_cli_env(root, pi_error=True)
            pi_fail = _run_runner(
                ["run", "--role", "council", "--repo", str(repo), "--member", "pi: cc-switch-kimi-for-coding / pin: k3 / high", "--prompt", "review", "--json"],
                env_err,
            )
            self.assertEqual(pi_fail.returncode, 1)
            err_data = json.loads(pi_fail.stdout)
            self.assertIn("api_key_expired", err_data["results"][0]["error"])

            env_slow_nb = _make_fake_cli_env(root, pi_sleep=15.0)
            t0 = time.time()
            nb = _run_runner(
                [
                    "run", "--role", "council", "--repo", str(repo),
                    "--member", "claude: anthropic / latest Opus / high; pi: cc-switch-kimi-for-coding / pin: k3 / high (non-blocking)",
                    "--prompt", "review", "--json",
                ],
                env_slow_nb,
            )
            elapsed = time.time() - t0
            self.assertEqual(nb.returncode, 0, nb.stdout + nb.stderr)
            self.assertLess(elapsed, 6.0)
            nb_data = json.loads(nb.stdout)
            self.assertTrue(nb_data["ok"])
            self.assertTrue(nb_data["results"][0]["ok"])
            self.assertFalse(nb_data["results"][1]["ok"])
            self.assertIn("skipped", nb_data["results"][1]["error"])

            env_mut = _make_fake_cli_env(root, mutate_file=True)
            mut = _run_runner(
                ["run", "--role", "reviewer", "--repo", str(repo), "--member", "claude: anthropic / latest Opus / high", "--prompt", "review", "--json"],
                env_mut,
            )
            self.assertEqual(mut.returncode, 1)
            self.assertTrue(json.loads(mut.stdout)["repo_mutated"])


class PrWaitCliTests(unittest.TestCase):
    def test_pr_wait_loads_gating_bots_from_estack_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.md"
            cfg.write_text("# schema: 2\ngating_bots: github-actions\n", encoding="utf-8")
            env = dict(os.environ)
            env["ESTACK_CONFIG"] = str(cfg)
            proc = subprocess.run([sys.executable, str(PR_WAIT_PATH), "1"], env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("github-actions", proc.stdout + proc.stderr)


class InstallScriptTests(unittest.TestCase):
    def test_install_sh_sandboxed_home_all_harnesses_and_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            for rel in (".codex", ".config/opencode", ".pi/agent", ".gemini/config"):
                (home / rel).mkdir(parents=True, exist_ok=True)

            env = dict(os.environ)
            env["HOME"] = str(home)

            dry = subprocess.run([str(INSTALL_SH), "--dry-run"], env=env, capture_output=True, text=True)
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertFalse((home / ".codex" / "skills").exists())

            run1 = subprocess.run([str(INSTALL_SH)], env=env, capture_output=True, text=True)
            self.assertEqual(run1.returncode, 0, run1.stderr)
            expected_targets = [
                home / ".claude" / "skills",
                home / ".agents" / "skills",
                home / ".codex" / "skills",
                home / ".config" / "opencode" / "skills",
                home / ".pi" / "agent" / "skills",
                home / ".gemini" / "config" / "skills",
            ]
            skill_names = sorted(p.name for p in (REPO_ROOT / "skills").iterdir() if (p / "SKILL.md").exists())
            for target in expected_targets:
                for name in skill_names:
                    link = target / name
                    self.assertTrue(link.is_symlink(), f"missing symlink {link}")
                    self.assertEqual(Path(os.readlink(link)), (REPO_ROOT / "skills" / name).resolve())

            stale = home / ".claude" / "skills" / "deleted-old-skill"
            stale.symlink_to(REPO_ROOT / "skills" / "deleted-old-skill")
            run2 = subprocess.run([str(INSTALL_SH)], env=env, capture_output=True, text=True)
            self.assertEqual(run2.returncode, 0, run2.stderr)
            self.assertFalse(stale.is_symlink())

            conflict_dir = home / ".codex" / "skills" / "council"
            conflict_dir.unlink()
            conflict_dir.mkdir()
            (conflict_dir / "keep.txt").write_text("user-owned", encoding="utf-8")
            run3 = subprocess.run([str(INSTALL_SH)], env=env, capture_output=True, text=True)
            self.assertNotEqual(run3.returncode, 0)
            self.assertEqual((conflict_dir / "keep.txt").read_text(encoding="utf-8"), "user-owned")


if __name__ == "__main__":
    unittest.main()
