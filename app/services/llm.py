import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

def get_chat_model() -> ChatOpenAI:
    """创建并返回 DeepSeek 模型客户端。"""

    # 获取 API 密钥
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("请在 .env 中配置 DEEPSEEK_API_KEY")

    # 创建模型客户端
    return ChatOpenAI(
        model=os.getenv("DEEPSEEK_MODEL","deepseek-flash"),
        api_key=api_key,
        base_url="https://api.deepseek.com",
        temperature=0.2,
        timeout=60,
        max_retries=2,
    )