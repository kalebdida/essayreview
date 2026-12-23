import type { Metadata, Viewport } from "next";
import { AuthProvider } from "@/components/auth";
import { Calm } from "@/components/motion";
import { Backdrop, Frame } from "@/components/shell";
import { MOTION } from "@/lib/calm";
import { KEEP_OFFER } from "@/lib/offer";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "MARGIN AI — Write with intention. Revise with purpose.", template: "%s · MARGIN AI" },
  description: "An independent essay review and writing-improvement platform for college applicants, powered by open-weight AI.",
  icons: { icon: "/icon-192.png", apple: "/icon-192.png" },
  appleWebApp: { capable: true, title: "MARGIN", statusBarStyle: "black-translucent" },
};
export const viewport: Viewport = { themeColor: "#0e1433", width: "device-width", initialScale: 1 };

// The styles and the code need a browser from about 2022 on; an older one would show an empty page without a word. The first script is written so
// that only a new enough browser can read it, the second so that every browser can. public/too-old.html asks the same before it leads back.
const READS = "class A{static{self.reads??=1}}";
const TOO_OLD = 'if(!self.reads||!self.CSSLayerBlockRule)location.replace("/too-old.html")';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: READS }} /><script dangerouslySetInnerHTML={{ __html: TOO_OLD }} /><script dangerouslySetInnerHTML={{ __html: `${MOTION};${KEEP_OFFER}` }} /></head>
      <body tabIndex={-1}><Calm><AuthProvider><Backdrop /><Frame />{children}</AuthProvider></Calm></body>
    </html>
  );
}
