#!/usr/bin/env python3
"""检测 daed 上游是否发布新版本，并决定本次 Actions 是否需要构建。

由 .github/workflows/build-fpk.yml 的 detect job 调用。
结果写入 $GITHUB_OUTPUT（本地直接运行时打印到终端）：

  version        上游 release tag，例如 v2.1.1
  pkg_version    不带 v 的版本号，例如 2.1.1
  should_build   true / false
  is_new         相对 fpk/manifest 当前版本是否为新版本（true / false）
"""

import json
import os
import re
import urllib.request
from pathlib import Path

UPSTREAM_REPO = "daeuniverse/daed"
REQUIRED_ASSETS = (
    "installer-daed-linux-arm64.deb",
    "installer-daed-linux-x86_64.deb",
)
MANIFEST = Path("fpk/manifest")


def api(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "daed-fpk-builder",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def current_version() -> str:
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^version\s*=\s*(\S+)\s*$", line)
        if m:
            return m.group(1).strip()
    raise SystemExit("fpk/manifest 中没有找到 version 字段")


def fetch_release(tag: str | None = None) -> dict:
    if tag:
        url = f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/tags/{tag}"
    else:
        url = f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/latest"
    return api(url)


def check_assets(release: dict) -> None:
    names = {a.get("name", "") for a in release.get("assets", [])}
    missing = [n for n in REQUIRED_ASSETS if n not in names]
    if missing:
        raise SystemExit(
            f"上游 {release.get('tag_name')} 缺少打包所需资产: {', '.join(missing)}"
        )


def write_outputs(values: dict) -> None:
    lines = [f"{k}={v}" for k, v in values.items()]
    out_path = os.environ.get("GITHUB_OUTPUT")
    if out_path:
        with open(out_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> None:
    event = os.environ.get("GITHUB_EVENT_NAME", "local")
    requested = (os.environ.get("REQUESTED_VERSION") or "").strip()
    cur = current_version()
    print(f"当前 fpk/manifest 版本: {cur}（触发事件: {event}）")

    release = None
    should_build = True

    if requested:
        version = requested if requested.startswith("v") else f"v{requested}"
        print(f"手动指定版本: {version}")
        release = fetch_release(version)
    elif event in ("schedule", "workflow_dispatch"):
        release = fetch_release()
        version = release["tag_name"]
        pkg = version.lstrip("v")
        should_build = pkg != cur
        if should_build:
            print(f"检测到上游新版本: {version}（当前 {cur}），将构建并发布")
        else:
            print(f"上游最新版本 {version} 与当前 manifest 一致，无需构建")
    elif event == "push":
        version = f"v{cur}"
        print(f"push 触发，使用 manifest 版本: {version}")
    else:
        version = f"v{cur}"
        print(f"本地运行，使用 manifest 版本: {version}")

    if release is not None:
        check_assets(release)

    pkg = version.lstrip("v")
    write_outputs(
        {
            "version": version,
            "pkg_version": pkg,
            "should_build": "true" if should_build else "false",
            "is_new": "true" if pkg != cur else "false",
        }
    )


if __name__ == "__main__":
    main()