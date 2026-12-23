"use client";
import { AnimatePresence, motion } from "framer-motion";
import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { Sheet } from "./sheet";
import { Button, field, InField } from "./ui";

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const parse = (v?: string) => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(v || ""); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
const say = (d: Date, how: Intl.DateTimeFormatOptions) => d.toLocaleDateString(undefined, how);

/** A day, as "2027-01-02" or "". */
export function DateField({ value, onChange, "aria-label": name }: { value?: string; onChange: (e: { target: { value: string } }) => void; "aria-label"?: string }) {
  const [open, setOpen] = React.useState(false), button = React.useRef<HTMLButtonElement>(null);
  const id = React.useId(), of = React.useContext(InField), label = name ?? of?.label ?? "Day", day = parse(value);
  const close = React.useCallback(() => setOpen(false), []);
  const take = (v: string) => { onChange({ target: { value: v } }); setTimeout(close, v ? 240 : 0); };
  return (<>
    <button ref={button} type="button" aria-haspopup="dialog" aria-expanded={open} {...(of && !name ? { "aria-labelledby": `${of.id} ${id}` } : { "aria-label": label })} onClick={() => setOpen(true)}
      className={cn(field, "flex h-11 items-center justify-between gap-2 px-3.5 text-left")}>
      <span id={id} className={cn("block truncate", !day && "text-ink-3")}>{day ? say(day, { day: "numeric", month: "short", year: "numeric" }) : "No date"}</span><CalendarDays size={16} className="shrink-0 text-ink-3" />
    </button>
    <Sheet open={open} close={close} label={label} at={button}><Month chosen={day} take={take} label={label} /></Sheet>
  </>);
}

function Month({ chosen, take, label }: { chosen: Date | null; take: (v: string) => void; label: string }) {
  const today = React.useMemo(() => new Date(), []);
  const [at, setAt] = React.useState(chosen ?? today), [dir, setDir] = React.useState(1); // the day the keyboard is on, and with it the month in sight
  const grid = React.useRef<HTMLDivElement>(null), byKey = React.useRef(false);
  const go = (to: Date) => { setDir(to < at ? -1 : 1); setAt(to); };
  const month = (by: number) => { const d = new Date(at.getFullYear(), at.getMonth() + by, 1); d.setDate(Math.min(at.getDate(), new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate())); go(d); };
  const day = (by: number) => go(new Date(at.getFullYear(), at.getMonth(), at.getDate() + by));
  React.useEffect(() => { if (byKey.current) { byKey.current = false; grid.current?.querySelector<HTMLElement>("[tabindex='0']")?.focus(); } }, [at]);
  const first = ((new Intl.Locale(typeof navigator === "undefined" ? "en-US" : navigator.language) as any).getWeekInfo?.().firstDay ?? 7) % 7; // Sunday is 0
  const start = new Date(at.getFullYear(), at.getMonth(), 1), empty = (start.getDay() - first + 7) % 7, days = new Date(at.getFullYear(), at.getMonth() + 1, 0).getDate();
  const key = (e: React.KeyboardEvent) => {
    const by = ({ ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 } as Record<string, number>)[e.key], m = ({ PageUp: -1, PageDown: 1 } as Record<string, number>)[e.key];
    if (!by && !m) return;
    e.preventDefault(); byKey.current = true; if (by) day(by); else month(m);
  };
  return (
    <div className="px-4 pb-5 pt-1 md:w-[20.5rem] md:p-4">
      <p className="px-2 pb-2 font-display text-xl font-bold md:hidden" aria-hidden>{label}</p>
      <div className="flex items-center justify-between">
        <Button type="button" variant="ghost" size="icon" aria-label="Month before" onClick={() => month(-1)}><ChevronLeft size={18} /></Button>
        <p className="font-display text-lg font-bold" aria-live="polite">{say(at, { month: "long", year: "numeric" })}</p>
        <Button type="button" variant="ghost" size="icon" aria-label="Month after" onClick={() => month(1)}><ChevronRight size={18} /></Button>
      </div>
      <div className="mt-2 grid grid-cols-7 text-center text-xs font-semibold text-ink-3" aria-hidden>{Array.from({ length: 7 }, (_, i) => <span key={i} className="py-1.5">{say(new Date(2023, 0, 1 + first + i), { weekday: "narrow" })}</span>)}</div>
      <div className="overflow-hidden"><AnimatePresence mode="popLayout" initial={false} custom={dir}>
        <motion.div key={`${at.getFullYear()}-${at.getMonth()}`} ref={grid} onKeyDown={key} className="grid grid-cols-7" custom={dir}
          variants={{ from: (d: number) => ({ opacity: 0, x: d * 70 }), here: { opacity: 1, x: 0 }, gone: (d: number) => ({ opacity: 0, x: d * -70 }) }} initial="from" animate="here" exit="gone" transition={{ duration: 0.24, ease: [0.2, 0.8, 0.2, 1] }}>
          {Array.from({ length: empty }, (_, i) => <span key={`e${i}`} />)}
          {Array.from({ length: days }, (_, i) => {
            const d = new Date(at.getFullYear(), at.getMonth(), i + 1), v = iso(d), on = !!chosen && iso(chosen) === v;
            return (
              <button key={v} type="button" aria-label={say(d, { weekday: "long", day: "numeric", month: "long", year: "numeric" })} aria-pressed={on} aria-current={v === iso(today) ? "date" : undefined} tabIndex={v === iso(at) ? 0 : -1} data-first={v === iso(at) || undefined}
                onClick={() => take(v)} className={cn("focus-ring flex h-11 items-center justify-center rounded-lg text-[15px] tabular-nums transition hover:bg-paper-2 md:h-9 md:text-sm", v < iso(today) && !on && "text-ink-3", v === iso(today) && "font-extrabold underline decoration-hi decoration-2 underline-offset-4")}>
                <span className="pick px-2">{i + 1}</span></button>);
          })}
        </motion.div></AnimatePresence></div>
      {chosen && <Button type="button" variant="ghost" className="mt-2 w-full" onClick={() => take("")}>Remove the date</Button>}
    </div>);
}
