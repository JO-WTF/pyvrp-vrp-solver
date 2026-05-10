from __future__ import annotations

import argparse
import csv
import json
import re
import shlex
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import TypeAlias

from pyvrp_vrp_solver.discovery import list_instance_paths


CSV_COLUMNS = [
    "instance",
    "path",
    "solver",
    "time_limit_s",
    "objective",
    "status",
    "elapsed_s",
    "command",
    "error",
    "completed_at",
]

RowKey: TypeAlias = tuple[str, str, str]


OBJECTIVE_PATTERNS = [
    re.compile(r"\bobjective\s*[=:]\s*([-+]?\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"\bbest(?:\s+objective)?\s*[=:]\s*([-+]?\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"\bcost\s*[=:]\s*([-+]?\d+(?:\.\d+)?)", re.IGNORECASE),
    re.compile(r"\bcost\s+([-+]?\d+(?:\.\d+)?)(?:\s*%)?", re.IGNORECASE),
]


@dataclass(frozen=True)
class RunResult:
    objective: str
    status: str
    elapsed_s: float
    command: list[str]
    error: str


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compare pyvrp and vrp-cli solution quality over data cases.")
    parser.add_argument("--data-dir", default="data", help="Directory containing instances.")
    parser.add_argument("--csv", default="solver_comparison.csv", help="Root-level output CSV path.")
    parser.add_argument("--time-limit", type=float, default=100.0, help="Time limit per solver per instance.")
    parser.add_argument("--seed", type=int, default=0, help="Seed passed to local pyvrp runner.")
    parser.add_argument(
        "--solutions-dir",
        default=".compare_solutions/pyvrp",
        help="Directory used by local pyvrp runner for JSON outputs.",
    )
    parser.add_argument("--limit", type=int, default=0, help="Only run the first N instances. 0 means all.")
    parser.add_argument(
        "--pyvrp-command",
        default="uv run --no-sync local_run.py",
        help="Command prefix for local pyvrp runner.",
    )
    parser.add_argument(
        "--vrp-cli-command",
        default="vrp-cli solve solomon",
        help="Command prefix for vrp-cli solver.",
    )
    parser.add_argument(
        "--vrp-cli-time-flag",
        default="--max-time",
        help="Time-limit flag for vrp-cli. Use an empty string to disable.",
    )
    parser.add_argument(
        "--vrp-cli-time-style",
        choices=["separate", "equals"],
        default="equals",
        help="Pass vrp-cli time as '--flag value' or '--flag=value'.",
    )
    parser.add_argument(
        "--vrp-cli-max-generations",
        default="1000000",
        help="Value for --max-generations. Use an empty string to disable.",
    )
    parser.add_argument("--force", action="store_true", help="Rerun rows even if successful CSV rows already exist.")
    return parser


def _command_parts(command: str) -> list[str]:
    return shlex.split(command)


def _format_limit(time_limit_s: float) -> str:
    return str(int(time_limit_s)) if float(time_limit_s).is_integer() else str(time_limit_s)


def _row_key(row: dict[str, str]) -> RowKey:
    return (row.get("instance", ""), row.get("solver", ""), row.get("time_limit_s", ""))


def _load_rows(csv_path: Path) -> dict[RowKey, dict[str, str]]:
    if not csv_path.exists():
        return {}

    rows: dict[RowKey, dict[str, str]] = {}
    with csv_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            normalised = {column: row.get(column, "") for column in CSV_COLUMNS}
            rows[_row_key(normalised)] = normalised

    return rows


def _completed_keys(rows: dict[RowKey, dict[str, str]]) -> set[RowKey]:
    return {key for key, row in rows.items() if row.get("status") == "ok"}


def _write_rows(csv_path: Path, rows: dict[RowKey, dict[str, str]]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = csv_path.with_name(f"{csv_path.name}.tmp")
    with tmp_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows.values():
            writer.writerow({column: row.get(column, "") for column in CSV_COLUMNS})
        f.flush()
    tmp_path.replace(csv_path)


def _upsert_row(csv_path: Path, rows: dict[RowKey, dict[str, str]], row: dict[str, str]) -> None:
    normalised = {column: row.get(column, "") for column in CSV_COLUMNS}
    rows[_row_key(normalised)] = normalised
    _write_rows(csv_path, rows)


def _extract_objective(text: str) -> str:
    for pattern in OBJECTIVE_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            return matches[-1]

    json_objective = _extract_json_objective(text)
    if json_objective is not None:
        return json_objective

    raise ValueError("Could not parse objective from solver output.")


def _extract_json_objective(text: str) -> str | None:
    for line in reversed([line.strip() for line in text.splitlines() if line.strip()]):
        if not line.startswith("{"):
            continue
        try:
            value = json.loads(line).get("objective")
        except json.JSONDecodeError:
            continue
        if value is not None:
            return str(value)

    return None


def _run_command(command: list[str], *, timeout_s: float | None = None) -> tuple[str, str, int, float]:
    start = time.perf_counter()
    proc = subprocess.run(
        command,
        text=True,
        capture_output=True,
        timeout=timeout_s,
        check=False,
    )
    elapsed = time.perf_counter() - start
    return proc.stdout, proc.stderr, int(proc.returncode), elapsed


def _run_pyvrp(instance: str, args: argparse.Namespace) -> RunResult:
    solutions_dir = Path(args.solutions_dir)
    output_json = solutions_dir / f"{instance}.json"
    if output_json.exists():
        output_json.unlink()

    command = [
        *_command_parts(str(args.pyvrp_command)),
        instance,
        "--data-dir",
        str(args.data_dir),
        "--solutions-dir",
        str(solutions_dir),
        "--time-limit",
        _format_limit(float(args.time_limit)),
        "--seed",
        str(int(args.seed)),
    ]

    try:
        stdout, stderr, returncode, elapsed = _run_command(command)
        if returncode != 0:
            return RunResult("", "error", elapsed, command, (stderr or stdout).strip())

        if output_json.exists():
            objective = str(json.loads(output_json.read_text(encoding="utf-8"))["objective"])
        else:
            objective = _extract_objective(stdout)

        return RunResult(objective, "ok", elapsed, command, "")
    except Exception as exc:  # noqa: BLE001
        return RunResult("", "error", 0.0, command, f"{type(exc).__name__}: {exc}")


def _run_vrp_cli(path: Path, args: argparse.Namespace) -> RunResult:
    command = [*_command_parts(str(args.vrp_cli_command)), str(path)]
    time_flag = str(args.vrp_cli_time_flag)
    if time_flag:
        time_value = _format_limit(float(args.time_limit))
        if str(args.vrp_cli_time_style) == "equals":
            command.append(f"{time_flag}={time_value}")
        else:
            command.extend([time_flag, time_value])

    max_generations = str(args.vrp_cli_max_generations)
    if max_generations:
        command.append(f"--max-generations={max_generations}")

    try:
        stdout, stderr, returncode, elapsed = _run_command(command)
        output = f"{stdout}\n{stderr}".strip()
        if returncode != 0:
            return RunResult("", "error", elapsed, command, output)

        return RunResult(_extract_objective(output), "ok", elapsed, command, "")
    except Exception as exc:  # noqa: BLE001
        return RunResult("", "error", 0.0, command, f"{type(exc).__name__}: {exc}")


def _record(
    csv_path: Path,
    rows: dict[RowKey, dict[str, str]],
    path: Path,
    solver: str,
    result: RunResult,
    time_limit_s: float,
) -> None:
    _upsert_row(
        csv_path,
        rows,
        {
            "instance": path.stem,
            "path": str(path),
            "solver": solver,
            "time_limit_s": _format_limit(time_limit_s),
            "objective": result.objective,
            "status": result.status,
            "elapsed_s": f"{result.elapsed_s:.3f}",
            "command": " ".join(result.command),
            "error": result.error.replace("\n", "\\n")[:1000],
            "completed_at": datetime.now(timezone.utc).isoformat(),
        },
    )


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    csv_path = Path(args.csv)
    time_limit = float(args.time_limit)
    rows = _load_rows(csv_path)
    completed = set() if bool(args.force) else _completed_keys(rows)
    time_limit_key = _format_limit(time_limit)

    paths = list_instance_paths(args.data_dir)
    if int(args.limit) > 0:
        paths = paths[: int(args.limit)]
    if not paths:
        raise SystemExit(f"No runnable instances found in: {args.data_dir}")

    for path in paths:
        for solver in ("pyvrp", "vrp-cli"):
            key = (path.stem, solver, time_limit_key)
            if key in completed:
                print(f"skip {path.stem} {solver}")
                continue

            print(f"run  {path.stem} {solver}")
            result = _run_pyvrp(path.stem, args) if solver == "pyvrp" else _run_vrp_cli(path, args)
            _record(csv_path, rows, path, solver, result, time_limit)
            if result.status == "ok":
                completed.add(key)
                print(f"ok   {path.stem} {solver} objective={result.objective}")
            else:
                print(f"fail {path.stem} {solver}: {result.error}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
