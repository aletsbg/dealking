
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DealKing | Deal Intelligence",
  description:
    "DealKing - marketplace intelligence and deal analysis platform.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="bg">
      <body>{children}</body>
    </html>
  );
}
