# 知识库管理 API

基于 **FastAPI + SQLAlchemy + MySQL** 的文档管理后端。提供知识库文档的增删改查；在 `app/main.py` 中配置 CORS 与全局异常处理，方便前端联调和面试展示。

---

## 目录

- [功能概览](#功能概览)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [环境要求](#环境要求)
- [安装依赖](#安装依赖)
- [数据库配置](#数据库配置)
- [启动服务](#启动服务)
- [访问 API 文档](#访问-api-文档)
- [接口说明](#接口说明)
- [全局异常处理](#全局异常处理)
- [跨域说明](#跨域说明)

---

## 功能概览

- 文档 CRUD：新增、分页列表、按 ID 查询、更新、删除
- Pydantic Schema 校验请求/响应，自动生成 OpenAPI
- 全局异常处理：未捕获异常统一返回 HTTP 500 JSON
- CORS：开发环境允许前端跨域访问
- Swagger UI / ReDoc 开箱即用

---

## 技术栈

| 类别 | 选型 | 说明 |
|------|------|------|
| Web 框架 | FastAPI | 异步 ASGI、自动文档 |
| ASGI 服务器 | Uvicorn | 开发用 `--reload` 热重载 |
| ORM | SQLAlchemy 2.x | `Mapped` 声明式模型 |
| 数据校验 | Pydantic v2 | `DocumentCreate` / `DocumentResponse` |
| 数据库 | MySQL | 库名 `knowledge_db` |
| 驱动 | PyMySQL | `mysql+pymysql://...` |
| 跨域 | CORSMiddleware | 开发期 `allow_origins=["*"]` |

---

## 项目结构

```text
knowledge-base-api/
├── README.md
└── app/
    ├── main.py              # 入口：创建 app → CORS → 异常处理 → 路由
    ├── database.py          # 连接串、engine、Session、get_db
    ├── models.py            # SQLAlchemy 模型 Document
    ├── schemas.py           # Pydantic 入参 / 出参
    └── routers/
        └── documents.py     # /documents 增删改查
```

`app/main.py` 初始化顺序（必须只创建一个 `app`）：

1. `app = FastAPI(...)`
2. `app.add_middleware(CORSMiddleware, ...)`
3. `@app.exception_handler(Exception)`
4. `app.include_router(documents.router)` 以及根路径 `GET /`

如果先加中间件再重新 `app = FastAPI()`，中间件会丢在被覆盖的旧实例上。当前文件已是单实例写法。

---

## 环境要求

- Python **3.10+**
- 本机已安装并启动 **MySQL**（默认端口 `3306`）

---

## 安装依赖

在项目根目录：

```bash
python -m venv .venv
```

Windows：

```bash
.venv\Scripts\activate
```

macOS / Linux：

```bash
source .venv/bin/activate
```

```bash
pip install fastapi uvicorn sqlalchemy pymysql pydantic
```

---

## 数据库配置

连接串在 `app/database.py` 的 `SQLALCHEMY_DATABASE_URL`：

```text
mysql+pymysql://用户名:密码@主机:端口/数据库名?charset=utf8mb4
```

当前代码默认：

| 项 | 值 |
|----|----|
| 主机 / 端口 | `localhost:3306` |
| 数据库名 | `knowledge_db` |
| 字符集 | `utf8mb4` |
| 连接探测 | `pool_pre_ping=True` |

请改成你本机的 MySQL 账号密码，不要把真实密码提交到公开仓库。

### 1. 创建数据库

```sql
CREATE DATABASE knowledge_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

### 2. 数据表 `documents`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INT，主键，自增 | 文档 ID |
| `title` | VARCHAR(255)，非空 | 标题 |
| `content` | TEXT，非空 | 正文 |
| `status` | VARCHAR(50)，默认 `pending` | 状态 |
| `created_at` | DATETIME | 创建时间 |
| `updated_at` | DATETIME | 更新时间 |

尚未建表时，可在 `app/main.py` 中解开 `Base.metadata.create_all(bind=engine)` 相关注释，并确保导入 `models`（否则 metadata 是空的）。

### 3. Session 注入

接口通过 `Depends(get_db)` 取会话：请求开始打开，结束关闭。

---

## 启动服务

在项目**根目录**执行：

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- `app.main:app`：模块 `app/main.py` 里的 `app` 对象
- `--reload`：改代码自动重启（仅开发）
- 服务地址：`http://127.0.0.1:8000/`

```json
{"message": "Hello Knowledge Base API"}
```

---

## 访问 API 文档

| 文档 | 地址 | 用途 |
|------|------|------|
| **Swagger UI** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | 在线调试 |
| **ReDoc** | [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | 阅读型说明 |
| OpenAPI JSON | [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) | 给前端 / 代码生成 |

Swagger 里展开 **文档管理** 即可调用 `/documents`。

---

## 接口说明

前缀：`/documents`  
Tag：`文档管理`

### `GET /`

健康检查。

### `POST /documents/`

新增，成功 **201**。

请求体（`DocumentCreate`）：

```json
{
  "title": "面试笔记",
  "content": "FastAPI 全局异常处理与 CORS"
}
```

响应体（`DocumentResponse`）：

```json
{
  "id": 1,
  "title": "面试笔记",
  "content": "FastAPI 全局异常处理与 CORS",
  "status": "pending",
  "created_at": "2026-11-29T12:00:00"
}
```

`id`、`status`、`created_at` 由服务端生成。

### `GET /documents/`

| Query | 默认 | 说明 |
|-------|------|------|
| `skip` | `0` | 跳过条数 |
| `limit` | `10` | 返回条数 |

示例：`GET /documents/?skip=0&limit=10`

### `GET /documents/{doc_id}`

不存在时 **404**：

```json
{"detail": "文档不存在"}
```

### `PUT /documents/{doc_id}`

整单更新 `title`、`content`。不存在 **404**。

### `DELETE /documents/{doc_id}`

成功 **204**（无响应体）。不存在 **404**。

---

## 全局异常处理

`app/main.py` 中 `@app.exception_handler(Exception)`：

| 异常类型 | HTTP 状态码 | 响应 |
|----------|-------------|------|
| 业务 `HTTPException`（如文档不存在） | 原状态码（如 404） | `{"detail": "..."}` |
| 其它未捕获异常 | **500** | `{"code": 500, "message": "服务器内部错误"}` |

```json
{"code": 500, "message": "服务器内部错误"}
```

`HTTPException` 必须单独返回，否则 404 会被误改成 500。响应里不带堆栈，避免泄露内部信息。

---

## 跨域说明

当前开发配置：

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

浏览器 CORS 规则：**`allow_origins=["*"]` 不能与 `allow_credentials=True` 同时使用**。前端用 `fetch`/`axios` 且不带 Cookie 时，保持现在这样即可。

若登录态走 Cookie，应写成明确域名，例如：

```python
allow_origins=["http://localhost:5173"]
allow_credentials=True
```

生产环境不要使用 `*`，改为实际前端域名。

---

## 快速自检

1. MySQL 已启动，已创建 `knowledge_db`
2. `app/database.py` 账号密码正确
3. 根目录执行 `uvicorn app.main:app --reload`
4. 打开 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
5. Swagger 中先 `POST /documents/`，再 `GET /documents/`
