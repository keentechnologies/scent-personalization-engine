"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  fetchAddresses,
  addAddress,
  updateAddress,
  deleteAddress,
  AddressItem,
  AddressPayload,
} from "@/services/api/address";
import { getCurrentSession } from "@/services/api/session";
import { lookupPincode } from "@/services/api/pincode";
import { getMe } from "@/services/api/auth";

export default function ShippingPage() {
  const router = useRouter();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [addresses, setAddresses] = useState<AddressItem[]>([]);
  const [selectedAddressId, setSelectedAddressId] = useState<string | null>(null);

  // Form states
  const [showForm, setShowForm] = useState(false);
  const [editingAddress, setEditingAddress] = useState<AddressItem | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const [consigneeName, setConsigneeName] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [addressType, setAddressType] = useState("home");
  const [addressLine1, setAddressLine1] = useState("");
  const [addressLine2, setAddressLine2] = useState("");
  const [city, setCity] = useState("");
  const [state, setState] = useState("");
  const [pincode, setPincode] = useState("");
  const [sessionPincode, setSessionPincode] = useState<string | null>(null);
  const [userPhoneNumber, setUserPhoneNumber] = useState<string>("");

  const loadData = () => {
    setLoading(true);
    fetchAddresses()
      .then((data) => {
        setAddresses(data);
        // By default select the default address
        const def = data.find((a) => a.is_default);
        if (def) {
          setSelectedAddressId(def.id);
        } else if (data.length > 0) {
          setSelectedAddressId(data[0].id);
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
    getCurrentSession()
      .then((session) => {
        if (session && session.pincode) {
          setSessionPincode(session.pincode);
        }
      })
      .catch((e) => console.log("Failed to load active session pincode:", e));

    getMe()
      .then((user) => {
        if (user && user.phone_number) {
          const cleaned = user.phone_number.replace(/\D/g, "");
          const tenDigits = cleaned.length > 10 ? cleaned.slice(-10) : cleaned;
          setUserPhoneNumber(tenDigits);
        }
      })
      .catch((e) => console.log("Failed to fetch user info:", e));
  }, []);

  const openAddForm = async () => {
    setEditingAddress(null);
    setConsigneeName("");
    setPhoneNumber(userPhoneNumber);
    setAddressType("home");
    setAddressLine1("");
    setAddressLine2("");
    setFormError(null);
    setShowForm(true);

    if (sessionPincode) {
      setPincode(sessionPincode);
      try {
        const res = await lookupPincode(sessionPincode);
        if (res && res.city && res.state) {
          setCity(res.city);
          setState(res.state);
        } else {
          setCity("");
          setState("");
        }
      } catch (e) {
        console.error("Failed to lookup session pincode:", e);
        setCity("");
        setState("");
      }
    } else {
      setPincode("");
      setCity("");
      setState("");
    }
  };

  const handlePincodeChange = async (value: string) => {
    setPincode(value);
    if (value.length === 6 && /^\d{6}$/.test(value)) {
      try {
        const res = await lookupPincode(value);
        if (res && res.city && res.state) {
          setCity(res.city);
          setState(res.state);
        }
      } catch (err) {
        console.log("Pincode not found in mapping table:", err);
        setCity("");
        setState("");
      }
    }
  };

  const openEditForm = (addr: AddressItem) => {
    setEditingAddress(addr);
    setConsigneeName(addr.consignee_name);
    setPhoneNumber(addr.phone_number);
    setAddressType(addr.address_type);
    setAddressLine1(addr.address_line_1);
    setAddressLine2(addr.address_line_2 || "");
    setCity(addr.city);
    setState(addr.state);
    setPincode(addr.pincode);
    setFormError(null);
    setShowForm(true);
  };

  // Enforces frontend character limits and phone/pincode constraints
  const validateForm = (): boolean => {
    if (consigneeName.trim().length < 3) {
      setFormError("Full name must be at least 3 characters.");
      return false;
    }
    if (!/^[6-9]\d{9}$/.test(phoneNumber)) {
      setFormError("Please enter a valid 10-digit mobile number.");
      return false;
    }
    if (addressLine1.trim().length < 3) {
      setFormError("Address Line 1 must be at least 3 characters.");
      return false;
    }
    if (city.trim().length < 3) {
      setFormError("City must be at least 3 characters.");
      return false;
    }
    if (state.trim().length < 3) {
      setFormError("State must be at least 3 characters.");
      return false;
    }
    if (!/^\d{6}$/.test(pincode)) {
      setFormError("Pincode must be exactly 6 digits.");
      return false;
    }
    return true;
  };

  const handleFormSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) return;

    const payload: AddressPayload = {
      consignee_name: consigneeName.trim(),
      phone_number: phoneNumber,
      address_type: addressType,
      address_line_1: addressLine1.trim(),
      address_line_2: addressLine2.trim() ? addressLine2.trim() : undefined,
      city: city.trim(),
      state: state.trim(),
      pincode: pincode,
    };

    try {
      if (editingAddress) {
        await updateAddress(editingAddress.id, payload);
      } else {
        await addAddress(payload);
      }
      setShowForm(false);
      loadData();
    } catch (e: any) {
      setFormError(e.message);
    }
  };

  const handleDelete = async (addressId: string, event: React.MouseEvent) => {
    event.stopPropagation();
    if (!confirm("Are you sure you want to delete this address?")) return;
    try {
      await deleteAddress(addressId);
      loadData();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleProceedToPayment = () => {
    if (!selectedAddressId) return;
    router.push(`/checkout?address_id=${selectedAddressId}`);
  };

  if (loading) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#151311", color: "#6b6057" }}>
        Loading addresses...
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-[#151311] pb-32">
      {/* Header */}
      <div className="border-b border-[#1d1a17] px-4 sm:px-8 py-5 sm:py-7 bg-[#151311]/95 sticky top-0 z-10 backdrop-blur-md">
        <h1 className="heading-serif text-2xl sm:text-3xl mb-1 text-[#f3efe8]">
          Shipping Address
        </h1>
        <p className="text-[#6b6057] text-[13px]">
          Choose your delivery destination
        </p>
      </div>

      <div className="max-w-[600px] mx-auto px-4 sm:px-6 py-6 sm:py-8">
        {error && <p className="text-[#b94a48] text-sm mb-4">{error}</p>}

        {/* Addresses list */}
        {!showForm && (
          <div className="flex flex-col gap-4">
            {addresses.map((addr) => (
              <div
                key={addr.id}
                onClick={() => setSelectedAddressId(addr.id)}
                className={`p-4 sm:p-5 rounded-2xl cursor-pointer relative transition-all duration-200 ${
                  selectedAddressId === addr.id
                    ? "bg-[#1d1a17] border-[1.5px] border-[#c4823a] shadow-md"
                    : "bg-[#1d1a17] border border-[#332d28] hover:border-[#b8aea1]/30"
                }`}
              >
                {/* Default indicator */}
                {addr.is_default && (
                  <span className="absolute top-4 right-4 text-[9px] bg-[#c4823a]/12 text-[#c4823a] border border-[#c4823a]/25 rounded px-2 py-0.5 font-bold">
                    DEFAULT
                  </span>
                )}

                <h3 className="heading-serif text-base sm:text-lg text-[#f3efe8] mb-1">
                  {addr.consignee_name}
                </h3>
                <span className="text-[10px] text-[#6b6057] bg-white/[0.04] rounded px-1.5 py-0.5 uppercase font-semibold">
                  {addr.address_type}
                </span>

                <p className="text-[#b8aea1] text-[13px] sm:text-[14px] mt-3 leading-relaxed break-words">
                  {addr.address_line_1}
                  {addr.address_line_2 && `, ${addr.address_line_2}`}
                  <br />
                  {addr.city}, {addr.state} - {addr.pincode}
                </p>

                <p className="text-[#6b6057] text-[12.5px] mt-2.5">
                  Phone: {addr.phone_number}
                </p>

                {/* Edit / Delete footer */}
                <div className="flex gap-4 mt-4 pt-3 border-t border-[#332d28]">
                  <button
                    onClick={(e) => { e.stopPropagation(); openEditForm(addr); }}
                    className="bg-transparent border-none text-[#c4823a] cursor-pointer text-[13px] hover:underline"
                  >
                    Edit
                  </button>
                  <button
                    onClick={(e) => handleDelete(addr.id, e)}
                    className="bg-transparent border-none text-[#b94a48] cursor-pointer text-[13px] hover:underline"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}

            <button className="btn-outline h-12 sm:h-14 rounded-2xl text-sm font-semibold" onClick={openAddForm}>
              + Add New Address
            </button>
          </div>
        )}

        {/* Address edit/add form */}
        {showForm && (
          <form onSubmit={handleFormSubmit} className="flex flex-col gap-4">
            <h2 className="heading-serif text-xl sm:text-2xl text-[#f3efe8]">
              {editingAddress ? "Edit Shipping Address" : "New Shipping Address"}
            </h2>

            {formError && <p className="text-[#b94a48] text-[13px]">{formError}</p>}

            <div>
              <label className="block text-xs text-[#6b6057] mb-1.5">Full Name</label>
              <input
                type="text"
                required
                placeholder="Enter full name"
                value={consigneeName}
                onChange={(e) => setConsigneeName(e.target.value)}
                className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-[#6b6057] mb-1.5">Phone Number</label>
              <input
                type="text"
                required
                maxLength={10}
                placeholder="10-digit number"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value.replace(/\D/g, ""))}
                className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-[#6b6057] mb-1.5">Address Type</label>
              <select
                value={addressType}
                onChange={(e) => setAddressType(e.target.value)}
                className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
              >
                <option value="home">Home</option>
                <option value="work">Work</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-[#6b6057] mb-1.5">Address Line 1</label>
              <input
                type="text"
                required
                placeholder="House / Flat no, Building name"
                value={addressLine1}
                onChange={(e) => setAddressLine1(e.target.value)}
                className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-[#6b6057] mb-1.5">Address Line 2</label>
              <input
                type="text"
                placeholder="Area, Street, Sector"
                value={addressLine2}
                onChange={(e) => setAddressLine2(e.target.value)}
                className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs text-[#6b6057] mb-1.5">City</label>
                <input
                  type="text"
                  required
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
                />
              </div>
              <div>
                <label className="block text-xs text-[#6b6057] mb-1.5">State</label>
                <input
                  type="text"
                  required
                  value={state}
                  onChange={(e) => setState(e.target.value)}
                  className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
                />
              </div>
              <div>
                <label className="block text-xs text-[#6b6057] mb-1.5">Pincode</label>
                <input
                  type="text"
                  required
                  maxLength={6}
                  placeholder="6 digits"
                  value={pincode}
                  onChange={(e) => handlePincodeChange(e.target.value)}
                  className="w-full h-12 bg-[#1d1a17] border border-[#332d28] rounded-xl px-4 text-[#f3efe8] text-sm focus:border-[#c4823a] outline-none"
                />
              </div>
            </div>

            <div className="flex gap-3 mt-3">
              <button type="submit" className="btn-gold flex-1 h-12 rounded-xl text-sm font-bold">
                {editingAddress ? "Save Changes" : "Save Address"}
              </button>
              <button type="button" className="btn-outline h-12 px-6 rounded-xl text-sm" onClick={() => setShowForm(false)}>
                Cancel
              </button>
            </div>
          </form>
        )}
      </div>

      {/* Sticky Bottom Actions */}
      {!showForm && addresses.length > 0 && (
        <div className="fixed bottom-0 left-0 right-0 p-4 sm:py-5 sm:px-6 bg-[#151311]/95 border-t border-[#332d28] backdrop-blur-md z-10">
          <div className="max-w-[600px] mx-auto flex justify-between items-center gap-3">
            <button className="btn-outline h-12 px-4 sm:px-6 rounded-xl text-xs sm:text-sm font-medium" onClick={() => router.push("/cart")}>
              ← Cart
            </button>
            <button className="btn-gold h-12 px-5 sm:px-7 rounded-xl text-xs sm:text-sm font-bold" onClick={handleProceedToPayment} disabled={!selectedAddressId}>
              Proceed to Payment →
            </button>
          </div>
        </div>
      )}
    </main>
  );
}
