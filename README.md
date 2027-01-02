# 曜石霓虹 · 推箱子

![曜石霓虹推箱子宣传画](霓虹钢铁工坊：兔司令出击.png)

![兔司令创意宣传画](宣传画/兔司令_创意带字宣传画.jpg)

基于 Pygame-CE 的中文桌面推箱子游戏，包含 Original 50 关和熔岩核心、深海遗迹、深空矩阵、钢铁工坊四套主题。Windows 标题栏、任务栏和桌面快捷方式使用统一的能量箱图标。

## 启动

双击 `start_game.bat`，或运行

```powershell
python -m pip install -r requirements.txt
python main.py
```

启动后可新建用户档案、管理和切换档案、继续游戏或退出。每个档案独立保存当前棋盘和最佳步数，移动后自动保存。删除档案需要确认。

方向键移动，Z 撤销，R 重置，Esc 打开关卡列表，T 切换主题，M 打开主菜单，F11 切换全屏。
关卡列表支持方向键翻页和数字选关。通关后按回车进入下一关。
顶部 HUD 将步数和箱数分行显示，避免步数达到三位数时文字挤在一起。

## 目录

| 路径 | 用途 |
|---|---|
| `main.py`、`hd_renderer.py`、`crate_effects.py` | 游戏逻辑、渲染和动态光效 |
| `level_data.py`、`data/` | 关卡加载、原始地图及整理后的数据 |
| `assets/metal/`、`assets/crystal/`、`assets/piano_white/` | 基础主题和角色素材 |
| `assets/lava/`、`assets/deep/`、`assets/matrix/`、`assets/steel/` | 熔岩、深海、深空矩阵、钢铁工坊运行素材 |
| `assets/source/`、`assets/lava_source/`、`assets/deep_source/` | 原始绘制素材 |
| `tools/art/` | 素材生成与裁切脚本 |
| `tools/levels/` | 原版关卡导入脚本 |
| `previews/` | 主题与光效预览 |
| `saves/` | 本地用户档案、进度和上次使用的主题，默认由 Git 忽略 |

## 检查

```powershell
python check_levels.py
python check_levels.py --solve 3 --limit 10000
```

第二条命令对前三关进行有限搜索。达到搜索上限不表示关卡无解。

## 关卡来源

地图来自 Thinking Rabbit 的 Original 50 关。
原始数据位于 `data/original_source.txt`。
下载来源 https://github.com/lieberkind/sokoban/blob/elm/original-levels.txt
历史资料 https://sokoban.dk/authors/thinking-rabbit-2/

游戏依据静态推箱距离下界、箱数和走廊数量估计难度并排序。实际解题难度可能有所不同。
原关卡权利归原作者或权利人，公开发布前请核实许可。

## 重新生成素材

生成脚本需要 Pillow、NumPy 和 Pygame-CE。运行游戏只需要 Pygame-CE。
重建基础素材后，可依次运行

```powershell
python tools/art/build_crystal_crates.py
python tools/art/build_materials.py
python tools/art/build_square_walls.py
python tools/art/build_lava_theme.py
python tools/art/build_lava_art.py
python tools/art/build_deep_sea.py
```

关卡导入脚本为 `python tools/levels/import_original.py`。

## 打包

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onedir --windowed --name "曜石霓虹推箱子" --icon "assets/ui/rainbow_goal_gate.ico" --distpath "Dist" --workpath "build/pyinstaller" --specpath "build/pyinstaller" --add-data "assets;assets" --add-data "data;data" main.py
```
