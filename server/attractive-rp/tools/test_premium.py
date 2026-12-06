#!/usr/bin/env python3
"""Run actual premium Pawn code against a disposable, socket-only InnoDB instance."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time


ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path("/workspace/tooling")
PAWN = TOOLS / "pawn"
VM_SOURCE = PAWN / "3.10.10-source/source"
MARIA = TOOLS / "mariadb/root/usr"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_logged(command: list[str], report: Path, env: dict[str, str], timeout: int = 60) -> subprocess.CompletedProcess:
    result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=timeout)
    report.write_bytes(result.stdout + b"\n" + result.stderr)
    if result.returncode:
        raise RuntimeError(f"Command failed with exit {result.returncode}; see {report}")
    return result


def main() -> int:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    reports = ROOT / "reports/test_premium" / stamp
    reports.mkdir(parents=True, exist_ok=False)
    scratch = TOOLS / "mariadb/test-runs" / stamp
    scratch.mkdir(parents=True, exist_ok=False)
    scratch.chmod(0o700)
    data, temporary, socket = scratch / "data", scratch / "tmp", scratch / "mysql.sock"
    data.mkdir(); temporary.mkdir()
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = str(MARIA / "lib/x86_64-linux-gnu") + (
        ":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    core = ROOT / "gamemodes/rrp/premium_core.inc"
    inputs = [core, ROOT / "sql/010_premium.sql", ROOT / "tools/test_premium.pwn", ROOT / "tools/test_premium_runner.c", Path(__file__).resolve()]
    inputs.extend(path for path in [ROOT / "sql/001_attractive_schema.sql", ROOT / "sql/002_fresh_world.sql"] if path.is_file())
    source_hashes = {str(path): sha(path) for path in inputs}
    summary: dict = {"generated_utc": datetime.now(timezone.utc).isoformat(), "success": False,
                     "actual_pawn_core": str(core), "input_sha256": source_hashes,
                     "database": "Disposable user-owned InnoDB, UNIX socket only, --skip-networking",
                     "scratch": str(scratch), "live_server_or_database_accessed": False}
    server = None
    try:
        runner = reports / "test_premium_runner"
        command = ["gcc", "-O2", "-fno-pie", "-no-pie", "-DAMX_DONT_RELOCATE", "-DHAVE_STDINT_H",
                   "-DHAVE_INTTYPES_H", "-DHAVE_ALLOCA_H", "-DLINUX",
                   "-I" + str(VM_SOURCE / "amx"), "-I" + str(VM_SOURCE / "linux"),
                   "-I" + str(MARIA / "include/mariadb"), str(PAWN / "amx-ansi64.c"),
                   str(ROOT / "tools/test_premium_runner.c")]
        command += [str(VM_SOURCE / path) for path in ["amx/amxaux.c", "amx/amxcore.c", "amx/amxcons.c",
                    "amx/amxstring.c", "linux/getch.c", "linux/binreloc.c"]]
        command += ["-ldl", "-l:libmariadb.so.3", "-o", str(runner)]
        run_logged(command, reports / "native-build.log", env)
        amx = reports / "test_premium.amx"
        compile_result = run_logged([str(TOOLS / "bin/pawncc"), str(ROOT / "tools/test_premium.pwn"),
                         "-i" + str(VM_SOURCE.parent / "include"),
                         "-i" + str(ROOT / "pawno/include"), "-o" + str(amx), "-d3", "-S32768"],
                         reports / "pawn-build.log", env)
        summary["pawn_compile_exit"] = compile_result.returncode
        summary["fixture_amx_sha256"] = sha(amx)
        run_logged([str(MARIA / "bin/mariadb-install-db"), "--no-defaults", "--basedir=" + str(MARIA),
                    "--datadir=" + str(data), "--auth-root-authentication-method=normal", "--skip-test-db"],
                   reports / "db-init.log", env)
        server_command = [str(MARIA / "sbin/mariadbd"), "--no-defaults", "--basedir=" + str(MARIA),
                          "--datadir=" + str(data), "--socket=" + str(socket),
                          "--pid-file=" + str(scratch / "mysql.pid"), "--tmpdir=" + str(temporary),
                          "--log-error=" + str(reports / "mariadb.log"), "--skip-networking", "--skip-name-resolve",
                          "--skip-log-bin", "--innodb-buffer-pool-size=32M", "--innodb-use-native-aio=0",
                          "--innodb-flush-log-at-trx-commit=1", "--performance-schema=OFF", "--max-connections=10"]
        server = subprocess.Popen(server_command, cwd=scratch, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        client = [str(MARIA / "bin/mariadb"), "--no-defaults", "--protocol=SOCKET", "--socket=" + str(socket),
                  "--user=root", "--batch", "--skip-column-names", "--connect-timeout=1"]
        for _ in range(150):
            if server.poll() is not None:
                raise RuntimeError("Scratch MariaDB exited during startup; see mariadb.log")
            probe = subprocess.run(client + ["-e", "SELECT 1"], env=env, capture_output=True)
            if probe.returncode == 0:
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("Scratch MariaDB socket did not become ready")

        def sql(query: str, database: str | None = None) -> str:
            command = client + (["--database=" + database] if database else []) + ["-e", query]
            result = subprocess.run(command, env=env, capture_output=True, timeout=30)
            if result.returncode:
                raise RuntimeError("Scratch SQL failed: " + result.stderr.decode(errors="replace"))
            return result.stdout.decode("utf-8", errors="replace").strip()

        def import_file(path: Path, database: str, name: str) -> None:
            content = path.read_bytes()
            try:
                content.decode("utf-8")
                charset = "utf8mb4"
            except UnicodeDecodeError:
                charset = "cp1251"
            result = subprocess.run(client + ["--database=" + database, "--default-character-set=" + charset],
                                    input=content, env=env, capture_output=True, timeout=45)
            (reports / (name + ".log")).write_bytes(result.stdout + b"\n" + result.stderr)
            if result.returncode:
                raise RuntimeError(f"Offline schema import failed: {path}; see {name}.log")

        sql("CREATE DATABASE rrp_premium_test CHARACTER SET utf8mb4")
        import_file(ROOT / "sql/010_premium.sql", "rrp_premium_test", "premium-schema")
        sql("CREATE TABLE accounts(id INT PRIMARY KEY,cash INT,donatemoney2 INT,donateadm INT,realdonate INT) ENGINE=MyISAM;"
            "INSERT INTO accounts VALUES(77,100000,2500,300,400),(88,100000,2500,300,400)", "rrp_premium_test")
        result = subprocess.run([str(runner), str(amx), str(socket)], env=env, cwd=ROOT, capture_output=True, timeout=60)
        (reports / "pawn-runtime.log").write_bytes(result.stdout + b"\n" + result.stderr)
        output = result.stdout.decode("utf-8", errors="replace")
        match = re.search(r"TEST_RESULT (\{[^\n]+\})", output)
        summary["pawn_tests"] = json.loads(match.group(1)) if match else None
        summary["pawn_runtime_exit"] = result.returncode
        if result.returncode or not match:
            raise RuntimeError("Actual Pawn premium tests failed; see pawn-runtime.log")

        schema, seed = ROOT / "sql/001_attractive_schema.sql", ROOT / "sql/002_fresh_world.sql"
        if schema.is_file() and seed.is_file():
            sql("CREATE DATABASE rrp_fresh_world_test CHARACTER SET cp1251")
            import_file(schema, "rrp_fresh_world_test", "fresh-schema")
            import_file(seed, "rrp_fresh_world_test", "fresh-seed-first")
            tables = sql("SHOW TABLES", "rrp_fresh_world_test").splitlines()
            def row_counts() -> dict[str, int]:
                return {table: int(sql("SELECT COUNT(*) FROM `" + table.replace("`", "``") + "`", "rrp_fresh_world_test"))
                        for table in tables}
            def content_hashes() -> dict[str, str]:
                return {table: hashlib.sha256("\n".join(sorted(sql("SELECT * FROM `" + table.replace("`", "``") + "`",
                        "rrp_fresh_world_test").splitlines())).encode("utf-8")).hexdigest() for table in tables}
            first = row_counts()
            first_hashes = content_hashes()
            import_file(seed, "rrp_fresh_world_test", "fresh-seed-second")
            second = row_counts()
            second_hashes = content_hashes()
            summary["fresh_world"] = {"schema_sha256": sha(schema), "seed_sha256": sha(seed), "tables": len(tables),
                                      "rows_after_first_seed": first, "rows_after_second_seed": second,
                                      "content_hashes_after_first_seed": first_hashes,
                                      "content_hashes_after_second_seed": second_hashes,
                                      "seed_idempotent": first == second and first_hashes == second_hashes}
            if first != second or first_hashes != second_hashes:
                raise RuntimeError("Fresh-world seed is not idempotent")
        summary["database_version"] = sql("SELECT VERSION()")
        summary["inputs_unchanged_during_tests"] = all(sha(Path(path)) == digest for path, digest in source_hashes.items())
        if not summary["inputs_unchanged_during_tests"]:
            raise RuntimeError("Core/schema changed during tests; repeat against settled input")
        summary["success"] = True
    except Exception as error:
        summary["error"] = str(error)
    finally:
        if server is not None and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill(); server.wait(timeout=5)
        summary["scratch_server_stopped"] = server is None or server.poll() is not None
        summary["report_directory"] = str(reports)
        summary["limitations"] = ["Actual compiled 32-cell Pawn core and its SQL executed on real scratch MariaDB/InnoDB; R39 cache/native calls are an offline adapter.", "No SA-MP server, Android rendering, payment processor or production database tested."]
        summary_text = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
        (reports / "summary.json").write_text(summary_text, encoding="utf-8")
        latest = ROOT / "reports/test_premium.json"
        if latest.exists():
            previous = TOOLS / "test-backups" / stamp / "test_premium.json"
            previous.parent.mkdir(parents=True, exist_ok=True)
            previous.write_bytes(latest.read_bytes())
        latest.write_text(summary_text, encoding="utf-8")
        print(json.dumps({"success": summary["success"], "tests": summary.get("pawn_tests"),
                          "error": summary.get("error"), "report": str(reports / "summary.json")}, ensure_ascii=False))
    return 0 if summary["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
