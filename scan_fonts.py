"""Ren'Py 字体路径提取与扫描工具。

同时支持两种扫描方式：
1. 扫描 .rpy 脚本中的字体路径引用（字符串与 {font=...} 标签）。
2. 扫描目录中的 .ttf / .otf / .ttc 实体字体文件。

输出标准 `define game_fonts = [...]` 格式，并在混合模式下用注释标出差异项。
"""

import argparse
import json
import os
import posixpath
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# 支持的字体文件扩展名（小写）
FONT_EXTENSIONS = (".ttf", ".otf", ".ttc")

# 匹配 .rpy 中常见的字体引用：
# 1) {font=...} 文本标签（允许可选空白与引号）
# 2) 双引号或单引号包裹的字体路径（禁止跨行与花括号，避免跨标签吞并）
FONT_REF_PATTERN = re.compile(
    r"""
    \{font\s*=\s*["']?([^"'{}\r\n]+?\.(?:otf|ttf|ttc))["']?\s*\}
    | "([^"{}\r\n]+?\.(?:otf|ttf|ttc))"
    | '([^'{}\r\n]+?\.(?:otf|ttf|ttc))'
    """,
    re.IGNORECASE | re.VERBOSE,
)

# 扫描时跳过的目录名（全小写精确匹配，避免误伤 title/battle 等名称含 tl 的目录）
IGNORED_DIR_NAMES = {"tl", ".git", "__pycache__"}


def normalize_font_path(raw_path: str) -> str:
    """规范化字体路径为 Ren'Py 惯用的 POSIX 相对路径。"""
    cleaned = raw_path.strip().strip("\"'")
    if not cleaned:
        return ""
    # 统一将 Windows 反斜杠转换为正斜杠，防止写入 .rpy 字符串后触发转义错误
    posix_path = cleaned.replace("\\", "/")
    normalized = posixpath.normpath(posix_path)
    if normalized == ".":
        return ""
    return normalized


def should_skip_dir(dir_name: str) -> bool:
    """判断目录是否应在遍历时跳过。"""
    return dir_name.lower() in IGNORED_DIR_NAMES


def extract_fonts_from_scripts(
    source_dir: Path,
    exclude_files: Optional[Set[Path]] = None,
) -> Set[str]:
    """扫描目录中所有 .rpy 脚本，提取被引用的字体路径。"""
    fonts: Set[str] = set()
    excluded = {p.resolve() for p in (exclude_files or set())}

    for root, dirs, files in os.walk(source_dir):
        dirs[:] = [d for d in dirs if not should_skip_dir(d)]

        for file_name in files:
            if not file_name.lower().endswith(".rpy"):
                continue

            file_path = Path(root) / file_name
            if file_path.resolve() in excluded:
                continue

            try:
                with open(file_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                    for line in f:
                        # 跳过整行注释，避免提取被注释掉的示例字体
                        if line.lstrip().startswith("#"):
                            continue

                        for match in FONT_REF_PATTERN.finditer(line):
                            raw_font = next((g for g in match.groups() if g), "")
                            # 过滤 Ren'Py 插值表达式（如 "[font_var].ttf"）
                            if "[" in raw_font or "]" in raw_font:
                                continue

                            normalized = normalize_font_path(raw_font)
                            if normalized:
                                fonts.add(normalized)
            except OSError as exc:
                print(f"读取脚本 {file_path} 时出错: {exc}")

    return fonts


def scan_font_files(source_dir: Path) -> Set[str]:
    """扫描目录中的实体字体文件，返回相对于 source_dir 的 POSIX 路径集合。"""
    fonts: Set[str] = set()

    for root, dirs, files in os.walk(source_dir):
        dirs[:] = [d for d in dirs if not should_skip_dir(d)]

        for file_name in files:
            if not file_name.lower().endswith(FONT_EXTENSIONS):
                continue

            file_path = Path(root) / file_name
            rel_path = os.path.relpath(file_path, source_dir)
            normalized = normalize_font_path(rel_path)
            if normalized:
                fonts.add(normalized)

    return fonts


def format_game_fonts_rpy(
    mode: str,
    script_fonts: Set[str],
    file_fonts: Set[str],
) -> Tuple[str, Dict[str, int]]:
    """生成 define game_fonts 内容及统计计数。"""
    lines: List[str] = [f"# 由 scan_fonts.py 自动生成（模式: {mode}）"]

    def append_entries(items: List[str], heading: Optional[str] = None) -> None:
        if not items:
            return
        if heading:
            lines.append(f"    # {heading}")
        for font in items:
            lines.append(f"    {json.dumps(font, ensure_ascii=False)},")

    if mode == "both":
        both_fonts = sorted(script_fonts & file_fonts)
        script_only = sorted(script_fonts - file_fonts)
        file_only = sorted(file_fonts - script_fonts)
        total = len(both_fonts) + len(script_only) + len(file_only)

        lines.append(
            f"# 共计 {total} 个去重字体路径"
            f"（共有: {len(both_fonts)}，仅脚本引用: {len(script_only)}，仅实体文件: {len(file_only)}）"
        )
        lines.append("define game_fonts = [")
        append_entries(both_fonts, f"--- 脚本引用与实体文件共有 ({len(both_fonts)}) ---")
        if both_fonts and (script_only or file_only):
            lines.append("")
        append_entries(
            script_only,
            f"--- 仅在 .rpy 脚本中引用 ({len(script_only)})"
            "（可能为引擎内置字体、未解包资源或失效路径） ---",
        )
        if script_only and file_only:
            lines.append("")
        append_entries(
            file_only,
            f"--- 仅目录中存在实体文件 ({len(file_only)})"
            "（可能为动态加载或未被脚本直接引用） ---",
        )
        lines.append("]")

        stats = {
            "total": total,
            "both": len(both_fonts),
            "script_only": len(script_only),
            "file_only": len(file_only),
        }
    elif mode == "script":
        ordered = sorted(script_fonts)
        lines.append(f"# 共计 {len(ordered)} 个脚本引用字体")
        lines.append("define game_fonts = [")
        append_entries(ordered)
        lines.append("]")
        stats = {"total": len(ordered)}
    else:
        ordered = sorted(file_fonts)
        lines.append(f"# 共计 {len(ordered)} 个实体字体文件")
        lines.append("define game_fonts = [")
        append_entries(ordered)
        lines.append("]")
        stats = {"total": len(ordered)}

    return "\n".join(lines) + "\n", stats


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="扫描 Ren'Py 项目的脚本字体引用或实体字体文件，生成 game_fonts 列表。"
    )
    parser.add_argument(
        "-d",
        "--dir",
        dest="source_dir",
        help="要扫描的目录路径（通常为游戏的 game 目录）",
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=["both", "script", "files"],
        help="扫描模式：both=两者合并（默认），script=仅脚本引用，files=仅实体字体文件",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output_file",
        help="输出文件路径（默认写入脚本同目录下的 fonts_output.rpy）",
    )
    return parser.parse_args()


def resolve_inputs(args: argparse.Namespace) -> Tuple[Path, str, Path]:
    """解析命令行参数；未传入目录时进入交互式输入。"""
    is_interactive = not args.source_dir
    raw_dir = args.source_dir or input("请输入要扫描的目录路径（通常为游戏的 game 目录）: ")
    # 兼容终端拖拽文件夹时自带的空格与首尾引号
    cleaned_dir = raw_dir.strip().strip("\"'")
    if not cleaned_dir:
        raise ValueError("目录路径不能为空")
    source_dir = Path(cleaned_dir)

    mode = args.mode
    if not mode:
        if is_interactive:
            print("请选择扫描模式:")
            print("  1. 同时扫描 .rpy 脚本引用与实体字体文件（推荐，默认）")
            print("  2. 仅扫描 .rpy 脚本中的字体引用")
            print("  3. 仅扫描目录中的实体字体文件")
            choice = input("请输入选项编号 [1/2/3] (直接回车默认 1): ").strip()
            mode_map = {"": "both", "1": "both", "2": "script", "3": "files"}
            mode = mode_map.get(choice, "")
            if not mode:
                raise ValueError(f"无效的选项: {choice}")
        else:
            mode = "both"

    if args.output_file:
        cleaned_output = args.output_file.strip().strip("\"'")
        if not cleaned_output:
            raise ValueError("输出文件路径不能为空")
        output_path = Path(cleaned_output)
    else:
        output_path = Path(__file__).resolve().parent / "fonts_output.rpy"

    return source_dir, mode, output_path


def main() -> int:
    """程序入口。"""
    args = parse_args()
    try:
        source_dir, mode, output_path = resolve_inputs(args)
    except ValueError as exc:
        print(f"参数错误: {exc}")
        return 1

    if not source_dir.is_dir():
        print(f"错误: {source_dir} 不是有效的目录路径")
        return 1

    script_fonts: Set[str] = set()
    file_fonts: Set[str] = set()

    if mode in ("both", "script"):
        script_fonts = extract_fonts_from_scripts(source_dir, exclude_files={output_path})
    if mode in ("both", "files"):
        file_fonts = scan_font_files(source_dir)

    content, stats = format_game_fonts_rpy(mode, script_fonts, file_fonts)

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
    except OSError as exc:
        print(f"写入输出文件 {output_path} 时出错: {exc}")
        return 1

    if mode == "both":
        print(
            f"扫描完成，共输出 {stats['total']} 个字体路径到 {output_path}"
            f"（共有 {stats['both']}，仅脚本引用 {stats['script_only']}，仅实体文件 {stats['file_only']}）"
        )
    else:
        print(f"扫描完成，共输出 {stats['total']} 个字体路径到 {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
