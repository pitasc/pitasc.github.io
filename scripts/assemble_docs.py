#!/usr/bin/env python3
"""Assemble the versioned pitasc documentation site.

Inputs are two built Sphinx HTML directories (ROS 1 and ROS 2). The script
copies them to ``<out>/ros1`` and ``<out>/ros2``, injects the static ROS version
switcher (and the ROS 1 -> ROS 2 notice banner when the source build did not
already render it), and writes the root redirect to the default version.
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

VERSION_SWITCHER_ROS1 = """<div class="rst-versions" data-toggle="rst-versions" role="note" aria-label="versions">
  <span class="rst-current-version" data-toggle="rst-current-version">
    <span class="fa fa-book"> Version:</span>
    ROS 1
    <span class="fa fa-caret-down"></span>
  </span>
  <div class="rst-other-versions">
    <dl>
      <dt>ROS Versions</dt>
      <dd><a href="/ros1/">ROS 1</a></dd>
      <dd><a href="/ros2/">ROS 2</a></dd>
    </dl>
  </div>
</div>
"""

VERSION_SWITCHER_ROS2 = VERSION_SWITCHER_ROS1.replace("ROS 1\n", "ROS 2\n", 1)

ROS1_BANNER = """<div class="admonition warning">
  <p class="admonition-title">ROS 1 Documentation</p>
  <p>
    You are viewing the <strong>ROS 1</strong> documentation for pitasc.
    An experimental <strong>ROS 2</strong> version is available at
    <a href="/ros2/">pitasc.github.io/ros2/</a>.
  </p>
</div>
"""

ROOT_REDIRECT = """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta http-equiv="refresh" content="0; url=./{version}/" />
    <link rel="canonical" href="https://pitasc.github.io/{version}/" />
    <title>pitasc Documentation</title>
  </head>
  <body>
    <p>Redirecting to <a href="./{version}/">pitasc documentation</a>...</p>
  </body>
</html>
"""

IGNORE = shutil.ignore_patterns(".doctrees", ".buildinfo", "__pycache__", ".DS_Store")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def inject_version_switcher(html: str, version: str) -> str:
    if 'data-toggle="rst-versions"' in html:
        return html
    switcher = VERSION_SWITCHER_ROS1 if version == "ros1" else VERSION_SWITCHER_ROS2
    match = re.search(r"</body\s*>", html, flags=re.IGNORECASE)
    if not match:
        return html + "\n" + switcher
    return html[: match.start()] + switcher + html[match.start() :]


def inject_ros1_banner(html: str) -> str:
    if "ROS 1 Documentation" in html:
        return html
    main = re.search(r'<div[^>]*\brole="main"[^>]*>', html, flags=re.IGNORECASE)
    if not main:
        main = re.search(r"<body[^>]*>", html, flags=re.IGNORECASE)
    if not main:
        return html
    return html[: main.end()] + "\n" + ROS1_BANNER + html[main.end() :]


def process_version(src: Path, dst: Path, version: str) -> int:
    if not (src / "index.html").is_file():
        raise SystemExit("missing index.html in %s" % src)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=IGNORE)

    changed = 0
    for html_file in dst.rglob("*.html"):
        original = read_text(html_file)
        updated = inject_version_switcher(original, version)
        if version == "ros1":
            updated = inject_ros1_banner(updated)
        if updated != original:
            write_text(html_file, updated)
            changed += 1
    return changed


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ros1-html", required=True, type=Path)
    parser.add_argument("--ros2-html", required=True, type=Path)
    parser.add_argument("--out", default=Path("docs"), type=Path)
    parser.add_argument("--repo-root", default=Path("."), type=Path)
    parser.add_argument(
        "--default-version",
        choices=("ros1", "ros2"),
        default="ros2",
    )
    args = parser.parse_args(argv)

    ros1_src = args.ros1_html.resolve()
    ros2_src = args.ros2_html.resolve()
    out = args.out.resolve()

    if out == Path.cwd().resolve() or out == Path("/"):
        raise SystemExit("refusing to replace %s" % out)

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    ros1_changed = process_version(ros1_src, out / "ros1", "ros1")
    ros2_changed = process_version(ros2_src, out / "ros2", "ros2")

    write_text(out / "index.html", ROOT_REDIRECT.format(version=args.default_version))

    (out / ".nojekyll").touch()
    (args.repo_root.resolve() / ".nojekyll").touch()

    print(
        "assembled %s: ros1 (%d pages patched), ros2 (%d pages patched), default=%s"
        % (out, ros1_changed, ros2_changed, args.default_version)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
