import os
import sys

__version__ = "1.0.0"
APP_NAME = "Gıcırt"
AUTHOR = "Latif"


def resource_dir():
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(*parts):
    return os.path.join(resource_dir(), *parts)
