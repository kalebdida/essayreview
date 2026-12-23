"use client";
/** On a phone the essay and its notes don't fit beside each other, so a note that is tapped comes along: it lies in hand at the bottom of the text with everything
 *  that can be done about it, and its passage is marked. Which of the notes that is stands in data-in-hand; globals.css (.in-hand) shows that one alone. */
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";
import { type Editor, Extension } from "@tiptap/react";
import { ChevronLeft, ChevronRight, PenLine, X } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { Button } from "./ui";

type Range = { from: number; to: number };
const SPOT = new PluginKey<DecorationSet>("spot");
/** Marks one passage in the editor. Like the underlines of open notes it is drawn over the text and never becomes part of it. */
export const Spot = Extension.create({
  name: "spot",
  addProseMirrorPlugins: () => [new Plugin<DecorationSet>({
    key: SPOT,
    state: {
      init: () => DecorationSet.empty,
      apply: (tr, now) => {
        const at: Range | null | undefined = tr.getMeta(SPOT);
        return at === undefined ? now.map(tr.mapping, tr.doc) : at ? DecorationSet.create(tr.doc, [Decoration.inline(at.from, at.to, { class: "spot" })]) : DecorationSet.empty;
      },
    },
    props: { decorations: (state) => SPOT.getState(state) },
  })],
});
export const mark = (editor: Editor, at: Range | null) => { if (!editor.isDestroyed) editor.view.dispatch(editor.state.tr.setMeta(SPOT, at)); };
const marked = (editor: Editor): Range | undefined => SPOT.getState(editor.state)?.find()[0];

type Show = (id: string, text?: string) => boolean;
export const Hand = React.createContext<{ at: string | null; show: Show }>({ at: null, show: () => false });
/** For the card of a note: what tells it apart, and how it shows its passage. False if the passage isn't in the text any more. */
export function useCard(id: string) {
  const { at, show } = React.useContext(Hand);
  return { card: { "data-card": id, "data-in-hand": at === id || undefined }, held: at === id, show: (text?: string) => show(id, text) };
}

/** What stands above the note in hand: its place among the others, and the ways on. */
export function Held({ at, box, editor, close }: { at: string; box: React.RefObject<HTMLElement | null>; editor: Editor | null; close: () => void }) {
  const [place, setPlace] = React.useState([0, 0]);
  const cards = () => [...(box.current?.querySelectorAll<HTMLElement>(".only:not(.hidden) [data-card]") || [])];
  React.useLayoutEffect(() => { const all = cards(); setPlace([all.findIndex((c) => c.dataset.card === at), all.length]); }, [at]); // eslint-disable-line react-hooks/exhaustive-deps
  const [i, n] = place, go = (by: number) => cards()[i + by]?.querySelector<HTMLElement>("[data-show]")?.click();
  const rewrite = () => { const r = editor && marked(editor); if (r) { editor.view.focus(); editor.chain().setTextSelection(r).run(); } };
  const small = "focus-ring flex h-11 w-11 items-center justify-center rounded-xl text-ink-2 transition disabled:opacity-30";
  return (
    <div className="sticky top-0 z-10 flex items-center gap-0.5 bg-card pb-1 pl-4 pr-2 pt-2">
      <p className="mr-auto text-[15px] text-ink-2">Note <span className="font-bold tabular-nums text-ink">{i + 1}</span> of {n}</p>
      <Button size="sm" variant="ghost" className="mr-1 h-9 bg-paper-2 !text-ink" onClick={rewrite}><PenLine size={14} /> Rewrite it</Button>
      <button type="button" aria-label="The note before" disabled={i <= 0} onClick={() => go(-1)} className={small}><ChevronLeft size={21} /></button>
      <button type="button" aria-label="The next note" disabled={i >= n - 1} onClick={() => go(1)} className={cn(small, "text-hi")}><ChevronRight size={21} /></button>
      <button type="button" aria-label="Put the note away" onClick={close} className={small}><X size={19} /></button>
    </div>);
}
