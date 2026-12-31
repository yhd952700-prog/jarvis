"""
Jarvis AI OS Python SDK.

A comprehensive Python SDK for interacting with the Jarvis AI OS platform.
Provides resource-oriented APIs for agent management, memory systems,
knowledge bases, and more.

Quick start::

    from jarvis_sdk import JarvisClient

    client = JarvisClient(api_key="your-api-key")
    agents = client.agents.list()

Resources:
    - agents: Agent management and execution
    - memory: Memory storage, retrieval, and semantic search
    - knowledge: Knowledge base and document management
"""

from jarvis_sdk.client import JarvisClient
from jarvis_sdk.config import Config
from jarvis_sdk.exceptions import (
    JarvisError,
    AuthenticationError,
    APIError,
    NotFoundError,
    RateLimitError,
    ValidationError,
    TimeoutError,
)

# Version info
__version__ = "1.0.0"
__author__ = "Jarvis AI OS Team"
__license__ = "Apache-2.0"

__all__ = [
    "JarvisClient",
    "Config",
    "JarvisError",
    "AuthenticationError",
    "APIError",
    "NotFoundError",
    "RateLimitError",
    "ValidationError",
    "TimeoutError",
    "__version__",
    "__author__",
    "__license__",
]
