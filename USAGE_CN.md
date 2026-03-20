# Clio 详细使用手册

> 完整的中文使用说明，涵盖安装、配置、日常使用、功能说明等所有内容。

---

## 目录

1. [前置条件](#1-前置条件)
2. [首次安装与配置](#2-首次安装与配置)
3. [日常启动流程](#3-日常启动流程)
4. [界面功能详解](#4-界面功能详解)
   - [4.1 宠物本体](#41-宠物本体)
   - [4.2 聊天气泡（Chat）](#42-聊天气泡chat)
   - [4.3 Settings 设置面板](#43-settings-设置面板)
   - [4.4 拖拽上传文件（DropZone）](#44-拖拽上传文件dropzone)
   - [4.5 记忆面板（Memory Panel）](#45-记忆面板memory-panel)
   - [4.6 系统托盘](#46-系统托盘)
5. [.env 配置文件详解](#5-env-配置文件详解)
6. [配置不同的 LLM 模式](#6-配置不同的-llm-模式)
7. [添加自定义宠物贴图](#7-添加自定义宠物贴图)
8. [打包成安装包](#8-打包成安装包)
9. [常见问题排查](#9-常见问题排查)

---

## 1. 前置条件

在开始之前，请确保以下软件已安装：

| 软件 | 版本要求 | 用途 | 下载地址 |
|------|---------|------|---------|
| Windows | 10 / 11 | 操作系统 | — |
| Python | 3.11+ | 后端运行环境 | https://python.org |
| Ollama | 最新版 | 本地 LLM 推理 | https://ollama.com |
| Node.js | 18+ | 前端构建工具 | https://nodejs.org |
| Rust | 最新稳定版 | Tauri 编译 | https://rustup.rs |

> **注意：** Rust 只有在开发模式（`npm run tauri dev`）或打包时才需要。如果只是运行已编译的安装包，不需要安装 Rust。

---

## 2. 首次安装与配置

### 2.1 拉取 AI 模型

打开命令提示符，运行：

```bash
ollama pull qwen3:8b
ollama pull bge-m3
```

> 这两个模型合计约 6.5 GB。`qwen3:8b` 是对话模型，`bge-m3` 是向量嵌入模型。
> 下载完成后可用 `ollama list` 确认。

### 2.2 创建 Python 虚拟环境

```bash
cd D:\你的项目路径\Clio\backend
python -m venv venv
venv\Scripts\activate
pip install fastapi uvicorn lancedb watchdog markitdown pywin32 psutil python-dotenv pyarrow requests freezegun
```

### 2.3 配置环境变量

```bash
# 在项目根目录
copy .env.example .env
```

用记事本或 VS Code 打开 `.env`，**至少修改以下这一项**：

```env
WATCH_DIRS=C:/Users/你的用户名/Desktop,C:/Users/你的用户名/Documents
```

其他项保持默认即可。完整配置说明见 [第 5 节](#5-env-配置文件详解)。

### 2.4 初始化数据库（仅需一次）

```bash
cd backend
venv\Scripts\activate
python storage/init_db.py
```

成功后会看到 `Database initialized` 字样，并在 `data/` 目录下生成 `desktop_pet.db` 和 `lancedb/` 文件夹。

### 2.5 安装前端依赖

```bash
cd frontend
npm install
```

---

## 3. 日常启动流程

每次使用 Clio，需要按顺序启动两个服务：

### 第一步：确保 Ollama 正在运行

Ollama 通常在系统托盘中常驻。如果没有，手动启动：

```bash
ollama serve
```

验证是否运行：浏览器访问 `http://localhost:11434`，看到 `"Ollama is running"` 即正常。

### 第二步：启动后端

打开一个命令提示符窗口：

```bash
cd D:\你的项目路径\Clio\backend
venv\Scripts\activate
uvicorn main:app --host 0.0.0.0 --port 8765 --reload
```

启动成功后，终端会持续输出日志。看到以下内容说明一切正常：

```
INFO:     Application startup complete.
INFO:     FileWatcher started
INFO:     WindowTracker started
INFO:     EventBuffer started — interval=300s, batch_size=50
```

> **小技巧：** 可以创建一个 `start_backend.bat` 文件放在桌面，内容如下，双击即可启动：
> ```bat
> @echo off
> cd /d D:\你的项目路径\Clio\backend
> call venv\Scripts\activate
> uvicorn main:app --host 0.0.0.0 --port 8765
> pause
> ```

### 第三步：启动前端

打开另一个命令提示符窗口：

```bash
cd D:\你的项目路径\Clio\frontend
npm run tauri dev
```

几秒后，屏幕右侧（默认位置）会出现一个小窗口显示宠物。

> **首次编译** 会下载 Rust 依赖，可能需要 5~10 分钟，之后启动会很快。

---

## 4. 界面功能详解

### 4.1 宠物本体

宠物是一个 120×120 的透明悬浮窗口，常驻在屏幕上方。

| 操作 | 效果 |
|------|------|
| **鼠标悬停** | 显示聊天输入框 |
| **左键按住拖动** | 拖动宠物到屏幕任意位置 |
| **右键单击** | 打开记忆面板（Memory Panel） |
| **拖文件到窗口** | 将文件"钉入"记忆（Pin File） |

**宠物动画状态说明：**

| 状态 | 触发时机 | 颜色（无贴图时） |
|------|---------|----------------|
| `idle` 待机 | 默认状态 | 蓝色 |
| `thinking` 思考 | 正在处理你的问题 | 黄色 |
| `talking` 说话 | 正在流式输出回答 | 绿色 |
| `happy` 高兴 | 文件钉入成功 | 橙色（播完回idle） |
| `receive_file` 接收文件 | 拖文件悬停时 | 紫色 |
| `drag` 拖动 | 被拖动时 | 粉色 |
| `sleep` 睡觉 | 超过 30 分钟无操作 | 青色 |
| `confused` 困惑 | 操作失败时 | 黄绿色（播完回idle） |

---

### 4.2 聊天气泡（Chat）

**如何打开：** 将鼠标移到宠物上，输入框自动出现。

**使用方法：**

1. 在输入框中用自然语言提问
2. 按 `Enter` 发送（`Shift+Enter` 换行）
3. 宠物变黄（thinking）→ 变绿（talking）→ 回复完成后变蓝（idle）

**提问示例：**

```
今天我用了哪些软件？
昨天下午我在看什么？
最近我打开了哪些 PDF 文件？
帮我总结一下这周的工作内容
What did I work on this morning?
```

> Clio 支持中英文混合提问，会用你提问时的语言回答。

**特殊功能：**

- **来源标注：** 回答下方会显示信息来源（文件名或时间）
- **流式光标：** 回答过程中显示闪烁 `▋` 表示正在生成
- **自动消失：** 回答完成 15 秒后输入框自动隐藏（鼠标移回可再次显示）

**错误提示说明：**

| 提示信息 | 原因 |
|---------|------|
| "I can't reach my brain right now 🧠" | 后端未启动或 Ollama 未运行 |
| "That took too long, try a shorter question" | 问题太复杂或模型响应超时（30s） |
| "I don't have anything on that yet" | 相关记忆为空（还没有收集到该内容） |

---

### 4.3 Settings 设置面板

**如何打开：** 点击宠物窗口右上角的 **⚙️** 按钮。

设置面板分为以下几个区域：

---

#### LLM 后端配置

**本地模式（Local / Ollama）** ← 推荐，完全离线

选择 `Local (Ollama)`，填写：

| 字段 | 说明 | 默认值 |
|------|------|-------|
| Ollama URL | Ollama 服务地址 | `http://localhost:11434` |
| LLM Model | 对话模型名称 | `qwen3:8b` |

点击 **Test Connection** 按钮可以验证连接是否正常。
- 显示 `✓ Connected` = 一切正常
- 显示 `✗ ...` = 检查 Ollama 是否在运行

---

**API 模式** ← 使用云端或其他 OpenAI 兼容 API

选择 `API`，填写：

| 字段 | 说明 | 示例 |
|------|------|-----|
| Base URL | API 服务地址 | `https://api.openai.com/v1` |
| API Key | 你的 API 密钥 | `sk-...` |
| Model Name | 模型名称 | `gpt-4o` |

> **注意：** 即使使用 API 模式，向量嵌入（BGE-M3）仍然在本地通过 Ollama 运行，不会上传你的文件内容。

---

#### 嵌入模型（Embedding）

嵌入模型固定使用本地 **BGE-M3**，不可更改。这保证了你的文件内容不会离开本机。

---

#### 监控目录（Watch Directories）

在文本框中填写要监控的目录，每行一个：

```
C:/Users/你的用户名/Desktop
C:/Users/你的用户名/Documents
C:/Users/你的用户名/Downloads
```

> 修改后需要重启后端才能生效（点击 Save，然后重启 `uvicorn`）。

---

#### 钉入记忆（Pinned Memory）

显示已手动钉入的文件和文本列表：
- 点击 **×** 删除某条记忆
- 拖拽文件到下方的虚线框可以快速钉入

---

#### 保存设置

点击底部的 **Save** 按钮：
- 如果 LLM 模式发生变化，会提示 `Restart required to apply changes`，需要重启后端
- 其他修改立即生效（无需重启）

---

### 4.4 拖拽上传文件（DropZone）

将文件"钉入"记忆后，Clio 会把文件内容索引到向量数据库，之后询问时会优先引用这些内容（权重 ×1.5）。

**操作方法：**

1. 打开文件管理器，找到要上传的文件
2. 直接拖拽文件到 **Clio 窗口的任意位置**（整个窗口都是拖拽区）
3. 拖入时窗口出现紫色边框光晕，宠物切换到 `receive_file` 状态
4. 松开鼠标：
   - 成功 → 宠物变 `happy`，窗口底部出现提示 `Got it! I'll remember 文件名 📎`
   - 失败 → 宠物变 `confused`，提示 `I couldn't read that file 😕`

**支持的文件格式：**

| 格式 | 说明 |
|------|------|
| `.txt`, `.md` | 纯文本、Markdown |
| `.pdf` | PDF 文档（通过 markitdown 提取文本） |
| `.docx`, `.xlsx`, `.pptx` | Office 文档 |
| `.py`, `.js`, `.ts`, `.json` | 代码文件 |
| `.html`, `.csv`, `.yaml` | 其他结构化文本 |

> 二进制文件、图片、视频等无法提取文本的格式会返回失败提示。

**同时上传多个文件：**

可以一次性拖入多个文件，成功后显示 `Got it! +N files`。

---

### 4.5 记忆面板（Memory Panel）

**如何打开：** 右键单击宠物。

**如何关闭：** 点击面板外任意位置，或按 `Esc` 键。

记忆面板分三个区域：

---

#### 📌 Pinned（钉入的记忆）

显示所有已钉入的文件和文本：

- `📄` = 文件类型
- `📝` = 文本类型
- 显示名称和钉入日期
- 点击 🗑 按钮删除（删除后宠物查询时不再引用该内容）
- 空列表时显示：`Drop files on me to pin them!`

---

#### 📅 Today（今日活动）

显示今天的行为摘要：

- **应用使用条形图**：前 3 个最常用的应用，宽度代表使用频率
- **最近 5 条事件时间线**：`HH:MM  应用名 — 内容预览`

例如：
```
14:32  Code.exe — def search_events(query_vector: list...
14:28  chrome.exe — GitHub - anthropics/claude-code...
14:15  explorer.exe — File opened: report.pdf
```

---

#### 📊 Stats（统计信息）

| 指标 | 说明 |
|------|------|
| Total events | 数据库中的总事件数 |
| Pinned | 已钉入的记忆数量 |
| Collectors | 各数据收集器状态（🟢运行中 / 🔴已停止 / ⚪未启动） |
| Buffered | 待写入数据库的事件数 |
| Avg flush | 平均批量写入耗时（毫秒） |

---

### 4.6 系统托盘

**前提：** 使用打包后的安装版（或开发模式下点击窗口关闭按钮）。

**关闭窗口不会退出程序** — Clio 会缩小到系统托盘（屏幕右下角的通知区域）继续在后台收集数据。

**托盘图标右键菜单：**

| 菜单项 | 功能 |
|-------|------|
| Show Pet | 重新显示宠物窗口 |
| Hide Pet | 隐藏宠物窗口（后台继续运行） |
| Open Memory Panel | 显示宠物并打开记忆面板 |
| Settings | 显示宠物并打开设置面板 |
| *(分隔线)* | |
| Quit | 完全退出程序 |

> 要彻底关闭 Clio，必须通过托盘菜单的 **Quit** 退出，或在任务管理器中结束进程。

---

## 5. .env 配置文件详解

`.env` 文件位于项目根目录，所有配置项说明如下：

```env
# ── LLM 推理 ────────────────────────────────────────
# 模式选择：local（本地 Ollama）或 api（OpenAI 兼容 API）
LLM_MODE=local

# Ollama 服务地址（local 模式使用）
OLLAMA_BASE_URL=http://localhost:11434

# 对话模型名称
LLM_MODEL=qwen3:8b

# 嵌入模型名称（固定，不要修改）
EMBED_MODEL=bge-m3

# LLM 请求超时秒数（读取超时；连接超时固定 10s）
LLM_TIMEOUT=30

# ── API 模式（LLM_MODE=api 时使用）─────────────────
API_BASE_URL=https://api.openai.com/v1
API_KEY=sk-你的密钥
# API 嵌入模型（留空 = 继续用本地 BGE-M3，推荐留空）
API_EMBED_MODEL=

# ── 存储路径 ─────────────────────────────────────────
LANCEDB_PATH=./data/lancedb
SQLITE_PATH=./data/desktop_pet.db
DATA_DIR=./data

# ── 数据收集 ─────────────────────────────────────────
# 监控的目录，逗号分隔（必须修改为你自己的路径）
WATCH_DIRS=C:/Users/你的用户名/Desktop,C:/Users/你的用户名/Documents

# screenpipe OCR 服务地址（未安装 screenpipe 可忽略）
SCREENPIPE_URL=http://localhost:3030

# ── EventBuffer 批处理 ───────────────────────────────
# 定时写入间隔（秒），默认 5 分钟
EMBED_BATCH_INTERVAL=300
# 达到此数量时提前写入
EMBED_BATCH_SIZE=50

# ── RAG 检索 ─────────────────────────────────────────
# 每次查询返回的最大结果数
TOP_K=5
# 钉入记忆的分数权重（乘以此值）
PINNED_WEIGHT=1.5

# ── 服务端口 ─────────────────────────────────────────
BACKEND_PORT=8765
```

---

## 6. 配置不同的 LLM 模式

### 方案 A：本地 Ollama（默认，推荐）

完全离线，适合有 GPU 的机器。

```env
LLM_MODE=local
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen3:8b
```

**使用其他本地模型：**

```bash
# 先用 Ollama 拉取想要的模型
ollama pull llama3.2:8b

# 然后在 .env 或 Settings 面板中修改
LLM_MODEL=llama3.2:8b
```

任何 Ollama 支持的模型都可以使用。推荐参数量在 7B~14B 之间，太小回答质量差，太大速度慢。

---

### 方案 B：OpenAI API

使用 OpenAI 官方 API：

```env
LLM_MODE=api
API_BASE_URL=https://api.openai.com/v1
API_KEY=sk-你的密钥
LLM_MODEL=gpt-4o-mini
```

> **注意：** 嵌入（Embedding）仍然在本地用 BGE-M3 运行。只有对话请求发送给 OpenAI。你的文件内容本身不会被发送，只有查询文本和相关的检索片段（摘要）会发给模型。

---

### 方案 C：其他 OpenAI 兼容 API

适用于 DeepSeek、Groq、本地 LM Studio 等：

**DeepSeek（推荐，价格便宜）：**
```env
LLM_MODE=api
API_BASE_URL=https://api.deepseek.com/v1
API_KEY=你的 DeepSeek API Key
LLM_MODEL=deepseek-chat
```

**LM Studio（本地 OpenAI 兼容服务器）：**
```env
LLM_MODE=api
API_BASE_URL=http://localhost:1234/v1
API_KEY=lm-studio
LLM_MODEL=你在 LM Studio 中加载的模型名
```

**修改后重启后端：**

```bash
# 按 Ctrl+C 停止当前后端
# 重新启动
uvicorn main:app --host 0.0.0.0 --port 8765 --reload
```

或者在 Settings 面板修改后点 Save，终端会提示 `Restart required`，然后手动重启。

---

## 7. 添加自定义宠物贴图

无贴图时宠物显示彩色方块（功能完全正常），添加 PNG 贴图后会自动切换为动画。

### 目录结构

在 `frontend/public/assets/sprites/` 下按如下结构放置文件：

```
sprites/
├── idle/
│   ├── idle_000.png
│   ├── idle_001.png
│   ├── idle_002.png
│   ├── idle_003.png
│   ├── idle_004.png
│   ├── idle_005.png
│   ├── idle_006.png
│   └── idle_007.png     ← 共 8 帧
├── thinking/
│   ├── thinking_000.png
│   └── ...              ← 共 6 帧 (000~005)
├── talking/             ← 共 6 帧
├── happy/               ← 共 6 帧（播完返回 idle）
├── receive_file/        ← 共 8 帧（播完返回 idle）
├── drag/                ← 共 4 帧
├── sleep/               ← 共 6 帧
└── confused/            ← 共 6 帧（播完返回 idle）
```

### 各状态帧数速查

| 状态 | 帧数 | 命名示例 |
|------|------|---------|
| idle | 8 | `idle_000.png` ~ `idle_007.png` |
| thinking | 6 | `thinking_000.png` ~ `thinking_005.png` |
| talking | 6 | `talking_000.png` ~ `talking_005.png` |
| happy | 6 | `happy_000.png` ~ `happy_005.png` |
| receive_file | 8 | `receive_file_000.png` ~ `receive_file_007.png` |
| drag | 4 | `drag_000.png` ~ `drag_003.png` |
| sleep | 6 | `sleep_000.png` ~ `sleep_005.png` |
| confused | 6 | `confused_000.png` ~ `confused_005.png` |

### 图片规格

- **尺寸：** 120 × 120 像素（与窗口大小一致）
- **格式：** PNG，**支持透明背景（RGBA）**，推荐用透明背景
- **帧命名：** 必须三位数编号（`000`、`001` ...），程序自动按顺序播放

### 只制作部分状态

不需要做所有状态。只放 `idle/` 的图，其他状态会显示彩色方块，功能不受影响。优先制作：`idle` → `thinking` → `talking`，这三个状态覆盖了 90% 的使用时间。

### 自动检测逻辑

程序启动时会尝试加载 `/assets/sprites/idle/idle_000.png`：
- 加载成功 → 切换到真实贴图模式（所有状态都用图片）
- 加载失败 → 继续使用彩色方块占位模式

---

## 8. 打包成安装包

将 Clio 打包成一个可分发的 Windows `.exe` 安装程序：

### 前提

- 已完成 [第 2 节](#2-首次安装与配置) 的设置（后端 venv 已创建）
- Node.js 和 Rust 已安装
- Ollama 已安装（目标机器上也需要安装）

### 运行打包脚本

在项目根目录打开命令提示符：

```bash
python scripts/build.py
```

脚本会依次执行：

1. **Step 1** — 在后端 venv 中安装 PyInstaller
2. **Step 2** — 将 `backend/main.py` 打包成单个 `clio-backend.exe`
3. **Step 3** — 将 exe 复制到 Tauri 的 sidecar 目录（附加平台后缀）
4. **Step 4** — 运行 `npm run tauri build` 编译前端 + Rust
5. **Step 5** — 输出安装包路径

### 安装包位置

```
frontend/src-tauri/target/release/bundle/nsis/DesktopPet_0.1.0_x64-setup.exe
```

### 目标机器需要安装

- **Ollama**（用于运行 qwen3:8b 和 bge-m3）
- 已通过 Ollama 拉取 `qwen3:8b` 和 `bge-m3` 模型

---

## 9. 常见问题排查

### Q: 宠物窗口不出现

- 检查 `npm run tauri dev` 是否有报错
- 检查后端是否在运行（`http://localhost:8765/status`）
- 等待启动轮询（前端会等待后端最多 10 秒）

---

### Q: 聊天显示 "I can't reach my brain right now 🧠"

1. 确认后端在运行：浏览器访问 `http://localhost:8765/status`，应该返回 JSON
2. 确认 Ollama 在运行：`ollama list` 看是否有 `qwen3:8b`
3. 检查 `.env` 中的 `OLLAMA_BASE_URL` 是否正确

---

### Q: 聊天回答很慢或超时

- 默认超时 30 秒，复杂问题可能触发
- 在 `.env` 中调大 `LLM_TIMEOUT=60`
- 如果在玩游戏，游戏检测会切换到 CPU 推理，速度会慢 3~5 倍属正常

---

### Q: 拖拽文件没反应

- 确认后端在运行
- 确认文件格式受支持（PDF、docx、txt 等）
- 检查后端终端是否有报错

---

### Q: 记忆面板没有数据

- 数据收集需要时间，刚启动时数据为空属正常
- 确认 `.env` 中的 `WATCH_DIRS` 目录存在
- 使用电脑一段时间后（打开文件、切换窗口），数据会逐渐积累

---

### Q: FileWatcher 提示 "watch dir does not exist, skipping"

- `.env` 中的 `WATCH_DIRS` 路径不存在
- 修改为真实存在的目录，使用正斜杠 `/`，例如：
  ```env
  WATCH_DIRS=C:/Users/张三/Desktop,C:/Users/张三/Documents
  ```

---

### Q: 如何重置所有数据

删除 `data/` 目录，然后重新初始化数据库：

```bash
# 删除数据目录
rmdir /s /q data

# 重新初始化
cd backend
venv\Scripts\activate
python storage/init_db.py
```

> 警告：这会清除所有收集的记忆，包括已钉入的文件。

---

### Q: `uvicorn` 启动报错 `No module named 'lancedb'`

虚拟环境没有激活，或者依赖没装完：

```bash
cd backend
venv\Scripts\activate
pip install -r requirements.txt  # 如果有 requirements.txt
# 或者手动安装
pip install fastapi uvicorn lancedb watchdog markitdown pywin32 psutil python-dotenv pyarrow
```

---

### Q: 查看后端实时日志

后端运行时，终端会持续输出日志。关键信息示例：

```
# 正常收集数据
INFO: WindowTracker: app_switch — Code.exe

# 批量写入向量数据库
INFO: EventBuffer: flushing 12 events
INFO: EventBuffer: persisted 12 events

# 游戏检测（有游戏运行时）
INFO: Game detected — switching to CPU inference

# 查询处理
INFO: Retriever: time_range=None, query_vec_dim=1024
```

---

### Q: 如何手动测试 API

可以用浏览器或 curl 直接调用 API：

```bash
# 健康检查
curl http://localhost:8765/status

# 查看今日活动
curl http://localhost:8765/events/today

# 查看已钉入记忆
curl http://localhost:8765/memory/pinned

# 发送聊天（非流式）
curl -X POST http://localhost:8765/chat \
  -H "Content-Type: application/json" \
  -d "{\"query\": \"今天我做了什么\", \"stream\": false}"
```
