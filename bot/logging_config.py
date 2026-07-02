import logging
import os

def setup_logging(log_filename="trading_bot.log"):
    """
    Configures structured logging to write all API requests, responses, and errors
    to a log file. External dependency logs (e.g., urllib3, requests) are silenced
    to avoid clutter.
    """
    # Define formatting
    log_format = "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s"
    
    # Create file handler
    file_handler = logging.FileHandler(log_filename, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(log_format))
    file_handler.setLevel(logging.INFO)
    
    # Configure root logger to only output to the file handler
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Clear existing handlers to prevent duplicate logging
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
        
    root_logger.addHandler(file_handler)
    
    # Silence verbose third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.INFO)
    return logger
