"""知识库索引、语义检索与 RAG 问答路由。"""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException, status
from openai import APIConnectionError, APITimeoutError, OpenAI, OpenAIError
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.rag_service import index_document, search_similar

router = APIRouter(prefix="/knowledge", tags=["知识库 RAG"])

_SILICONFLOW_BASE_URL = "https://api.siliconflow.cn/v1"
_CHAT_MODEL = "Qwen/Qwen2.5-7B-Instruct"
# 问答接口单独设超时，避免大模型卡住拖死整个请求
_LLM_TIMEOUT_SECONDS = 30.0

_chat_client = OpenAI(
    api_key=os.getenv("SILICONFLOW_API_KEY"),
    base_url=_SILICONFLOW_BASE_URL,
    timeout=_LLM_TIMEOUT_SECONDS,
    max_retries=0,
)


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(3, ge=1, le=20)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int = Field(3, ge=1, le=20)


def _build_context(hits: list[dict]) -> str:
    """把检索片段拼成 Context，带上来源，方便模型引用且我们能回传 sources。"""
    if not hits:
        return "（知识库中没有检索到相关片段）"

    parts: list[str] = []
    for i, hit in enumerate(hits, start=1):
        parts.append(
            f"[{i}] 标题：{hit.get('title') or '未知'}（doc_id={hit.get('doc_id')}）\n"
            f"{hit.get('text') or ''}"
        )
    return "\n\n".join(parts)


def _build_prompt(question: str, context: str) -> str:
    return (
        "你是企业知识库助手。请只根据下面的 Context 回答用户问题。"
        "如果 Context 不足以回答，请直接说「根据现有知识库无法回答」，不要编造。\n\n"
        f"Context:\n{context}\n\n"
        f"Question:\n{question}"
    )


@router.post("/index/{doc_id}")
def index_knowledge(doc_id: int, db: Session = Depends(get_db)):
    """从 MySQL 取出文档，切分并写入 Chroma 向量库。"""
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")

    chunk_count = index_document(doc.id, doc.title, doc.content)
    return {
        "message": "索引建立成功",
        "doc_id": doc.id,
        "title": doc.title,
        "chunks": chunk_count,
    }


@router.post("/search")
def semantic_search(body: SemanticSearchRequest):
    """语义检索：query → 向量 → Chroma 近邻。"""
    results = search_similar(body.query, top_k=body.top_k)
    return {"query": body.query, "top_k": body.top_k, "results": results}


@router.post("/ask")
def ask_knowledge(body: AskRequest):
    """RAG：检索 → 拼 Context → 调 Qwen → 返回答案和来源。"""
    if not os.getenv("SILICONFLOW_API_KEY"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="未设置环境变量 SILICONFLOW_API_KEY",
        )

    hits = search_similar(body.question, top_k=body.top_k)
    context = _build_context(hits)
    prompt = _build_prompt(body.question, context)

    try:
        completion = _chat_client.chat.completions.create(
            model=_CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "你是严谨的知识库问答助手，回答必须有依据。",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
    except APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"大模型调用超时（{_LLM_TIMEOUT_SECONDS:.0f}s），请稍后重试",
        ) from None
    except APIConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="无法连接硅基流动接口，请检查网络",
        ) from None
    except OpenAIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"大模型调用失败：{exc}",
        ) from None

    answer = ""
    if completion.choices:
        answer = (completion.choices[0].message.content or "").strip()

    sources = [
        {
            "doc_id": hit.get("doc_id"),
            "title": hit.get("title"),
            "text": hit.get("text"),
            "distance": hit.get("distance"),
        }
        for hit in hits
    ]

    return {
        "question": body.question,
        "answer": answer,
        "sources": sources,
    }
