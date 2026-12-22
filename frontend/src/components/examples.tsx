"use client";
/** Two whole reviews of invented essays, for everyone who wants to know what MARGIN says before showing it anything of their own.
 *  They are real: its answers, saved as they came (src/examples). Left out is only what it had consulted from the library, which isn't public. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { useAuth } from "@/components/auth";
import { Report } from "@/components/report";
import { PublicShell } from "@/components/shell";
import { Button, PageHeader } from "@/components/ui";
import laundromat from "@/examples/laundromat.json";
import pump from "@/examples/pump.json";
import { cn, READINESS } from "@/lib/api";

const ALL = [{ name: "laundromat", title: "The lost-and-found drawer", r: laundromat }, { name: "pump", title: "The bike pump", r: pump }];
const DONE: Record<string, string> = { accept: "accepted", reject: "rejected", reset: "pending" };
const seconds = (r: { duration_ms: number }) => Math.round(r.duration_ms / 1000);

export function Examples() {
  const { user } = useAuth();
  const [name, setName] = React.useState(ALL[0].name);
  const [tried, setTried] = React.useState<Record<string, string>>({}); // what a visitor does with the suggestions stays on this page
  React.useEffect(() => { // a link may lead to one of them (/example#pump)
    const read = () => { const n = window.location.hash.slice(1); if (ALL.some((x) => x.name === n)) setName(n); };
    read(); window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);
  const x = ALL.find((e) => e.name === name)!;
  const r = React.useMemo(() => ({ ...x.r, suggestions: x.r.suggestions.map((s) => ({ ...s, status: tried[`${x.name}-${s.id}`] || s.status })) }), [x, tried]);
  const choose = (n: string) => { setName(n); window.history.replaceState(null, "", `#${n}`); };
  return (
    <PublicShell>
      <div className="mx-auto max-w-[1440px]">
        <PageHeader title="What a review looks like">
          MARGIN wrote these two about essays invented for testing, in {seconds(ALL[0].r)} and {seconds(ALL[1].r)} seconds. They are shown word for word; only the list of writing guidance it consulted is left out.
        </PageHeader>
        <div className="no-print stagger mb-8 grid gap-3 sm:grid-cols-2" role="group" aria-label="Choose an example">
          {ALL.map((e) => {
            const on = e.name === name, level = READINESS[e.r.result.readiness.level];
            return (
              <button key={e.name} aria-pressed={on} onClick={() => choose(e.name)}
                className={cn("focus-ring group rounded-3xl border p-5 text-left transition-colors md:px-7 md:py-6", on ? "border-hi/70 bg-card" : "border-rule/70 bg-card/50 hover:border-ink-3")}>
                <span className="flex flex-wrap items-center justify-between gap-2">
                  <span className="relative font-display text-xl font-bold tracking-[-.01em] md:text-2xl">
                    {on && <motion.span layoutId="example" className="absolute inset-x-0 bottom-[.05em] h-[.34em] rounded-sm bg-hi/80" transition={{ type: "spring", stiffness: 380, damping: 34 }} />}
                    <span className={cn("relative", !on && "text-ink-2 group-hover:text-ink")}>{e.title}</span></span>
                  <span className={cn("rounded-full px-3 py-1 text-xs font-bold", level.tone)}>{level.label}</span></span>
                <span className="mt-2.5 block font-serif text-[15px] leading-relaxed text-ink-2">{e.r.reviewed_text.slice(0, 118).replace(/\s\S*$/, "")}…</span>
              </button>);
          })}
        </div>
        <AnimatePresence mode="wait">
          <motion.div key={name} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.3 }}>
            <Report r={r} decide={(s, action) => setTried((t) => ({ ...t, [`${x.name}-${s.id}`]: DONE[action] }))} example="Choose a marked passage to open its note, or go through them one by one." />
          </motion.div>
        </AnimatePresence>
        {process.env.NEXT_PUBLIC_PREVIEW !== "1" && (
          <section className="no-print mt-14 flex flex-wrap items-center justify-between gap-6 rounded-[2rem] bg-hi p-7 text-paper md:p-12">
            <div>
              <h2 className="font-display text-3xl font-extrabold tracking-[-.02em] md:text-4xl">Now a draft of your own.</h2>
              <p className="mt-2 max-w-xl font-serif text-lg leading-relaxed text-paper/80">Paste it and choose what you want to know. The first notes appear within seconds.</p>
            </div>
            <Button asChild size="lg" variant="dark"><Link href={user ? "/essays/new" : "/register"}>Review my essay <ArrowRight size={16} /></Link></Button>
          </section>)}
      </div>
    </PublicShell>);
}
