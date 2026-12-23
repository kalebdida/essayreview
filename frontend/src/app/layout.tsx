import type { Metadata, Viewport } from "next";
import { AuthProvider } from "@/components/auth";
import { Calm } from "@/components/motion";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "MARGIN AI — Write with intention. Revise with purpose.", template: "%s · MARGIN AI" },
  description: "An independent essay review and writing-improvement platform for college applicants, powered by open-weight AI.",
  icons: { icon: "/icon-192.png", apple: "/icon-192.png" },
  appleWebApp: { capable: true, title: "MARGIN", statusBarStyle: "black-translucent" },
};
export const viewport: Viewport = { themeColor: "#0e1433", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body><Calm><AuthProvider>{children}</AuthProvider></Calm></body>
    </html>
  );
}
