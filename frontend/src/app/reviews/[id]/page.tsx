"use client";
import { motion } from "framer-motion";
import { ArrowLeft } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "@/components/link";
import { useParams } from "next/navigation";
import { useFetch, useLiveReview } from "@/components/auth";
import { LiveReview, Report } from "@/components/report";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { missing } from "@/components/three/missing";
import { Button, ErrorNote, Spinner, useTab } from "@/components/ui";
import { api } from "@/lib/api";

const ReadingScene = dynamic(() => import("@/components/three/reading-scene").catch(missing), { ssr: false });

export default function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const { data: r, reload, error, setData } = useFetch<any>(`/reviews/${id}`);
  useLiveReview(r, setData);
  useTab(r?.essay_title && `${["queued", "running"].includes(r.status) ? "Reading" : "Review of"} ${r.essay_title}`);

  if (error && !r) return <NotHere error={error} to="/essays">My essays</NotHere>;
  if (!r) return <AppShell><div className="space-y-4"><div className="skeleton h-12 w-2/3 rounded-xl" /><div className="skeleton h-40 rounded-2xl" /><div className="skeleton h-72 rounded-2xl" /></div></AppShell>;

  if (r.status === "running" && r.result?.partial) return <LiveReview r={r} />;
  if (r.status === "completed") return <AppShell wide><Report r={r} decide={(s, action) => api(`/suggestions/${s.id}`, { method: "POST", json: { action } })} reload={reload} /></AppShell>;
  return (
    <AppShell>
      <Link href={`/essays/${r.essay_id}`} className="mb-6 inline-flex items-center gap-1 text-sm text-ink-2 hover:text-ink"><ArrowLeft size={14} /> Back to essay</Link>
      <div className="grid items-center gap-8 lg:grid-cols-[1fr_1fr]">
        <div>
          <p className="text-sm font-medium text-ink-3">{r.mode_label}</p>
          <h1 className="mt-2 font-display text-5xl font-bold tracking-[-.02em]">{r.status === "failed" ? "This review didn’t finish." : r.status === "cancelled" ? "Review cancelled." : "Reading your essay…"}</h1>
          {r.status === "failed" ? <div className="mt-5 space-y-4"><ErrorNote error={r.error} />
            <p className="text-sm text-ink-3">No partial report is shown, because an unfinished review can&apos;t be checked. Your essay is unchanged and failed reviews don&apos;t count against your quota.</p>
            <Link href={`/essays/${r.essay_id}`}><Button>Back to the essay to run it again</Button></Link></div> : r.status !== "cancelled" && (
            <div className="mt-6 space-y-3 text-ink-2">
              <p className="flex items-center gap-3"><Spinner /> {r.status === "queued" ? `Waiting in line${r.queue_position ? ` (position ${r.queue_position})` : ""}` : r.progress}</p>
              {/roughly (\d+)%/.test(r.progress || "") && (
                <div className="h-1.5 max-w-md overflow-hidden rounded-full bg-paper-2" role="progressbar" aria-label="Review progress" aria-valuenow={+(/roughly (\d+)%/.exec(r.progress)![1])}>
                  <motion.div className="h-full rounded-full bg-hi" initial={false} animate={{ width: `${/roughly (\d+)%/.exec(r.progress)![1]}%` }} transition={{ duration: 0.8 }} />
                </div>)}
              <p className="max-w-md text-sm text-ink-3">MARGIN reads the whole essay first. Notes then appear here one by one, each checked against your text. You can leave this page; the report will be here when you come back.</p>
            </div>)}
        </div>
        {["queued", "running"].includes(r.status) && <div className="h-[360px]" aria-hidden><ReadingScene /></div>}
      </div>
    </AppShell>);
}
