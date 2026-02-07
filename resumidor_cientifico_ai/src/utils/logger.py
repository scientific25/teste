import logging
import os
from datetime import datetime


def setup_logger(cache_dir: str) -> logging.Logger:
    os.makedirs(cache_dir, exist_ok=True)
    log_path = os.path.join(cache_dir, "resumidor.log")

    logger = logging.getLogger("resumidor_cientifico_ai")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logger.info("Logger iniciado em %s", datetime.now().isoformat())
    return logger
