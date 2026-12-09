#!/usr/bin/env python3

import re
import subprocess
import sys


def update_version(version: str) -> None:
    try:
        subprocess.run(["uv", "version", "--", version], check=True)
    except subprocess.SubprocessError as e:
        print(f"Error: 'uv version' command failed: {e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("Error: 'uv' executable not found in PATH.", file=sys.stderr)
        sys.exit(1)

    targets = [
        (
            "src/yadisk/__init__.py",
            r'^__version__ = ["\'][0-9]+\.[0-9]+\.[0-9]+["\']$',
            fr'__version__ = "{version}"',
        ),
        (
            "docs/conf.py",
            r'^version = ["\'][0-9]+\.[0-9]+\.[0-9]+["\']$',
            fr'version = "{version}"',
        ),
    ]

    for file_path, pattern, replacement in targets:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            new_content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
            if new_content == content:
                print(f"Warning: substitution did not change file at {file_path}", file=sys.stderr)
            else:
                print(f"Set version to {version} at {file_path}")

                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)

        except FileNotFoundError:
            print(f"Error: File not found: {file_path}", file=sys.stderr)
            sys.exit(1)


def main() -> None:
    # Python's sys.argv[0] is the script name, so len == 2 means exactly 1 argument passed
    if len(sys.argv) != 2:
        print(
            "Update the current package version in relevant files.",
            file=sys.stderr,
        )
        print(f"Usage: {sys.argv[0]} x.y.z", file=sys.stderr)
        sys.exit(1)

    update_version(sys.argv[1])


if __name__ == "__main__":
    main()
