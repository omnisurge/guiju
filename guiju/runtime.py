"""本地数据路径和目录时间戳，按调用读取当前环境。"""

import os
from datetime import datetime
from pathlib import Path


def default_home() -> Path:
    return Path(os.environ.get("GUIJU_HOME") or (Path.home() / ".guiju"))


def default_catalog_path() -> Path:
    return default_home() / "catalog.db"


def now() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
