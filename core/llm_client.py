import os
from openai import OpenAI
from pathlib import Path
from dotenv import load_dotenv

def get_llm_client():
    """获取并配置大模型的 OpenAI 客户端"""
    # 读取环境变量（注意这里的路径层级，按你之前的来）
    env_path = Path(__file__).resolve().parent.parent.parent / "1_APLdiaoyon" / "first_deepseek_env.env"
    load_dotenv(str(env_path))

    client = OpenAI(
        api_key=os.environ.get('DEEPSEEK_API_KEY'),
        base_url="https://api.deepseek.com/v1",
    )
    return client