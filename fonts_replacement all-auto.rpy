# 运行 scan_fonts.py 以获取游戏字体列表
define game_fonts = [
    # 在此列出需要替换的游戏内字体文件
    # 例如: "fonts/old_font.ttf",
    "xxx.ttf",
    "fonts/xxx.ttf",
]

# 手动设置替换的字体，按顺序排列
define replacement_fonts = [
    # 在此列出新的字体文件
    # 例如: "fonts/new_font.ttf",
    # 动态生成替换字体列表
    # replacement_fonts = ["tl/xxx/fonts/xxx.ttf"] * len(game_fonts)
    # replacement_fonts = (["tl/xxx/fonts/xxx.ttf"] * x ) + ["tl/xxx/fonts/xxx.ttf"] + .....
    "tl/Chinese/fonts/xxx.ttf",
    "C:/Windows/Fonts/xxx.ttf",
    ]

    
# 字体替换函数
init python:
    _original_font_replacement_map = None

    def apply_font_replacement():
        global _original_font_replacement_map

        # 检查字体列表长度
        if len(game_fonts) != len(replacement_fonts):
            raise Exception(f"game_fonts length: {len(game_fonts)}, replacement_fonts length: {len(replacement_fonts)}")

        # 首次替换前保存游戏原本的字体映射规则
        if _original_font_replacement_map is None:
            _original_font_replacement_map = (config.font_replacement_map or {}).copy()

        # 创建字体替换映射
        config.font_replacement_map = {}
        # 所有粗体和斜体的组合
        style_combinations = [
                (False, False),
                (True, False),
                (False, True),
                (True, True),
        ]
        #把上面的排列组合丢进config.font_replacement_map替换
        for old_font, new_font in zip(game_fonts, replacement_fonts):
            for bold, italic in style_combinations:
                config.font_replacement_map[old_font, bold, italic] = (new_font, bold, italic)

        # 调试：打印简易替换映射到 Ren'Py 控制台
        for old, new in config.font_replacement_map.items():
            print(f"字体替换: {old[0]} -> {new[0]}")

    def restore_font_replacement():
        # 仅在执行过替换并存在备份时回填原始映射，避免覆盖默认语言的初始配置
        if _original_font_replacement_map is not None:
            config.font_replacement_map = _original_font_replacement_map.copy()
            print("字体替换已恢复为原始映射")

#仅在特定语言进行替换
translate Chinese python:
    apply_font_replacement()
translate None python:
    restore_font_replacement()
