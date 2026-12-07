"""
Canonical fragrance product pricing configuration and resolver.
Single source of truth across the backend application.
"""

import logging
from sqlalchemy.orm import Session
from app.models.pricing import PriceConfig

logger = logging.getLogger(__name__)

# Canonical fallback prices when price_configs table has no rows
DEFAULT_PRICE_CONFIGS: dict[str, float] = {
    "50ml": 800.0,
    "100ml": 1200.0,
}


def get_price_map(db: Session) -> dict[str, float]:
    """
    Returns active pricing map for product sizes from price_configs,
    falling back to DEFAULT_PRICE_CONFIGS for any missing sizes.
    """
    price_map = dict(DEFAULT_PRICE_CONFIGS)
    try:
        configs = db.query(PriceConfig).all()
        for cfg in configs:
            if cfg.price and float(cfg.price) > 0:
                price_map[cfg.size] = float(cfg.price)
    except Exception as exc:
        logger.warning("Failed to query price_configs, using canonical defaults: %s", exc)

    return price_map
