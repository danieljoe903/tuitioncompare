"""Compatibility alias for the fresh TCD source review command."""
from importlib import import_module
import sys

sys.modules[__name__] = import_module("app.scraping.ireland.tcd.commands.review_tcd_fresh")
