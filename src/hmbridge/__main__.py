from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

from hmbridge.app import HMBridgeApplication
from hmbridge.config import ConfigError, load_config
from hmbridge.logging_setup import configure_logging


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hmbridge")
    p.add_argument("--config", type=Path, default=Path(os.getenv("HMBRIDGE_CONFIG", "config.yaml")))
    p.add_argument("--check-config", action="store_true")
    p.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    return p


async def async_main() -> int:
    args = parser().parse_args()
    try:
        cfg = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    configure_logging(args.log_level or cfg.app.log_level, cfg.app.log_file)
    if args.check_config:
        print(f"Configuration valid: {args.config}")
        return 0
    await HMBridgeApplication(cfg).run()
    return 0


def main() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    try:
        exit_code = asyncio.run(async_main())
    except KeyboardInterrupt:
        exit_code = 130

    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
