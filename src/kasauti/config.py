"""Reads config.yaml so the model and its settings can be changed in one place."""

import yaml


def load_config(path="config.yaml"):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)