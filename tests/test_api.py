from fastapi.testclient import TestClient
from app.main import app

# 创建测试客户端
client = TestClient(app)


def test_read_documents_with_auth():
    """
    测试带 Token 访问文档列表接口。
    预期：能成功获取列表，返回状态码 200。
    """
    # 1. 构造一个测试用户的账号密码
    test_user = {"username": "pytest_user", "password": "testpassword"}

    # 2. 尝试注册（如果已注册会报400，这里我们忽略这个错误，只要保证库里有这个用户就行）
    client.post("/users/register", json=test_user)

    # 3. 登录获取 Token
    login_data = {
        "username": "pytest_user",
        "password": "testpassword"
    }
    response = client.post("/users/login", data=login_data)
    assert response.status_code == 200, "登录失败，无法获取 Token"
    token = response.json().get("access_token")

    # 4. 带着 Token 请求文档列表
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/documents/", headers=headers)

    # 5. 断言（验证结果）
    assert response.status_code == 200
    assert isinstance(response.json(), list)  # 确保返回的是一个列表

