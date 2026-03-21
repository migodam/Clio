# Clio 详细使用手册

> 完整的中文使用说明，涵盖安装、配置、日常使用、功能说明等所有内容。
> 当前版本：**Phase 4**（控制面板 + 桌面宠物双窗口模式）

---

## 目录

1. [前置条件](#1-前置条件)
2. [首次安装与配置](#2-首次安装与配置)
3. [日常启动流程](#3-日常启动流程)
4. [首次运行：新手引导向导](#4-首次运行新手引导向导)
5. [控制面板详解](#5-控制面板详解)
   - [5.1 主页（Home）](#51-主页home)
   - [5.2 活动记录（Activity）](#52-活动记录activity)
   - [5.3 记忆管理（Memory）](#53-记忆管理memory)
   - [5.4 设置（Settings）](#54-设置settings)
6. [桌面宠物详解](#6-桌面宠物详解)
   - [6.1 宠物本体操作](#61-宠物本体操作)
   - [6.2 聊天功能](#62-聊天功能)
   - [6.3 宠物动画状态](#63-宠物动画状态)
7. [系统托盘](#7-系统托盘)
8. [.env 配置文件详解](#8-env-配置文件详解)
9. [配置不同的 LLM 模式](#9-配置不同的-llm-模式)
10. [添加自定义宠物贴图](#10-添加自定义宠物贴图)
11. [打包成安装包](#11-打包成安装包)
12. [常见问题排查](#12-常见问题排查)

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

### 2.3 配置环境变量（可选，新手引导会帮你完成）

```bash
# 在项目根目录
copy .env.example .env
```

> Phase 4 新增了**新手引导向导**，首次启动时会引导你完成 Ollama 连接检测、模型选择和监控目录设置，**无需手动编辑 .env 文件**。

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

几秒后，屏幕上会出现 **Clio 控制面板**（1100×700 的普通窗口）。

> **Phase 4 变化：** 与旧版不同，Clio 启动后首先显示**控制面板**，而非直接显示透明宠物。宠物需要在控制面板中手动启动。

---

## 4. 首次运行：新手引导向导

**首次启动**（或清除浏览器本地存储后）会自动显示新手引导向导，共 3 步：

### 第 1 步：Ollama 连接检测

点击 **Check Connection** 按钮，Clio 会尝试连接 Ollama：

- **绿色提示（Connected）**：连接正常，显示当前模型名称，点击 **Continue →** 继续
- **红色提示（Not connected）**：连接失败，按提示操作：
  1. 安装 Ollama（ollama.ai）
  2. 在命令行运行 `ollama serve`
  3. 运行 `ollama pull qwen3:8b`
  4. 再次点击 **Check Connection**

### 第 2 步：选择语言模型

从下拉菜单中选择你已下载的 Ollama 模型（默认选中 `qwen3:8b`）。

- 嵌入模型固定为 **BGE-M3**（本地运行，无需选择）
- 点击 **Apply →** 保存配置并进入下一步

### 第 3 步：设置监控目录

在文本框中填写你希望 Clio 监控的文件夹（每行一个路径）：

```
C:\Users\你的用户名\Desktop
C:\Users\你的用户名\Documents
C:\Users\你的用户名\Downloads
```

- 点击 **Finish** 保存并进入控制面板
- 点击 **Skip** 跳过（可以之后在设置中添加）

完成向导后，**以后启动都会直接进入控制面板主页**，不再显示向导。

> 如果需要重新运行向导，在浏览器开发者工具中执行 `localStorage.removeItem('clio_onboarded')` 后刷新页面。

---

## 5. 控制面板详解

控制面板是 Clio 的主界面，1100×700 大小的普通窗口，左侧为导航栏，右侧为内容区。

**导航栏项目：**

| 图标 | 页面 | 功能 |
|------|------|------|
| ⌂ | Home（主页） | 系统状态、快速统计、启动/停止宠物 |
| 📊 | Activity（活动） | 事件图表、时间线、近期文件 |
| 📌 | Memory（记忆） | 管理钉入的记忆 |
| ⚙️ | Settings（设置） | 所有配置项 |

关闭控制面板窗口不会退出程序，Clio 会缩到系统托盘继续运行。

---

### 5.1 主页（Home）

主页分三个区域：

#### 系统状态（System Health）

4 张状态卡片，实时显示各组件运行状态：

| 卡片 | 显示内容 | 绿色 = 正常 / 红色 = 异常 |
|------|---------|--------------------------|
| LLM | Ollama 连接状态 + 当前模型名 | `Connected` / `Offline` |
| LanceDB | 向量数据库路径是否存在 | `Ready` / `Not found` |
| SQLite | 关系数据库路径是否存在 | `Ready` / `Not found` |
| Collectors | 各收集器运行状态 | 三个点：文件监控、窗口追踪、屏幕OCR |

> 状态每 10 秒自动刷新一次。

#### 快速统计（Quick Stats）

3 张数字卡片：
- **Events Today** — 今日已收集的事件数
- **Total Events** — 数据库中的总事件数
- **Pinned Memories** — 已手动钉入的记忆数

#### 桌面宠物控制（Desktop Pet）

- 显示宠物当前状态（**running** / **not running**）
- 点击 **Launch Pet**（绿色按钮）→ 屏幕上出现 160×220 透明悬浮宠物窗口
- 点击 **Stop Pet**（灰色按钮）→ 宠物窗口隐藏（数据继续收集）

---

### 5.2 活动记录（Activity）

#### 日期范围筛选

页面顶部有两个日期选择器（From / To），默认显示今天的数据：
1. 选择开始日期和结束日期
2. 点击 **Apply** 按钮加载对应时间段的数据

#### 事件类型图表

水平条形图，展示各事件类型的数量（如 `app_switch`、`file_open`、`screen_ocr` 等），按数量从多到少排列。

#### 近期事件时间线

列出最近 20 条事件，格式：

```
HH:MM   应用名称   事件内容预览（前80字符）
```

#### 近期文件

列出最近 20 个被监控到的文件，显示文件名、类型和修改时间。

---

### 5.3 记忆管理（Memory）

#### 查看已钉入记忆

页面显示所有手动钉入的记忆列表，包含：
- **Name** — 记忆名称（文件名或标签）
- **Type** — 类型（`file` 或 `text`）
- **Date Added** — 钉入时间
- **删除按钮（×）** — 点击后记忆渐隐消失，并从数据库中移除

空列表时显示：`Drop files or pin text to build your memory`

#### 钉入文本

点击右上角的 **+ Pin Text** 按钮，弹出对话框：
1. **Label** — 为这段文本起一个名字（如"项目计划"、"会议记录"）
2. **Content** — 粘贴要记住的内容
3. 点击 **Pin** 保存，宠物查询时会优先引用这段内容（权重 ×1.5）

#### 拖拽上传文件

将文件从文件管理器直接拖到右上角的虚线框中：
- 支持格式：`.txt`、`.md`、`.pdf`、`.docx`、`.xlsx`、`.pptx`、`.py`、`.js`、`.json` 等
- 拖入后 Clio 自动解析文件内容、分块、向量化并存入数据库
- 完成后显示 `Pinned 文件名` 提示

---

### 5.4 设置（Settings）

设置页面分为 5 个区域，修改后点击底部 **Save Settings** 按钮生效。

#### LLM 后端

**本地模式（Local / Ollama）** ← 推荐，完全离线

| 字段 | 说明 | 默认值 |
|------|------|-------|
| Ollama URL | Ollama 服务地址 | `http://localhost:11434` |
| LLM Model | 对话模型（下拉菜单，自动从 Ollama 获取） | `qwen3:8b` |
| LLM Timeout | 请求超时秒数 | `30` |

**API 模式（API / OpenAI 兼容）**

| 字段 | 说明 |
|------|------|
| Base URL | API 服务地址 |
| API Key | 密钥（留空 = 保持现有密钥不变） |
| Model Name | 模型名称 |
| LLM Timeout | 请求超时秒数 |

#### 嵌入模型（Embeddings）

嵌入始终在本地运行，保护隐私。显示当前使用的嵌入模型（默认 `bge-m3`）。

#### RAG 检索参数

| 字段 | 说明 | 默认值 |
|------|------|-------|
| Top K Results | 每次查询返回的最大结果数 | `5` |
| Pinned Memory Weight | 钉入记忆的权重倍数 | `1.5` |

#### 文件监控

| 字段 | 说明 |
|------|------|
| Watch Directories | 监控目录，每行一个路径 |
| Screenpipe URL | OCR 服务地址（未安装可忽略） |

#### 高级（Advanced）

| 字段 | 说明 | 默认值 |
|------|------|-------|
| Batch Interval | 定时写入间隔（秒） | `300` |
| Batch Size | 触发提前写入的事件数 | `50` |
| Backend Port | 后端监听端口 | `8765` |

#### 保存

点击 **Save Settings**：
- **Saved!**（绿色）— 设置已保存，3 秒后消失
- **Restart required to apply changes**（橙色）— 修改了 LLM 模式或 Ollama 地址等关键配置，需要重启后端（`Ctrl+C` 后重新运行 `uvicorn`）才能生效

---

## 6. 桌面宠物详解

宠物窗口是 160×220 的透明悬浮窗，常驻在屏幕上，始终置顶。

### 6.1 宠物本体操作

| 操作 | 效果 |
|------|------|
| **鼠标悬停** | 显示聊天输入框 |
| **左键按住拖动** | 拖动宠物到屏幕任意位置 |
| **右键单击** | 打开记忆面板（Memory Panel） |
| **拖文件到窗口** | 将文件"钉入"记忆 |

---

### 6.2 聊天功能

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
- **自动消失：** 回答完成 15 秒后输入框自动隐藏

**错误提示说明：**

| 提示信息 | 原因 |
|---------|------|
| "I can't reach my brain right now" | 后端未启动或 Ollama 未运行 |
| "That took too long, try a shorter question" | 问题太复杂或模型响应超时（30s） |
| "I don't have anything on that yet" | 相关记忆为空（还没有收集到该内容） |

---

### 6.3 宠物动画状态

| 状态 | 触发时机 |
|------|---------|
| `idle` 待机 | 默认状态 |
| `thinking` 思考 | 正在处理问题 |
| `talking` 说话 | 正在输出回答 |
| `happy` 高兴 | 文件钉入成功 |
| `receive_file` 接收文件 | 拖文件悬停时 |
| `drag` 拖动 | 被拖动时 |
| `sleep` 睡觉 | 超过 30 分钟无操作 |

---

## 7. 系统托盘

关闭控制面板或宠物窗口后，Clio 缩到系统托盘（屏幕右下角通知区域）继续后台运行。

**托盘图标右键菜单：**

| 菜单项 | 功能 |
|-------|------|
| Open Control Panel | 显示控制面板主窗口 |
| *(分隔线)* | |
| Launch Pet | 显示透明宠物悬浮窗 |
| Stop Pet | 隐藏宠物窗口（后台继续运行） |
| *(分隔线)* | |
| Quit | 完全退出程序 |

> 要彻底关闭 Clio，必须通过托盘菜单的 **Quit** 退出。

---

## 8. .env 配置文件详解

`.env` 文件位于项目根目录（`backend/` 同级）。**Phase 4 起，大部分配置可直接在控制面板的 Settings 页面修改，无需手动编辑此文件。**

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

# LLM 请求超时秒数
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
# 监控的目录，逗号分隔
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

## 9. 配置不同的 LLM 模式

### 方案 A：本地 Ollama（默认，推荐）

完全离线，适合有 GPU 的机器。在控制面板 Settings 中选择 `Local (Ollama)` 即可。

**使用其他本地模型：**

```bash
# 先用 Ollama 拉取想要的模型
ollama pull llama3.2:8b

# 然后在控制面板 Settings → LLM Backend → LLM Model 下拉菜单中选择
```

任何 Ollama 支持的模型都可以使用。推荐参数量在 7B~14B 之间。

---

### 方案 B：OpenAI API

在控制面板 Settings 中选择 `API (OpenAI-compatible)`，填写：

| 字段 | 值 |
|------|---|
| Base URL | `https://api.openai.com/v1` |
| API Key | `sk-你的密钥` |
| Model Name | `gpt-4o-mini` |

---

### 方案 C：其他 OpenAI 兼容 API

**DeepSeek（推荐，价格便宜）：**

| 字段 | 值 |
|------|---|
| Base URL | `https://api.deepseek.com/v1` |
| API Key | 你的 DeepSeek API Key |
| Model Name | `deepseek-chat` |

**LM Studio（本地 OpenAI 兼容服务器）：**

| 字段 | 值 |
|------|---|
| Base URL | `http://localhost:1234/v1` |
| API Key | `lm-studio` |
| Model Name | 你在 LM Studio 中加载的模型名 |

**保存后若提示 `Restart required`：** 按 `Ctrl+C` 停止后端，重新运行 `uvicorn main:app --host 0.0.0.0 --port 8765`。

---

## 10. 添加自定义宠物贴图

无贴图时宠物显示彩色方块（功能完全正常），添加 PNG 贴图后会自动切换为动画。

### 目录结构

在 `frontend/public/assets/sprites/` 下按如下结构放置文件：

```
sprites/
├── idle/           ← 8 帧 (idle_000.png ~ idle_007.png)
├── thinking/       ← 6 帧 (thinking_000.png ~ thinking_005.png)
├── talking/        ← 6 帧
├── happy/          ← 6 帧（播完返回 idle）
├── receive_file/   ← 8 帧（播完返回 idle）
├── drag/           ← 4 帧
└── sleep/          ← 6 帧
```

### 图片规格

- **尺寸：** 120 × 120 像素
- **格式：** PNG，支持透明背景（RGBA）
- **帧命名：** 必须三位数编号（`000`、`001` ...）

### 只制作部分状态

不需要做所有状态。优先制作：`idle` → `thinking` → `talking`，这三个状态覆盖了 90% 的使用时间。

---

## 11. 打包成安装包

```bash
# 在项目根目录
python scripts/build.py
```

安装包输出路径：

```
frontend/src-tauri/target/release/bundle/nsis/DesktopPet_0.1.0_x64-setup.exe
```

目标机器需要安装 Ollama 并拉取 `qwen3:8b` 和 `bge-m3` 模型。

---

## 12. 常见问题排查

### Q: 启动后只看到控制面板，宠物在哪里？

Phase 4 中宠物需要手动启动。在控制面板主页（Home）找到 **Desktop Pet** 卡片，点击绿色的 **Launch Pet** 按钮。

---

### Q: 新手引导反复出现

在浏览器开发者工具（F12）的 Console 中执行：
```js
localStorage.setItem('clio_onboarded', 'true')
```
然后刷新页面。

---

### Q: 控制面板显示 "Backend error" 或状态全红

1. 确认后端在运行：访问 `http://localhost:8765/status`
2. 确认 Ollama 在运行：`ollama list`
3. 检查 `.env` 中的 `OLLAMA_BASE_URL` 是否正确

---

### Q: 聊天显示 "I can't reach my brain right now"

1. 确认后端在运行：`http://localhost:8765/status`
2. 确认 Ollama 在运行：`ollama list` 看是否有 `qwen3:8b`
3. 检查 `.env` 中的 `OLLAMA_BASE_URL`

---

### Q: 聊天回答很慢或超时

- 默认超时 30 秒，可在 Settings → LLM Timeout 调大（如 60）
- 如果在玩游戏，游戏检测会切换到 CPU 推理，速度会慢 3~5 倍

---

### Q: 拖拽文件到 Memory 页面没反应

- 确认后端在运行
- 确认文件格式受支持（PDF、docx、txt 等）
- 检查后端终端是否有报错

---

### Q: 设置保存后提示 "Restart required"

某些设置（如 LLM 模式、Ollama 地址、端口号）在后端启动时加载，修改后需要重启后端：

```bash
# 在后端终端按 Ctrl+C，然后重新运行：
uvicorn main:app --host 0.0.0.0 --port 8765 --reload
```

---

### Q: Activity 页面图表没有数据

- 数据收集需要时间，刚启动时属正常
- 确认 Settings 中的 Watch Directories 目录存在
- 使用电脑一段时间后数据会逐渐积累

---

### Q: 如何重置所有数据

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

### Q: 如何手动测试 API

```bash
# 健康检查
curl http://localhost:8765/status

# 查看当前设置
curl http://localhost:8765/settings

# 查看今日活动
curl http://localhost:8765/events/today

# 查看已钉入记忆
curl http://localhost:8765/memory/pinned

# 获取可用 Ollama 模型列表
curl http://localhost:8765/ollama/models

# 发送聊天（非流式）
curl -X POST http://localhost:8765/chat \
  -H "Content-Type: application/json" \
  -d "{\"query\": \"今天我做了什么\", \"stream\": false}"
```

---

### Q: 查看后端实时日志

后端运行时，终端会持续输出日志：

```
# 正常收集数据
INFO: WindowTracker: app_switch — Code.exe

# 批量写入向量数据库
INFO: EventBuffer: flushing 12 events
INFO: EventBuffer: persisted 12 events

# 查询处理
INFO: Retriever: time_range=None, query_vec_dim=1024
```
