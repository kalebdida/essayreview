"use client";
/** Whose books MARGIN has learned from, rolled in like the credits of a film: what it is on the left, who made it on the right. A title opens the library with that book chosen. */
import { motion } from "framer-motion";
import * as React from "react";
import { INKS } from "@/components/ask-books";
import { useFetch } from "@/components/auth";
import Link from "@/components/link";
import { AppShell, Back } from "@/components/shell";
import { Empty, PageHeader, Spinner } from "@/components/ui";
import { useCalm } from "@/lib/calm";

type Work = { id: number; title: string; author: string; /** The copyright line, as the book prints it */ line: string };

const Note = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <section><h2 className="font-display text-2xl font-bold leading-tight md:text-3xl">{title}</h2><p className="mt-3 text-lg leading-relaxed text-ink-2">{children}</p></section>);

export function Credits({ contact }: { contact?: string }) {
  const calm = useCalm(), { data } = useFetch<Work[]>("/knowledge/credits"), works = data?.filter((w) => w.author || w.line), rest = data?.filter((w) => !w.author && !w.line) ?? [];
  return (
    <AppShell>
      <Back href="/library">Library</Back>
      <PageHeader title="Credits">MARGIN learned about essays from these books and articles. They belong to the authors and publishers named here, who have nothing to do with MARGIN and haven’t endorsed it.</PageHeader>
      {!works ? <Spinner /> : !works.length ? <Empty title="No books yet">As soon as MARGIN has read one, its author stands here.</Empty> : (
        <ul className="my-14 space-y-11 md:my-20 md:space-y-12">{works.map((w, i) => (
          <motion.li key={w.id} initial={calm ? false : { opacity: 0, y: 150 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 + Math.min(i, 9) * 0.17, duration: 1.3, ease: [0.16, 0.8, 0.3, 1] }}>
            <Link href={`/library?book=${w.id}`} className="focus-ring group grid gap-x-12 gap-y-1.5 rounded-xl md:grid-cols-2 md:items-baseline">
              <span className="text-balance font-display text-[1.9rem] font-bold leading-[1.1] tracking-[-.015em] md:text-right md:text-[2.6rem]" style={{ color: INKS[w.id % INKS.length] }}><span className="hl-pick">{w.title}</span></span>
              <span><span className="block font-serif text-2xl leading-snug md:text-[1.9rem]">{w.author || w.line}</span>{w.author && w.line && <span className="mt-0.5 block text-lg text-ink-3">{w.line}</span>}</span>
            </Link></motion.li>))}</ul>)}
      {rest.length > 0 && <p className="mb-14 max-w-3xl text-lg leading-relaxed text-ink-2 md:mb-20">MARGIN also learned from notes that name no author: {rest.map((w) => w.title).join("; ")}.</p>}
      <div className="grid gap-x-14 gap-y-10 border-t border-rule/50 pt-10 md:grid-cols-2 md:pt-14">
        <Note title="You get the advice, not the book">What MARGIN tells you is in new words, with the book and the page it comes from. The books can’t be read or downloaded here. If one helps you, read all of it: a library near you may have it.</Note>
        <Note title="The essays belong to their writers">Some of these books are full of accepted essays. MARGIN only counts which techniques they share. It shows an essay when its writer agreed, and never otherwise.</Note>
        {contact && <Note title="Is something here yours?">If you want it changed or taken out, write to <a className="focus-ring rounded font-semibold text-hi hover:underline" href={`mailto:${contact}`}>{contact}</a>.</Note>}
      </div>
    </AppShell>);
}
