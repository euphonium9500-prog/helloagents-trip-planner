# HelloAgents智能旅行助手 🌍✈️

基于 HelloAgents 框架构建的智能旅行规划助手，集成高德地图 MCP 服务，提供个性化的旅行计划生成、账号登录和行程管理。

## ✨ 功能特点

- 🤖 **AI驱动的旅行规划**：基于 HelloAgents 框架的 SimpleAgent，智能生成详细的多日旅程
- 🗺️ **高德地图集成**：通过 MCP 协议接入高德地图服务，支持景点搜索、路线规划、天气查询
- 🧠 **智能工具调用**：Agent 自动调用高德地图 MCP 工具，获取实时 POI、路线和天气信息
- 🖼️ **目的地美图**：集成 Unsplash API，为目的地展示高质量实景图片
- 🎨 **现代化前端**：Vue3 + TypeScript + Vite，响应式设计，流畅的用户体验
- 📱 **完整功能**：包含住宿、交通、餐饮和景点游览时间推荐
- ⏱️ **实时规划进度**：展示后端实际执行阶段、地图工具调用、已用时间和最近动态，支持失败提示与备用方案提醒
- 👤 **账号与历史行程**：支持注册、登录、保存、编辑、删除和导出个人行程
- 🛣️ **真实道路路线**：按天查询相邻景点之间的驾车、步行或公交路线，并展示距离与耗时
- 🐳 **容器化部署**：提供 Docker Compose、数据库迁移、备份和跨电脑迁移说明

## 🏗️ 技术栈

### 后端
- **框架**：HelloAgents（基于 SimpleAgent）
- **API**：FastAPI
- **数据层**：SQLAlchemy + Alembic + MySQL 8.4
- **MCP工具**：amap-mcp-server（高德地图）
- **LLM**：Qwen2.5-7B-Instruct（硅基流动 OpenAI 兼容接口）
- **图片服务**：Unsplash API

### 前端
- **框架**：Vue 3 + TypeScript
- **构建工具**：Vite
- **UI组件库**：Ant Design Vue
- **地图服务**：高德地图 JavaScript API
- **HTTP客户端**：Axios
- **导出能力**：html2canvas + jsPDF

## 📁 项目结构

```
helloagents-trip-planner/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── agents/            # Agent实现
│   │   │   └── trip_planner_agent.py
│   │   ├── api/               # FastAPI路由
│   │   │   ├── main.py
│   │   │   └── routes/
│   │   │       ├── trip.py         # 旅行计划生成与 SSE 进度
│   │   │       ├── map.py          # POI、天气与道路路线
│   │   │       ├── poi.py          # POI详情与图片代理
│   │   │       ├── auth.py         # 注册、登录与当前账号
│   │   │       └── saved_trips.py  # 历史行程 CRUD
│   │   ├── services/          # 服务层
│   │   │   ├── amap_service.py        # 高德地图 MCP 服务
│   │   │   ├── road_route_service.py  # 高德道路路线 Web 服务
│   │   │   ├── llm_service.py         # LLM 服务
│   │   │   └── unsplash_service.py    # Unsplash 图片服务
│   │   ├── models/            # 数据模型
│   │   │   └── schemas.py
│   │   └── config.py          # 配置管理
│   ├── requirements.txt
│   └── .env.example
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/        # Vue组件
│   │   ├── services/          # API服务
│   │   ├── types/             # TypeScript类型
│   │   └── views/             # 页面视图（Home / Result）
│   ├── public/destinations/   # 内置目的地图片
│   ├── tests/                 # 前端服务测试
│   ├── package.json
│   └── vite.config.ts
├── scripts/                    # 辅助脚本
│   ├── windows/                # Windows启动与停止脚本
│   │   ├── start.bat / start.ps1
│   │   └── stop.bat / stop.ps1
│   ├── glm-4.7-flash-free.py   # 模型连通性测试
│   ├── kimi-k2.6.py
│   └── Qwen2.5-7B-Instruct.py
├── docs/                       # 补充说明文档
│   └── 环境配置.txt
└── compose.yaml                # Docker Compose部署入口
```

## 🚀 快速开始

### Docker Compose 部署（适合换电脑与独立运行）

已提供前端 Nginx、后端 API 和 MySQL 三个服务。复制 `deploy/.env.example` 为 `deploy/.env` 并填写密钥和密码后，在根目录执行：

```powershell
docker compose --env-file deploy/.env up -d --build --wait --wait-timeout 300
```

访问 `http://localhost:5173`。后端对外提供 `http://127.0.0.1:8001`，前端通过同源代理访问 API。后端自动执行数据库迁移，数据保存在独立 Docker 卷中。完整的配置、备份、跨电脑迁移与镜像导出步骤见 [Docker 部署说明](deploy/README.md)。

### 前提条件

- Python 3.10+
- Node.js 18+
- MySQL 8（本机或 WSL）
- 高德地图 API 密钥（Web服务 API 和 Web端 JS API），[申请地址](https://lbs.amap.com/)
- 硅基流动 API 密钥（SILICONFLOW_API_KEY）
- Unsplash API 密钥（[申请地址](https://unsplash.com/developers)）

### 初始化数据库

当前账号密码写入 `users.password`，数据库读取者可以看到原密码。系统兼容已有 Argon2 哈希，并在使用旧哈希成功登录后迁移为当前存储格式。接口响应不返回密码。

在已启动的 MySQL 8 中用管理员账号执行以下语句，把密码占位符替换成本地密码。

```sql
CREATE DATABASE trip_planner CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
CREATE USER 'trip_planner'@'localhost' IDENTIFIED BY 'REPLACE_WITH_LOCAL_PASSWORD';
GRANT ALL PRIVILEGES ON trip_planner.* TO 'trip_planner'@'localhost';
```

按 `backend/.env.example` 将 `DATABASE_URL`、`AUTH_SECRET_KEY` 和 `AUTH_TOKEN_MINUTES` 加入本地 `backend/.env`。已有 `.env` 时追加这些配置即可。MySQL 地址和端口按实际监听设置，连接密码中的 `@`、`#`、`%` 等字符需要百分号编码。运行下面的命令生成签名密钥，将输出填入 `AUTH_SECRET_KEY` 并在重启后继续使用同一个值。会话默认 120 分钟，支持 1–1440 分钟。

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

安装后端依赖后，从项目根目录执行迁移。已有数据库升级时也使用同一命令。

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

若首次运行时尚未创建 `.venv`，先执行 `python -m venv .venv`。使用 WSL 或其他虚拟环境时，在激活环境后执行 `python -m pip install -r backend/requirements.txt` 和 `python -m alembic -c backend/alembic.ini upgrade head`。

### Windows 一键启动（推荐）

```powershell
.\scripts\windows\start.ps1  # 或双击 scripts\windows\start.bat
```

完成数据库初始化后运行 `scripts/windows/start.ps1`。脚本会检查环境、准备依赖，并同时启动后端（读取 `backend/.env` 中的 `PORT`，默认 8000）和前端（端口 5173）。后端端口被占用时会停止并提示，避免误连其他项目服务。修改后端端口时，需要同步修改 `frontend/.env` 中的 `VITE_API_BASE_URL`，例如 `PORT=8001` 对应 `VITE_API_BASE_URL=http://127.0.0.1:8001`。停止服务运行 `scripts/windows/stop.ps1`，也可以双击对应的 `.bat` 文件。

当前本机开发环境使用独立容器 `helloagents-trip-planner-mysql`（MySQL 8.4，映射至 `127.0.0.1:3307`）和后端端口 8001。数据库保存在 Docker 卷 `helloagents-trip-planner-mysql-data`；数据库连接和认证密钥位于本地 `backend/.env`，容器初始化凭据位于 `backend/.env.mysql.local`，均不提交 Git。Docker 重启后若数据库未启动，可运行 `docker start helloagents-trip-planner-mysql`。

### 手动启动

#### 后端

1. 创建虚拟环境并安装依赖
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 LLM / 高德地图 / Unsplash API 密钥
```

在项目根目录 `.env` 配置 `SILICONFLOW_API_KEY=你的密钥` 和 `MODEL_NAME=Qwen/Qwen2.5-7B-Instruct`。后端会显式加载 `backend/.env` 和根目录 `.env`，与启动目录无关；已有进程环境变量优先。`MODEL_NAME`、`SILICONFLOW_API_KEY` 优先于兼容的 `LLM_MODEL_ID`、`LLM_API_KEY`。

默认接口为 `https://api.siliconflow.cn/v1`，温度为 0.7，单次最大输出为 8,192 tokens。`backend/.env` 中可通过 `LLM_RPM=1000`、`LLM_TPM=50000` 调整限额。所有 Agent 的普通及流式调用共享进程内 60 秒滑动窗口，按 UTF-8 输入字节数保守估算 token 并预留最大输出，预算不足时等待；429 按 Retry-After 或指数退避重试。单次预算超过 TPM 会直接报错。多个服务进程或其他程序共用同一密钥时，需分摊配额或使用集中式限流。修改配置后请重启后端。

3. 在 `backend` 下运行迁移并启动后端服务
```bash
alembic upgrade head
uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端

1. 安装依赖
```bash
cd frontend
npm install
```

2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，填入高德地图 Web API Key 和 Web端 JS API Key
```

3. 启动开发服务器
```bash
npm run dev
```

4. 打开浏览器访问 `http://localhost:5173`

## 📝 使用指南

1. 从页面右上角注册并登录，再在首页填写旅行信息：
   - 目的地城市
   - 旅行日期和天数
   - 交通方式偏好
   - 住宿偏好
   - 旅行风格标签

2. 点击"生成旅行计划"按钮

   页面会实时展示初始化、搜索景点、查询天气、推荐酒店、编排行程、校验结果六个阶段，以及当前工具调用和耗时。百分比表示阶段进度，不代表预计剩余时间；长时间生成时会停留在实际执行阶段。失败或断线后可直接重新提交；如果生成的是备用示例行程，页面会明确提醒核实内容。

3. 系统将：
   - 调用 HelloAgents Agent 生成初步计划
   - Agent 自动调用高德地图 MCP 工具搜索景点
   - Agent 获取天气信息和路线规划
   - 整合所有信息生成完整行程

4. 成功生成完整行程后，页面自动保存并打开可刷新的详情。保存失败时可在预览页重试，重试沿用同一请求 ID。

5. 在结果页查看以下内容：
   - 每日详细行程
   - 景点信息与地图标记
   - 交通路线规划
   - 天气预报
   - 餐饮推荐

6. 从顶部「历史行程」查看自己的已保存行程。打开详情后，可编辑、保存、确认删除，也可通过「导出行程」下载 PNG 或 PDF。登录保留在当前浏览器会话。旧游客行程可在原浏览器的 `/result` 查看，账号历史只收录保存到数据库的行程。

结果页“景点地图”右上角提供“真实路线”开关，默认关闭，仅显示景点位置。开启后，按每天相邻景点顺序查询高德道路路线；可按行程交通方式自动选择，也可手动切换驾车、步行、公交/地铁。“混合”默认按驾车查询。地图下方显示查询进度和各段距离、交通耗时的合计（不含游览时间）。不同日期不会相连；失败段显示提示，不以直线代替。关闭或切换方式会取消当前前端请求并清理旧路线，已到达高德的请求仍可能计入服务配额。

真实路线由后端 `POST /api/map/route/coordinates` 调用高德 Web 服务获取道路几何，使用现有 `backend/.env` 的 `AMAP_API_KEY`；前端仍使用 `VITE_AMAP_WEB_JS_KEY` 显示地图。此功能不调用大模型，不依赖 JS 路线插件的安全码配置。修改后请重启后端并刷新前端。

## 🔧 核心实现

### HelloAgents Agent集成

```python
from hello_agents import SimpleAgent
from hello_agents.tools import MCPTool
from app.services.llm_service import get_llm

# 创建高德地图MCP工具
amap_tool = MCPTool(
    name="amap",
    server_command=["uvx", "amap-mcp-server"],
    env={"AMAP_MAPS_API_KEY": "your_api_key"},
    auto_expand=True
)

# 创建旅行规划Agent
agent = SimpleAgent(
    name="旅行规划助手",
    llm=get_llm(),
    system_prompt="你是一个专业的旅行规划助手..."
)

# 添加工具
agent.add_tool(amap_tool)
```

### MCP工具调用

Agent 可以自动调用以下高德地图 MCP 工具：
- `maps_text_search`：搜索景点POI
- `maps_weather`：查询天气
- `maps_direction_walking_by_address`：步行路线规划
- `maps_direction_driving_by_address`：驾车路线规划
- `maps_direction_transit_integrated_by_address`：公共交通路线规划

## 📄 API文档

手动启动后访问 `http://localhost:8000/docs`，Compose 部署后访问 `http://localhost:8001/docs` 查看完整的 API 文档（Swagger UI）。

| 接口 | 用途 |
| --- | --- |
| `POST /api/auth/register` | 提交 `username`、`password` 注册账号 |
| `POST /api/auth/login` | 提交账号密码，获取有时效的 Bearer 令牌 |
| `GET /api/auth/me` | 获取当前账号 |
| `GET /api/trips` | 按更新时间、ID 倒序查询当前账号的历史摘要 |
| `POST /api/trips` | 提交 `plan` 和 UUID 格式的 `client_request_id`，首次创建返回 201，重试返回已有记录和 200 |
| `GET /api/trips/{id}` | 获取行程详情 |
| `PUT /api/trips/{id}` | 提交 `plan` 替换行程 |
| `DELETE /api/trips/{id}` | 删除行程，返回 204 |
| `GET /api/map/poi` | 按城市和关键词搜索 POI |
| `GET /api/map/weather` | 查询城市天气 |
| `POST /api/map/route/coordinates` | 查询两组坐标之间的真实道路路线 |
| `GET /api/poi/detail/{poi_id}` | 获取 POI 详情 |
| `GET /api/poi/photo` | 获取景点图片代理 |

当前账号与行程接口需要 `Authorization: Bearer <token>`。失效会话返回 401，重复用户名返回 409，非法请求数据返回 422，查询或变更不可见行程返回 404。数据库与行程接口时间戳使用 UTC。

前端使用 `POST /api/trip/plan/stream` 接收 SSE 事件：`progress` 包含 `stage`、`percent`、`message`、`status`；`result` 包含与普通接口一致的完整计划响应；`error` 表示生成失败。连接空闲时每 15 秒发送一次心跳。部署反向代理时，应关闭该路径的响应缓冲并允许长连接。原有 `POST /api/trip/plan` JSON 接口继续可用。

回归验证（无需调用真实模型或地图服务）：

```bash
cd backend
python -X utf8 -m unittest discover -s tests
cd ../frontend
npm test
npm run build
```

## 🤝 贡献指南

欢迎提交 Pull Request 或 Issue！

## 📜 开源协议

CC BY-NC-SA 4.0

## 🙏 致谢

- [HelloAgents](https://github.com/datawhalechina/Hello-Agents) - 智能体教程
- [HelloAgents框架](https://github.com/jjyaoao/HelloAgents) - 智能体框架
- [高德地图开放平台](https://lbs.amap.com/) - 地图服务
- [amap-mcp-server](https://github.com/sugarforever/amap-mcp-server) - 高德地图MCP服务器
- [Unsplash](https://unsplash.com/) - 图片服务

---

**HelloAgents智能旅行助手** - 让旅行计划变得简单而智能 🌈
