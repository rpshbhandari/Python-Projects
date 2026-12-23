import json
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_FILE = Path(__file__).resolve().parent / "config.json"


@dataclass
class Config:
    pfx_path: str
    # Kept out of repr() so that printing the configuration never shows them.
    pfx_password: str = field(repr=False)
    url: str
    transaction_details: dict
    headers: dict
    auth: tuple = field(repr=False)
    log_file: str


def load_config(path=CONFIG_FILE) -> Config:
    """Read the settings described in the readme from a JSON file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Copy config/config.example.json to config/config.json and fill it in."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        return Config(
            pfx_path=data["pfx_path"],
            pfx_password=data["pfx_password"],
            url=data["url"],
            transaction_details=data["transaction_details"],
            headers=data.get("headers", {"Content-Type": "application/json"}),
            auth=(data["auth"]["username"], data["auth"]["password"]),
            log_file=data.get("log_file", "logs/logs.log"),
        )
    except KeyError as e:
        raise KeyError(f"Missing setting {e} in {path}") from e
