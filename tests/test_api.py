import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# fixture：只在当前模块执行一次，生成可用token，所有测试函数共享
@pytest.fixture(scope="module")
def valid_token():
    test_user = {"username": "pytest_user", "password": "testpassword"}
    # 注册用户
    reg_resp = client.post("/users/register", json=test_user)
    assert reg_resp.status_code in (201, 400)
    # 登录拿token
    login_resp = client.post("/users/login", data=test_user)
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    yield token  # 把token传给测试函数


def test_read_documents_with_auth(valid_token):
    """带有效Token访问文档列表，预期200，返回文档列表"""
    headers = {"Authorization": f"Bearer {valid_token}"}
    doc_resp = client.get("/documents/", headers=headers)

    assert doc_resp.status_code == 200
    data = doc_resp.json()
    assert isinstance(data, list)
    # 可选增强：校验文档对象结构，比如至少包含id字段
    # if data:
    #     assert "id" in data[0]


def test_read_documents_no_token():
    """无token访问文档接口，预期返回401未授权"""
    response = client.get("/documents/")
    assert response.status_code == 401


def test_read_documents_invalid_token():
    """错误token访问文档接口，预期401"""
    headers = {"Authorization": "Bearer fake_token_123456"}
    response = client.get("/documents/", headers=headers)
    assert response.status_code == 401
