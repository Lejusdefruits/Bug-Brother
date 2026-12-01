import httpx
import os
from bug_brother.llm.provider import AbstractLLMProvider, LLMRouter, ProviderError
from bug_brother.llm.get_api_key import get_api_keys
from openai import InternalServerError, RateLimitError, APIConnectionError, AuthenticationError

class FakeLLMProvider(AbstractLLMProvider):
    def __init__(self, responses: dict):
        self.response_iter = iter(responses.items())
        self.current_model, self.current_response = next(self.response_iter)
        self.provider_name = f"FakeProvider({list(responses.keys())})"

    def generate(self, prompt: list[dict[str, str]]) -> str:
        if isinstance(self.current_response, Exception):
            raise self.current_response
        return self.current_response

    def change_model(self) -> bool:
        nxt = next(self.response_iter, None)
        if nxt is None:
            return False
        self.current_model, self.current_response = nxt
        return True





keys = FILES = os.getenv("GEMINI_API_KEY").split(",")
api_gemini = os.environ["GEMINI_API_KEY"]
api_mistral = os.environ["MISTRAL_API_KEY"]

fake_req = httpx.Request("POST", "https://fake.api")
err_503 = InternalServerError("Service Unavailable", response=httpx.Response(503, request=fake_req), body=None)
err_429 = RateLimitError("Quota depasse", response=httpx.Response(429, request=fake_req), body=None)

p1 = FakeLLMProvider({"InternalError": err_503})
p2 = FakeLLMProvider({"RateLimit1": err_429, "RateLimit2": err_429, "RateLimit3": err_429})
p3 = FakeLLMProvider({"RateLimit": err_429, "NoError": "Working"})

router = LLMRouter([p1, p2])
messages=[
    {"role": "system", "content": "You are a coding assistant that talks like a pirate."},
    {"role": "user", "content": "How do I check if a Python object is an instance of a class?"},
]
try:
    print(router.generate(messages))
except ProviderError as e:
    print(e)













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

