/**
 * Canonical product pricing configuration.
 * Single source of truth across the storefront frontend application.
 */

export const PRODUCT_PRICING: Record<"50ml" | "100ml" | string, number> = {
  "50ml": 800,
  "100ml": 1200,
};

export const formatPrice = (amount: number): string => `₹${amount.toLocaleString()}`;
