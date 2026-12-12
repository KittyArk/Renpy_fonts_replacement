# Renpy_fonts_replacement

[简体中文](README.md) | [English](README_EN.md)

基于 Ren'Py `config.font_replacement_map` 的快速字体替换工具集，提供字体路径提取脚本与可按语言切换生效的 `.rpy` 替换模板，并在切换回默认语言时自动恢复游戏原有的字体映射规则。

## 功能特性

- **按语言动态生效**：仅在切换到指定翻译语言（默认示例为 `Chinese`）时应用字体替换；切回默认语言（`None`）时自动恢复。
- **保留原始映射规则**：首次替换前自动备份游戏原本的 `config.font_replacement_map`，切回默认语言时完整回填；若游戏以默认语言启动且未触发过替换，不会覆盖原有配置。
- **两种替换模式可选**：提供可精细区分常规/粗体/斜体/粗斜体的模板，以及一套配置覆盖全部字形的自动模板。
- **配套字体扫描工具**：提供一体化脚本 `scan_fonts.py`，支持同时从 `.rpy` 脚本引用与目录字体文件中提取并合并去重生成 `define game_fonts = [...]`，并按差异分类注释。

## 文件说明

| 文件 | 用途 | 适用场景 |
| --- | --- | --- |
| `fonts_replacement.rpy` | 精细字体替换脚本 | 需要分别为常规、粗体、斜体、粗斜体指定不同字体文件（支持填 `None` 回退） |
| `fonts_replacement all-auto.rpy` | 全自动字形映射脚本 | 只需指定一个替换字体文件，自动覆盖常规/粗体/斜体/粗斜体 4 种组合 |
| `scan_fonts.py` | 字体扫描与提取工具 | 扫描 `.rpy` 中的字体引用与目录中的 `.ttf`/`.otf`/`.ttc` 实体文件（自动精确跳过 `tl` 目录） |

## 使用方法

### 1. 提取游戏内字体列表

运行 `scan_fonts.py`（若游戏脚本或字体打包在 `.rpa` 中，需先解包后再扫描）：

- **交互式运行**：
  ```bash
  python scan_fonts.py
  ```
  按提示输入待扫描的目录路径（通常为游戏的 `game` 目录），并选择扫描模式：
  1. 同时扫描 `.rpy` 脚本引用与实体字体文件（默认，推荐）
  2. 仅扫描 `.rpy` 脚本中的字体引用
  3. 仅扫描目录中的实体字体文件

- **命令行参数运行**：
  ```bash
  python scan_fonts.py -d /path/to/game -m both -o fonts_output.rpy
  ```
  - `-d / --dir`：要扫描的目录路径
  - `-m / --mode`：`both`（默认）、`script` 或 `files`
  - `-o / --output`：输出文件路径（默认生成在脚本同目录下的 `fonts_output.rpy`）

脚本会自动统一路径分隔符为 `/`，排除 `tl` 翻译目录及注释行，在 `both` 模式下合并去重输出单个 `define game_fonts = [...]` 列表，并用注释区分「共有」「仅脚本引用」「仅实体文件」三类条目。

### 2. 选择并放置 `.rpy` 脚本

从以下两个文件中**任选其一**复制到游戏项目的 `game/` 目录（或对应语言的 `game/tl/<语言名>/` 目录）：

- `fonts_replacement.rpy`（精细控制版）
- `fonts_replacement all-auto.rpy`（全自动版）

> **注意**：请勿同时将两个 `.rpy` 文件放入同一个游戏项目中，否则两者定义的 `game_fonts`、`apply_font_replacement()` 等全局标识符会发生冲突。

### 3. 配置字体映射

将第一步提取到的字体路径填入 `game_fonts`，再按对应顺序填写替换字体路径（路径相对于游戏的 `game/` 目录，例如 `"tl/Chinese/fonts/xxx.ttf"`）。

#### 方式 A：使用 `fonts_replacement.rpy`（区分字形）

```python
define game_fonts = [
    "fonts/old_font.ttf",
]

define replacement_fonts = [
    "tl/Chinese/fonts/new_regular.ttf",
]

define replacement_bold_fonts = [
    "tl/Chinese/fonts/new_bold.ttf",  # 若无专用粗体文件可填 None
]

define replacement_italic_fonts = [
    None,  # 填 None 时由 Ren'Py 算法倾斜或使用常规字体
]

define replacement_bold_italic_fonts = [
    None,
]
```

> **提示**：`replacement_fonts`、`replacement_bold_fonts`、`replacement_italic_fonts`、`replacement_bold_italic_fonts` 四个列表的长度必须与 `game_fonts` 完全一致，否则启动时会抛出异常提示长度不匹配。

#### 方式 B：使用 `fonts_replacement all-auto.rpy`（自动全字形）

仅需配置 `game_fonts` 与 `replacement_fonts`（两者长度须一致），脚本会自动将每个字体对应的 `(False, False)`、`(True, False)`、`(False, True)`、`(True, True)` 四种粗斜体组合全部映射到目标字体：

```python
define game_fonts = [
    "fonts/old_font.ttf",
]

define replacement_fonts = [
    "tl/Chinese/fonts/new_font.ttf",
]
```

### 4. 按需修改语言标识

两个脚本默认在 `Chinese` 语言下生效、切回默认语言 `None` 时恢复：

```python
translate Chinese python:
    apply_font_replacement()

translate None python:
    restore_font_replacement()
```

如果你的翻译目录名称不是 `Chinese`（例如 `schinese`、`chinese`、`Japanese` 等），请将 `translate Chinese python:` 改为实际使用的语言名。

## 备份与恢复机制说明

- **延迟备份**：脚本不会在 `init` 阶段过早读取 `config.font_replacement_map`，而是在 `apply_font_replacement()` **首次**执行且通过列表长度校验后，再备份当时的 `(config.font_replacement_map or {}).copy()`，避免游戏自身在更晚的 `init` 块中设置的原映射丢失。
- **安全回填**：当通过 `translate None python:` 调用 `restore_font_replacement()` 时，仅在已生成备份的情况下回填原始映射副本；若游戏以默认语言 `None` 启动且尚未执行过替换，则保留原配置不做改动。
- **覆盖策略**：切换到目标语言时，脚本会清空 `config.font_replacement_map` 并仅应用当前配置的替换规则，以防原映射中残留粗体/斜体指向旧西文字体；切回默认语言时再将原始映射完整回填。

## 注意事项

- 请确保替换字体文件在游戏路径下真实存在，且字体名（含大小写与相对路径）与游戏原脚本中的写法一致。
- 如游戏内存在多种语言互相切换（例如从 `Chinese` 切换到另一翻译语言 `Japanese` 而非直接切回 `None`），请根据需要在其他语言的 `translate <语言名> python:` 块中也处理映射恢复或重置。
- 若启用了控制台调试，可在 Ren'Py 控制台查看替换与恢复日志以确认映射生效情况。

## License

本项目基于 [MIT License](LICENSE) 开源。
