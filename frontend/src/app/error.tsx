"use client";
import * as React from "react";
import { saveDrafts } from "@/components/draft";
import { saveGuides } from "@/components/guide/keep";
import { StruckOut } from "@/components/struck-out";
import { Button } from "@/components/ui";
import { api } from "@/lib/api";

const OUTDATED = /ChunkLoadError|Loading chunk|Failed to load chunk|dynamically imported module|importing a module script/i;
const again = async () => { await Promise.all([saveDrafts(), saveGuides()]); window.location.reload(); };

export default function Crashed({ error }: { error: Error }) {
  React.useEffect(() => {
    // A page that was open while MARGIN was updated asks for parts that are gone. Loading it again is all it needs.
    if (OUTDATED.test(`${error.name} ${error.message}`) && Date.now() - Number(sessionStorage.getItem("margin-reloaded") || 0) > 60_000) {
      sessionStorage.setItem("margin-reloaded", String(Date.now())); again(); return;
    }
    // For the owner: what kind of error and where in the program. Not the message, which could quote an essay.
    const at = (error.stack || "").split("\n").filter((l) => /\.js(\?[^:]*)?:\d+:\d+\)?$/.test(l)).slice(0, 8).join("\n").slice(0, 1500);
    api("/page-error", { method: "POST", stay: true, json: { page: window.location.pathname.replace(/\d+/g, "N").slice(0, 100), kind: error.name.slice(0, 60), at } }).catch(() => {});
  }, [error]);
  return (
    <StruckOut title="Something went wrong here." text="Your essays are on your account as you left them. Load the page again; if this keeps happening, tell the person who gave you MARGIN’s address.">
      <Button onClick={again}>Load it again</Button>
      <Button asChild variant="outline"><a href="/essays">My essays</a></Button>
    </StruckOut>
  );
}
