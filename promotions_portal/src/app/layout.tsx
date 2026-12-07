import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Crafted Sprays — Promotions & Influencer Portal",
  description: "Discounts, Promotions, and Partner Commission Management",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}
