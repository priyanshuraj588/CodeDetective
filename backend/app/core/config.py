from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CD_", env_file=".env")
    data: Path = Path("data")
    approved: list[Path] = [Path("examples/buggy-demo-repository")]
    sandbox_enabled: bool = False
    disk_reserve: int = 256_000_000
    clone_budget: int = 512_000_000
    max_clone_bytes: int = 128_000_000
    max_bytes: int = 16_000_000
    max_files: int = 3000
    max_file: int = 300_000
    model: str = "qwen2.5-coder:1.5b"
    coverage: dict[str, Path] = {}
    embeddings: Path | None = None


settings = Settings()
