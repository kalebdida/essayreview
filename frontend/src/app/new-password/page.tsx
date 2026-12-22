import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";
export const metadata = { title: "New password", robots: { index: false } };
export default function Page() { return <Suspense><AuthForm mode="new-password" /></Suspense>; }
