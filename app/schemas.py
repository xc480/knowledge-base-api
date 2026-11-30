from datetime import datetime

from pydantic import BaseModel, ConfigDict
from pydantic import BaseModel

class DocumentBase(BaseModel):
    title: str
    content: str


class DocumentCreate(DocumentBase):
    pass


class DocumentResponse(BaseModel):
    id: int
    title: str
    content: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VectorSearchRequest(BaseModel):
    query: str


class UserCreate(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str