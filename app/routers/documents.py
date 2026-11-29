from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas

# 创建一个路由器，前缀是 /documents
router = APIRouter(
    prefix="/documents",
    tags=["文档管理"]
)


# 1. 新增文档 (POST)
@router.post("/", response_model=schemas.DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_document(doc: schemas.DocumentCreate, db: Session = Depends(get_db)):
    # 将 Pydantic 模型转换成 SQLAlchemy 模型
    new_doc = models.Document(title=doc.title, content=doc.content)
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)  # 刷新以获取数据库自动生成的 ID 和时间
    return new_doc


# 2. 获取文档列表 (GET)
@router.get("/", response_model=List[schemas.DocumentResponse])
def get_documents(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    docs = db.query(models.Document).offset(skip).limit(limit).all()
    return docs


# 3. 关键词搜索（必须写在 /{doc_id} 之前，否则 search 会被当成 ID）
@router.get("/search", response_model=List[schemas.DocumentResponse])
def search_documents(
    keyword: str = Query(..., min_length=1, description="匹配标题或正文的关键词"),
    db: Session = Depends(get_db),
):
    pattern = f"%{keyword}%"
    docs = (
        db.query(models.Document)
        .filter(
            or_(
                models.Document.title.like(pattern),
                models.Document.content.like(pattern),
            )
        )
        .all()
    )
    return docs


# 4. 向量检索预留接口
# 未来这里会：把 query 送进 Embedding 模型 → 得到向量 → 在向量库（如 Milvus / pgvector）里做相似度检索
@router.post("/search_vector")
def search_documents_vector(body: schemas.VectorSearchRequest):
    return {
        "message": "向量检索接口预留",
        "query": body.query,
        "results": [],
    }


# 5. 获取单个文档 (GET 按 ID)
@router.get("/{doc_id}", response_model=schemas.DocumentResponse)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc


# 6. 修改文档 (PUT)
@router.put("/{doc_id}", response_model=schemas.DocumentResponse)
def update_document(doc_id: int, doc_update: schemas.DocumentCreate, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 更新字段
    doc.title = doc_update.title
    doc.content = doc_update.content
    db.commit()
    db.refresh(doc)
    return doc


# 7. 删除文档 (DELETE)
@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")

    db.delete(doc)
    db.commit()
    return None
