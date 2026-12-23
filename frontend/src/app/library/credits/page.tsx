import { Credits } from "@/components/credits";

export const dynamic = "force-dynamic"; // the contact address is set on the server, not at build time

export default function Page() { return <Credits contact={process.env.MARGIN_CONTACT_EMAIL} />; }
