# AI Knowledge Base 企业级智能知识库系统

基于 **Python + FastAPI + MySQL + ChromaDB + RAG** 构建的智能知识库系统，实现用户认证、文档管理、向量检索和智能问答等功能。

项目采用前后端分离的基本架构，后端使用 FastAPI 提供 RESTful API，通过 SQLAlchemy 操作 MySQL，使用 ChromaDB 存储和检索文本向量，并通过 SiliconFlow 提供 Embedding 和大语言模型 API 能力。

## 一、项目功能

### 1. 用户认证与权限管理

- 用户注册与登录。
- 基于 JWT 的身份认证。
- 通过 Token 识别当前登录用户。
- 基于 `owner_id` 实现用户文档数据隔离。
- 接口通过认证依赖获取当前用户信息。

### 2. 知识库文档管理

- 文档新增、查询、更新、删除。
- 文档列表分页查询。
- 按标题和正文进行关键词模糊搜索。
- 文档归属用户管理。
- 使用 Pydantic Schema 校验请求数据和响应数据。

### 3. RAG 智能问答

- 文档文本向量化。
- 使用 BGE-M3 Embedding 模型生成文本向量。
- 使用 ChromaDB 保存和检索向量数据。
- 根据用户问题检索相关知识内容。
- 将检索结果作为上下文提供给 Qwen2.5。
- 通过 SiliconFlow API 获取模型生成的回答。

### 4. 后端工程能力

- FastAPI 路由模块化管理。
- SQLAlchemy ORM 数据库操作。
- JWT 身份认证与依赖注入。
- 统一异常处理。
- CORS 跨域配置。
- pytest 接口测试。
- 前端 HTML / CSS / JavaScript 基础联调。

## 二、技术栈

| 技术 | 用途 |
|---|---|
| Python | 后端开发语言 |
| FastAPI | Web API 框架 |
| Uvicorn | ASGI 服务运行 |
| SQLAlchemy 2.x | ORM 数据库操作 |
| MySQL | 用户及文档业务数据存储 |
| PyMySQL | MySQL 数据库驱动 |
| Pydantic v2 | 请求参数与响应数据校验 |
| JWT | 用户身份认证 |
| Passlib / bcrypt | 密码哈希处理 |
| ChromaDB | 向量数据库 |
| BGE-M3 | 文本 Embedding 向量模型 |
| Qwen2.5 | 大语言模型 |
| SiliconFlow | Embedding 与 LLM API 服务 |
| pytest | 接口测试 |
| HTML / CSS / JavaScript | 基础前端页面 |

## 三、项目结构

```text
knowledge-base-api/
│
├── app/
│   ├── routers/
│   │   ├── documents.py       # 文档管理接口
│   │   ├── knowledge.py       # 知识库问答接口
│   │   └── users.py           # 用户注册与登录接口
│   │
│   ├── auth.py                # JWT 身份认证与用户依赖
│   ├── database.py            # MySQL 连接、Engine、Session
│   ├── main.py                # FastAPI 应用入口
│   ├── models.py              # SQLAlchemy 数据模型
│   ├── schemas.py             # Pydantic 数据结构
│   └── rag_service.py         # RAG 检索与生成服务
│
├── chroma_db/
│   └── ...                    # ChromaDB 本地持久化数据
│
├── tests/
│   └── test_api.py            # API 接口测试
│
├── index.html                 # 基础前端页面
├── requirements.txt           # Python 依赖
├── README.md
└── .gitignore
```

## 四、核心业务流程

### 1. 用户认证流程

1. 用户通过注册接口创建账号。
2. 用户通过登录接口提交账号信息。
3. 后端校验用户身份。
4. 验证成功后生成 JWT Token。
5. 前端后续请求携带 Token。
6. 后端通过认证依赖解析 Token，获取当前用户。

### 2. 文档管理流程

1. 前端提交文档标题和正文。
2. FastAPI 接收请求。
3. Pydantic Schema 校验请求数据。
4. 认证依赖获取当前用户。
5. SQLAlchemy 创建文档对象。
6. 通过 `owner_id` 绑定文档所属用户。
7. Session 提交事务，将数据保存到 MySQL。
8. 查询、修改和删除操作均进行用户归属校验。

### 3. RAG 智能问答流程

```text
用户上传或管理知识文档
          |
          v
     文本处理
          |
          v
   BGE-M3 向量化
          |
          v
   ChromaDB 向量存储
          |
          v
用户提交自然语言问题
          |
          v
    问题向量化
          |
          v
   ChromaDB 相似检索
          |
          v
   获取相关知识内容
          |
          v
构建 Prompt / 上下文
          |
          v
 SiliconFlow 调用 Qwen2.5
          |
          v
      返回回答
```

## 五、环境要求

- Python 3.10+
- MySQL 8.x（项目使用 MySQL，具体版本以本地环境为准）
- 可用的 SiliconFlow API Key
- Windows、macOS 或 Linux

## 六、安装与运行

### 1. 克隆项目

```bash
git clone <你的GitHub仓库地址>
cd knowledge-base-api
```

### 2. 创建虚拟环境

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

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置 MySQL

创建业务数据库：

```sql
CREATE DATABASE knowledge_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

在 `app/database.py` 中配置数据库连接信息，或根据后续配置改造使用环境变量。

数据库连接地址格式：

```text
mysql+pymysql://用户名:密码@主机:端口/数据库名?charset=utf8mb4
```

注意：不要将真实数据库密码提交到公开 GitHub 仓库。

### 5. 配置 SiliconFlow

项目使用 SiliconFlow 提供模型 API 服务。

需要根据 `rag_service.py` 中的实际配置提供：

- SiliconFlow API Key
- BGE-M3 Embedding 模型配置
- Qwen2.5 模型配置

建议将 API Key 放入环境变量或本地 `.env` 文件，并将 `.env` 加入 `.gitignore`。

### 6. 启动服务

在项目根目录执行：

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

服务启动后：

- API 根路径：`http://127.0.0.1:8000/`
- Swagger UI：`http://127.0.0.1:8000/docs`
- ReDoc：`http://127.0.0.1:8000/redoc`
- OpenAPI JSON：`http://127.0.0.1:8000/openapi.json`

## 七、接口说明

项目采用 APIRouter 对接口进行模块化管理。

| 模块 | 路由文件 | 主要职责 |
|---|---|---|
| 用户管理 | `users.py` | 用户注册、登录 |
| 文档管理 | `documents.py` | 文档 CRUD、分页、关键词搜索 |
| 知识库问答 | `knowledge.py` | 知识库问答相关接口 |

### 文档管理接口

路由前缀：`/documents`

| 请求方式 | 接口路径 | 功能 |
|---|---|---|
| POST | `/documents/` | 新增文档 |
| GET | `/documents/` | 分页查询文档 |
| GET | `/documents/search` | 关键词搜索 |
| GET | `/documents/{doc_id}` | 查询指定文档 |
| PUT | `/documents/{doc_id}` | 更新文档 |
| DELETE | `/documents/{doc_id}` | 删除文档 |

文档新增请求示例：

```json
{
  "title": "FastAPI 学习笔记",
  "content": "FastAPI 是一个现代化的 Python Web 框架。"
}
```

分页查询示例：

```text
GET /documents/?skip=0&limit=10
```

文档搜索示例：

```text
GET /documents/search?keyword=FastAPI
```

新增文档成功返回 HTTP 201；删除成功返回 HTTP 204；不存在或无权访问的文档返回 HTTP 404。

用户管理和知识库问答接口的具体请求方式、路径及参数，以当前代码和 Swagger `/docs` 展示为准。

## 八、数据库与向量存储

### MySQL

MySQL 用于保存系统的业务数据，例如：

- 用户账号信息。
- 文档标题与正文。
- 文档所属用户。
- 其他由 SQLAlchemy 模型定义的业务字段。

SQLAlchemy 通过 Engine、Session 和 ORM 模型完成数据库操作。

### ChromaDB

ChromaDB 用于保存文本向量及相关检索数据。

项目通过本地 `chroma_db/` 目录持久化向量数据库数据。

注意：`chroma_db/` 是项目运行数据目录，不是普通缓存目录。删除它可能导致已经保存的向量数据丢失。

## 九、测试

项目使用 pytest 进行 API 测试。

运行测试：

```bash
pytest -v
```

测试范围以 `tests/test_api.py` 中实际编写的用例为准。

## 十、后端工程设计

### 1. 分层与模块化

- `main.py`：应用入口、中间件、异常处理、路由注册。
- `routers/`：接收 HTTP 请求并组织业务接口。
- `models.py`：定义数据库模型。
- `schemas.py`：定义请求与响应数据结构。
- `database.py`：管理数据库连接和 Session。
- `auth.py`：处理身份认证。
- `rag_service.py`：封装 RAG 相关业务逻辑。

### 2. 依赖注入

通过 FastAPI `Depends` 注入数据库 Session 和当前登录用户。

```python
db: Session = Depends(get_db)

current_user: models.User = Depends(get_current_user)
```

### 3. 用户数据隔离

文档查询、修改、删除等操作使用当前用户 ID 限制数据范围，避免不同用户访问彼此的私有文档。

### 4. 异常处理与跨域

在 `main.py` 中配置 CORS 中间件和全局异常处理，方便前后端联调。

开发环境配置不等于生产环境安全配置。正式部署时应限制允许访问的前端域名，并妥善管理密钥。

## 十一、安全注意事项

- 不要将 MySQL 真实密码提交到公开仓库。
- 不要将 SiliconFlow API Key 提交到公开仓库。
- 不要上传 `.env` 文件。
- 不要将用户密码以明文形式保存。
- JWT Secret 应使用安全的环境变量配置。
- 正式部署时应限制 CORS 来源。
- 生产环境应配置数据库备份及必要的访问控制。

## 十二、项目说明

本项目是个人学习与实践项目，主要用于理解和实践：

- FastAPI 后端接口开发。
- SQLAlchemy ORM 与 MySQL 数据交互。
- JWT 身份认证与依赖注入。
- 用户数据权限隔离。
- ChromaDB 向量存储与检索。
- Embedding 与大语言模型 API 调用。
- RAG 检索增强生成基本流程。
- pytest 接口测试与前后端联调。

项目持续完善中。
