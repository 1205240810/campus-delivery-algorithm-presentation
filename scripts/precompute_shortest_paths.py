from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import get_all_campuses, get_campus_map  # noqa: E402


def export_campus(campus_name: str, output_dir: Path) -> Path:
    campus = get_campus_map(campus_name)
    relevant_nodes = campus.all_relevant_nodes()

    distances: dict[str, dict[str, float]] = {}
    paths: dict[str, dict[str, list[str]]] = {}
    for source in relevant_nodes:
        distances[source] = {}
        paths[source] = {}
        for target in relevant_nodes:
            distance, path = campus.graph.shortest_path(source, target)
            distances[source][target] = distance
            paths[source][target] = path

    payload = {
        "campus": campus.name,
        "gate": campus.gate,
        "dorms": campus.dorms,
        "distances_m": distances,
        "paths": paths,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{campus.name}_shortest_paths.json"
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Precompute shortest paths for campus maps.")
    parser.add_argument(
        "--campus",
        choices=["all", "npu", "cdut"],
        default="all",
        help="which campus to export",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "shortest_paths"),
        help="directory for exported json files",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()

    if args.campus == "all":
        campus_names = sorted(get_all_campuses())
    else:
        campus_names = [args.campus]

    for campus_name in campus_names:
        path = export_campus(campus_name, output_dir)
        print(f"[ok] exported {campus_name} -> {path}")


if __name__ == "__main__":
    main()
