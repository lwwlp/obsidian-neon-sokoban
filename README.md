# 曜石霓虹 · 推箱子

Pygame-CE 中文桌面推箱子，包含经典 Original 关卡集的 50 张地图。

## 启动

双击 start_game.bat，或运行

~~~powershell
python -m pip install -r requirements.txt
python main.py
~~~

方向键移动，Z 撤销，R 重置，Esc 打开关卡列表。
F11 切换全屏和窗口。1920×1080 屏幕默认全屏，其他屏幕使用适配窗口。
高分辨率渲染会直接绘制文字和素材，保持游戏画面比例。
列表支持鼠标翻页、方向键翻页和数字键选关。数字 0 对应本页第十关。
通关后按回车进入下一关。

## 关卡与难度

地图来源为 Thinking Rabbit 的 Original 50 关。
下载来源 https://github.com/lieberkind/sokoban/blob/elm/original-levels.txt
历史资料 https://sokoban.dk/authors/thinking-rabbit-2/

原始数据保存在 original_source.txt。levels_original.json 记录地图、原版编号及难度估计。
游戏按静态最少推箱距离下界、箱数和走廊数量的加权分数排列。关卡难度因人而异，估计顺序不保证实际解题难度严格递增。

原关卡权利归原作者或权利人。公开下载不代表已取得再发行授权，公开发布前需核实许可。

## 检查

~~~powershell
python check_levels.py
python check_levels.py --solve 3 --limit 10000
~~~

第一条检查地图结构和排序。第二条对前三关进行有限搜索，达到搜索上限不表示关卡无解。
导入时还检查了静态推箱可达性和箱子到目标的匹配下界。

## 素材

游戏使用 assets/metal 和 assets/piano_white 中的二维素材。
素材生成脚本需要 Pillow、NumPy 和 Pygame-CE。运行游戏只需要 Pygame-CE。

## 打包

~~~powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name ObsidianNeon --add-data "assets;assets" --add-data "levels_original.json;." main.py
~~~
