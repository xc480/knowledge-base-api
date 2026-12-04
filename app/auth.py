import os
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.database import get_db
from app import models

SECRET_KEY = os.getenv("JWT_SECRET", "supersecret")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
    #解析密码:把用户输入的明文和数据库里的乱码比对，返回 True 或 False


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)
    #把用户输入的 "123456" 变成类似 "$2b$12$..." 的乱码


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta if expires_delta is not None else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

#登录成功时用：把用户名（{"sub": "admin"}）和过期时间打包，盖上防伪印章，变成一长串 eyJhb... 的 Token 发给前端。


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    # 1. 提前准备好 401 拒绝通知单
    credentials_exception = HTTPException(status_code=401, detail="无法验证凭据")

    try:
        # 2. 解密 Token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # 3. 提取用户名
        username = payload.get("sub")
        if not isinstance(username, str) or not username:
            raise credentials_exception
    except InvalidTokenError:
        # 4. 如果 Token 过期、被篡改，直接打回
        raise credentials_exception

    # 5. 二次核实：去数据库查这个人还在不在
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception

    # 6. 放行，把完整的 User 对象交出去
    return user


