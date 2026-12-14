"""One-command entry point for the analysis.

Default: re-code the source workbooks if they are in data/raw/ (otherwise use the committed
data/processed/ CSVs), aggregate statistics, run the robustness analyses, render all figures,
rebuild the results section and write the paper's number macros and figure (paper/generated/).

    python src/run_pipeline.py                 # everything except data collection (about 30 s)
    python src/run_pipeline.py --fetch         # download and verify the public workbooks first
    python src/run_pipeline.py --collect       # also re-run the main pipeline benchmark (2-3 min)
    python src/run_pipeline.py --collect-extra # also re-run the B = 10,000 benchmark (about 2 min)
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report  # noqa: E402
import collector  # noqa: E402
import fetch_data  # noqa: E402
import process_data  # noqa: E402
import robustness  # noqa: E402
import visualize  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run the analysis pipeline.')
    parser.add_argument('--config', default='configs/research.yaml')
    parser.add_argument('--fetch', action='store_true', help='download the source workbooks (internet required)')
    parser.add_argument('--collect', action='store_true', help='re-collect data/raw/test_run.jsonl before analysis')
    parser.add_argument('--collect-extra', action='store_true',
                        help='re-run the supplementary B = 10,000 benchmark (data/raw/benchmark_b10000.jsonl)')
    parser.add_argument('--no-paper', action='store_true', help='skip writing paper/generated/')
    args = parser.parse_args(argv)
    started = time.perf_counter()
    cfg = process_data.load_config(args.config)
    if args.fetch:
        fetch_data.fetch(cfg)
    if args.collect:
        collector.main(['--config', args.config])
    if args.collect_extra:
        import benchmark_extra
        benchmark_extra.main()
    process_data.main(['--config', args.config])
    robustness.main(['--config', args.config])
    visualize.main(['--config', args.config])
    build_report.main(['--config', args.config])
    if not args.no_paper:
        import importlib.util
        spec = importlib.util.spec_from_file_location('make_assets', ROOT / 'paper' / 'make_assets.py')
        make_assets = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_assets)
        make_assets.main()
    print(f'pipeline finished in {time.perf_counter() - started:.1f} s')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
