# AI-SALES-OS

AI-SALES-OS 是一个面向销售自动化场景的全栈单仓项目，目标是把 CRM、Agent、知识库、异步任务和 AI 搜索能力组合成一个可运行的销售工作台。

当前版本已经具备以下核心能力：

- CRM 基础实体管理：公司、联系人、线索、商机、活动
- Agent 运行框架：线索评分、需求分析、邮件生成、企业调研
- RAG 知识库：上传、解析、分片、嵌入、混合检索
- 事件与工作流：线索创建后自动触发评分、需求分析与邮件任务
- 统一 AI 搜索中心：同时聚合模拟全网企业、内部 CRM 与知识库结果
- AI 搜索结果一键加入 CRM：支持创建或复用 `Company + Lead`

## 项目截图级能力概览

### 业务侧

- 仪表盘：展示线索数、商机金额、转化率等关键指标
- 公司管理：维护公司档案、行业、规模、官网和地址
- 联系人管理：维护联系人、职位和所属公司
- 线索管理：查看线索、评分、需求分析，进入线索详情
- 商机管理：维护商机金额、阶段、概率和预计成交时间
- 知识库：上传文档、查看文档列表、搜索知识片段
- Agent 管理：查看已注册 Agent，并支持手动运行
- AI 搜索中心：输入自然语言画像，统一返回外部企业、CRM 命中、知识库命中和推荐动作

### 技术侧

- FastAPI 分层后端
- Next.js 14 前端
- PostgreSQL + Redis
- Celery 异步任务
- FAISS 向量检索
- OpenAI / Anthropic / Gemini 多厂商适配
- Docker Compose 一键启动

## 技术栈

### 后端

- `FastAPI`
- `SQLAlchemy 2.0` 异步模式
- `Alembic`
- `Pydantic v2`
- `PostgreSQL 15`
- `Redis 7`
- `Celery 5`

### 前端

- `Next.js 14`
- `React 18`
- `TypeScript`
- `Tailwind CSS`

### AI 与检索

- 自定义 `BaseAgent` / `AgentRegistry`
- 多厂商 LLM Provider 抽象
- `FAISS` 向量库
- 关键词 + 语义混合检索
- AI 搜索中心 mock / API 双模式预留

### 基础设施

- `Docker Compose`
- `Nginx`

## 系统架构

后端遵循严格分层：

```text
api -> services -> repositories -> models
```

分层约束如下：

- `api`：只负责 HTTP 入口、依赖注入、参数绑定、统一响应
- `services`：负责业务逻辑、工作流编排、事件发布、Agent 调用
- `repositories`：负责数据库读写
- `models`：负责 ORM 实体

统一响应格式：

```json
{
  "code": 200,
  "data": {},
  "message": "success"
}
```

## 目录结构

```text
AI-SALES-OS/
├─ backend/
│  ├─ agents/          # Agent 基类、注册中心与具体 Agent
│  ├─ alembic/         # 数据库迁移
│  ├─ api/             # FastAPI 路由
│  ├─ core/            # 配置、数据库、异常
│  ├─ events/          # 事件模型与事件总线
│  ├─ knowledge/       # 文档解析、分片、导入
│  ├─ llm/             # 多厂商 LLM 适配层
│  ├─ models/          # ORM 模型
│  ├─ rag/             # 嵌入、向量库、检索、重排
│  ├─ repositories/    # 数据访问层
│  ├─ schemas/         # Pydantic Schema
│  ├─ services/        # 业务服务层
│  ├─ tasks/           # Celery 任务
│  ├─ workflows/       # 自动化工作流
│  ├─ alembic.ini
│  ├─ celery_app.py
│  └─ main.py
├─ docker/
│  ├─ backend.Dockerfile
│  ├─ frontend.Dockerfile
│  └─ nginx.conf
├─ frontend/
│  ├─ src/app/
│  ├─ src/components/
│  └─ src/lib/
├─ .env.example
├─ Makefile
├─ docker-compose.yml
└─ README.md
```

## 已实现功能

### CRM 模块

- `Company` CRUD
- `Contact` CRUD
- `Lead` CRUD
- `Opportunity` CRUD
- `Activity` CRUD

### Agent 模块

- `lead_scoring`
- `need_analysis`
- `email_agent`
- `research_agent`
- Agent 列表查询
- 按名称运行 Agent

### 知识库模块

- 上传文档
- 解析 PDF / DOC / DOCX / TXT
- 文本分片
- 生成嵌入
- 向量存储
- 关键词 + 语义混合搜索
- 文档列表与删除

### 事件与自动化

- 事件总线
- `LeadCreatedEvent`
- `LeadScoredEvent`
- `OpportunityCreatedEvent`
- 线索自动化工作流
- Celery 任务执行与重试

### AI 搜索中心

- 统一入口搜索全网企业、CRM 和知识库
- 当前默认 `hybrid` 低成本混合模式，无需真实 API Key
- 支持从 `backend/data/external_search/` 导入公开线索库 `CSV / JSON`
- 公开线索库可来自海关买家名录、展会参展商、行业黄页、官网整理
- 预留真实外部企业搜索 API 接入配置
- AI 搜索结果可一键加入 CRM
- 导入时自动去重并复用已有公司或线索

## 快速开始

### 1. 准备环境

建议使用：

- Docker Desktop 或 Docker Engine
- Docker Compose V2

如果通过默认 Docker 方式运行，本机不需要单独安装 Python 或 Node.js。

### 2. 创建环境变量文件

Windows PowerShell：

```powershell
Copy-Item .env.example .env
```

Linux / macOS：

```bash
cp .env.example .env
```

如果你希望直接复制完整配置，可以使用下面两套模板。

#### 单管理员 `.env` 模板

```env
APP_NAME=AI-SALES-OS
APP_ENV=local
APP_HOST=0.0.0.0
APP_PORT=8000
LOG_LEVEL=info

API_PREFIX=/api
API_V1_PREFIX=/api/v1
AUTH_SESSION_TTL_HOURS=168
ADMIN_USERNAME=ea
ADMIN_PASSWORD=change-this-admin-password
ADMIN_EMAIL=ea@local.admin
ADMIN_FULL_NAME=EA Admin
ADMIN_ACCOUNTS=[]

POSTGRES_DB=ai_sales_os
POSTGRES_USER=ai_sales_os
POSTGRES_PASSWORD=ai_sales_os_password

DATABASE_URL=postgresql+asyncpg://ai_sales_os:ai_sales_os_password@postgres:5432/ai_sales_os
SQLALCHEMY_ECHO=false

REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
CELERY_TASK_SOFT_TIME_LIMIT=240
CELERY_TASK_TIME_LIMIT=300
CELERY_TASK_MAX_RETRIES=3
CELERY_TASK_RETRY_DELAY_SECONDS=60

SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_USE_TLS=true
SMTP_FROM_EMAIL=

AI_SEARCH_PROVIDER=hybrid
AI_SEARCH_API_BASE_URL=
AI_SEARCH_API_KEY=
AI_SEARCH_WEB_PROVIDER=none
AI_SEARCH_WEB_API_KEY=
AI_SEARCH_INCLUDE_MOCK=false

LLM_PROVIDER=openai
EMBEDDING_PROVIDER=
LLM_TIMEOUT_SECONDS=60
LLM_MAX_RETRIES=3
LLM_RETRY_DELAY_SECONDS=1.0

OPENAI_API_KEY=
OPENAI_BASE_URL=
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

ANTHROPIC_API_KEY=
ANTHROPIC_BASE_URL=https://api.anthropic.com
ANTHROPIC_CHAT_MODEL=claude-3-5-sonnet-latest

GEMINI_API_KEY=
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
GEMINI_CHAT_MODEL=gemini-1.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001

KNOWLEDGE_BASE_DIR=backend/data/knowledge
RAG_INDEX_NAME=default
RAG_CHUNK_SIZE=800
RAG_CHUNK_OVERLAP=120
RAG_KEYWORD_WEIGHT=0.35
RAG_SEMANTIC_WEIGHT=0.65
RAG_TOP_K=5
EVENT_BUS_MAX_RETRIES=3
EVENT_BUS_RETRY_DELAY_SECONDS=1.0
LEAD_WORKFLOW_ENABLED=true
LEAD_WORKFLOW_SCORE_THRESHOLD=70
LEAD_WORKFLOW_AUTO_NEED_ANALYSIS=true
LEAD_WORKFLOW_AUTO_SEND_EMAIL=true
LEAD_WORKFLOW_EMAIL_SCENE=

NEXT_PUBLIC_API_BASE_URL=
```

#### 多管理员 `.env` 模板

```env
APP_NAME=AI-SALES-OS
APP_ENV=local
APP_HOST=0.0.0.0
APP_PORT=8000
LOG_LEVEL=info

API_PREFIX=/api
API_V1_PREFIX=/api/v1
AUTH_SESSION_TTL_HOURS=168
ADMIN_USERNAME=
ADMIN_PASSWORD=
ADMIN_EMAIL=
ADMIN_FULL_NAME=系统管理员
ADMIN_ACCOUNTS=[{"username":"ea","password":"change-this-admin-password","email":"ea@local.admin","full_name":"EA Admin"},{"username":"boss","password":"change-this-boss-password","email":"boss@local.admin","full_name":"Boss Admin"}]

POSTGRES_DB=ai_sales_os
POSTGRES_USER=ai_sales_os
POSTGRES_PASSWORD=ai_sales_os_password

DATABASE_URL=postgresql+asyncpg://ai_sales_os:ai_sales_os_password@postgres:5432/ai_sales_os
SQLALCHEMY_ECHO=false

REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
CELERY_TASK_SOFT_TIME_LIMIT=240
CELERY_TASK_TIME_LIMIT=300
CELERY_TASK_MAX_RETRIES=3
CELERY_TASK_RETRY_DELAY_SECONDS=60

SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_USE_TLS=true
SMTP_FROM_EMAIL=

AI_SEARCH_PROVIDER=hybrid
AI_SEARCH_API_BASE_URL=
AI_SEARCH_API_KEY=
AI_SEARCH_WEB_PROVIDER=none
AI_SEARCH_WEB_API_KEY=
AI_SEARCH_INCLUDE_MOCK=false

LLM_PROVIDER=openai
EMBEDDING_PROVIDER=
LLM_TIMEOUT_SECONDS=60
LLM_MAX_RETRIES=3
LLM_RETRY_DELAY_SECONDS=1.0

OPENAI_API_KEY=
OPENAI_BASE_URL=
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

ANTHROPIC_API_KEY=
ANTHROPIC_BASE_URL=https://api.anthropic.com
ANTHROPIC_CHAT_MODEL=claude-3-5-sonnet-latest

GEMINI_API_KEY=
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
GEMINI_CHAT_MODEL=gemini-1.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001

KNOWLEDGE_BASE_DIR=backend/data/knowledge
RAG_INDEX_NAME=default
RAG_CHUNK_SIZE=800
RAG_CHUNK_OVERLAP=120
RAG_KEYWORD_WEIGHT=0.35
RAG_SEMANTIC_WEIGHT=0.65
RAG_TOP_K=5
EVENT_BUS_MAX_RETRIES=3
EVENT_BUS_RETRY_DELAY_SECONDS=1.0
LEAD_WORKFLOW_ENABLED=true
LEAD_WORKFLOW_SCORE_THRESHOLD=70
LEAD_WORKFLOW_AUTO_NEED_ANALYSIS=true
LEAD_WORKFLOW_AUTO_SEND_EMAIL=true
LEAD_WORKFLOW_EMAIL_SCENE=

NEXT_PUBLIC_API_BASE_URL=
```

### 3. 启动服务

```bash
make start
```

等价命令：

```bash
docker compose up -d --build
```

### 4. 执行迁移

```bash
make migrate
```

等价命令：

```bash
docker compose exec backend alembic upgrade head
```

### 5. 检查容器状态

```bash
docker compose ps
```

### 6. 访问地址

- 前端：`http://localhost:3000`
- Nginx 统一入口：`http://localhost`
- Swagger：`http://localhost:8000/docs`
- OpenAPI：`http://localhost:8000/openapi.json`
- 健康检查：`http://localhost:8000/api/v1/health`

## Docker 服务说明

`docker-compose.yml` 当前包含以下服务：

- `postgres`：数据库，映射端口 `5432`
- `redis`：缓存与消息中间件，映射端口 `6379`
- `backend`：FastAPI 服务，映射端口 `8000`
- `celery-worker`：异步任务消费者
- `frontend`：Next.js 服务，映射端口 `3000`
- `nginx`：统一入口，映射端口 `80`

当前编排有两个关键点：

- `backend` 与 `celery-worker` 直接挂载本地 `./backend`
- `frontend` 通过 `BACKEND_INTERNAL_URL=http://backend:8000` 访问后端，而不是容器内的 `localhost`

## 环境变量说明

完整模板见 `./.env.example`。

### 应用基础配置

- `APP_NAME`
- `APP_ENV`
- `APP_HOST`
- `APP_PORT`
- `LOG_LEVEL`
- `API_PREFIX`
- `API_V1_PREFIX`
- `AUTH_SESSION_TTL_HOURS`

### 管理员账号配置

- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `ADMIN_EMAIL`
- `ADMIN_FULL_NAME`
- `ADMIN_ACCOUNTS`

说明：

- 如果只需要一个固定管理员，修改 `ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_EMAIL / ADMIN_FULL_NAME` 即可。
- 如果需要多个固定管理员，只需要在 `.env` 中设置 `ADMIN_ACCOUNTS`，系统启动时会自动同步这些管理员账号。
- 普通账户不受影响，仍然由管理员在系统内创建和管理。

单管理员示例：

```env
ADMIN_USERNAME=ea
ADMIN_PASSWORD=change-this-admin-password
ADMIN_EMAIL=ea@local.admin
ADMIN_FULL_NAME=EA Admin
ADMIN_ACCOUNTS=[]
```

多管理员示例：

```env
ADMIN_USERNAME=
ADMIN_PASSWORD=
ADMIN_EMAIL=
ADMIN_FULL_NAME=系统管理员
ADMIN_ACCOUNTS=[{"username":"ea","password":"change-this-admin-password","email":"ea@local.admin","full_name":"EA Admin"},{"username":"boss","password":"change-this-boss-password","email":"boss@local.admin","full_name":"Boss Admin"}]
```

补充说明：

- `ADMIN_ACCOUNTS` 使用 JSON 数组格式。
- 每一项至少包含 `username`、`password`、`email`，`full_name` 可选。
- `APP_ENV=prod` 时禁止使用 `00000000`、`12345678`、`admin123`、少于 12 位等弱管理员密码。
- 修改 `.env` 后，执行 `docker compose restart backend` 即可生效。

### 数据库配置

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `DATABASE_URL`
- `SQLALCHEMY_ECHO`

### Redis / Celery

- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `CELERY_TASK_SOFT_TIME_LIMIT`
- `CELERY_TASK_TIME_LIMIT`
- `CELERY_TASK_MAX_RETRIES`
- `CELERY_TASK_RETRY_DELAY_SECONDS`

### SMTP / 邮件发送

- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_USE_TLS`
- `SMTP_FROM_EMAIL`

说明：

- 如果 `SMTP_HOST` 为空，邮件任务会自动进入 mock 模式
- 未配置 SMTP 时，工作流仍然会执行，但不会真实发信

### AI 搜索中心

- `AI_SEARCH_PROVIDER`
- `AI_SEARCH_API_BASE_URL`
- `AI_SEARCH_API_KEY`
- `AI_SEARCH_DATA_DIR`
- `AI_SEARCH_MIN_CONFIDENCE`

当前建议：

```env
AI_SEARCH_PROVIDER=hybrid
AI_SEARCH_API_BASE_URL=
AI_SEARCH_API_KEY=
AI_SEARCH_WEB_PROVIDER=none
AI_SEARCH_WEB_API_KEY=
AI_SEARCH_INCLUDE_MOCK=false
AI_SEARCH_DATA_DIR=backend/data/external_search
AI_SEARCH_MIN_CONFIDENCE=55
```

说明：

- `mock`：使用内置行业样本结果，仅建议开发调试时临时开启
- `hybrid`：优先搜索公开线索库和已配置的联网搜索，推荐默认使用
- `api`：预留给后续接入你的真实企业搜索 API
- `AI_SEARCH_WEB_PROVIDER`：可选 `none / brave / serpapi / firecrawl`，当前已实现 Brave Search
- `AI_SEARCH_WEB_API_KEY`：联网搜索 API Key，未配置时不会访问外网搜索
- `AI_SEARCH_INCLUDE_MOCK`：是否允许返回 `.example` 内置样本，默认 `false`，避免把模拟公司混入客户池
- `AI_SEARCH_DATA_DIR`：放置公开线索库文件，支持 `CSV / JSON`
- `AI_SEARCH_MIN_CONFIDENCE`：低于该置信度的公开线索不进入结果列表

### LLM 配置

- `LLM_PROVIDER`
- `EMBEDDING_PROVIDER`
- `LLM_TIMEOUT_SECONDS`
- `LLM_MAX_RETRIES`
- `LLM_RETRY_DELAY_SECONDS`

#### OpenAI

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_CHAT_MODEL`
- `OPENAI_EMBEDDING_MODEL`

#### Anthropic

- `ANTHROPIC_API_KEY`
- `ANTHROPIC_BASE_URL`
- `ANTHROPIC_CHAT_MODEL`

#### Gemini

- `GEMINI_API_KEY`
- `GEMINI_BASE_URL`
- `GEMINI_CHAT_MODEL`
- `GEMINI_EMBEDDING_MODEL`

### RAG / 知识库

- `KNOWLEDGE_BASE_DIR`
- `RAG_INDEX_NAME`
- `RAG_CHUNK_SIZE`
- `RAG_CHUNK_OVERLAP`
- `RAG_KEYWORD_WEIGHT`
- `RAG_SEMANTIC_WEIGHT`
- `RAG_TOP_K`

### 事件与工作流

- `EVENT_BUS_MAX_RETRIES`
- `EVENT_BUS_RETRY_DELAY_SECONDS`
- `LEAD_WORKFLOW_ENABLED`
- `LEAD_WORKFLOW_SCORE_THRESHOLD`
- `LEAD_WORKFLOW_AUTO_NEED_ANALYSIS`
- `LEAD_WORKFLOW_AUTO_SEND_EMAIL`
- `LEAD_WORKFLOW_EMAIL_SCENE`

## 前端页面

当前主要页面包括：

- `/`：仪表盘
- `/companies`：公司管理
- `/contacts`：联系人管理
- `/leads`：线索管理
- `/leads/{id}`：线索详情
- `/opportunities`：商机管理
- `/knowledge`：知识库
- `/agents`：Agent 管理
- `/ai-search`：统一 AI 搜索中心

## API 总览

完整接口文档请访问 `http://localhost:8000/docs`。

### 系统接口

- `GET /api/v1/health`
- `GET /api/v1/users`
- `POST /api/v1/users`

### CRM 接口

- `GET /api/v1/companies`
- `GET /api/v1/companies/{id}`
- `POST /api/v1/companies`
- `PUT /api/v1/companies/{id}`
- `DELETE /api/v1/companies/{id}`
- `GET /api/v1/contacts`
- `GET /api/v1/contacts/{id}`
- `POST /api/v1/contacts`
- `PUT /api/v1/contacts/{id}`
- `DELETE /api/v1/contacts/{id}`
- `GET /api/v1/leads`
- `GET /api/v1/leads/{id}`
- `POST /api/v1/leads`
- `PUT /api/v1/leads/{id}`
- `DELETE /api/v1/leads/{id}`
- `GET /api/v1/opportunities`
- `GET /api/v1/opportunities/{id}`
- `POST /api/v1/opportunities`
- `PUT /api/v1/opportunities/{id}`
- `DELETE /api/v1/opportunities/{id}`
- `GET /api/v1/activities`
- `GET /api/v1/activities/{id}`
- `POST /api/v1/activities`
- `PUT /api/v1/activities/{id}`
- `DELETE /api/v1/activities/{id}`

### Agent 接口

- `GET /api/v1/agents`
- `POST /api/v1/agents/{name}:run`

### 知识库接口

- `POST /api/v1/knowledge/upload`
- `POST /api/v1/knowledge/search`
- `GET /api/v1/knowledge/documents`
- `DELETE /api/v1/knowledge/documents/{document_id}`

### AI 搜索接口

- `POST /api/v1/customer-search/query`
- `POST /api/v1/ai-search/query`
- `POST /api/v1/ai-search/add-to-crm`

## AI 搜索中心说明

`AI 搜索中心` 的目标不是只在本地 CRM 中查找，而是把三类信息整合在一个页面中：

- 模拟全网企业候选
- 内部 CRM 匹配结果
- 知识库命中片段

当前工作方式：

1. 用户输入自然语言目标客户画像
2. 后端解析查询意图
3. 返回外部企业候选、CRM 命中、知识库命中和推荐动作
4. 用户可将外部企业一键加入 CRM

### 一键加入 CRM

当用户点击 `一键加入 CRM` 时，系统会：

1. 按企业官网或企业名称做去重
2. 不存在则创建 `Company`
3. 按 `company_id + lead_name` 或来源复用 / 创建 `Lead`
4. 把 AI 搜索摘要、匹配原因、公开信号写入线索需求分析字段
5. 返回线索详情页路径

这使得 AI 搜索结果能够自然流入 CRM，而不是停留在一次性搜索结果里。

## Agent 能力

### `lead_scoring`

根据以下维度计算 `0-100` 分：

- 公司规模
- 行业匹配度
- 联系人职位
- 来源质量

### `need_analysis`

从对话中提取结构化结果：

- 客户需求
- 痛点
- 预算
- 决策周期

### `email_agent`

根据线索信息和需求分析结果生成个性化开发信，支持场景包括：

- `cold_outreach`
- `pain_point_followup`
- `demo_invitation`
- `proposal_followup`

### `research_agent`

根据企业名称生成结构化调研结果，当前以规则与模拟数据为主，后续可扩展为真实搜索 API。

## 知识库与 RAG 流程

知识库上传后会执行：

1. 上传文档
2. 解析内容
3. 文本分片
4. 生成嵌入
5. 写入向量索引
6. 执行关键词 + 语义混合检索
7. 简单重排返回结果

当前支持的主要文件类型：

- `PDF`
- `DOC`
- `DOCX`
- `TXT`

## 线索自动化工作流

工作流入口事件是 `LeadCreatedEvent`。

执行顺序：

1. 创建线索
2. 发布线索创建事件
3. 运行 `lead_scoring`
4. 当评分达到阈值时运行 `need_analysis`
5. 生成邮件内容
6. 投递到 Celery 邮件任务
7. 将评分与需求分析结果回写到数据库

当前已验证：

- `Lead.score` 自动更新
- `Lead.need_analysis_summary` 自动更新
- `Lead.need_analysis_result` 自动更新
- 邮件任务自动进入 Celery Worker

## 邮件发送说明

### Mock 模式

如果没有配置 SMTP，邮件任务会返回类似结果：

```json
{
  "status": "mocked",
  "delivery_mode": "mock"
}
```

这表示：

- 工作流和 Celery 链路是通的
- 但系统不会真实发邮件

### 真实发信

如果要对接 Mailtrap 或真实 SMTP，请在 `.env` 中配置：

```env
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_USE_TLS=true
SMTP_FROM_EMAIL=
```

然后重启相关服务：

```bash
docker compose up -d backend celery-worker
```

## 常用命令

```bash
make start
make stop
make migrate
make test
docker compose ps
docker compose logs backend
docker compose logs frontend
docker compose logs celery-worker
```

## 常见问题

### 1. `localhost` 返回 `502 Bad Gateway`

请确认 `nginx` 已启动，并使用当前仓库内的配置：

```bash
docker compose up -d nginx
```

本项目的 `nginx.conf` 已处理 Docker DNS 场景。

### 2. 前端访问后端报 `ECONNREFUSED`

请确认前端容器内部访问的是：

```text
http://backend:8000
```

不要把容器内后端地址写成 `localhost:8000`。

### 3. Swagger 有接口，但前端请求不到

优先检查：

- `frontend` 是否使用了最新构建
- `backend` 是否使用了最新容器实例
- 是否需要执行 `docker compose up -d --build --force-recreate backend frontend`

### 4. 创建线索后没有自动评分或自动发信

请确认：

- `LEAD_WORKFLOW_ENABLED=true`
- `LEAD_WORKFLOW_AUTO_NEED_ANALYSIS=true`
- `LEAD_WORKFLOW_AUTO_SEND_EMAIL=true`
- `celery-worker` 正常运行

### 5. AI 搜索中心没有真实联网搜索

这是当前版本的预期行为，但现在已经不是只能看纯模拟数据。

默认情况下：

- `AI_SEARCH_PROVIDER=hybrid`
- 优先读取 `backend/data/external_search/` 下的公开线索库文件
- 默认不返回 `.example` 系统内置样本，避免把模拟公司混入客户池
- 只有显式设置 `AI_SEARCH_INCLUDE_MOCK=true` 时，才会用内置行业样本做开发调试补全

推荐低成本方案：

- 把海关买家名录、展会参展商、行业黄页、官网整理数据导出为 `CSV / JSON`
- 放入 `backend/data/external_search/`
- 让系统按行业匹配度、采购/贸易信号、官网完整度自动排序

当你后续提供真实 API 时，只需要在 `.env` 中切换配置即可。

## 当前状态

当前仓库更偏向“可运行的产品骨架 + 已落地业务链路”，适合继续往以下方向扩展：

- 接入真实外部企业搜索 API
- 接入真实 SMTP / Mailtrap
- 增加工作流执行记录查询
- 增加自动化测试与 CI/CD
- 增加权限、多租户和更完整的销售流程

## License

当前仓库未单独声明 License；如果需要公开发布到 GitHub，建议补充 `MIT`、`Apache-2.0` 或内部专用许可证。
