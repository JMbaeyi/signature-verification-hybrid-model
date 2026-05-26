import type { Metadata } from "next";
import "./globals.css";
import LayoutContent from "./LayoutContent";

export const metadata: Metadata = {
  title: "SigVerify — Precision Signature Authentication",
  description: "Hybrid deep learning signature verification platform with CNN-RNN architecture, Grad-CAM explainability, and real-time pair verification.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <body className="h-full m-0 p-0">
        <LayoutContent>{children}</LayoutContent>
      </body>
    </html>
  );
}
