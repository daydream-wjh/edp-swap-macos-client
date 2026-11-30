#!/usr/bin/env python3
"""检查仓库结构与 Python 语法，不导入或运行任何设备代码。

- 按 docs/整理迁移清单.json 校验迁移文件的 SHA256。
- 清单里的目标文件缺失一律判失败：它记录的是"这个文件应该在这个位置"，
  缺了说明移动/改名后清单没同步，而不是"本机没这个东西"。
- 唯一允许跳过的是 .gitignore 排除的二进制（archive/backups 下的 edp-mount 等），
  它们在新克隆里本来就不存在。判定依据是路径是否匹配 EXCLUDED_BINARIES。
- 对 outputs/ work/ scripts/ 下的 .py 做 ast 语法解析。
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {"analysis-env", "exfat-upstream", "__pycache__", ".venv"}

# .gitignore 排除、因此允许在新克隆中缺失的二进制（相对仓库根的精确路径）
EXCLUDED_BINARIES = {
    "archive/backups/edp-mount.shipped-20261026-2136.bak",
    "archive/backups/修复备份-20261027/edp-mount",
    "archive/backups/修复备份-20261027/U盘原版-edp-mount",
    "archive/backups/修复备份-20261027/本机助手-edp-mount",
}


def main() -> int:
    records = json.loads((ROOT / "docs" / "整理迁移清单.json").read_text(encoding="utf-8"))
    checked = excluded = 0
    failed: list[str] = []

    for item in records:
        target = ROOT / item["to"]
        for rel, expected in item["sha256"].items():
            path = target if rel == "." else target / rel
            repo_rel = path.relative_to(ROOT).as_posix()
            if not path.exists():
                if repo_rel in EXCLUDED_BINARIES:
                    excluded += 1
                    continue
                failed.append(f"{repo_rel}: 清单记录的文件不存在（移动或改名后请更新清单）")
                continue
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual == expected:
                checked += 1
            else:
                failed.append(f"{repo_rel}: 期望 {expected}，实际 {actual}")

    parsed = 0
    for folder in ("outputs", "work", "scripts"):
        base = ROOT / folder
        if not base.exists():
            continue
        for path in base.rglob("*.py"):
            if any(part in SKIP_PARTS for part in path.parts):
                continue
            try:
                ast.parse(path.read_bytes(), filename=str(path))
            except SyntaxError as exc:
                failed.append(f"{path.relative_to(ROOT)}: 语法错误 {exc}")
            else:
                parsed += 1

    for line in failed:
        print(f"[失败] {line}", file=sys.stderr)
    print(f"迁移文件一致 {checked}，按 .gitignore 排除 {excluded}；Python 语法有效 {parsed}。")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
