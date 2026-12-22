import type { Metadata } from "next";
import { Examples } from "@/components/examples";

export const metadata: Metadata = { title: "Example reviews", description: "Two complete reviews by MARGIN, of essays invented for testing." };

export default function Page() { return <Examples />; }
