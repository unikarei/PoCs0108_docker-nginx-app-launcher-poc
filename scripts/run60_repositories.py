"""Manage registered repositories on the host. Never stage files or force push."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def git(path, *args):
    return subprocess.check_output(["git", *args], cwd=path, text=True).strip()


def repositories():
    apps = json.loads((ROOT / "config/apps.json").read_text(encoding="utf-8"))
    sources = {app["app_id"]: app["source_directory"] for app in apps}
    urls = json.loads((ROOT / "config/repositories.json").read_text(encoding="utf-8"))
    for name, url in urls.items():
        path = ROOT
        if name != "launcher":
            path = (ROOT / sources[name]).resolve()
            if not path.is_relative_to(ROOT / "apps") or path == ROOT / "apps":
                raise ValueError(f"Invalid application path for {name}")
        if not url.startswith("https://github.com/"):
            raise ValueError(f"Invalid GitHub URL for {name}")
        yield name, path, url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "push", "restore"])
    action = parser.parse_args().action
    items = list(repositories())
    for name, path, url in items:
        print(f"[{name}]", flush=True)
        if action == "restore" and not path.exists():
            subprocess.run(["git", "clone", "-b", "main", url, str(path)], check=True)
        if not (path / ".git").exists() or git(path, "remote", "get-url", "origin") != url:
            raise ValueError(f"Missing repository or unexpected origin at {path}")
        print(git(path, "status", "-sb"), flush=True)
        if action == "push":
            if git(path, "remote", "get-url", "--push", "--all", "origin") != url:
                raise ValueError(f"Unexpected push destination for {name}")
            if git(path, "branch", "--show-current") != "main":
                raise ValueError(f"Switch {name} to main before push")
    if action == "push":
        for name, path, _ in items:
            print(f"Pushing committed main only: {name}", flush=True)
            subprocess.run(["git", "push", "origin", "main"], cwd=path, check=True)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
