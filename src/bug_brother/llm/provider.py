import os
from .get_api_key import get_api_keys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from dotenv import load_dotenv
from openai import (OpenAI,
                    APIConnectionError,
					AuthenticationError,
					RateLimitError,
					InternalServerError,
					PermissionDeniedError,
					NotFoundError,
					APITimeoutError)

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

	def change_key(self):
		...

	def refresh_model(self):
		...


class LLMProvider(AbstractLLMProvider):
	def __init__(self, provider_name: str, base_url: str = None, model_name: str = None):
		# user input CLI
		if base_url and model_name:
			clean_url = base_url.strip().rstrip("/")
			matched_config = None

			for cfg in PROVIDERS.values():
				if cfg.base_url.rstrip("/") == clean_url:
					matched_config = cfg
					break

		if provider_name not in PROVIDERS.keys():
			raise ValueError(f"Unknown provider: {provider_name}")

		self.provider = PROVIDERS[provider_name]
		api_keys = get_api_keys(self.provider.api_key)
		if not api_keys:
			raise ValueError(f"api_key of {provider_name} not found")

		self.api_key_iter = iter(api_keys)
		self.current_key = next(self.api_key_iter)
		self.client = OpenAI(base_url=self.provider.base_url, api_key=self.current_key)
		self.provider_name = provider_name
		self.models_iter = iter(self.provider.models.values())
		self.current_model = next(self.models_iter)

	def generate(self, prompt: list[dict[str, str]])-> str:
		response = self.client.chat.completions.create(
    		model=self.current_model,
   			messages=prompt,
            timeout= 15.0
		)
		return(response.choices[0].message.content) or ""

	def change_key(self) -> bool:
		self.current_key = next(self.api_key_iter, None)
		if not self.current_key:
			return False
		print(f"Switching API Key of {self.provider_name}")
		self.client = OpenAI(base_url=self.provider.base_url, api_key=self.current_key)
		self.refresh_model()
		return True

	def change_model(self)-> bool:
		prev_model = self.current_model
		self.current_model = next(self.models_iter, None)
		if not self.current_model:
			return False
		else:
			print(f"switching model: {prev_model} to {self.current_model}....\n")
			return True

	def refresh_model(self):
		self.models_iter = iter(self.provider.models.values())
		self.current_model = next(self.models_iter)


class LLMRouter:
	def __init__(self, providers=None):
		if not providers:
			p = []
			for name in PROVIDERS.keys():
				try:
					p.append(LLMProvider(name))
				except ValueError as e:
					print(f"Provider Error: {name} can't be initialize: {e}")
					
					pass
			if not p:
				raise ValueError("All providers fail")
			self.providers_iter = iter(p)
		else:
			self.providers_iter = iter(providers)
		self.current_provider = next(self.providers_iter)

	def generate(self, prompt: list[dict[str, str]]) -> str:
			while True:
				try:
					return self.current_provider.generate(prompt)

				except RateLimitError:
					if not self.current_provider.change_model():
						if not self.current_provider.change_key():
							if not self.change_provider():
								raise ProviderError(
									"All API keys, models, and fallback providers exhausted due to rate limits or quota exhaustion."
								)

				except AuthenticationError:
					if not self.current_provider.change_key():
						if not self.change_provider():
							raise ProviderError(
								"Authentication failed: all configured API keys and fallback providers were rejected."
							)

				except PermissionDeniedError:
					if not self.current_provider.change_model():
						if not self.change_provider():
							raise ProviderError(
								"Permission denied: no configured API key or provider has access to the requested models."
							)

				except NotFoundError:
					if not self.current_provider.change_model():
						if not self.change_provider():
							raise ProviderError(
								"Model not found: none of the configured models exist on the available providers."
							)

				except (APIConnectionError, InternalServerError, APITimeoutError):
					if not self.change_provider():
						raise ProviderError(
							"Provider unavailable: all configured LLM providers are unreachable or returned server errors."
						)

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