import os
from openai import OpenAI

# 使用阿里云百炼国际站（dashscope-intl）提取模型
# base_url 对应 SDK 配置，接口即 POST {base_url}/chat/completions
try:
    client = OpenAI(
        api_key=os.getenv("DASHSCOPE_API_KEY", "sk-0224cd9ba0db46b9a982191a0a091946"),
        base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    )

    completion = client.chat.completions.create(
        model="qwen-plus",  # 提取任务可改为对应模型名，见: https://help.aliyun.com/model-studio/getting-started/models
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "你是谁？"},
        ],
    )
    print(completion.choices[0].message.content)
except Exception as e:
    print(f"错误信息：{e}")
    print("请参考文档：https://help.aliyun.com/model-studio/developer-reference/error-code")
