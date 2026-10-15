from fastapi.testclient import TestClient

from main import app


def test_research_api_validation():
    # 启动应用，检查 PostgreSQL 和工作流能否正常初始化
    with TestClient(app) as client:
        # 故意传入过短的主题，测试参数校验
        response = client.post(
            "/research",
            json={"topic": "AI"},
        )

    # topic 最少需要 5 个字符，预期返回 HTTP 422
    assert response.status_code == 422, response.text

    print("测试通过：接口已注册，主题参数校验正常。")


if __name__ == "__main__":
    test_research_api_validation()