import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class ModelError(Exception):
	pass


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    api_key: str
    models: dict[int, str]

PROVIDERS_NAME = ["gemini", "mistral", "openrouter"]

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
		self.model_index = 1
		if provider_name not in PROVIDERS.keys():
			raise ValueError(f"Unknown provider: {provider_name}")

		provider = PROVIDERS[provider_name]
		api_key = os.getenv(provider.api_key)
		if not api_key:
			raise ValueError(f"api_key of {provider_name} not found")
		self.client = OpenAI(base_url=provider.base_url, api_key=api_key)
		self.models = provider.models

	def generate(self, prompt: list[dict[str, str]]):
		response = self.client.chat.completions.create(
    		model=self.models[self.model_index],
   			messages=prompt,
            timeout= 15.0
		)
		return(response.choices[0].message.content) or ""

	def change_model(self):
		if self.model_index + 1 > len(self.models.keys()):
			raise ModelError()
		else:
			self.model_index += 1

class LLMRouter:
	def __init__(self):
		provid