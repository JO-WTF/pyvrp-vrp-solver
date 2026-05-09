from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from pyvrp_vrp_solver.discovery import list_instance_paths, resolve_instance_path
from pyvrp_vrp_solver.reader import solve_instance


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Solve one VRPLIB/Solomon instance using pyvrp",
    )
    parser.add_argument(
        "instance",
        nargs="?",
        help="Instance file path or name inside data-dir. The extension may be omitted.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List runnable instances in data-dir and exit.",
    )
    parser.add_argument("--data-dir", default="data", help="Directory containing instance files")
    parser.add_argument("--solutions-dir", default="solutions", help="Where to write solution JSON files")
    parser.add_argument("--time-limit", type=float, default=10.0, help="Time limit per instance (seconds)")
    parser.add_argument("--seed", type=int, default=0, help="Random seed")
    parser.add_argument(
        "--round-func",
        default="none",
        choices=["none", "round", "trunc", "dimacs", "exact"],
        help="Optional rounding/scaling used when reading VRPLIB",
    )
    parser.add_argument("--display", action="store_true", help="Print pyvrp progress")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if bool(args.list):
        paths = list_instance_paths(args.data_dir)
        if not paths:
            raise SystemExit(f"No runnable instances found in: {args.data_dir}")

        for path in paths:
            print(path.stem)
        return 0

    if args.instance is None:
        parser.error("the following arguments are required: instance (or use --list)")

    try:
        instance_path = resolve_instance_path(str(args.instance), args.data_dir)
    except (FileNotFoundError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc

    solutions_dir = Path(args.solutions_dir)
    solutions_dir.mkdir(parents=True, exist_ok=True)

    try:
        output = solve_instance(
            instance_path,
            time_limit_s=float(args.time_limit),
            seed=int(args.seed),
            round_func=str(args.round_func),
            display=bool(args.display),
        )
    except Exception as exc:  # noqa: BLE001
        msg = (
            f"Failed to read/solve instance: {instance_path}\n"
            f"Original error: {type(exc).__name__}: {exc}"
        )
        raise SystemExit(msg) from exc

    output_path = solutions_dir / f"{instance_path.stem}.json"
    output_path.write_text(
        json.dumps(asdict(output), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{instance_path.name}: objective={output.objective} routes={output.num_routes} -> {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
