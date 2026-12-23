"use client";
import NextLink, { useLinkStatus } from "next/link";
import { usePathname } from "next/navigation";
import * as React from "react";
import { comingBack } from "@/lib/place";
import { way } from "@/lib/ways";

/** How many links are waiting for their page. The stroke at the top of the screen shows it (shell.tsx). */
let waiting = 0;
const ears = new Set<() => void>();
const say = (by: number) => { waiting += by; ears.forEach((f) => f()); };
export const useGoing = () => React.useSyncExternalStore((f) => { ears.add(f); return () => { ears.delete(f); }; }, () => waiting > 0, () => false);

function Going() {
  const { pending } = useLinkStatus();
  React.useEffect(() => {
    if (!pending) return;
    let said = false; const t = setTimeout(() => { said = true; say(1); }, 90); // most pages are there before that
    return () => { clearTimeout(t); if (said) say(-1); };
  }, [pending]);
  return null;
}

/** A link inside MARGIN. The page it leads to comes from where it lies: from the right when it goes deeper, from the left on the way back.
 *  An arrow back (transitionTypes "back") leads to where one stood on that page. */
export default function Link({ children, ...p }: React.ComponentProps<typeof NextLink>) {
  const here = usePathname() ?? "", to = typeof p.href === "string" ? p.href : p.href.pathname ?? "";
  return <NextLink {...p} onClick={(e) => { p.onClick?.(e); if (p.transitionTypes?.includes("back")) comingBack(to.replace(/[?#].*/, "")); }} transitionTypes={p.transitionTypes ?? way(here, to)}>{children}<Going /></NextLink>;
}
