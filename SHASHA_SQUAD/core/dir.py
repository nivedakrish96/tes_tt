import os

from ..logging import LOGGER


def dirr():
    # Remove leftover temporary images from the working directory
    for file in os.listdir():
        if file.endswith((".jpg", ".jpeg", ".png")):
            os.remove(file)

    LOGGER(__name__).info("Directories Updated.")
