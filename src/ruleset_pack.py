"""RuleSet 导入/导出（zip）。"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any


MANIFEST_NAME = "ruleset.manifest.json"

# 参与打包/复制的规则文件后缀
RULE_SUFFIXES = frozenset({".md", ".yaml", ".yml", ".json", ".txt"})


def iter_rule_files(folder: Path) -> list[Path]:
    """遍历目录下的规则文件，跳过隐藏文件与非规则后缀。"""
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        return []
    files: list[Path] = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() not in RULE_SUFFIXES:
            continue
        files.append(path)
    return files


def copy_rule_files(source: Path, target: Path) -> list[str]:
    """把 source 下的规则文件复制到 target（保留相对路径）。返回写入的文件路径。"""
    source = source.expanduser().resolve()
    target = target.expanduser().resolve()
    written: list[str] = []
    for path in iter_rule_files(source):
        rel = path.relative_to(source)
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(path.read_bytes())
        written.append(str(dest))
    return written


def build_export_zip(
    *,
    name: str,
    node_rules: dict[str, list[str]],
    folder: Path,
) -> bytes:
    folder = folder.expanduser().resolve()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        manifest = {
            "format": "loop-ai-ruleset-v1",
            "name": name,
            "node_rules": node_rules or {},
        }
        zf.writestr(MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for path in iter_rule_files(folder):
            rel = path.relative_to(folder).as_posix()
            zf.write(path, arcname=f"files/{rel}")
    return buffer.getvalue()


def parse_import_zip(data: bytes) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        names = zf.namelist()
        if MANIFEST_NAME not in names:
            raise ValueError(f"缺少 {MANIFEST_NAME}")
        manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("manifest 格式错误")
        files: dict[str, bytes] = {}
        for name in names:
            if not name.startswith("files/") or name.endswith("/"):
                continue
            rel = name[len("files/") :]
            if not rel or ".." in Path(rel).parts:
                continue
            files[rel] = zf.read(name)
    return {
        "name": str(manifest.get("name") or "").strip() or "导入规则目录",
        "node_rules": {
            str(k): [str(item) for item in (v if isinstance(v, list) else [])]
            for k, v in (manifest.get("node_rules") or {}).items()
        },
        "files": files,
    }


def write_imported_files(folder: Path, files: dict[str, bytes]) -> list[str]:
    folder = folder.expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for rel, content in files.items():
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        written.append(str(target))
    return written
