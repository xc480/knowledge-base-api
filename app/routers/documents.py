from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user  # 导入认证依赖

router = APIRouter(prefix="/documents", tags=["文档管理"])


@router.post("/", response_model=schemas.DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_document(doc: schemas.DocumentCreate, db: Session = Depends(get_db),
                    current_user: models.User = Depends(get_current_user)):
    # 新增时绑定 owner_id
    new_doc = models.Document(title=doc.title, content=doc.content, owner_id=current_user.id)
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)
    return new_doc


@router.get("/", response_model=List[schemas.DocumentResponse])
def get_documents(skip: int = 0, limit: int = 10, db: Session = Depends(get_db),
                  current_user: models.User = Depends(get_current_user)):
    # 只能查到自己名下的文档
    docs = db.query(models.Document).filter(models.Document.owner_id == current_user.id).offset(skip).limit(limit).all()
    return docs


@router.get("/search", response_model=List[schemas.DocumentResponse])
def search_documents(keyword: str, db: Session = Depends(get_db),
                     current_user: models.User = Depends(get_current_user)):
    # 搜索也必须限定在自己名下
    docs = db.query(models.Document).filter(
        models.Document.owner_id == current_user.id,  # 权限过滤
        or_(
            models.Document.title.like(f"%{keyword}%"),
            models.Document.content.like(f"%{keyword}%")
        )
    ).all()
    return docs


@router.get("/{doc_id}", response_model=schemas.DocumentResponse)
def get_document(doc_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # 找不到 或者 不是自己的，都返回 404
    doc = db.query(models.Document).filter(models.Document.id == doc_id,
                                           models.Document.owner_id == current_user.id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在或无权访问")
    return doc


@router.put("/{doc_id}", response_model=schemas.DocumentResponse)
def update_document(doc_id: int, doc_update: schemas.DocumentCreate, db: Session = Depends(get_db),
                    current_user: models.User = Depends(get_current_user)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id,
                                           models.Document.owner_id == current_user.id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在或无权访问")

    doc.title = doc_update.title
    doc.content = doc_update.content
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(doc_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id,
                                           models.Document.owner_id == current_user.id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在或无权访问")

    db.delete(doc)
    db.commit()
    return None