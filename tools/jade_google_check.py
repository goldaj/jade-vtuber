"""Manual Google verification on the PC. Run with python -m tools.jade_google_check."""
import asyncio
import os

from src.jade_runtime.config import Settings
from src.jade_runtime.web_reader.google import Google, ReadError


async def check():
    if os.name == "nt" and not os.getenv("JADE_WEB_LOG_DIR"):
        from tools.jade_pycharm_runner import load_environment
        load_environment(os.environ)
    config = Settings.load(require_web_key=False)
    if not (config.web_enabled and config.web_reader_enabled and config.web_google_enabled):
        print("La lecture Google de Jade est désactivée.")
        return 1
    google = Google(config.web_log_dir)
    print("Ouvre la fenêtre de Jade et termine la vérification si Google le demande. "
          "Aucun compte Google nécessaire. Ne ferme pas la fenêtre avant le résultat.", flush=True)
    try:
        page = await google.read("hauteur de la tour Eiffel", interactive=True)
        print(f"Google est de nouveau accessible. {len(page.links)} liens visibles.")
        return 0
    except ReadError as exc:
        print(exc)
        print("Le moteur de secours reste disponible. Si Jade vient de chercher, attends "
              "la fermeture du navigateur (35 secondes), puis réessaie.")
        return 1
    finally:
        await google.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(check()))
