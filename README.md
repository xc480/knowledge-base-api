
# AI Knowledge Base 企业级智能知识库系统

基于 **Python + FastAPI + MySQL + ChromaDB + RAG** 构建的智能知识库系统，实现用户认证、文档管理、非结构化文件解析、向量检索和智能问答等功能。

项目采用前后端分离的基本架构，后端使用 FastAPI 提供 RESTful API，通过 SQLAlchemy 操作 MySQL，使用 ChromaDB 存储和检索文本向量，并通过 SiliconFlow 提供 Embedding 和大语言模型 API 能力。

## 一、项目功能

### 1. 用户认证与权限管理
- 用户注册与登录。
- 基于 JWT 的身份认证。
- 通过 Token 识别当前登录用户。
- 基于 `owner_id` 实现用户文档数据隔离（水平越权防护）。
- 接口通过 FastAPI 依赖注入获取当前用户信息。

### 2. 知识库文档管理
- 文档新增、查询、更新、删除。
- 文档列表分页查询。
- 按标题和正文进行关键词模糊搜索。
- **支持 PDF / Word 非结构化文件一键上传解析。**
- **内置数据清洗逻辑，自动去除多余空行与无效字符。**
- 文档归属用户管理。
- 使用 Pydantic Schema 校验请求数据和响应数据。

### 3. RAG 智能问答
- 文档文本按语义边界切分（Chunking）。
- 使用 BGE-M3 Embedding 模型生成文本向量。
- 使用 ChromaDB 保存和检索向量数据，基于余弦距离进行 Top-K 召回。
- 根据用户问题检索相关知识内容，拼装上下文。
- 结合严谨的 Prompt 工程，提供 Qwen2.5 模型生成回答。
- 通过 SiliconFlow API 获取模型生成的回答，并返回参考来源及匹配度。

### 4. 后端工程能力
- FastAPI 路由模块化管理。
- SQLAlchemy ORM 数据库操作。
- JWT 身份认证与依赖注入。
- 全局异常处理与模型 API 超时/断网降级兜底。
- CORS 跨域配置。
- pytest 接口测试。
- 前端 HTML / CSS / JavaScript 基础联调。

## 二、技术栈

| 技术 | 用途 |
|---|---|
| Python 3.10+ | 后端开发语言 |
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
| PyPDF | PDF 文件二进制流解析 |
| python-docx | Word 文件段落提取 |
| python-multipart | FastAPI 接收表单上传文件 |
| pytest | 接口测试 |
| HTML / CSS / JavaScript | 基础前端页面 |

## 三、项目结构

```text
knowledge-base-api/
│
├── app/
│   ├── routers/
│   │   ├── documents.py       # 文档管理接口 (CRUD + 文件上传)
│   │   ├── knowledge.py       # 知识库问答接口 (RAG)
│   │   └── users.py           # 用户注册与登录接口
│   │
│   ├── auth.py                # JWT 身份认证与用户依赖
│   ├── database.py            # MySQL 连接、Engine、Session
│   ├── file_parser.py         # 核心模块：PDF/Word 文件解析与清洗
│   ├── main.py                # FastAPI 应用入口
│   ├── models.py              # SQLAlchemy 数据模型
│   ├── schemas.py             # Pydantic 数据结构
│   └── rag_service.py         # RAG 检索与生成服务 (向量化/ChromaDB)
│
├── chroma_db/
│   └── ...                    # ChromaDB 本地持久化数据
│
├── tests/
│   └── test_api.py            # API 接口自动化测试
│
├── index.html                 # 全栈前端页面 (含登录拦截/文档管理/聊天)
├── requirements.txt           # Python 依赖
├── README.md
└── .gitignore
```

## 四、核心业务流程

### 1. 用户认证流程
1. 用户通过注册接口创建账号，密码经 `bcrypt` 哈希后存入 MySQL。
2. 用户通过登录接口提交账号信息，后端校验身份。
3. 验证成功后生成 JWT Token 返回给前端。
4. 前端后续请求携带 Token，后端通过 `get_current_user` 解析校验，获取当前用户。

### 2. 文件解析与文档管理流程
1. 前端上传 PDF / Word 文件。
2. 后端读取二进制流，调用 `file_parser.py` 进行文本提取。
3. 清洗文本后，通过 `owner_id` 绑定文档所属用户，存入 MySQL。
4. 前端可触发 `/knowledge/index` 接口，异步建立向量索引。

### 3. RAG 智能问答流程
```text
文档数据导入 (MySQL / 上传解析)
          |
          v
     文本语义切分 (Chunking)
          |
          v
   BGE-M3 向量化 (Embedding)
          |
          v
   ChromaDB 向量存储 (先删后插)
          |
          v
用户提交自然语言问题
          |
          v
    问题向量化
          |
          v
   ChromaDB 相似检索 (Cosine)
          |
          v
   获取 Top-K 相关知识片段
          |
          v
构建 Prompt / 上下文 (带溯源编号)
          |
          v
 SiliconFlow 调用 Qwen2.5
          |
          v
      返回回答及来源引用
```

## 五、环境要求

- Python 3.10+
- MySQL 8.x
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
Windows: `.venv\Scripts\activate`
macOS / Linux: `source .venv/bin/activate`

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 4. 配置 MySQL
创建业务数据库：
```sql
CREATE DATABASE knowledge_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
在 `app/database.py` 中配置数据库连接信息，或使用环境变量注入。
连接地址格式：`mysql+pymysql://用户名:密码@主机:端口/数据库名?charset=utf8mb4`

### 5. 配置 SiliconFlow
需要配置以下环境变量（建议放在本地 `.env` 文件中）：
- `SILICONFLOW_API_KEY`: 你的硅基流动密钥
- `JWT_SECRET`: 用于 JWT 签名的安全密钥

### 6. 启动服务
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
服务启动后：
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## 七、接口说明

| 模块 | 路由文件 | 主要职责 |
|---|---|---|
| 用户管理 | `users.py` | 用户注册、登录 |
| 文档管理 | `documents.py` | 文档 CRUD、分页、关键词搜索、文件上传 |
| 知识库问答 | `knowledge.py` | 语义检索、RAG 问答、建立索引 |

### 文档管理接口
路由前缀：`/documents`

| 请求方式 | 接口路径 | 功能 |
|---|---|---|
| POST | `/documents/` | 新增文档（纯文本） |
| **POST** | **`/documents/upload`** | **上传 PDF/Word 文件并解析入库** |
| GET | `/documents/` | 分页查询文档 |
| GET | `/documents/search` | 关键词搜索 |
| GET | `/documents/{doc_id}` | 查询指定文档 |
| PUT | `/documents/{doc_id}` | 更新文档 |
| DELETE | `/documents/{doc_id}` | 删除文档 |

## 八、数据库与向量存储

### MySQL
用于保存系统的业务数据（用户信息、文档标题与正文等）。通过 SQLAlchemy 的 Engine、Session 和 ORM 模型完成数据库操作。

### ChromaDB
用于保存文本向量及相关检索数据。项目通过本地 `chroma_db/` 目录持久化向量数据库数据。
**注意：`chroma_db/` 是项目运行数据目录，删除它会导致已保存的向量数据丢失。**

## 九、测试

项目使用 pytest 进行 API 测试。运行测试：
```bash
pytest -v
```

## 十、后端工程设计

### 1. 分层与模块化
- `main.py`：应用入口、中间件、全局异常处理、路由注册。
- `routers/`：接收 HTTP 请求，组织业务接口。
- `models.py`：定义 SQLAlchemy 数据库模型。
- `schemas.py`：定义 Pydantic 请求与响应数据结构。
- `database.py`：管理数据库连接和 Session。
- `auth.py`：处理 JWT 身份认证。
- `rag_service.py`：封装 RAG 检索、向量化与存储等底层业务逻辑。
- `file_parser.py`：封装 PDF/Word 文件的解析与清洗。

### 2. 文件解析与数据清洗管道
系统支持接收二进制文件流。通过 `file_parser.py` 独立模块，根据文件后缀动态调度不同的解析库提取纯文本，并经过清洗后存入 MySQL。该设计实现了**接入层（路由）与解析层（工具类）的彻底解耦**。

### 3. 依赖注入与数据隔离
通过 FastAPI `Depends` 注入数据库 Session 和当前登录用户。在文档查询、修改、删除时，强校验 `owner_id`，避免用户越权访问私有文档。

## 十一、安全注意事项

- 不要将 MySQL 真实密码及 SiliconFlow API Key 提交到公开仓库。
- 不要上传 `.env` 文件。
- JWT Secret 应使用安全的环境变量配置。
- 生产环境应严格限制 CORS 来源，并配置必要的数据库备份及访问控制。

## 十二、项目说明

- FastAPI 后端接口开发与依赖注入。
- SQLAlchemy ORM 与 MySQL 数据交互。
- 非结构化数据（PDF/Word）解析与数据清洗。
- JWT 身份认证与用户数据权限隔离。
- ChromaDB 向量存储与语义检索。
- Embedding 与大语言模型 API 调用及 RAG 防幻觉设计。
- pytest 接口测试与前后端联调。

项目持续完善中...
