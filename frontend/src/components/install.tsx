"use client";
/** MARGIN on the Home Screen. Chrome on Android offers it by itself (the offer is kept until someone wants it, see lib/offer.ts); on an iPhone it takes two taps that MARGIN can only explain. */
import { AnimatePresence, motion } from "framer-motion";
import { Share, SquarePlus } from "lucide-react";
import * as React from "react";
import { useMotionChoice } from "@/lib/calm";
import { Button } from "./ui";

const LATER = "margin-install-later", STILL = "margin-still-told";

/** What the desk says once: how MARGIN gets onto the phone, and why nothing moves on a device that asks for that. */
export function Welcoming() { return <><Install /><Still /></>; }

function Still() {
  const { choice, asked, choose } = useMotionChoice(), [told, setTold] = React.useState(true);
  React.useEffect(() => { try { setTold(!!localStorage.getItem(STILL)); } catch {} }, []);
  const done = () => { try { localStorage.setItem(STILL, "1"); } catch {} setTold(true); };
  if (told || !asked || choice !== "auto") return null;
  return (
    <section className="rounded-2xl bg-paper-2/60 p-5">
      <h2 className="font-display text-xl font-bold">MARGIN is keeping still</h2>
      <p className="mt-1.5 leading-relaxed text-ink-2">This device asks apps for less movement, so pages don’t slide and nothing is drawn. You can turn that on for MARGIN alone.</p>
      <div className="mt-4 flex gap-2"><Button onClick={() => { choose("full"); done(); }}>Turn animations on</Button><Button variant="ghost" onClick={done}>Keep it still</Button></div>
    </section>);
}

function Install() {
  const [way, setWay] = React.useState<"" | "android" | "iphone">("");
  React.useEffect(() => {
    const look = () => {
      let later = false; try { later = !!localStorage.getItem(LATER); } catch {}
      const app = window.matchMedia("(display-mode: standalone)").matches || (navigator as any).standalone, small = window.matchMedia("(pointer: coarse)").matches;
      setWay(app || later || !small ? "" : (window as any).installOffer ? "android" : /iPhone|iPad/.test(navigator.userAgent) && /Safari/.test(navigator.userAgent) ? "iphone" : "");
    };
    look(); window.addEventListener("install-offer", look); window.addEventListener("appinstalled", look);
    return () => { window.removeEventListener("install-offer", look); window.removeEventListener("appinstalled", look); };
  }, []);
  const later = () => { try { localStorage.setItem(LATER, "1"); } catch {} setWay(""); };
  const install = async () => { const offer = (window as any).installOffer; (window as any).installOffer = null; await offer?.prompt(); setWay(""); };
  return (
    <AnimatePresence>{way && (
      <motion.section key="install" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }} className="overflow-hidden">
        <div className="rounded-2xl bg-paper-2/60 p-5">
          <h2 className="font-display text-xl font-bold">{way === "android" ? "Put MARGIN on your phone" : "Put MARGIN on your Home Screen"}</h2>
          <p className="mt-1.5 leading-relaxed text-ink-2">{way === "android" ? "It gets its own icon and opens like an app, without the browser around it." : <>In Safari, tap <Share size={17} className="mx-0.5 inline -translate-y-0.5 text-sky" aria-label="Share" />, then <span className="whitespace-nowrap font-semibold text-ink">Add to Home Screen <SquarePlus size={17} className="inline -translate-y-0.5" aria-hidden /></span>.</>}</p>
          <div className="mt-4 flex gap-2">{way === "android" && <Button onClick={install}>Install it</Button>}<Button variant="ghost" onClick={later}>{way === "android" ? "Not now" : "Got it"}</Button></div>
        </div>
      </motion.section>)}</AnimatePresence>);
}
