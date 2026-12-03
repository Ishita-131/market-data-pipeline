"""Every data source the pipeline can load, keyed by its command-line name."""

from pipeline.sources import boe_bank_rate, ecb_fx, ons_inflation, stocks

REGISTRY = {module.NAME: module for module in (ecb_fx, boe_bank_rate, ons_inflation, stocks)}
