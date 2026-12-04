from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user  # 导入认证依赖

from fastapi import UploadFile, File
from app.file_parser import extract_text_from_file
import uuid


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


@router.post("/upload", response_model=schemas.DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),  # 接收前端上传的文件
    db: Session = Depends(get_db), # 依赖注入数据库
    current_user: models.User = Depends(get_current_user) # 依赖注入当前登录用户
):
    # 1. 获取后缀，校验格式
    ext = file.filename.split(".")[-1].lower()
    if ext not in ["pdf", "docx", "doc"]:
        raise HTTPException(status_code=400, detail="仅支持 PDF 或 Word 文件")

    # 2. 读取文件二进制数据并调用工具类解析
    try:
        contents = await file.read() # 异步读取
        extracted_text = extract_text_from_file(contents, file.filename)
    except Exception as e:
        # 解析失败，返回 400 错误
        raise HTTPException(status_code=400, detail=str(e))

    if not extracted_text:
        raise HTTPException(status_code=400, detail="未能从文件中提取到有效文本")

    # 3. 使用文件名作为标题，如果没名字就用随机串
    doc_title = file.filename or f"上传文档_{uuid.uuid4().hex[:6]}"

    # 4. 存入 MySQL（注意：这里绑定了 owner_id，符合你之前的权限隔离设计）
    new_doc = models.Document(title=doc_title, content=extracted_text, owner_id=current_user.id)
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)
    # 5.存入数据库后，直接触发向量索引
    from app.rag_service import index_document
    try:
        index_document(new_doc.id, new_doc.title, new_doc.content)
    except Exception as e:
        print(f"索引失败，但这不影响文档保存: {e}")

    return new_doc