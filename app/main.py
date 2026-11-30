from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

# 1. 确保导入了 users 路由
from app.routers import documents, knowledge, users

# 2. 导入数据库引擎和模型，用于自动建表
from app.database import engine, Base
from app import models  # noqa: F401 让 User 和 Document 注册到 Base.metadata

# 3. 自动在数据库中创建表（解开注释，这行会在启动时检查并建表）
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="知识库管理 API",
    description="用于面试展示的 FastAPI 项目",
    version="1.0.0",
)

# 开发环境允许任意来源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. 挂载所有路由（这里只保留一份，去掉了你之前的重复挂载）
app.include_router(users.router)
app.include_router(documents.router)
app.include_router(knowledge.router)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """捕获所有未被业务代码处理的异常，统一返回 500 JSON。"""
    # HTTPException（如 404、401）是业务预期错误，不要吞成 500
    if isinstance(exc, StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误"},
    )

@app.get("/")
def read_root():
    return {"message": "Hello Knowledge Base API"}