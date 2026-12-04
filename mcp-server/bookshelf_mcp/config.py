import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_API_URL = "http://localhost:8000"


@dataclass(frozen=True)
class Settings:
    api_url: str
    firebase_api_key: str | None
    agent_email: str | None
    agent_password: str | None

    def missing(self) -> list[str]:
        required = {
            "BOOKSHELF_FIREBASE_API_KEY": self.firebase_api_key,
            "BOOKSHELF_AGENT_EMAIL": self.agent_email,
            "BOOKSHELF_AGENT_PASSWORD": self.agent_password,
        }
        return [name for name, value in required.items() if not value]


def _value(environ: Mapping[str, str], name: str) -> str | None:
    return (environ.get(name) or "").strip() or None


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    return Settings(
        api_url=(_value(env, "BOOKSHELF_API_URL") or DEFAULT_API_URL).rstrip("/"),
        firebase_api_key=_value(env, "BOOKSHELF_FIREBASE_API_KEY"),
        agent_email=_value(env, "BOOKSHELF_AGENT_EMAIL"),
        agent_password=_value(env, "BOOKSHELF_AGENT_PASSWORD"),
    )
