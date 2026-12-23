import type { Metadata } from "next";
import Link from "@/components/link";
import { Logo } from "@/components/shell";

export const metadata: Metadata = { title: "Privacy" };
export const dynamic = "force-dynamic"; // the contact address is set on the server, not at build time

const H = ({ children, id }: { children: React.ReactNode; id?: string }) => <h2 id={id} className="mt-12 scroll-mt-8 font-display text-3xl font-bold text-ink">{children}</h2>;

// What each company says about the text it is sent. Checked on December 22, 2026; the names match HOSTED_SERVICES in the backend.
const SAYS: Record<string, { name: string; says: string; page: string; link: string }> = {
  cloudflare: { name: "Cloudflare", says: "keeps the text only as long as it takes to answer, apart from what the law requires, and doesn\u2019t use it to train AI models", page: "data usage page", link: "https://developers.cloudflare.com/workers-ai/platform/data-usage/" },
  deepinfra: { name: "DeepInfra", says: "processes such requests in memory, doesn\u2019t keep them afterwards and doesn\u2019t train on them", page: "data privacy page", link: "https://docs.deepinfra.com/account/data-privacy" },
};

export default function Privacy() {
  const contact = process.env.MARGIN_CONTACT_EMAIL;
  // The company that keeps the database, if it isn't on this server. Same rule as Settings.storage_name in the backend.
  const storage = process.env.MARGIN_DATABASE_HOST_NAME || (/@[^/]*\.supabase\.(com|co)[:/]/.test(process.env.MARGIN_DATABASE_URL || "") ? "Supabase" : "");
  const service = process.env.MARGIN_LLM_PROVIDER === "hosted" ? process.env.MARGIN_HOSTED_SERVICE || (process.env.MARGIN_HOSTED_URL ? "other" : "cloudflare") : null;
  const host = service && (process.env.MARGIN_HOSTED_NAME || SAYS[service]?.name || (process.env.MARGIN_HOSTED_URL ? new URL(process.env.MARGIN_HOSTED_URL).hostname : "another company"));
  return (
    <main className="mx-auto max-w-3xl px-6 py-10 text-lg leading-relaxed text-ink-2 [&_p]:mt-3 [&_strong]:text-ink">
      <Logo />
      <h1 className="mt-12 font-display text-5xl font-bold tracking-[-.02em] text-ink">Privacy</h1>
      <p>What MARGIN stores, who can see it, and how to take it back.</p>

      <H>Your essays</H>
      <p>Essays, drafts, application notes and reviews are stored in MARGIN&rsquo;s database{storage ? <>, which is kept by <strong>{storage}</strong>, a company that hosts databases</> : host ? "" : <> on the server that runs this site</>}. Other students can&rsquo;t see them, and the administration pages don&rsquo;t show them. As with any website, whoever operates the server and its database could technically reach the data stored there.</p>
      {host ? <>
      <p>Reviews are written by an open-weight language model that runs on the servers of <strong>{host}</strong>, a company that hosts AI models. When you ask for a review, your draft, the essay prompt and any notes you added to the essay are sent there, without your name or email address. (If your essay itself contains your name, that is part of the draft.) Beside a review, two buttons ask about a single passage: “Does it work now?” and “Fit it in,” which also sends the answer you typed.</p>
      <p>In the writing guide and in the lessons you write without the AI. It reads something there only when you press a button that asks it: “Ask me more about this,” “What does a reader see?” or “Look for a thread.” Then the text you ask about is sent, with the essay prompt and your other answers in the same guide, so that it doesn&rsquo;t ask what you&rsquo;ve told it already. <strong>Nothing is sent before you press a button.</strong></p>
      <p>When you ask the books in the library something, your question is sent there too, with the pages that fit it. MARGIN keeps neither the question nor the answer, only that you asked one.</p>
      <p>{service && SAYS[service] ? <>{SAYS[service].name} states that it {SAYS[service].says}; see its <a className="font-semibold text-hi underline" href={SAYS[service].link}>{SAYS[service].page}</a>. </> : null}MARGIN itself never uses your essay to train a model, and never uses it in anyone else&rsquo;s review.</p>
      </> : <p>Reviews are written by an open-weight language model running on MARGIN&rsquo;s own server. <strong>Your essay is not sent to an outside AI company.</strong> It is never used to train a model, and it is never used in anyone else&rsquo;s review. When you open the review panel, the model reads your draft in advance so the review can start sooner; nothing is written or kept unless you ask for the review. Questions to the books in the library, and what you ask in the writing guide or in a lesson, stay on this server as well.</p>}

      <H>Your account</H>
      <p>MARGIN keeps your name, email address, a one-way hash of your password, your preferences, and counts of the reviews you run and the questions you ask. It uses one sign-in cookie. There are no ads, no trackers and no analytics from other companies. Error logs record what went wrong, with essay text removed.</p>
      <p>If you forget your password, the person who runs this site can make you a link for choosing a new one. It works once, within 24 hours. Whoever opens it gets into your account, so it is meant for you alone. After it is used your old password no longer works, so you would notice if someone else had used it.</p>
      <p>The writing profile exists only if you turn it on in settings, is built only from your own reviews, and is deleted when you turn it off.</p>

      <H>Books</H>
      <p>MARGIN&rsquo;s advice on writing draws on books and articles that belong to their authors and publishers, who have nothing to do with MARGIN and haven&rsquo;t endorsed it. The advice is in new words and names the book and the page. The books themselves can&rsquo;t be read or downloaded here. Once you&rsquo;ve signed in, the <Link className="font-semibold text-hi underline" href="/library/credits">credits</Link> name all of them. If something of yours is here and you want it gone, it will be removed.</p>

      <H>Example essays</H>
      <p>Essays in the example library are published only when the person who supplied them has confirmed that the writer agreed. Other accepted essays may be studied for technique. What reviews use from them is limited to counts of common techniques, never their sentences or stories. If an essay of yours is here and you want it gone, it will be removed.</p>

      <H>AI feedback</H>
      <p>Feedback comes from an AI model and can be wrong. It doesn&rsquo;t predict admission. Every review has a rating and comment box; use it to report feedback that is inaccurate, unfair or offensive.</p>

      <H>Age</H>
      <p>MARGIN is made for college applicants and isn&rsquo;t directed to children under 13.</p>

      <H id="delete">Export or delete your data</H>
      <p>Sign in and open <Link className="font-semibold text-hi underline" href="/settings">Settings</Link>. <strong>Export</strong> downloads everything stored about you. <strong>Delete account</strong> removes your account, essays, drafts, reviews and writing profile from the live database immediately. Copies in server backups last until those backups are replaced.</p>
      {contact ? <p>If you can&rsquo;t sign in, or have a question, write to <a className="font-semibold text-hi underline" href={`mailto:${contact}`}>{contact}</a>.</p> : null}
      <p className="pt-6 text-base text-ink-3">Last updated December 23, 2026.</p>
    </main>
  );
}
