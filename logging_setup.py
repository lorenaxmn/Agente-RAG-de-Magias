import logging
import sys
from logging import FileHandler, StreamHandler


def setup_logging(log_file: str = "interactions.log") -> logging.Logger:
    """
    Configura logging da aplicação:
    - console (stdout)
    - arquivo de log simples para registrar interações.
    """
    fmt = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"

    stream_handler = StreamHandler(sys.stdout)
    stream_handler.setFormatter(logging.Formatter(fmt))

    file_handler = FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(fmt))

    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)
    logger.handlers = [stream_handler, file_handler]
    logger.propagate = False
    return logger
