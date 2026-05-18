from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class LLMConfig:
    model: str = "deepseek-chat"
    api_key: str = ""
    temperature: float = 0.3


@dataclass
class RedisConfig:
    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: str | None = None
    state_ttl: int = 86400


@dataclass
class SQLiteConfig:
    db_path: str = "resume_chat.db"


@dataclass
class AppConfig:
    max_recent_messages: int = 10


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    sqlite: SQLiteConfig = field(default_factory=SQLiteConfig)
    app: AppConfig = field(default_factory=AppConfig)


_config: Config | None = None


def load_config(config_path: str | None = None) -> Config:
    global _config
    if _config is not None:
        return _config

    if config_path is None:
        config_path = os.environ.get(
            "RESUME_WRITER_CONFIG",
            str(Path(__file__).parent.parent / "config.yaml"),
        )

    with open(config_path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    _config = Config(
        llm=LLMConfig(**data.get("llm", {})),
        redis=RedisConfig(**data.get("redis", {})),
        sqlite=SQLiteConfig(**data.get("sqlite", {})),
        app=AppConfig(**data.get("app", {})),
    )

    if _config.llm.api_key:
        os.environ.setdefault("DEEPSEEK_API_KEY", _config.llm.api_key)

    return _config


def get_config() -> Config:
    if _config is None:
        return load_config()
    return _config
