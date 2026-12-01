import os


def get_api_keys(env_var: str) -> list[str]:
    raw_api_key = os.getenv(env_var, "")
    api_keys = [k.strip() for k in raw_api_key.split(",") if k.strip()]
    if not api_keys:
        raise ValueError(f"{env_var} is missing or empty in .env")
    return api_keys