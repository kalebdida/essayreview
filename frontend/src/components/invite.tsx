"use client";
/** How the owner gets testers in: one link, and nothing to explain. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, Copy, Share2 } from "lucide-react";
import * as React from "react";
import Link from "@/components/link";
import { cn } from "@/lib/api";
import { useAuth, useFetch } from "./auth";
import { notice } from "./notice";
import { Button } from "./ui";

export type Person = { id: number; name: string; email: string; role: string; created_at: string; essays: number; usage: { used: number } };
/** Everyone who has an account besides the owner who is looking. Undefined while the server is asked. */
export function usePeople() {
  const { user } = useAuth(), { data } = useFetch<Person[]>(user?.role === "admin" ? "/admin/users" : null);
  return data?.filter((p) => p.id !== user?.id).reverse();
}

const TEXT = "Would you test MARGIN for me? It marks up college essays like an editor would. Open this link, create an account and paste an essay:";

export function ShareLink({ className }: { className?: string }) {
  const [url, setUrl] = React.useState(""), [can, setCan] = React.useState(false), [done, setDone] = React.useState(false);
  React.useEffect(() => { setUrl(`${window.location.origin}/join`); setCan(!!navigator.share && window.matchMedia("(pointer: coarse)").matches); }, []);
  const copy = async () => {
    try { await navigator.clipboard.writeText(url); setDone(true); setTimeout(() => setDone(false), 2200); } catch { notice("action", { text: "Copying isn’t allowed here. Hold the link to copy it." }); }
  };
  const share = async () => { try { await navigator.share({ title: "MARGIN", text: TEXT, url }); } catch (e: any) { if (e.name !== "AbortError") copy(); } };
  return (
    <div className={className}>
      <p className="copyable overflow-x-auto whitespace-nowrap rounded-xl bg-paper px-4 py-3.5 font-semibold text-hi [scrollbar-width:none]">{url.replace(/^https?:\/\//, "") || " "}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {can && <Button size="lg" onClick={share} className="flex-1"><Share2 size={22} /> Send the link</Button>}
        <Button size="lg" variant={can ? "ghost" : "primary"} onClick={copy} className={cn("min-w-[9.5rem]", can && "bg-paper-2/70 !text-ink")}>
          <AnimatePresence mode="popLayout" initial={false}><motion.span key={String(done)} initial={{ y: 14, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: -14, opacity: 0 }} transition={{ duration: 0.18 }} className="flex items-center gap-2">{done ? <><Check size={22} /> Copied</> : <><Copy size={22} /> Copy the link</>}</motion.span></AnimatePresence></Button>
      </div>
    </div>);
}

/** On the owner's desk until people have come. After that it is one line. */
export function InviteCard() {
  const people = usePeople();
  if (!people) return null;
  if (people.length > 1) return (
    <Link href="/invite" className="lift focus-ring group flex items-center justify-between gap-4 rounded-2xl bg-paper-2/50 px-6 py-5 text-lg"><span className="font-semibold">{people.length} people have joined</span><span className="flex items-center gap-1.5 text-base font-semibold text-hi">Invite more <ArrowRight size={20} className="transition-transform group-hover:translate-x-1" /></span></Link>);
  return (
    <section className="animate-rise rounded-3xl bg-card p-5 md:flex md:items-center md:gap-10 md:p-7">
      <div className="md:flex-1"><h2 className="font-display text-2xl font-bold tracking-[-.01em]">Now invite your testers.</h2>
        <p className="mt-1.5 leading-relaxed text-ink-2">Send them this link. They create an account, paste an essay and tell you what they think. <Link href="/invite" className="font-semibold text-hi underline-offset-4 hover:underline">How it looks for them</Link></p></div>
      <ShareLink className="mt-4 md:mt-0 md:w-[23rem]" />
    </section>);
}
