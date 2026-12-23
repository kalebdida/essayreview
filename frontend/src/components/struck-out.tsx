"use client";
import { motion } from "framer-motion";
import Link from "@/components/link";
import * as React from "react";
import { usePathname } from "next/navigation";
import { inside } from "@/lib/ways";
import { useAuth } from "./auth";
import { AppShell, Logo, Page } from "./shell";
import { Button, useTab } from "./ui";

type Said = { title: string; text: string; children: React.ReactNode };

/** A page that can't be shown, said the way an editor would: one line struck out, and where to go from here. */
export function StruckOut(p: Said) {
  const { user } = useAuth(), barred = inside(usePathname()) && !!user?.onboarded; // the bars are there already
  return (
    <Page><div className="flex min-h-[80dvh] flex-col px-6 py-8 md:px-14">
      {!barred && <header><Logo className="w-fit" /></header>}
      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center py-16"><Struck {...p} /></main>
    </div></Page>
  );
}

/** The same inside the workspace, for what the server doesn't give: it was deleted, the address is wrong, or it belongs to someone else. */
export function NotHere({ error, to, admin, children }: { error: string; to: string; admin?: boolean; children: React.ReactNode }) {
  const gone = /not found|nothing (here|at this address)|no such/i.test(error);
  useTab(gone ? "Not here" : "Can’t be shown");
  return (
    <AppShell admin={admin}>
      <div className="mx-auto max-w-2xl py-8 md:py-16">
        <Struck title={gone ? "It was cut in revision." : "This page can’t be shown."} text={gone ? "There is nothing at this address. It may be mistyped, or what was here was deleted." : error}>
          <Button asChild><Link href={to}>{children}</Link></Button>
        </Struck>
      </div>
    </AppShell>
  );
}

function Struck({ title, text, children }: Said) {
  return (
    <>
      <p className="relative w-fit font-serif text-3xl text-ink-3 md:text-5xl" aria-hidden>This page
        <motion.span className="absolute -inset-x-2 top-[54%] h-[.1em] rounded-full bg-margin" style={{ originX: 0 }} initial={{ scaleX: 0, rotate: 0 }} animate={{ scaleX: 1, rotate: -1.5 }} transition={{ delay: 0.5, duration: 0.45, ease: [0.2, 0.8, 0.2, 1] }} />
      </p>
      <motion.h1 initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.8 }} className="mt-6 font-display text-4xl font-bold leading-tight tracking-[-.02em] md:text-5xl">{title}</motion.h1>
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1 }}>
        <p className="mt-4 max-w-lg text-ink-2">{text}</p>
        <div className="mt-8 flex flex-wrap gap-3">{children}</div>
      </motion.div>
    </>
  );
}
