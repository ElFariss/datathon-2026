"""Run all enabled pipeline stages outside Jupyter."""
from __future__ import annotations

import argparse
from pathlib import Path

from src.pasarpulse import PasarPulsePipeline, load_config


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--close-figures", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    config = load_config(root / args.config, project_root=root)
    pipeline = PasarPulsePipeline(config)
    print(pipeline.preflight().to_string(index=False))
    status = pipeline.run_all(close_figures=args.close_figures)
    print("\nPipeline status:\n", status.to_string(index=False))
    if pipeline.errors:
        print("\nFailed stages:", ", ".join(pipeline.errors))


if __name__ == "__main__":
    main()
