# 二游剧情阅读器

边玩边跳对白，回头按角色和时间补剧情。这个 Windows 小工具只截取游戏窗口下方的字幕区域，把识别到的中文对白保存为 TXT。遇到绕口的长句，还可以让本地模型改写成大白话，和原文对照着看。

**目前实测《原神》简体中文窗口模式。** 仓库只有这一套游戏配置。其他游戏需要针对字幕位置、字体颜色和人名样式单独调试。

## 开始记录

**已经打包的版本** · 先打开游戏，再双击 **二游剧情阅读器.exe**。看到「停止记录」说明采集已经启动，切回游戏即可。若先打开了阅读器，等游戏窗口出现后点击「开始记录」。关闭面板仍会后台运行，想结束时点击「停止记录」。

请保留 EXE 旁边的 `runtime/`、`app/`、`games.json` 和 `capture.ps1`。可以给 EXE 创建桌面快捷方式。打包版已包含 Python 和 OCR 依赖，仍需 Windows PowerShell 5.1 和相应的 OCR 语言功能或本地模型。

### 从 GitHub 下载源码后运行

1. 准备 Windows 10/11、Windows PowerShell 5.1 和带 Tkinter 的 Python 3.10 或更新版本。安装 Python 时将它加入 PATH，确保可以运行 `pythonw.exe`。默认模式的 Python 部分只用标准库。
2. 确认系统装有简体中文 OCR 语言功能。下载仓库并解压到可写目录，打开游戏，再双击 **Start.cmd**。
3. 切回游戏，进入有角色名的对话。面板会更新原文和识别次数。点击 **记录目录**，在资源管理器中查看本次日志。

只想回看原文，到这里就够了。无需安装 LM Studio、下载模型或提供 API 密钥。

| 操作 | 效果 |
| --- | --- |
| Start.cmd | 启动记录和阅读面板，已有记录进程时避免重复采集 |
| tools/Monitor.cmd | 重新打开面板。关闭面板后后台仍会记录 |
| tools/Stop.cmd | 停止记录并关闭本程序启动的模型服务 |
| 窗口置顶 | 让面板保持可见，请把它放在字幕区域之外 |
| 设置 | 查看识别引擎、采样间隔、改写模型文件和运行状态 |

切到别的窗口时暂停采集。游戏退出或单次运行满 4 小时后自动停止。

## OCR 用了什么？

默认使用 **Windows 自带的简体中文 OCR**，通过 WinRT 的 `Windows.Media.Ocr.OcrEngine` 调用，语言为 `zh-Hans-CN`。OCR 负责把像素转成文字，本地语言模型只接收识别后的文本。

1. **定位和裁剪** · `capture.ps1` 内嵌 C#，用 Win32 核对前台窗口及客户区坐标，再用 `Graphics.CopyFromScreen` 读取屏幕下方的一条区域。程序不读取游戏内存，不模拟按键。
2. **分离人名和正文** · 对金色人名和白色台词分别做颜色过滤和二值化。默认要求出现人名，减少血条、技能栏等界面文字混入。
3. **跳过重复画面** · 复用位图和像素缓冲区。只有文字像素变化超过阈值才重新识别，名字没有变化就沿用上一次结果。每轮处理后默认等待 125 毫秒。
4. **合并逐字动画** · `notes.py` 使用前缀比较、`difflib.SequenceMatcher` 和游戏词典合并半句、过滤常见误识别。Tkinter 面板展示最近 90 条记录。

可以在 Windows PowerShell 中检查已安装的 OCR 语言。

```powershell
[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]::AvailableRecognizerLanguages.LanguageTag
```

如果没有简体中文识别器，请先在 Windows 语言设置里安装简体中文的 OCR 功能。

## 切换 OCR 引擎

在 **设置 → 字幕识别** 里选择引擎，点击 **保存设置**。主窗口显示实际运行的引擎。切换会短暂重启采集，日志继续写入同一文件。建议趁对白暂停时操作。

| 引擎 | 适用场景 |
| --- | --- |
| Windows 自带 OCR | 默认。启动快，适合快速跳过对白 |
| PP-OCRv4 Mobile | 较小的识别模型 |
| PP-OCRv5 Mobile | 可选中文识别模型 |
| PP-OCRv6 Small | 可选中文识别模型，建议对照常见错字实测 |

使用源码版启用 PP-OCR 之前，请用运行阅读器的 Python 安装依赖。

~~~powershell
python -m pip install -r tools/requirements-ocr.txt
~~~

阅读器只读取本机模型。默认查找 Windows Program Files 下的 `BetterGI/Assets/Model/PaddleOCR/Rec`。如果安装在其他位置，在设置里选择 Rec 文件夹，或选择包含相匹配的 `slim.onnx` 和 `inference.yml` 的单个中文识别模型目录。请使用可信来源的模型。仓库不包含 BetterGI 程序、模型或字典。

识别流程参考 [BetterGI 的无检测器模式](https://github.com/babalae/better-genshin-impact/blob/main/BetterGenshinImpact/Core/Recognition/OCR/Paddle/PaddleOcrService.cs) 和 [行识别实现](https://github.com/babalae/better-genshin-impact/blob/main/BetterGenshinImpact/Core/Recognition/OCR/Paddle/Rec.cs)。本项目用 Python 独立实现，直接通过 ONNX Runtime 的 CPU 后端推理。字幕位置已知，按水平投影切行、缩放至 48 像素高，最后用 CTC 贪心解码合并重复字符。没有加载额外的检测或方向分类模型。

PP-OCR 推理比系统 OCR 更耗 CPU，快速跳剧情时可能漏句。引擎加载失败会尝试回退到 Windows OCR，面板标出“备用”。没有安装中文 OCR 的系统需先补齐语言功能才能回退。大白话模型与识别引擎分别设置。

## 窗口尺寸

按游戏画面宽度至少 900 像素设计。面板下方显示实际游戏画面尺寸，不含窗口边框。每次采集都读取当前游戏客户区，按实际像素重新定位字幕。小窗口在颜色过滤前放大字幕带，超大窗口缩小后再处理，宽屏按居中的参考区域裁剪。建议从 1280×720 或更大开始。低分辨率下笔画容易丢失，窗口越小越明显。不同游戏的字幕布局仍需独立配置。新游戏请先在真实对话中核对角色名、长短句和白话位置，再切回跑图画面确认界面文字没有写入日志。

## 可选功能 · 翻译成大白话

保持阅读面板打开。勾选后，白话会显示在面板对应原句下方，也会在游戏底部原文下方显示一行可穿透鼠标的浮层。长句每三秒换页。浮层与对白时间戳绑定，切出游戏或对白消失时隐藏，延迟返回的上一句只留在面板和日志中。小窗口请在下方预留一点桌面空间。

浮层从 OCR 裁剪区域下方开始。移动窗口期间如有重叠，采集程序会遮掉浮层所在区域。面板和浮层还会请求 Windows 将其排除在屏幕抓取之外，因此部分截图或录屏里可能看不到阅读器。

例如“待潮水退却，方可循石阶而下”可以改成“等退潮后，才能沿石阶走下去”。

打开 **设置**，选择支持中文指令的 GGUF 模型，以及随 llama.cpp 提供的 `llama-server.exe`。程序路径留空时，先搜索 PATH，再查找 LM Studio 的 Windows CUDA 12 后端。保存后勾选 **翻译成大白话**。设置页会显示实际加载的文件名或未配置、加载中、不可用等状态。

- 推理服务仅监听 `127.0.0.1:18973`。使用支持 `--reasoning off` 和 `--no-webui` 的版本。若端口被占用或模型不兼容，请检查本地 `engine.log` 和游戏目录下的错误日志。
- 模型通过独立线程处理上一句和当前句。少于 12 个汉字的短句、改写后相同的句子和队列来不及处理的句子可能只有原文。
- 改写可能改变语义，判断剧情时以游戏画面为准。显存紧张时取消勾选即可卸载模型，原文记录继续运行。

## 日志与隐私

每次启动按游戏和时间新建文件，例如 `logs/原神/原神_20261231_200000_对白.txt`。白话另存为同一时间戳的 `_大白话.txt`，可按每行的时间对应查看。

屏幕图像仅在内存中处理。程序读取屏幕上的可见像素，浮窗遮挡可能导致漏字或误识别。游戏日志、本机模型路径 `local.json`、状态文件和权重都已在 Git 中排除。分享日志前请检查是否含有昵称等个人信息。

## 适配其他游戏

复制 `games.json` 中的“原神”配置，换成新游戏名，更新 `active` 和精确窗口标题 `titles`。停止记录、关闭面板后重新启动。建议先在长句上调位置，再用跑图画面检查误识别。

| 参数 | 用途 |
| --- | --- |
| width / top / bottom | 居中截取宽度、字幕上沿和下沿 |
| nameEnd / nameWidth | 人名与正文的分界、人名区域相对宽度 |
| gold / white | 人名红绿通道下限和蓝通道上限、正文各通道亮度下限 |
| requireName | 开启能减少界面干扰，也会漏掉无名旁白 |
| intervalMs / changeRatio | 采样等待时间和正文变化阈值。调高可能漏掉快速跳过的字幕 |
| aliases / fix / exclude | 人名纠错、正文替换、排除规则 |

坐标以客户区底边对齐的参考矩形为基准。参考高取客户区高度和客户区宽度除以 `referenceAspect` 的较小值。参考宽取客户区宽度和参考高乘以 1.78 的较小值。上下沿从该矩形顶部向下计算。

## 项目结构与打包

`app/` 放阅读面板和记录逻辑，`tools/` 放启动器源码、构建脚本和辅助命令，`tests/` 放测试。游戏适配参数在根目录的 `games.json`，本机生成的 `runtime/`、EXE 和日志不提交到 Git。

在 64 位 Windows 上使用 python.org 的标准 CPython 安装（含 Tkinter）和 .NET Framework 4.x 的 C# 编译器。在项目根目录运行以下命令。

~~~powershell
python -m pip install -r tools/requirements-ocr.txt
python tools/build.py
~~~

构建会在根目录生成 EXE 和独立的 runtime 目录。重新打包前先退出程序，并把旧 runtime 移出项目。仅更新应用源码时无需重新打包。

## 测试

在 Windows 项目目录运行 `python -m unittest -v`，检查字幕合并、界面过滤和本地模型配置。游戏实测仍需检查不同窗口比例、快速跳过和背景变化。
