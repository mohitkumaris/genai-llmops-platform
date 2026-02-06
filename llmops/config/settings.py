"""
LLMOps Configuration

Central configuration for the observability platform.

DESIGN RULES:
- Environment-driven
- Sensible defaults
- Explicit over implicit
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class LLMOpsConfig:
    """
    Immutable configuration for LLMOps platform.
    """
    
    # Storage configuration
    storage_type: Literal["memory", "file"] = "memory"
    data_dir: Path = Path("data")
    
    # API configuration
    host: str = "0.0.0.0"
    port: int = 8100
    debug: bool = False
    
    # Query limits
    default_query_limit: int = 100
    max_query_limit: int = 1000


def load_config() -> LLMOpsConfig:
    """
    Load configuration from environment variables.
    
    Environment variables:
    - LLMOPS_STORAGE_TYPE: "memory" or "file" (default: "memory")
    - LLMOPS_DATA_DIR: Path to data directory (default: "data")
    - LLMOPS_HOST: API host (default: "0.0.0.0")
    - LLMOPS_PORT: API port (default: 8100)
    - LLMOPS_DEBUG: Enable debug mode (default: false)
    """
    return LLMOpsConfig(
        storage_type=os.getenv("LLMOPS_STORAGE_TYPE", "memory"),  # type: ignore
        data_dir=Path(os.getenv("LLMOPS_DATA_DIR", "data")),
        host=os.getenv("LLMOPS_HOST", "0.0.0.0"),
        port=int(os.getenv("LLMOPS_PORT", "8100")),
        debug=os.getenv("LLMOPS_DEBUG", "false").lower() == "true",
    )


# Global config instance
_config: LLMOpsConfig | None = None


def get_config() -> LLMOpsConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = load_config()
    return _config
