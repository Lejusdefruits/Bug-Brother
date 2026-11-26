from bug_brother.llm.provider import LLMRouter

try:
    router = LLMRouter()
    messages=[
        {"role": "system", "content": "You are a coding assistant that talks like a pirate."},
        {"role": "user", "content": "How do I check if a Python object is an instance of a class?"},
    ]
    print(router.generate(messages))
except Exception as e:
    print(f"Provider error: {router.get_provider()}\nModel Error: {router.get_model()}\nExecption: {e}")













# import os
# from dotenv import load_dotenv
# from openai import OpenAI

# load_dotenv()

# client = OpenAI(
#     base_url="https://openrouter.ai/api/v1",
#     api_key=os.getenv("OPENROUTER_API_KEY"),
# )

# response = client.chat.completions.create(
#     model="openrouter/free",
#     messages=[
#         {"role": "system", "content": "You are a coding assistant that talks like a pirate."},
#         {"role": "user", "content": "How do I check if a Python object is an instance of a class?"},
#     ],
# )

# print(response.choices[0].message.content)

