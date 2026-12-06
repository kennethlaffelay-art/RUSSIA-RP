#!/usr/bin/env python3
"""Compile Attractive RP locally; never starts the game server or a database."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default="/workspace/tooling/bin/pawncc")
    parser.add_argument("--source", default="gamemodes/supreme.pwn")
    parser.add_argument("--output", default="build/gamemodes/supreme.amx")
    parser.add_argument("--log", default="reports/build.log")
    parser.add_argument("--summary", help="Default: JSON beside the build log")
    parser.add_argument("--debug", type=int, choices=range(4), default=3)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--backup-root", default="backups/build")
    args = parser.parse_args()

    source = project_path(args.source)
    output = project_path(args.output)
    log = project_path(args.log)
    summary_path = project_path(args.summary) if args.summary else log.with_suffix(".json")
    compiler = Path(args.compiler).expanduser().resolve()
    if not source.is_file() or not compiler.is_file():
        parser.error("The source and trusted compiler must exist before building.")
    if len({source, output, log, summary_path}) != 4:
        parser.error("Source, output, log and summary must be different files.")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup_root = project_path(args.backup_root) / stamp
    backups: list[str] = []
    for path in (output, log, summary_path):
        if path.exists():
            if not path.is_file() or path.is_symlink():
                parser.error(f"Refusing to overwrite a non-regular file: {path}")
            relative = path.relative_to(ROOT) if path.is_relative_to(ROOT) else Path("external") / path.name
            backup = backup_root / relative
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup)
            backups.append(str(backup))
        path.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()  # A failed compile must not leave the previous AMX as its result.

    before = sha256(source)
    includes = [ROOT / "pawno/include", ROOT / "library", ROOT / "gamemodes"]
    command = [str(compiler), str(source)]
    command.extend("-i" + str(path) for path in includes)
    command.extend(["-o" + str(output), "-d" + str(args.debug)])
    timed_out = False
    try:
        result = subprocess.run(command, cwd=source.parent, capture_output=True, timeout=args.timeout)
        stdout, stderr, exit_code = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as error:
        stdout, stderr, exit_code = error.stdout or b"", error.stderr or b"", 124
        timed_out = True
    combined = stdout + (b"\n" if stdout and stderr else b"") + stderr
    log.write_bytes(combined)
    diagnostic_text = combined.decode("cp1251", errors="replace")
    errors = re.findall(r"^.*\b(?:fatal )?error\s+\d+.*$", diagnostic_text, re.MULTILINE)
    warnings = re.findall(r"^.*\bwarning\s+\d+.*$", diagnostic_text, re.MULTILINE)
    after = sha256(source)
    source_stable = before == after
    success = exit_code == 0 and output.is_file() and source_stable
    metadata = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "command": command,
        "cwd": str(source.parent),
        "compiler": str(compiler),
        "exit_code": exit_code,
        "timed_out": timed_out,
        "success": success,
        "source": str(source),
        "source_sha256_before": before,
        "source_sha256_after": after,
        "source_unchanged_during_compile": source_stable,
        "source_encoding": "Existing source bytes are read without transcoding.",
        "include_paths": [str(path) for path in includes],
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "log": str(log),
        "backups": backups,
        "amx": None,
        "starts_server_or_database": False,
    }
    if exit_code == 0 and output.is_file():
        metadata["amx"] = {"path": str(output), "bytes": output.stat().st_size, "sha256": sha256(output)}
    summary_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"success": success, "compiler_exit": exit_code, "errors": len(errors),
                      "warnings": len(warnings), "output": str(output), "log": str(log),
                      "summary": str(summary_path)}, ensure_ascii=False))
    if not source_stable:
        print("The source changed during compilation; repeat the build after editing completes.", file=sys.stderr)
    return 0 if success else (exit_code or 2)


if __name__ == "__main__":
    raise SystemExit(main())
