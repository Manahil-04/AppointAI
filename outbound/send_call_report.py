"""Send saved call reports (call_reports/*.json) to the app backend.

Usage: python send_call_report.py [report.json ...]
With no arguments, sends every report in call_reports/. Reports that are
accepted are moved to call_reports/sent/.
"""

import asyncio
import glob
import json
import logging
import os
import shutil
import sys

from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from call_report import REPORT_DIR, post_report  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(message)s")


async def main(paths: list[str]) -> int:
    paths = paths or sorted(glob.glob(os.path.join(REPORT_DIR, "*.json")))
    if not paths:
        print("no saved call reports to send")
        return 0
    failed = 0
    for path in paths:
        with open(path, encoding="utf-8") as f:
            report = json.load(f)
        if await post_report(report):
            os.makedirs(os.path.join(REPORT_DIR, "sent"), exist_ok=True)
            shutil.move(path, os.path.join(REPORT_DIR, "sent", os.path.basename(path)))
            print(f"sent {os.path.basename(path)}")
        else:
            failed += 1
            print(f"FAILED {os.path.basename(path)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
