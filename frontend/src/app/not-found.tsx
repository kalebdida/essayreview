import type { Metadata } from "next";
import Link from "@/components/link";
import { StruckOut } from "@/components/struck-out";
import { Button } from "@/components/ui";

export const metadata: Metadata = { title: "Page not found" };
export default function NotFound() {
  return (
    <StruckOut title="It was cut in revision." text="There is nothing at this address. It may be mistyped, or what was here was deleted.">
      {process.env.NEXT_PUBLIC_PREVIEW !== "1" && <Button asChild><Link href="/essays">My essays</Link></Button>}
      <Button asChild variant="outline"><Link href="/">Front page</Link></Button>
    </StruckOut>
  );
}
