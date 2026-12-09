import sys
from pathlib import Path

from dotenv import load_dotenv

project = Path.home() / "maria-bot"
sys.path.insert(0, str(project))
load_dotenv(project / ".env")

from bot import webhook  # noqa: E402

application = webhook.app
