"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  fetchCartData,
  saveCartSelection,
  logCartTrace,
  CartComboResponseItem,
} from "@/services/api/cart";
import { resolveApiAssetUrl } from "@/services/api/client";
import {
  fetchAvailableCoupons,
  applyCouponCode,
  AvailableCoupon,
  ApplyCouponItem,
} from "@/services/api/discounts";
import {
  Trash2,
  Plus,
  Minus,
  Check,
  ShoppingBag,
  ArrowRight,
  Star,
  ShieldCheck,
  Clock,
  Award,
  Sparkles,
  Tag,
  Percent,
  X,
} from "lucide-react";
import { PRODUCT_PRICING, formatPrice } from "@/constants/pricing";

export default function CartPage() {
  const router = useRouter();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cartItems, setCartItems] = useState<CartComboResponseItem[]>([]);
  const [prices, setPrices] = useState<Record<string, number>>(PRODUCT_PRICING);
  const [sessionId, setSessionId] = useState<string | null>(null);

  // selections structure: { [pre_cart_item_id]: { "50ml": qty, "100ml": qty } }
  const [selections, setSelections] = useState<Record<string, Record<string, number>>>({});

  // ── Coupon / Promotion State ──────────────────────────────────────
  const [availableCoupons, setAvailableCoupons] = useState<AvailableCoupon[]>([]);
  const [couponInput, setCouponInput] = useState("");
  const [appliedCouponCode, setAppliedCouponCode] = useState<string | null>(null);
  const [couponDiscount, setCouponDiscount] = useState<number>(0);
  const [couponNotice, setCouponNotice] = useState<{
    text: string;
    tone: "warning" | "error";
  } | null>(null);
  const [applyingCoupon, setApplyingCoupon] = useState(false);

  // ── Initialize Cart Data ──────────────────────────────────────────
  useEffect(() => {
    const sid = localStorage.getItem("session_id");
    if (!sid) {
      setError("No active session found. Please complete the quiz.");
      setLoading(false);
      return;
    }
    setSessionId(sid);

    fetchCartData(sid)
      .then((data) => {
        if (!data.combinations || data.combinations.length === 0) {
          setError("No recommendations found. Please retake the quiz.");
          return;
        }
        setCartItems(data.combinations);
        if (data.prices) {
          setPrices({ ...PRODUCT_PRICING, ...data.prices });
        }

        // Map server selections to local state
        const initialSelections: Record<string, Record<string, number>> = {};
        data.combinations.forEach((combo) => {
          const comboSel = { "50ml": 0, "100ml": 0 };
          combo.selections.forEach((sel) => {
            if (sel.size === "50ml" || sel.size === "100ml") {
              comboSel[sel.size] = sel.qty;
            }
          });

          // Failsafe: if Rank 1 has no active sizes, select 100ml with qty 1 by default
          if (
            combo.recommendation_rank === 1 &&
            comboSel["50ml"] === 0 &&
            comboSel["100ml"] === 0
          ) {
            comboSel["100ml"] = 1;
          }

          initialSelections[combo.pre_cart_item_id] = comboSel;
        });

        setSelections(initialSelections);
      })
      .catch((e) => {
        console.error("Fetch Cart Error:", e);
        setError(e.message || "Failed to load cart selections.");
      })
      .finally(() => setLoading(false));
  }, []);

  // ── Helper to log trace to backend ────────────────────────────────
  const triggerTrace = async (
    actionType: string,
    comboId: string,
    comboName: string,
    size?: string,
    oldQty?: number,
    newQty?: number
  ) => {
    if (!sessionId) return;
    try {
      await logCartTrace({
        session_id: sessionId,
        pre_cart_item_id: comboId,
        combo_name: comboName,
        action_type: actionType,
        size,
        old_qty: oldQty,
        new_qty: newQty,
      });
    } catch (err) {
      console.error("Failed to log trace:", err);
    }
  };

  // ── Add whole card (Combo) to order ───────────────────────────────
  const handleAddCard = (comboId: string, comboName: string) => {
    setSelections((prev) => {
      const updated = {
        ...prev,
        [comboId]: {
          ...prev[comboId],
          "100ml": 1, // Default to 100ml with quantity 1
        },
      };
      return updated;
    });

    triggerTrace("add_card", comboId, comboName, "100ml", 0, 1);
  };

  // ── Remove whole card (Combo) from order (Trash button) ───────────
  const handleRemoveCard = (comboId: string, comboName: string) => {
    setSelections((prev) => {
      const updated = {
        ...prev,
        [comboId]: {
          "50ml": 0,
          "100ml": 0,
        },
      };

      const remaining = Object.values(updated).reduce(
        (acc, item) => acc + (item["50ml"] || 0) + (item["100ml"] || 0),
        0
      );
      if (remaining === 0) {
        setAppliedCouponCode(null);
        setCouponDiscount(0);
        setCouponNotice(null);
        localStorage.removeItem("applied_coupon_code");
      }

      return updated;
    });

    triggerTrace("remove_card", comboId, comboName);
  };

  // ── Toggle Size selection (Checkbox boxes) ───────────────────────
  const handleToggleSize = (comboId: string, comboName: string, size: string) => {
    const currentQty = selections[comboId]?.[size] || 0;
    const isSelected = currentQty > 0;
    const nextQty = isSelected ? 0 : 1;

    setSelections((prev) => {
      const updated = {
        ...prev,
        [comboId]: {
          ...prev[comboId],
          [size]: nextQty,
        },
      };

      const remaining = Object.values(updated).reduce(
        (acc, item) => acc + (item["50ml"] || 0) + (item["100ml"] || 0),
        0
      );
      if (remaining === 0) {
        setAppliedCouponCode(null);
        setCouponDiscount(0);
        setCouponNotice(null);
        localStorage.removeItem("applied_coupon_code");
      }

      return updated;
    });

    if (isSelected) {
      triggerTrace("deselect_size", comboId, comboName, size, currentQty, 0);
    } else {
      triggerTrace("select_size", comboId, comboName, size, 0, 1);
    }
  };

  // ── Change Size Quantity ──────────────────────────────────────────
  const handleQtyChange = (
    comboId: string,
    comboName: string,
    size: string,
    change: number
  ) => {
    const currentQty = selections[comboId]?.[size] || 0;
    const nextQty = Math.max(0, currentQty + change);

    setSelections((prev) => {
      const updated = {
        ...prev,
        [comboId]: {
          ...prev[comboId],
          [size]: nextQty,
        },
      };

      const remaining = Object.values(updated).reduce(
        (acc, item) => acc + (item["50ml"] || 0) + (item["100ml"] || 0),
        0
      );
      if (remaining === 0) {
        setAppliedCouponCode(null);
        setCouponDiscount(0);
        setCouponNotice(null);
        localStorage.removeItem("applied_coupon_code");
      }

      return updated;
    });

    triggerTrace("update_qty", comboId, comboName, size, currentQty, nextQty);
  };

  // ── Final batch save and redirect to shipping ─────────────────────
  const handleContinue = async () => {
    if (!sessionId) return;
    setSaving(true);
    try {
      // Map active selections from state into save payload
      const payloadItems = cartItems.map((item) => {
        const comboSel = selections[item.pre_cart_item_id] || { "50ml": 0, "100ml": 0 };
        const selectionsList = [];
        if (comboSel["50ml"] > 0) {
          selectionsList.push({ size: "50ml", qty: comboSel["50ml"] });
        }
        if (comboSel["100ml"] > 0) {
          selectionsList.push({ size: "100ml", qty: comboSel["100ml"] });
        }
        return {
          pre_cart_item_id: item.pre_cart_item_id,
          selections: selectionsList,
        };
      });

      // Filter out combinations that have no sizes selected
      const hasAnySelection = payloadItems.some((item) => item.selections.length > 0);
      if (!hasAnySelection) {
        toast.error("Please add at least one fragrance to your cart before proceeding.");
        setSaving(false);
        return;
      }

      await saveCartSelection({
        session_id: sessionId,
        items: payloadItems,
      });

      router.push("/shipping");
    } catch (err: any) {
      console.error("Save Cart Error:", err);
      toast.error(err.message || "Failed to save cart. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  // ── Calculations ──────────────────────────────────────────────────
  let totalItems = 0;
  let subtotal = 0;
  const liveDiscountItems: ApplyCouponItem[] = [];

  cartItems.forEach((item) => {
    const comboSel = selections[item.pre_cart_item_id] || { "50ml": 0, "100ml": 0 };
    const qty50 = comboSel["50ml"] || 0;
    const qty100 = comboSel["100ml"] || 0;
    const price50 = prices["50ml"] ?? PRODUCT_PRICING["50ml"];
    const price100 = prices["100ml"] ?? PRODUCT_PRICING["100ml"];

    totalItems += qty50 + qty100;
    subtotal += qty50 * price50 + qty100 * price100;

    if (qty50 > 0) liveDiscountItems.push({ size: "50ml", price: price50, qty: qty50 });
    if (qty100 > 0) liveDiscountItems.push({ size: "100ml", price: price100, qty: qty100 });
  });

  const liveItemsKey = JSON.stringify(liveDiscountItems);

  // ── Coupon Effects & Handlers ─────────────────────────────────────
  useEffect(() => {
    if (loading) return;
    fetchAvailableCoupons(subtotal, totalItems).then((data) => {
      setAvailableCoupons(data);
    });
  }, [loading, subtotal, totalItems]);

  useEffect(() => {
    const saved = localStorage.getItem("applied_coupon_code");
    if (saved) {
      setAppliedCouponCode(saved);
    }
  }, []);

  useEffect(() => {
    if (loading) return;

    // If cart has 0 items or subtotal is 0, automatically disapply coupon in all cases
    if (totalItems === 0 || subtotal === 0) {
      if (appliedCouponCode) {
        setAppliedCouponCode(null);
        setCouponDiscount(0);
        setCouponNotice(null);
        localStorage.removeItem("applied_coupon_code");
      }
      return;
    }

    if (!appliedCouponCode) return;

    const currentItems: ApplyCouponItem[] = JSON.parse(liveItemsKey);
    let cancelled = false;

    applyCouponCode({
      code: appliedCouponCode,
      sessionId,
      items: currentItems,
    })
      .then((res) => {
        if (cancelled) return;
        if (!res.valid) {
          setAppliedCouponCode(null);
          setCouponDiscount(0);
          localStorage.removeItem("applied_coupon_code");
          setCouponNotice({
            text: res.message || "Cart requirements no longer met for applied coupon.",
            tone: res.is_subtle_warning ? "warning" : "error",
          });
        } else {
          setCouponDiscount(Math.round(res.discount_amount));
          setCouponNotice(null);
        }
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, [loading, appliedCouponCode, subtotal, totalItems, liveItemsKey, sessionId]);

  const handleApplyCoupon = async (code: string) => {
    const clean = code.trim().toUpperCase();
    if (!clean) return;

    if (totalItems === 0 || subtotal === 0) {
      setCouponNotice({
        text: "Add fragrances to your cart before applying a coupon.",
        tone: "warning",
      });
      return;
    }

    setApplyingCoupon(true);
    setCouponNotice(null);

    try {
      const res = await applyCouponCode({
        code: clean,
        sessionId,
        items: liveDiscountItems,
      });

      if (!res.valid) {
        setCouponDiscount(0);
        setAppliedCouponCode(null);
        localStorage.removeItem("applied_coupon_code");
        setCouponNotice({
          text: res.message || `Coupon '${clean}' could not be applied.`,
          tone: res.is_subtle_warning ? "warning" : "error",
        });
        if (!res.is_subtle_warning) {
          toast.error(res.message || `Coupon '${clean}' is not valid.`);
        }
        return;
      }

      setAppliedCouponCode(res.code);
      setCouponDiscount(Math.round(res.discount_amount));
      localStorage.setItem("applied_coupon_code", res.code);
      setCouponInput("");
      setCouponNotice(null);
      toast.success(
        res.message || `Coupon '${res.code}' applied! You save ₹${Math.round(res.discount_amount)}`
      );
    } catch (err: any) {
      setCouponNotice({
        text: err.message || "Failed to apply coupon.",
        tone: "error",
      });
      toast.error(err.message || "Failed to apply coupon.");
    } finally {
      setApplyingCoupon(false);
    }
  };

  const handleRemoveCoupon = () => {
    setAppliedCouponCode(null);
    setCouponDiscount(0);
    setCouponNotice(null);
    localStorage.removeItem("applied_coupon_code");
    toast.info("Coupon removed.");
  };

  // ── Render States ─────────────────────────────────────────────────
  if (loading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-[#151311] gap-4">
        <div className="w-12 h-12 border-2 border-[#332d28] border-t-[#c4823a] rounded-full animate-spin" />
        <p className="text-[#b8aea1] font-medium tracking-wide">Crafting your cart...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-[#151311] gap-6 px-6 text-center">
        <p className="text-[#b94a48] text-[16px] font-medium">{error}</p>
        <button
          className="btn-outline"
          onClick={() => router.push("/")}
          style={{ padding: "12px 24px" }}
        >
          Retake Quiz
        </button>
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-[#151311] text-[#f3efe8] font-sans pb-36 relative grain-overlay overflow-x-hidden">
      {/* Background glow effects */}
      <div className="absolute top-[-200px] left-[-200px] w-[500px] h-[500px] bg-[radial-gradient(circle,rgba(196,130,58,0.05)_0%,transparent_70%)] pointer-events-none" />
      <div className="absolute top-[400px] right-[-200px] w-[600px] h-[600px] bg-[radial-gradient(circle,rgba(196,130,58,0.03)_0%,transparent_70%)] pointer-events-none" />

      {/* ── Sticky Header ── */}
      <header className="sticky top-0 z-40 bg-[#151311]/90 backdrop-blur-md border-b border-[#332d28]/40 px-6 py-5 md:px-12 flex justify-between items-center transition-all duration-300">
        <div className="flex items-center gap-2">
          <span
            className="font-serif text-[22px] font-semibold tracking-tight text-[#f3efe8] cursor-pointer"
            onClick={() => router.push("/")}
          >
            Crafted Sprays
          </span>
        </div>
        <div className="relative">
          <ShoppingBag className="w-[22px] h-[22px] text-[#f3efe8]" />
          {totalItems > 0 && (
            <span className="absolute -top-1.5 -right-1.5 bg-[#c4823a] text-[#1a1410] text-[9px] font-bold w-4 h-4 rounded-full flex items-center justify-center shadow-md animate-pulse">
              {totalItems}
            </span>
          )}
        </div>
      </header>

      {/* ── Main Content Container ── */}
      <div className="max-w-[1100px] mx-auto px-6 pt-10 md:pt-16 space-y-12">
        {/* Title */}
        <div className="space-y-3 text-center md:text-left max-w-2xl">
          <h1 className="heading-serif text-3xl md:text-4xl font-bold tracking-tight">
            Your Order
          </h1>
          <p className="text-[14px] text-[#b8aea1] leading-relaxed">
            Review your selected fragrances, choose size and quantity before we craft them for you.
          </p>
        </div>

        {/* Layout Grid: Cards on left/middle, details on right if desktop */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Left Column: Fragrance Cards */}
          <div className="lg:col-span-8 space-y-6">
            {cartItems.map((item) => {
              const comboSel = selections[item.pre_cart_item_id] || { "50ml": 0, "100ml": 0 };
              const isSelected = comboSel["50ml"] > 0 || comboSel["100ml"] > 0;

              // Dynamic matching metadata based on backend scores
              const rank = item.recommendation_rank;
              const matchPercent = item.match_score != null ? `${item.match_score}% Match` : (rank === 1 ? "94% Match" : rank === 2 ? "87% Match" : "84% Match");
              const tagLabel = rank === 1 ? "BEST MATCH" : rank === 2 ? "ALTERNATIVE" : "WILD CARD";
              const bottleImage = resolveApiAssetUrl(item.image_url);

              if (isSelected) {
                // ── EXPANDED CARD STATE (Selected) ──
                return (
                  <div
                    key={item.pre_cart_item_id}
                    className="card-glow p-4 sm:p-6 md:p-8 space-y-5 sm:space-y-6 relative transition-all duration-300 rounded-2xl sm:rounded-3xl"
                  >
                    {/* Header: Title, Image, Rank, and Trash */}
                    <div className="flex gap-3 sm:gap-5 items-start">
                      {/* Bottle image display */}
                      <div className="w-[72px] h-[92px] sm:w-[85px] sm:h-[105px] md:w-[100px] md:h-[125px] flex-shrink-0 bg-[#1d1a17]/80 rounded-xl sm:rounded-2xl border border-[#332d28]/50 flex items-center justify-center p-1.5 sm:p-2 relative overflow-hidden group shadow-inner">
                        <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(196,130,58,0.15),transparent_75%)]" />
                        <img
                          src={bottleImage}
                          alt={item.combo_name}
                          onError={(e) => {
                            (e.target as HTMLImageElement).src = "/assets/pricing-bottle.png";
                          }}
                          className="max-h-[90%] object-contain drop-shadow-[0_12px_15px_rgba(0,0,0,0.6)] group-hover:scale-105 transition-transform duration-300"
                        />
                      </div>

                      {/* Content details */}
                      <div className="flex-1 space-y-1.5 min-w-0">
                        <div className="flex items-center flex-wrap gap-2">
                          {rank === 1 ? (
                            <span className="eyebrow text-[10px] bg-[#c4823a]/12 border border-[#c4823a]/30 rounded-md px-2 py-0.5 font-bold tracking-widest flex items-center gap-1">
                              <Star className="w-3 h-3 fill-[#c4823a]" /> {tagLabel}
                            </span>
                          ) : (
                            <span className="text-[10px] text-[#b8aea1] bg-[#332d28]/35 border border-[#332d28] rounded-md px-2 py-0.5 font-bold tracking-widest">
                              {tagLabel}
                            </span>
                          )}
                          <span className="text-[11px] font-semibold text-[#c4823a] tracking-wide">
                            {matchPercent}
                          </span>
                        </div>

                        <h3 className="heading-serif text-lg sm:text-xl md:text-2xl font-bold tracking-tight truncate">
                          {item.combo_name}
                        </h3>

                        <p className="text-[12px] sm:text-[12.5px] text-[#b8aea1] leading-relaxed line-clamp-2 md:line-clamp-3">
                          {item.description}
                        </p>

                        {/* Dynamic Personality Tags */}
                        {item.personality_tags && item.personality_tags.length > 0 && (
                          <div className="flex items-center flex-wrap gap-1.5 pt-1">
                            {item.personality_tags.map((tag, tIdx) => (
                              <span
                                key={tIdx}
                                className="text-[10px] text-[#e0d6c8] bg-[#2a241f] border border-[#3e352d] rounded-md px-2 py-0.5 capitalize tracking-wide font-medium"
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>

                      {/* Trash action */}
                      <button
                        onClick={() => handleRemoveCard(item.pre_cart_item_id, item.combo_name)}
                        className="text-[#b8aea1] hover:text-[#b94a48] transition-colors p-1.5 hover:bg-[#b94a48]/10 rounded-xl outline-none flex-shrink-0"
                        title="Remove from Order"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>

                    {/* Choose Size Variant Blocks */}
                    <div className="space-y-2.5 sm:space-y-3 pt-3 border-t border-[#332d28]/40">
                      <h4 className="text-[11.5px] sm:text-[12px] font-bold tracking-widest text-[#b8aea1] uppercase">
                        Choose Size
                      </h4>
                      <div className="grid grid-cols-2 gap-3 sm:gap-4">
                        {/* 50ml Box */}
                        <div
                          onClick={() => handleToggleSize(item.pre_cart_item_id, item.combo_name, "50ml")}
                          className={`relative border rounded-[16px] sm:rounded-[20px] p-3 sm:p-4 cursor-pointer flex flex-col items-center justify-center gap-0.5 sm:gap-1 transition-all duration-300 select-none ${
                            comboSel["50ml"] > 0
                              ? "bg-[#c4823a]/12 border-[#c4823a]/65 shadow-[0_4px_20px_rgba(196,130,58,0.08)]"
                              : "bg-[#1d1a17]/50 border-[#332d28] hover:border-[#b8aea1]/30 hover:bg-[#1d1a17]/85"
                          }`}
                        >
                          {comboSel["50ml"] > 0 && (
                            <span className="absolute top-2 right-2 sm:top-2.5 sm:right-2.5 w-4 h-4 bg-[#c4823a] text-[#1a1410] rounded-full flex items-center justify-center">
                              <Check className="w-2.5 h-2.5 stroke-[3px]" />
                            </span>
                          )}
                          <span className="text-[14px] sm:text-[15px] font-semibold tracking-wide">50ml</span>
                          <span className="text-[11.5px] sm:text-[12.5px] text-[#b8aea1]">
                            {formatPrice(prices["50ml"] ?? PRODUCT_PRICING["50ml"])}
                          </span>
                        </div>

                        {/* 100ml Box */}
                        <div
                          onClick={() => handleToggleSize(item.pre_cart_item_id, item.combo_name, "100ml")}
                          className={`relative border rounded-[16px] sm:rounded-[20px] p-3 sm:p-4 cursor-pointer flex flex-col items-center justify-center gap-0.5 sm:gap-1 transition-all duration-300 select-none ${
                            comboSel["100ml"] > 0
                              ? "bg-[#c4823a]/12 border-[#c4823a]/65 shadow-[0_4px_20px_rgba(196,130,58,0.08)]"
                              : "bg-[#1d1a17]/50 border-[#332d28] hover:border-[#b8aea1]/30 hover:bg-[#1d1a17]/85"
                          }`}
                        >
                          {comboSel["100ml"] > 0 && (
                            <span className="absolute top-2 right-2 sm:top-2.5 sm:right-2.5 w-4 h-4 bg-[#c4823a] text-[#1a1410] rounded-full flex items-center justify-center">
                              <Check className="w-2.5 h-2.5 stroke-[3px]" />
                            </span>
                          )}
                          <span className="text-[14px] sm:text-[15px] font-semibold tracking-wide">100ml</span>
                          <span className="text-[11.5px] sm:text-[12.5px] text-[#b8aea1]">
                            {formatPrice(prices["100ml"] ?? PRODUCT_PRICING["100ml"])}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Quantity selectors for active sizes */}
                    {(comboSel["50ml"] > 0 || comboSel["100ml"] > 0) && (
                      <div className="space-y-3 sm:space-y-4 pt-3 sm:pt-4 border-t border-[#332d28]/40">
                        <h4 className="text-[11.5px] sm:text-[12px] font-bold tracking-widest text-[#b8aea1] uppercase">
                          Quantity
                        </h4>
                        <div className="space-y-2.5 sm:space-y-3">
                          {/* 50ml selector */}
                          {comboSel["50ml"] > 0 && (
                            <div className="flex justify-between items-center bg-[#1d1a17]/40 border border-[#332d28]/30 rounded-xl sm:rounded-2xl px-3.5 sm:px-5 py-2.5 sm:py-3">
                              <span className="text-[12.5px] sm:text-[13.5px] font-medium text-[#f3efe8]">
                                50ml Variant <span className="text-[#b8aea1] text-xs">({formatPrice(prices["50ml"] ?? PRODUCT_PRICING["50ml"])})</span>
                              </span>
                              <div className="flex items-center gap-3 sm:gap-4">
                                <button
                                  onClick={() => handleQtyChange(item.pre_cart_item_id, item.combo_name, "50ml", -1)}
                                  className="w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#24201d] border border-[#332d28] hover:border-[#c4823a] hover:bg-[#c4823a]/10 flex items-center justify-center transition-all"
                                >
                                  <Minus className="w-3 h-3 sm:w-3.5 sm:h-3.5" />
                                </button>
                                <span className="text-[14px] sm:text-[15px] font-bold w-5 sm:w-6 text-center">
                                  {comboSel["50ml"]}
                                </span>
                                <button
                                  onClick={() => handleQtyChange(item.pre_cart_item_id, item.combo_name, "50ml", 1)}
                                  className="w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#24201d] border border-[#332d28] hover:border-[#c4823a] hover:bg-[#c4823a]/10 flex items-center justify-center transition-all"
                                >
                                  <Plus className="w-3 h-3 sm:w-3.5 sm:h-3.5" />
                                </button>
                              </div>
                            </div>
                          )}

                          {/* 100ml selector */}
                          {comboSel["100ml"] > 0 && (
                            <div className="flex justify-between items-center bg-[#1d1a17]/40 border border-[#332d28]/30 rounded-xl sm:rounded-2xl px-3.5 sm:px-5 py-2.5 sm:py-3">
                              <span className="text-[12.5px] sm:text-[13.5px] font-medium text-[#f3efe8]">
                                100ml Variant <span className="text-[#b8aea1] text-xs">({formatPrice(prices["100ml"] ?? PRODUCT_PRICING["100ml"])})</span>
                              </span>
                              <div className="flex items-center gap-3 sm:gap-4">
                                <button
                                  onClick={() => handleQtyChange(item.pre_cart_item_id, item.combo_name, "100ml", -1)}
                                  className="w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#24201d] border border-[#332d28] hover:border-[#c4823a] hover:bg-[#c4823a]/10 flex items-center justify-center transition-all"
                                >
                                  <Minus className="w-3 h-3 sm:w-3.5 sm:h-3.5" />
                                </button>
                                <span className="text-[14px] sm:text-[15px] font-bold w-5 sm:w-6 text-center">
                                  {comboSel["100ml"]}
                                </span>
                                <button
                                  onClick={() => handleQtyChange(item.pre_cart_item_id, item.combo_name, "100ml", 1)}
                                  className="w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-[#24201d] border border-[#332d28] hover:border-[#c4823a] hover:bg-[#c4823a]/10 flex items-center justify-center transition-all"
                                >
                                  <Plus className="w-3 h-3 sm:w-3.5 sm:h-3.5" />
                                </button>
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Preparation Accords */}
                    <div className="space-y-2 pt-3 border-t border-[#332d28]/40">
                      <h4 className="text-[11.5px] sm:text-[12px] font-bold tracking-widest text-[#b8aea1] uppercase flex items-center gap-1.5">
                        <Sparkles className="w-3.5 h-3.5 text-[#c4823a]" />
                        Preparation Accords
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {item.formula && item.formula.length > 0 ? (
                          item.formula.map((accord, aIdx) => (
                            <span
                              key={accord.accord_id || aIdx}
                              title={accord.volume_ml ? `${accord.volume_ml}ml` : undefined}
                              className="text-[10.5px] sm:text-[11px] font-semibold text-[#c4823a] bg-[#c4823a]/8 border border-[#c4823a]/20 rounded-full px-2.5 sm:px-3 py-0.5 sm:py-1 flex items-center gap-1"
                            >
                              <Sparkles className="w-3 h-3 text-[#c4823a]" />
                              {accord.accord_name}
                            </span>
                          ))
                        ) : (
                          <span className="text-[11px] text-[#b8aea1]/70 italic">
                            Custom accords crafted to order
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                );
              } else {
                // ── COLLAPSED CARD STATE (Deselected / Alternative options) ──
                return (
                  <div
                    key={item.pre_cart_item_id}
                    className="card p-4 sm:p-5 md:p-6 flex gap-3 sm:gap-4 md:gap-5 items-center hover:border-[#c4823a]/30 transition-all duration-300 relative group overflow-hidden"
                  >
                    {/* Dark gradient slide on hover */}
                    <div className="absolute inset-0 bg-gradient-to-r from-transparent via-[#c4823a]/1 to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-1000" />

                    {/* Bottle thumbnail */}
                    <div className="w-[50px] h-[65px] sm:w-[55px] sm:h-[70px] md:w-[65px] md:h-[80px] flex-shrink-0 bg-[#1d1a17] rounded-xl border border-[#332d28]/40 flex items-center justify-center p-1.5 shadow-md">
                      <img
                        src={bottleImage}
                        alt={item.combo_name}
                        onError={(e) => {
                          (e.target as HTMLImageElement).src = "/assets/pricing-bottle.png";
                        }}
                        className="max-h-[90%] object-contain drop-shadow-[0_8px_10px_rgba(0,0,0,0.55)] opacity-85 group-hover:scale-105 transition-transform duration-300"
                      />
                    </div>

                    {/* Details content */}
                    <div className="flex-1 min-w-0 space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-[9px] text-[#b8aea1] bg-[#1d1a17] border border-[#332d28] rounded px-1.5 py-0.5 tracking-wider uppercase font-bold">
                          {tagLabel}
                        </span>
                        <span className="text-[10px] font-medium text-[#c4823a] tracking-wide">
                          {matchPercent}
                        </span>
                      </div>
                      <h4 className="heading-serif text-[14px] sm:text-[15px] md:text-[17px] font-semibold text-[#f3efe8] truncate">
                        {item.combo_name}
                      </h4>
                      <p className="text-[11.5px] sm:text-[12px] text-[#b8aea1] truncate max-w-md">
                        {item.description}
                      </p>
                    </div>

                    {/* Sleek Add Button */}
                    <div className="flex flex-col items-center gap-1 sm:gap-1.5 pl-1 sm:pl-2 flex-shrink-0">
                      <button
                        onClick={() => handleAddCard(item.pre_cart_item_id, item.combo_name)}
                        className="w-9 h-9 sm:w-10 sm:h-10 md:w-11 md:h-11 rounded-full border border-[#c4823a]/30 bg-[#1d1a17] text-[#c4823a] flex items-center justify-center hover:bg-[#c4823a] hover:text-[#1a1410] hover:scale-105 hover:border-transparent transition-all duration-300 outline-none shadow-md"
                        title="Add to order"
                      >
                        <Plus className="w-4 h-4 sm:w-5 sm:h-5" />
                      </button>
                      <span className="text-[9.5px] sm:text-[10px] text-[#b8aea1] font-medium tracking-wide">
                        Add
                      </span>
                    </div>
                  </div>
                );
              }
            })}
          </div>

          {/* Right Column: Order Trust Badges & Policies & Coupons */}
          <div className="lg:col-span-4 space-y-5">
            <div className="card p-5 sm:p-6 bg-[#1d1a17]/50 border-[#332d28]/60 space-y-5">
              <h3 className="heading-serif text-base sm:text-lg font-bold border-b border-[#332d28]/50 pb-3">
                Crafting Philosophy
              </h3>
              <p className="text-[12.5px] sm:text-[13px] text-[#b8aea1] leading-relaxed">
                Every bottle is freshly mixed to order. We compute your scent profile based on your sensory selections and local climate zones to compose a truly customized botanical experience.
              </p>
              <div className="space-y-3.5 pt-1">
                <div className="flex gap-3 items-start">
                  <div className="p-2 bg-[#c4823a]/10 rounded-xl text-[#c4823a] border border-[#c4823a]/15 flex-shrink-0">
                    <Sparkles className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-[12.5px] font-bold text-[#f3efe8]">Custom Compounded</h4>
                    <p className="text-[10.5px] text-[#b8aea1] mt-0.5">Freshly hand-mixed upon order approval.</p>
                  </div>
                </div>
                <div className="flex gap-3 items-start">
                  <div className="p-2 bg-[#c4823a]/10 rounded-xl text-[#c4823a] border border-[#c4823a]/15 flex-shrink-0">
                    <ShieldCheck className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-[12.5px] font-bold text-[#f3efe8]">Aroma Integrity</h4>
                    <p className="text-[10.5px] text-[#b8aea1] mt-0.5">Using high-potency premium base components.</p>
                  </div>
                </div>
              </div>
            </div>

            {/* ── Coupons & Special Offers Card (Right below Crafting Philosophy) ── */}
            <div className="card p-4 sm:p-5 bg-[#1d1a17]/40 border border-[#332d28]/60 rounded-2xl space-y-3.5">
              <div className="flex items-center justify-between pb-2.5 border-b border-[#332d28]/45">
                <div className="flex items-center gap-2">
                  <Tag className="w-4 h-4 text-[#c4823a]" />
                  <h3 className="heading-serif text-[14px] sm:text-[15px] font-bold">Apply Coupon</h3>
                </div>
                {appliedCouponCode && (
                  <span className="text-[10.5px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-full font-bold">
                    Active
                  </span>
                )}
              </div>

              {/* Special Coupon Code Input */}
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Enter coupon code"
                  value={couponInput}
                  onChange={(e) => setCouponInput(e.target.value.toUpperCase())}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      handleApplyCoupon(couponInput);
                    }
                  }}
                  className="w-full h-9 px-3 text-xs font-mono uppercase bg-[#151311] border border-[#332d28] rounded-xl text-[#f3efe8] placeholder:text-[#6b6057] placeholder:normal-case focus:outline-none focus:border-[#c4823a] transition-all"
                />
                <button
                  onClick={() => handleApplyCoupon(couponInput)}
                  disabled={!couponInput.trim() || applyingCoupon}
                  className="btn-gold h-9 px-3.5 rounded-xl text-xs font-bold tracking-wide transition-all disabled:opacity-40 cursor-pointer flex-shrink-0"
                >
                  {applyingCoupon ? "..." : "Apply"}
                </button>
              </div>

              {/* Condition Warning (Subtle) or Validation Error */}
              {couponNotice && (
                <div
                  className={`p-2.5 rounded-xl text-[11px] flex items-center justify-between border ${
                    couponNotice.tone === "warning"
                      ? "bg-[#c4823a]/8 border-[#c4823a]/25 text-[#d7b68a] font-medium"
                      : "bg-rose-950/30 border-rose-800/40 text-rose-300 font-semibold"
                  }`}
                >
                  <span className="leading-snug">{couponNotice.text}</span>
                  <button
                    onClick={() => setCouponNotice(null)}
                    className={`text-[11px] font-semibold underline cursor-pointer ml-2 flex-shrink-0 ${
                      couponNotice.tone === "warning"
                        ? "text-[#c4823a] hover:text-[#e0a35a]"
                        : "text-rose-400 hover:text-rose-300"
                    }`}
                  >
                    Dismiss
                  </button>
                </div>
              )}

              {/* Applied Coupon Pill Card */}
              {appliedCouponCode && (
                <div className="flex items-center justify-between p-2.5 bg-[#c4823a]/10 border border-[#c4823a]/30 rounded-xl text-xs">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="font-mono font-bold text-[#f3efe8] bg-[#1d1a17] px-2 py-0.5 rounded border border-[#332d28] text-xs uppercase truncate">
                      {appliedCouponCode}
                    </span>
                    <span className="text-[#b8aea1] text-[11px]">applied</span>
                    {couponDiscount > 0 && (
                      <span className="text-emerald-400 font-bold text-[11px]">(-₹{couponDiscount})</span>
                    )}
                  </div>
                  <button
                    onClick={handleRemoveCoupon}
                    className="text-[#b8aea1] hover:text-[#f3efe8] p-1 cursor-pointer flex-shrink-0"
                    title="Remove Coupon"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}

              {/* Active Generic Coupons Section */}
              {availableCoupons.length > 0 && (
                <div className="pt-1.5 space-y-2">
                  <span className="text-[10.5px] font-bold tracking-wider text-[#b8aea1] uppercase block">
                    Available Offers
                  </span>
                  <div className="space-y-2">
                    {availableCoupons.map((c) => {
                      const isCurrent = appliedCouponCode === c.code;
                      return (
                        <div
                          key={c.code}
                          className={`p-2.5 rounded-xl border transition-all flex items-center justify-between gap-2.5 ${
                            isCurrent
                              ? "bg-[#c4823a]/10 border-[#c4823a]"
                              : c.is_eligible
                              ? "bg-[#151311]/80 border-[#332d28] hover:border-[#c4823a]/40"
                              : "bg-[#151311]/40 border-[#332d28]/40 opacity-65"
                          }`}
                        >
                          <div className="space-y-0.5 min-w-0">
                            <div className="flex items-center gap-1.5">
                              <span className="font-mono font-bold text-xs text-[#f3efe8]">{c.code}</span>
                              <span className="text-[9.5px] text-[#c4823a] font-semibold">
                                {c.discount_type === "percentage"
                                  ? `${c.discount_value}% OFF`
                                  : c.discount_type === "flat"
                                  ? `₹${c.discount_value} OFF`
                                  : "BOGO OFFER"}
                              </span>
                            </div>
                            <p className="text-[10px] text-[#b8aea1] leading-tight line-clamp-2">
                              {c.description || "Promotional offer"}
                            </p>
                            {!c.is_eligible && c.condition_message && (
                              <p className="text-[10px] text-[#c4823a]/80 leading-tight">
                                {c.condition_message}
                              </p>
                            )}
                          </div>

                          {isCurrent ? (
                            <button
                              onClick={handleRemoveCoupon}
                              className="px-2 py-0.5 text-[10px] font-bold text-rose-400 border border-rose-500/30 rounded-md hover:bg-rose-500/10 cursor-pointer flex-shrink-0"
                            >
                              Remove
                            </button>
                          ) : (
                            <button
                              onClick={() => handleApplyCoupon(c.code)}
                              disabled={!c.is_eligible || applyingCoupon}
                              className="px-2.5 py-0.5 text-[10.5px] font-bold text-[#c4823a] border border-[#c4823a]/40 hover:bg-[#c4823a]/15 rounded-md transition-all cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed flex-shrink-0"
                            >
                              {c.is_eligible ? "Apply" : "Locked"}
                            </button>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* ── Bottom Trust Badges ── */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 sm:gap-4 pt-8 sm:pt-10 border-t border-[#332d28]/35">
          {/* Badge 1 */}
          <div className="card p-3.5 sm:p-5 bg-[#1d1a17]/30 border-[#332d28]/40 text-center space-y-1.5 sm:space-y-2 hover:border-[#c4823a]/15 transition-all">
            <div className="mx-auto w-8 h-8 sm:w-9 sm:h-9 bg-[#c4823a]/10 border border-[#c4823a]/15 rounded-full flex items-center justify-center text-[#c4823a]">
              <Sparkles className="w-4 h-4 sm:w-4.5 sm:h-4.5" />
            </div>
            <div className="space-y-0.5">
              <h4 className="text-[12.5px] sm:text-[13.5px] font-bold tracking-tight">Crafted Fresh</h4>
              <p className="text-[10px] sm:text-[11px] text-[#b8aea1]">After confirmation</p>
            </div>
          </div>

          {/* Badge 2 */}
          <div className="card p-3.5 sm:p-5 bg-[#1d1a17]/30 border-[#332d28]/40 text-center space-y-1.5 sm:space-y-2 hover:border-[#c4823a]/15 transition-all">
            <div className="mx-auto w-8 h-8 sm:w-9 sm:h-9 bg-[#c4823a]/10 border border-[#c4823a]/15 rounded-full flex items-center justify-center text-[#c4823a]">
              <Award className="w-4 h-4 sm:w-4.5 sm:h-4.5" />
            </div>
            <div className="space-y-0.5">
              <h4 className="text-[12.5px] sm:text-[13.5px] font-bold tracking-tight">Pure Extracts</h4>
              <p className="text-[10px] sm:text-[11px] text-[#b8aea1]">Top tier accords</p>
            </div>
          </div>

          {/* Badge 3 */}
          <div className="card p-3.5 sm:p-5 bg-[#1d1a17]/30 border-[#332d28]/40 text-center space-y-1.5 sm:space-y-2 hover:border-[#c4823a]/15 transition-all">
            <div className="mx-auto w-8 h-8 sm:w-9 sm:h-9 bg-[#c4823a]/10 border border-[#c4823a]/15 rounded-full flex items-center justify-center text-[#c4823a]">
              <ShieldCheck className="w-4 h-4 sm:w-4.5 sm:h-4.5" />
            </div>
            <div className="space-y-0.5">
              <h4 className="text-[12.5px] sm:text-[13.5px] font-bold tracking-tight">Secure Pay</h4>
              <p className="text-[10px] sm:text-[11px] text-[#b8aea1]">Encrypted gateway</p>
            </div>
          </div>

          {/* Badge 4 */}
          <div className="card p-3.5 sm:p-5 bg-[#1d1a17]/30 border-[#332d28]/40 text-center space-y-1.5 sm:space-y-2 hover:border-[#c4823a]/15 transition-all">
            <div className="mx-auto w-8 h-8 sm:w-9 sm:h-9 bg-[#c4823a]/10 border border-[#c4823a]/15 rounded-full flex items-center justify-center text-[#c4823a]">
              <Clock className="w-4 h-4 sm:w-4.5 sm:h-4.5" />
            </div>
            <div className="space-y-0.5">
              <h4 className="text-[12.5px] sm:text-[13.5px] font-bold tracking-tight">Express Dispatch</h4>
              <p className="text-[10px] sm:text-[11px] text-[#b8aea1]">To your doorstep</p>
            </div>
          </div>
        </div>
      </div>

      {/* ── Sticky Bottom Checkout Summary Bar ── */}
      {totalItems > 0 && (
        <div className="fixed bottom-0 left-0 right-0 z-40 bg-[#151311]/95 backdrop-blur-lg border-t border-[#332d28]/60 py-3.5 sm:py-5 px-4 sm:px-6 shadow-[0_-12px_40px_rgba(0,0,0,0.5)]">
          <div className="max-w-[1100px] mx-auto flex items-center justify-between gap-3 sm:gap-6">
            {/* Summary info */}
            <div className="flex items-center gap-3 sm:gap-4 min-w-0">
              <div className="w-10 h-10 sm:w-12 sm:h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl flex items-center justify-center relative shadow-inner flex-shrink-0">
                <ShoppingBag className="w-4 h-4 sm:w-5 sm:h-5 text-[#c4823a]" />
                <span className="absolute -top-1 -right-1 bg-[#c4823a] text-[#1a1410] text-[9px] sm:text-[9.5px] font-extrabold w-4 h-4 sm:w-4.5 sm:h-4.5 rounded-full flex items-center justify-center">
                  {totalItems}
                </span>
              </div>
              <div className="space-y-0.5 min-w-0">
                <span className="text-[10px] sm:text-[11px] text-[#b8aea1] uppercase font-bold tracking-wider truncate block">
                  {totalItems} Item{totalItems !== 1 ? "s" : ""} Selected
                </span>
                <div className="flex items-baseline gap-2">
                  <p className="text-[17px] sm:text-[20px] font-extrabold text-[#f3efe8] leading-none">
                    ₹{Math.max(0, subtotal - couponDiscount).toLocaleString()}
                  </p>
                  {couponDiscount > 0 && (
                    <span className="text-xs text-[#b8aea1] line-through">
                      ₹{subtotal.toLocaleString()}
                    </span>
                  )}
                  {couponDiscount > 0 && (
                    <span className="text-[10px] text-emerald-400 font-bold bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/20">
                      Save ₹{couponDiscount.toLocaleString()}
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Action button */}
            <button
              onClick={handleContinue}
              disabled={saving}
              className="btn-gold relative h-[46px] sm:h-[52px] px-4 sm:px-8 rounded-xl sm:rounded-2xl text-[13px] sm:text-[14.5px] font-semibold tracking-wide active:scale-[0.98] transition-all disabled:opacity-50 disabled:active:scale-100 flex items-center justify-center gap-1.5 sm:gap-2 group flex-shrink-0"
            >
              <span>{saving ? "Saving..." : "Continue to Shipping"}</span>
              <ArrowRight className="w-3.5 h-3.5 sm:w-4 sm:h-4 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>
        </div>
      )}
    </main>
  );
}
