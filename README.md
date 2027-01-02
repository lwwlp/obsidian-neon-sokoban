# 曜石霓虹 · 推箱子

![兔司令出击 · 推箱子宣传画](宣传画/兔司令_创意带字宣传画.jpg)

操控机器人推动能量箱，把每个箱子送到目标点。这是一款使用 Python 和 Pygame-CE 制作的中文桌面推箱子游戏，采用暗色科幻界面、霓虹灯效和可切换主题。

## 游戏内容

- **205 个关卡**：Thinking Rabbit Original 经典 50 关，以及 David W. Skinner 的 Microban I 精选 155 关。关卡选择界面可切换关卡包、翻页和选关。
- **四套视觉主题**：熔岩核心、深海遗迹、深空矩阵、钢铁工坊。主题切换后会保存，下次启动时继续使用上次选择。
- **用户档案**：可新建、切换和删除档案；每个档案分别保存当前进度和最佳步数，移动后自动保存。
- **游戏设置**：可开关音效、切换主题、调整窗口或全屏显示。箱子会根据是否归位呈现不同的发光效果。
- **统一游戏图标**：窗口标题栏、任务栏和桌面快捷方式使用能量箱图标。

## 下载 Windows 版

在 [GitHub Releases 下载 Windows 独立版](https://github.com/lwwlp/obsidian-neon-sokoban/releases/tag/windows-build-2027.01.02)。下载 ZIP 后完整解压，再双击“曜石霓虹推箱子.exe”启动。首次运行会在程序文件夹创建 `saves`，用于保存你的档案和设置。

## 从源码运行

安装 Python 3 和依赖后，双击 `start_game.bat`，或运行：

```powershell
python -m pip install -r requirements.txt
python main.py
```

## 操作

| 按键 | 操作 |
|---|---|
| `↑ ↓ ← →` | 移动机器人、推箱子；关卡列表中翻页 |
| `Z` | 撤销上一步 |
| `R` | 重置当前关卡 |
| `Esc` | 打开关卡列表或返回上一页 |
| `Tab` | 在关卡列表中切换关卡包 |
| `1–0` | 选择当前页对应关卡 |
| `T` | 快速切换主题 |
| `M` | 打开或返回主菜单 |
| `F11` | 切换全屏和窗口模式 |
| `Enter` | 通关后进入下一关 |

## 音效来源

游戏使用 Kenney 的免费音效素材，采用 CC0 1.0 许可。设置菜单可以关闭或开启音效。素材来源和文件清单见 [`assets/sounds/ATTRIBUTION.txt`](assets/sounds/ATTRIBUTION.txt)。

## 关卡来源

- Original 50 关：Thinking Rabbit，1988。原始数据见 [`data/original_source.txt`](data/original_source.txt)。
- Microban I：David W. Skinner。原始数据见 [`data/microban_source.txt`](data/microban_source.txt)。

关卡原始数据来源和版权归属请以各数据文件的说明为准。

## 开发检查

```powershell
python check_levels.py
python check_levels.py --solve 3 --limit 10000
```

第二条命令对前三关进行有限搜索；达到搜索上限不表示关卡无解。
