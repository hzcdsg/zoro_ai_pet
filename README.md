# 索隆 AI 桌宠

Q 版索隆桌面宠物：透明置顶窗口、待机/说话循环动画、一次性挥手、点头、坐地、原地跑步和抱胸晃脑；空闲时每 10 秒随机来一个动作（可暂停）；按住鼠标中键拖动可查看侧面和背面；双击打开 AI 聊天、索隆会先挥手打招呼。Windows 语音播报。
模型、骨骼和动画都在本项目中重新制作，运行时不需要 Blender。

![桌宠待机](docs/ui_pet_idle.png)
![聊天窗口](docs/ui_chat.png)

动图预览：`docs/preview.gif`（全部动作 + 转台）
单个动作：`docs/preview_sit.gif`、`docs/preview_run.gif`、`docs/preview_smug.gif`

## 环境要求

- Windows 10 / 11（使用 Win32 分层窗口和 SAPI 语音）
- Python 3.10+
- `Pillow >= 10`、`numpy >= 1.24`、`tkinter`（Python 安装包默认自带）

```bat
pip install -r requirements.txt
```

## 启动

双击 `启动桌宠.bat`（无控制台）；需要看日志时双击 `调试运行.bat`，或：

```bat
python main.py
```

首次启动桌宠出现在屏幕右下角。右键菜单：

| 菜单项 | 作用 |
| --- | --- |
| 和索隆聊天 | 打开聊天窗口（已在运行则置前），并先挥手打招呼 |
| 挥挥手 | 播放一次 3 秒挥手 |
| 点点头 | 播放一次 2 秒点头 |
| 坐下 | 坐在地上、双腿前伸 4 秒，再起身 |
| 跑步 | 原地小跑 6 秒（6 步，手臂前后摆、掌心朝内、手腕不折） |
| 抱胸晃脑 | 收臂抱胸、摇头晃身 4 秒 |
| 每隔10秒随机动作 | 勾选时空闲每 10 秒随机播放一个动作；取消勾选即暂停随机，设置会保存 |
| 重置位置 | 回到右下角 |
| 暂停待机 / 继续待机 | 暂停或恢复动画 |
| 退出 | 关闭桌宠 |

鼠标操作：拖动可移动；单击会小跳一下；双击打开聊天；**按住鼠标中键左右拖动**可旋转查看侧面/背面（松手回到正面，类似 Blender 的中键旋转）。

随机动作只在待机且没有拖动、旋转、聊天时触发；刚看完一个动作或聊完天，会重新等满 10 秒，不会连着弹。开关状态保存在 `config.json` 的 `pet.random_actions`。

聊天窗口会自动排到桌宠左侧，间隔 14px。两个窗口通过 `127.0.0.1:48766` 的 UDP 心跳联动：聊天在“思考中/播报中”时桌宠切换说话动作，停止后 5 秒内自动回到待机。

## 配置 AI 对话

点聊天窗口右上角「设置」：

- **DeepSeek**（默认）：`https://api.deepseek.com/v1`，模型 `deepseek-chat`
- **OpenAI**：`https://api.openai.com/v1`，默认 `gpt-4o-mini`
- **Ollama 本地**：默认 `http://127.0.0.1:11434/v1`、`qwen2.5:7b`，不需要 Key
- **自定义**：任何兼容 OpenAI `/chat/completions` 的服务，填 `base_url` 和 `model`

API Key 的读取顺序：

1. `config.json` 里的 `api_key`
2. 环境变量 `ZORO_PET_API_KEY`
3. 对应服务商的环境变量：`DEEPSEEK_API_KEY` / `OPENAI_API_KEY`

没有配置 Key（且不是 Ollama）时自动进入**离线闲聊模式**，用内置关键词回复，不联网也能玩。

### Ollama 示例

```bat
ollama pull qwen2.5:7b
ollama serve
```

设置里选「Ollama 本地」，`base_url` 填 `http://127.0.0.1:11434/v1`，模型名与 `ollama list` 一致，Key 留空。

### 配置文件

`config.json` 在首次保存设置时生成，示例见 `config.example.json`。
Key 以明文保存在本地，`config.json` 已加入 `.gitignore`；更推荐用环境变量。
`pet.random_actions` 记录随机动作开关（右键菜单切换时自动写入）。

## 语音播报

使用 Windows 自带的 `System.Speech`（SAPI）朗读回复，可在聊天窗口勾选/取消「语音播报」。
如果系统没有安装中文语音，播报会静默但聊天照常；可在
「设置 → 时间和语言 → 语音」里添加中文语音包。

## 项目结构

```
zoro_ai_pet/
├── main.py                 入口
├── 启动桌宠.bat            无控制台启动
├── 调试运行.bat            带控制台启动
├── config.json             AI 配置（本地生成，不入库）
├── config.example.json
├── requirements.txt
├── zoro_pet/
│   ├── app.py              DPI 感知、单实例、启动聊天进程
│   ├── window.py           Win32 分层窗口、逐帧动画、拖动/菜单
│   ├── frames.py           PNG 帧与 36 角度转台的加载、缩放、预乘 alpha
│   ├── states.py           循环状态机（idle/talk）与一次性动作帧
│   ├── random_actions.py   空闲时每 10 秒挑一个动作的调度器
│   ├── signals.py          UDP 说话心跳
│   ├── chat.py             Tkinter 聊天界面、设置、异步请求
│   ├── ai.py               OpenAI 兼容客户端、离线回复
│   ├── tts.py              SAPI 语音播报
│   └── config.py           路径、参数、服务商预设、随机动作开关
├── assets/frames/
│   ├── idle/               72 帧待机动画
│   ├── talk/               48 帧说话动画
│   ├── wave/               72 帧挥手（3 秒一次性）
│   ├── nod/                48 帧点头（2 秒）
│   ├── sit/                96 帧坐地伸腿（4 秒）
│   ├── run/                144 帧原地跑步（6 秒循环，3 个 2 秒循环）
│   └── smug/               96 帧抱胸晃脑（4 秒）
├── assets/turntable/       36 张转台帧（每 10°）
├── docs/                   预览图、头像、GIF、骨骼检查图
├── tools/                  模型/动画/截图工具
└── tests/                  单元测试
```

## 重新生成模型与动画

需要 Blender 5.2（本项目在 `D:\soft\Blender`）和原始 `D:\pydemo\zoro.blend`。

```bat
rem 1. 绑定骨骼并做蒙皮，输出 D:\pydemo\zoro_rigged.blend 和骨骼检查图
"D:\soft\Blender\blender.exe" -b "D:\pydemo\zoro.blend" --factory-startup --python tools/rig_zoro.py

rem 2. 生成七个动作、36 角度转台和七个 NLA 动作轨道，保存 zoro_animated.blend
"D:\soft\Blender\blender.exe" -b "D:\pydemo\zoro_rigged.blend" --factory-startup --python tools/animate_render.py

rem 2b. 只补渲染某几个动作（已存在的帧不会被改动）
set RENDER_ONLY=sit,run,smug
"D:\soft\Blender\blender.exe" -b "D:\pydemo\zoro_rigged.blend" --factory-startup --python tools/animate_render.py

rem 3. 生成头像、预览图和 GIF
python tools/make_preview.py
```

说明：

- 骨骼 16 根，24fps；Idle 72 帧、Talk 48 帧、Run 144 帧为无缝循环；Wave 72、Nod 48、Sit 96、Smug 96 为一次性，首尾误差 ≤0.4°，播完回到待机/说话。
- `zoro_animated.blend` 里每个动作都有 15 个按骨骼划分的 Action Groups；NLA 每个动作一条轨道（如「循环动作 · Run (6s)」「一次性动作 · Sit (4s)」），默认静音，当前激活 Idle；Text 编辑器里另有「动作说明」动作表。
- 蒙皮是程序化权重（numpy），每个顶点最多 4 个影响。
- 手部（含拇指）刚性绑到 `hand` 骨，耳朵/耳环强制归 `head`，避免抬手时被拉长；手腕过渡带加宽，手腕旋转限制在约 ±5°，防止袖口折出硬角。
- 手臂几何与 `zoro.blend` 逐点一致：`rig_zoro.py` 不再改动网格顶点。此前的手腕补圆会把 |x| 0.236–0.306 整段径向放大 10–16%（目标曲线 0.058 → 0.0735），但复制条件只看 |x|，同一 X 带里的头发、耳环、刀柄被一起撑大（最大 6.3 cm），手腕也发胀，已撤销。`tools/restore_reference_arms.py` 可把 `zoro_rigged.blend` / `zoro_animated.blend` 的顶点位置逐点还原成参考模型；权重本来就是按参考位置算的，还原后蒙皮、动作、NLA 都不变。
- 跑步把大臂绕长轴滚 +90°，两只掌心都朝内（对着腰/大腿，整段循环掌面法线 x 在 −0.75…−0.92），手腕保持 0°，小臂直接顺进拳头，腕关节没有折角。掌心朝内时拇指自然朝前、贴在拳头上；以前的 −120° 会把拇指甩到拳头侧面、把腕口折出一个缺口。
- 转台用 Idle 第 0 帧的姿势绕竖轴旋转 36 次，桌宠按住滚轮时按 10° 一档取帧。
- 修改权重后必须重新执行第 1、2 步并重新生成预览。

## 测试

```bat
python -m unittest discover -s tests -t .
```

当前 44 个用例覆盖配置解析、AI 回复提取、状态机、随机动作调度、帧格式、转台加载与 UDP 心跳。

## 常见问题

**提示“桌宠已经在运行”**
同一时间只允许一个桌宠实例；右键桌宠 → 退出，或关闭已有的 `pythonw.exe`。

**聊天报 401 / 403 / 429**
Key 无效、权限不足或请求过快，按聊天里的提示检查对应服务商。

**语音没有声音**
系统缺少中文语音包，或 SAPI 被禁用；不影响文字聊天。

**桌宠不在右下角**
右键 → 重置位置。程序是 per-monitor DPI 感知的，会按工作区（不含任务栏）计算位置。

**截图里看不到桌宠**
部分截图工具抓不到 `UpdateLayeredWindow` 的分层窗口，这是工具限制，不是桌宠没显示；
可用 `tools/capture_pet.py` 通过 `PrintWindow` 抓取窗口内容。

## 素材说明

角色与模型版权归原作者 / 版权方所有。模型由使用者提供的 3d66 资源转换而来，本项目仅用于个人学习与本地娱乐，请勿商用或公开再分发模型资源。
