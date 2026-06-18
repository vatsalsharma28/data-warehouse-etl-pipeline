"""Configuration loader for the ETL pipeline."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parent.parent


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """
    Load YAML configuration file with environment variable substitution.

    Args:
        config_path: Optional path to config file. Defaults to config/config.yaml.

    Returns:
        Parsed configuration dictionary.
    """
    root = get_project_root()
    path = Path(config_path) if config_path else root / "config" / "config.yaml"

    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with open(path, encoding="utf-8") as file:
        config: dict[str, Any] = yaml.safe_load(file)

    _resolve_env_vars(config)
    _resolve_paths(config, root)
    return config


def _resolve_env_vars(obj: Any) -> None:
    """Recursively substitute ${VAR} placeholders with environment values."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                obj[key] = os.getenv(env_var, "")
            else:
                _resolve_env_vars(value)
    elif isinstance(obj, list):
        for item in obj:
            _resolve_env_vars(item)


def _resolve_paths(config: dict[str, Any], root: Path) -> None:
    """Convert relative paths in config to absolute paths."""
    paths = config.get("paths", {})
    for key, value in paths.items():
        if isinstance(value, str) and not Path(value).is_absolute():
            paths[key] = str(root / value)

    db_config = config.get("database", {})
    if db_config.get("engine") == "sqlite":
        sqlite_path = db_config.get("sqlite_path", "warehouse/warehouse.db")
        if not Path(sqlite_path).is_absolute():
            db_config["sqlite_path"] = str(root / sqlite_path)

    logging_config = config.get("logging", {})
    log_file = logging_config.get("file")
    if log_file and not Path(log_file).is_absolute():
        logging_config["file"] = str(root / log_file)


def get_database_url(config: dict[str, Any]) -> str:
    """Build SQLAlchemy database URL from configuration."""
    db = config["database"]
    engine = db.get("engine", "sqlite")

    if engine == "sqlite":
        return f"sqlite:///{db['sqlite_path']}"

    if engine == "postgresql":
        pg = db["postgresql"]
        return (
            f"postgresql://{pg['user']}:{pg['password']}"
            f"@{pg['host']}:{pg['port']}/{pg['database']}"
        )

    raise ValueError(f"Unsupported database engine: {engine}")
