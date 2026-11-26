import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, AuthenticationError, RateLimitError, InternalServerError

load_dotenv()

class ProviderError(Exception):
	pass


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    api_key: str
    models: dict[int, str]

PROVIDERS = {
    "gemini": ProviderConfig(
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "GEMINI_API_KEY",
        {
            1: "gemini-3.8-flash",
            2: "gemini-3.5-flash-lite",
            3: "gemini-3.1-flash-lite",
        },
    ),
    "mistral": ProviderConfig(
        "https://api.mistral.ai/v1",
        "MISTRAL_API_KEY",
        {
            1: "mistral-large-latest",
            2: "mistral-small-latest",
            3: "ministral-3b-latest",
        },
    ),
    "openrouter": ProviderConfig(
        "https://openrouter.ai/api/v1",
        "OPENROUTER_API_KEY",
        {
            1: "nvidia/nemotron-3-ultra-550b-a55b:free",
            2: "google/gemma-4-26b-a4b-it:free",
            3: "liquid/lfm-3-1.7b:free",
        },
    ),
}


class AbstractLLMProvider(ABC):
	@abstractmethod
	def generate(self, prompt: list[dict[str, str]]):
		...
	
	def change_model(self):
		...


class LLMProvider(AbstractLLMProvider):
	def __init__(self, provider_name: str):
		if provider_name not in PROVIDERS.keys():
			raise ValueError(f"Unknown provider: {provider_name}")
		provider = PROVIDERS[provider_name]
		api_key = os.getenv(provider.api_key)
		if not api_key:
			raise ValueError(f"api_key of {provider_name} not found")
		self.client = OpenAI(base_url=provider.base_url, api_key=api_key)
		self.provider_name = provider_name
		self.models_iter = iter(provider.models.values())
		self.current_model = next(self.models_iter)

	def generate(self, prompt: list[dict[str, str]])-> str:
		response = self.client.chat.completions.create(
    		model=self.current_model,
   			messages=prompt,
            timeout= 15.0
		)
		return(response.choices[0].message.content) or ""

	def change_model(self)-> bool:
		self.current_model = next(self.models_iter, None)
		if not self.current_model:
			return False
		else:
			return True


class LLMRouter:
	def __init__(self, providers=None):
		if not providers:
			self.providers_iter = iter([LLMProvider(name) for name in PROVIDERS.keys()])
		else:
			self.providers_iter = iter(providers)
		self.current_provider = next(self.providers_iter)

	def generate(self, prompt: list[dict[str, str]])-> str:
		while True:
			try:
				return self.current_provider.generate(prompt)
			
			except RateLimitError:
				if not self.current_provider.change_model():
					if not self.change_provider():
						return ProviderError("No more token.....\n")
			
			except AuthenticationError, APIConnectionError, InternalServerError:
				if not self.change_provider():
					return ProviderError("All provider broken....\n")

	def change_provider(self)-> bool:
		previous_provider = self.current_provider
		self.current_provider = next(self.providers_iter, None)
		if not self.current_provider:
			return False
		else:
			print(f"switching {previous_provider.provider_name} to {self.get_provider()}....\n")
			return True

	def get_provider(self)-> str:
		return self.current_provider.provider_name

	def get_model(self)-> str:
		return self.current_provider.current_model