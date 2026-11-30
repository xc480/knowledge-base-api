"""
RAG 语义检索服务。

设计要点：
1. Embedding 走硅基流动 OpenAI 兼容接口，和本地业务解耦，换模型只改 model 名。
2. 向量自己算好再写入 Chroma，关闭 Chroma 默认 Embedding，避免「入库一套模型、查询另一套」。
3. 按块（Chunk）入库而不是整篇文档：检索粒度更细，也方便把最相关片段塞进 Prompt。
4. metadata 带上 doc_id / title / text，便于回溯到原文档，而不只拿到一串向量。
"""

from __future__ import annotations

import os
from typing import Any

import chromadb
from openai import OpenAI

# ---------------------------------------------------------------------------
# 1. 客户端初始化
# ---------------------------------------------------------------------------
# 硅基流动提供 OpenAI 兼容的 /embeddings，所以可以直接用官方 openai SDK，
# 只需改 base_url。Key 放环境变量，避免写进代码仓库。
_SILICONFLOW_BASE_URL = "https://api.siliconflow.cn/v1"
_EMBEDDING_MODEL = "BAAI/bge-m3"

_api_key = os.getenv("SILICONFLOW_API_KEY")
_openai_client = OpenAI(
    api_key=_api_key,
    base_url=_SILICONFLOW_BASE_URL,
)

# ---------------------------------------------------------------------------
# 2. ChromaDB 初始化
# ---------------------------------------------------------------------------
# PersistentClient：向量落盘到 ./chroma_db，重启服务后索引还在，不用每次重算。
# embedding_function=None：告诉 Chroma「不要用内置 MiniLM」，我们每次传入现成向量。
# cosine：bge 系列向量用余弦相似度更合适（关注方向而不是绝对长度）。
_chroma_client = chromadb.PersistentClient(path="./chroma_db")
_collection = _chroma_client.get_or_create_collection(
    name="knowledge_base",
    metadata={"hnsw:space": "cosine"},
    embedding_function=None,
)


def get_embedding(text: str) -> list[float]:
    """把一段文本变成向量（list[float]）。

    检索和入库必须用同一个模型，否则空间不一致，相似度没有意义。
    """
    if not os.getenv("SILICONFLOW_API_KEY"):
        raise RuntimeError("未设置环境变量 SILICONFLOW_API_KEY，无法调用 Embedding 接口")

    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("get_embedding 不能对空文本调用")

    response = _openai_client.embeddings.create(
        model=_EMBEDDING_MODEL,
        input=cleaned,
    )
    return list(response.data[0].embedding)


def _split_into_chunks(content: str, chunk_size: int = 500) -> list[str]:
    """按约 500 字切分。

    硬切会把一句话劈成两半，语义破碎。这里在窗口末尾向前找标点/换行，
    尽量在句界断开；找不到标点时才退回固定长度，保证实现仍然简单。
    """
    text = (content or "").strip()
    if not text:
        return []

    separators = "。！？；\n.!?;"
    lookback = 80
    chunks: list[str] = []
    start = 0
    n = len(text)

    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            window = text[start:end]
            cut = -1
            search_from = max(0, len(window) - lookback)
            for i in range(len(window) - 1, search_from - 1, -1):
                if window[i] in separators:
                    cut = i + 1
                    break
            if cut > 0:
                end = start + cut

        # 极端情况：标点切分失败且 end 没前进，强制前进，避免死循环
        if end <= start:
            end = min(start + chunk_size, n)

        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        start = end

    return chunks


def index_document(doc_id: int, title: str, content: str) -> int:
    """切分文档、向量化并写入 Chroma。

    返回写入的 chunk 数量。

    先按 doc_id 删掉旧向量再写入：同一篇文档更新后不会留下过期 chunk，
    避免检索结果里出现两份互相矛盾的内容。
    """
    chunks = _split_into_chunks(content, chunk_size=500)
    if not chunks:
        return 0

    # Chroma 的 where 过滤对 int 可用；删不到时忽略即可
    try:
        _collection.delete(where={"doc_id": int(doc_id)})
    except Exception:
        pass

    ids: list[str] = []
    embeddings: list[list[float]] = []
    documents: list[str] = []
    metadatas: list[dict[str, Any]] = []

    for i, chunk in enumerate(chunks):
        vector = get_embedding(chunk)
        ids.append(f"{doc_id}_{i}")
        embeddings.append(vector)
        documents.append(chunk)
        # documents 给检索展示；metadata 再存一份 text，方便按字段拼 Prompt / 回表
        metadatas.append(
            {
                "doc_id": int(doc_id),
                "title": title or "",
                "text": chunk,
            }
        )

    _collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )
    return len(chunks)


def search_similar(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """语义检索：query → 向量 → Chroma 近邻。

    返回列表元素包含：
    - text: 命中的原文片段
    - doc_id: 来源文档 ID，可回头查 MySQL
    - title: 文档标题
    - distance: 距离（cosine 空间下越小越相似）
    """
    query_vec = get_embedding(query)
    k = max(1, int(top_k))

    result = _collection.query(
        query_embeddings=[query_vec],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )

    hits: list[dict[str, Any]] = []
    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]

    for text, meta, dist in zip(documents, metadatas, distances):
        meta = meta or {}
        hits.append(
            {
                "text": meta.get("text") or text or "",
                "doc_id": meta.get("doc_id"),
                "title": meta.get("title") or "",
                "distance": dist,
            }
        )
    return hits


 #为什么这样设计
#硅基流动 + OpenAI SDK：接口兼容 OpenAI，只改 base_url，Key 用 SILICONFLOW_API_KEY，不写进代码。
#自己算向量再写入 Chroma：embedding_function=None，检索和入库都用 BAAI/bge-m3，避免和 Chroma 默认 MiniLM 混用。
#按约 500 字切块：检索粒度是片段而不是整篇；切分时尽量在句号、问号、换行处断开。
#metadata 带 doc_id / title / text：命中后能回到 MySQL 原文档；同一 doc_id 会先删旧向量再写入，避免更新后出现重复块。
#PersistentClient(path="./chroma_db")：索引落在本地目录，重启不用重算。
#核心函数

#get_embedding(text) → list[float]
#index_document(doc_id, title, content) → 切分、向量化、入库
#search_similar(query, top_k=3) → [{text, doc_id, title, distance}, ...]（cosine 下 distance 越小越相似）
