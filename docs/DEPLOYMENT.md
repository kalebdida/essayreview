# Putting MARGIN AI online

There are two ways. Both run the same code.

| | A. Hosted services | B. Your own server |
|---|---|---|
| Website | Render's free plan for a small beta; Northflank's free plan or Render at $7 a month when it has to be awake all the time | A rented server, 16 GB of memory |
| Database | Supabase, free plan | On that server |
| Language model | Cloudflare's free daily allowance, or DeepInfra, paid per use, with a **hard stop at a monthly amount you set** | On that server, no bill per review |
| Where a draft goes | To Cloudflare (or DeepInfra) while it is reviewed; stored in Supabase | Stays on the server |
| A full review | About 10 seconds, the first notes after 3 to 4; also with three students at once (Render's free plan and Cloudflare, December 22) | About 2 to 3 minutes on 4 CPU cores, one at a time |

## A. Hosted: Render or Northflank, with Supabase and Cloudflare

Any host that builds a Dockerfile will do. The values below are typed into the host's own settings and never stored in the code:

| Name | Value |
|---|---|
| `MARGIN_DATABASE_URL` | Supabase → your project → **Connect** → **Session pooler**, exactly as it is shown, with `[YOUR-PASSWORD]` still in it. Not the direct connection: that is IPv6 only on the free plan, and most hosts can't reach it. |
| `MARGIN_DATABASE_PASSWORD` | The password of that database. MARGIN puts it into the address itself, so characters like `@` or `#` can't break it. |
| `MARGIN_CLOUDFLARE_ACCOUNT_ID` | Cloudflare → **Workers AI** → **Use REST API**: the account ID, 32 letters and digits. |
| `MARGIN_HOSTED_API_KEY` | On the same page: **Create a Workers AI API Token**. It is shown once. |
| `MARGIN_SETUP_CODE` | Any word you choose. Until the owner's account exists, only someone with this word can sign up. |

### The language model
**Cloudflare Workers AI** (`MARGIN_HOSTED_SERVICE=cloudflare`, the default) needs a free account and [no bank card](https://workers.cloudflare.com/). It gives [10,000 "neurons" a day](https://developers.cloudflare.com/workers-ai/platform/pricing/) and then refuses for a while, so it can't send a bill. A full review takes about 145 of them, and about 80 once 80% of the day is used, because reviews are then written in one slower answer. That makes **roughly 45 reviews on a day when books are being read as well, and 80 on other days**. MARGIN adds up the last 24 hours (`MARGIN_AI_DAILY_BUDGET_USD`, 0.11 = 10,000 neurons). Reading books stops while half of that is used, and only goes on while the site is awake. The library can be searched from the start.

**A new day doesn't start at midnight.** Cloudflare's page says that all limits start again at 00:00 UTC. On 23 December 2026 it refused from 00:17 UTC on: 11,496 neurons had been used since 13:00 the day before, but only 2,259 of them after midnight. [Others](https://github.com/cloudflare/cloudflare-docs/issues/34137) [report the same](https://github.com/cloudflare/workers-sdk/issues/16828). So MARGIN counts the last 24 hours. Near the end of the allowance, and after a refusal, it asks Cloudflare itself with one word every five minutes, which costs nothing while the answer is no, and reviews start again by themselves.

Things to know: some people on the free plan [report being refused](https://community.cloudflare.com/t/workers-ai-free-rejects-at-7-675-10-000-neurons-with-error-4006/977402) before their allowance is used up. Cloudflare's guide says answers in a fixed form [can't be streamed](https://developers.cloudflare.com/workers-ai/features/json-mode/), but with this model they can, so notes appear while the review is written. If that ever stops working, MARGIN asks for the whole answer at once and they appear together at the end. Now and then a request waits 20 seconds for a free copy of the model; MARGIN then asks a second one.

**DeepInfra** (`MARGIN_HOSTED_SERVICE=deepinfra`, and only the key) is paid per use with a bank card and has no daily limit.

### On Northflank's free plan
No monthly cost, and it [doesn't sleep](https://northflank.com/pricing). A bank card is needed to [prove who you are](https://northflank.com/docs/v1/application/billing/pricing-on-northflank).

1. Sign up at northflank.com, choose the free **Sandbox** plan, add the card, and link your GitHub account.
2. Create a project. Region: **Europe West Frankfurt**, next to the database.
3. In the project: **Create new → Service → Combined**. Name `marginai`, your copy of this repository and its branch, build with the **Dockerfile**.
4. **Environment variables:** switch the editor to **ENV** and paste this, with your own values after the five empty names:
   ```
   MARGIN_LLM_PROVIDER=hosted
   MARGIN_HOSTED_SERVICE=cloudflare
   MARGIN_AI_MONTHLY_BUDGET_USD=5
   MARGIN_CLIENT_IP_HEADER=x-envoy-external-address
   MARGIN_DATABASE_URL=
   MARGIN_DATABASE_PASSWORD=
   MARGIN_CLOUDFLARE_ACCOUNT_ID=
   MARGIN_HOSTED_API_KEY=
   MARGIN_SETUP_CODE=
   ```
5. **Networking:** port 3000, HTTP, public. It is found in the Dockerfile by itself.
6. **Resources:** `nf-compute-50` (half a processor, 1 GB, listed at $12 a month, inside the $20 a month the free plan covers), **one** instance.
7. **Create service.** The first build takes a few minutes. The address ends in `.code.run`.

If something is wrong with the database address or its password, the service's log says what, in one sentence. Set a [billing alert](https://northflank.com/docs/v1/application/billing/monitor-spending) as well. Northflank says its free plan is for trying things out and [not for production](https://northflank.com/docs/v1/application/billing/pricing-on-northflank), so plan to pay for hosting once many students depend on it.

### On Render
`render.yaml` describes the website. The values are typed in on the **Environment** page of the service, with `MARGIN_CLIENT_IP_HEADER=cf-connecting-ip`.

The free plan is enough for a beta with a handful of people. MARGIN sleeps after 15 minutes without visitors and takes about half a minute to wake; an open page with nothing running doesn't keep it awake, and books that were being read continue at the next visit. **Mind the hours:** all free sites of a workspace share 750 a month (see below). Another site that keeps itself awake has to sleep part of the day: 8 hours a night leaves MARGIN about 8 hours a day.

### Reading at night
A site that sleeps doesn't read. On Supabase a timer can open it at night, but only while something is waiting to be read. In the SQL editor, once, with the address of your site (it needs the extensions `pg_cron` and `pg_net`):
```sql
select cron.schedule('margin-reads-at-night', '*/10 1,2 * * *', $$
  select net.http_get(url := 'https://YOUR-SITE/api/live', timeout_milliseconds := 90000)
  where exists (select 1 from margin.knowledge_sources where status = 'pending' or read_status = 'pending')
     or exists (select 1 from margin.example_essays where study_status = 'pending')
$$);
```
It runs from 01:00 to 02:50 UTC. Choose two hours in which nobody writes, and the same ones every night: what was read the night before is a day old then and no longer counts. That is up to about two hours of the host's free time a night.

### A database login of MARGIN's own
Better than handing the site Supabase's main password: a user that can only reach MARGIN's own tables. In Supabase's SQL editor, once:

```sql
create schema if not exists margin;
create extension if not exists vector schema extensions;
create role margin_app login noinherit connection limit 20 password 'a long random password';
grant margin_app to postgres;
grant usage, create on schema margin to margin_app;
grant usage on schema extensions to margin_app;
```

In the Session pooler address, `postgres.PROJECT` then becomes `margin_app.PROJECT`. To change the password later (for example when the beta ends): `alter role margin_app password 'the new one';`, put the same password into `MARGIN_DATABASE_PASSWORD`, and deploy again.

### Cloudflare without a token
`deploy/cloudflare-worker.js` is a small Worker that passes MARGIN's requests on to Workers AI, so no API token or account ID has to be created and copied. It uses the same free daily allowance. Upload it with a binding `AI` (type `ai`) and `KEY_SHA256` (plain text: the SHA-256 of a long random key), switch on its `workers.dev` address, and set `MARGIN_HOSTED_URL=https://NAME.SUBDOMAIN.workers.dev/ai/v1` and `MARGIN_HOSTED_API_KEY` to that key. `MARGIN_CLOUDFLARE_ACCOUNT_ID` stays empty. Its test: `node --test deploy/cloudflare-worker.test.mjs`.

### Filling a new server before anyone has signed up
Make a long random token, set `MARGIN_LIBRARY_TOKEN_SHA256` to its SHA-256, and send the library file: `curl -H "X-Library-Token: TOKEN" -F file=@margin-library.margin https://YOUR-SITE/api/supply/library`. Empty the setting afterwards; without it that address doesn't exist.

### First sign-in
Open `/register`, enter the setup word, and you are the owner. After that, students can join without it. Books and lessons go in on **Admin → Send files**.

### When someone forgets their password
MARGIN sends no email. On **Admin → People**, press **Make a link** beside their name and send them the link in a private message. It works once, within 24 hours. Every device that was signed in with the old password is signed out.

If you are locked out yourself and nobody else is an administrator, set `MARGIN_BOOTSTRAP_ADMIN_EMAIL` to an address that has no account yet and `MARGIN_BOOTSTRAP_ADMIN_PASSWORD` to a password (on your own server: `MARGIN_ADMIN_EMAIL` and `MARGIN_ADMIN_PASSWORD` in `.env`), and let the site restart. Sign in with those two, make a link for your own account, delete the helper account on its Settings page, and remove both settings.

**What the code takes care of**
- **The stops.** `MARGIN_AI_MONTHLY_BUDGET_USD` (5 by default), and `MARGIN_AI_DAILY_BUDGET_USD` for any 24 hours. The highest possible price of a call is booked in the database *before* the call is made, and corrected afterwards. When an amount is used up, nothing more is sent: students are told when reviews start again, and everything else keeps working. Cloudflare's free allowance is the exception: it can't cost anything, and MARGIN's sum is only an estimate of it, so there Cloudflare's own yes or no decides. Reading books pauses while half of either amount is used, so a big book can't use up the students' reviews. Admin → Overview shows what has been used. As a second lock at DeepInfra, use prepaid credit at DeepInfra with automatic top-up off, and set a [monthly limit on the key](https://docs.deepinfra.com/api-reference/billing/set-key-limit).
- **The database.** On Supabase the tables are kept in a schema called `margin`, which Supabase's public web API can't read. Tables are created and updated when the site starts.
- **The signing key.** Made once and kept in the database if `MARGIN_SECRET_KEY` isn't set.
- **Honesty.** The landing page, the review panel and the privacy page say that drafts are sent to Cloudflare (or the company you chose) to be reviewed, and that they are stored with the hosting company.

**Limits of the free plans**
- **Render's free sites share 750 hours a month.** One site that never sleeps uses 744 of them. If another free site in the same workspace is always awake, a second one uses up the rest, and Render then [suspends all of them](https://render.com/docs/free) until the 1st. In that case give MARGIN the `0.5c-512mb` plan ($7 a month), or put it on another host.
- Render's free site sleeps after 15 minutes without visitors, and the next visitor waits about half a minute. It has 512 MB of memory and 0.15 of a processor.
- Supabase's free database holds 500 MB and is paused after a week without use.
- `deploy/backup.sh` doesn't cover Supabase, and its free plan has no backups. Keep the file from **Save everything** for the library. For accounts and essays, use `pg_dump` with the same address.

**Measured** in a container held to 512 MB and a tenth of a processor, with PostgreSQL laid out like Supabase and a stand-in for the hosted model that writes 60 tokens a second: starts in about 60 seconds; the whole library (10 sources, 1,685 passages, 164 essays, 12 MB) loads in 33 seconds and is searchable within 3 minutes; eight students starting a review together all have it in 30 to 35 seconds; memory stays under 300 MB. With half a processor and 1 GB (Northflank's free size): starts in 13 seconds, eight reviews in about 20 seconds, 309 MB.

**Another host.** Anything that runs a Dockerfile with 512 MB of memory and one open port (3000, or the one in `PORT`) will do, with the same values. `MARGIN_CLIENT_IP_HEADER` names the header in which the host passes on the visitor's address; it is `cf-connecting-ip` on Render and [`x-envoy-external-address`](https://northflank.com/docs/v1/application/network/networking-on-northflank) on Northflank, and must be left out unless the host overwrites that header itself, or visitors could get around the request limits.

**When it grows**, in the order you will probably need it:
1. When students meet the daily stop: DeepInfra, or Cloudflare's paid plan (from $5 a month; also raise `MARGIN_AI_DAILY_BUDGET_USD`, or MARGIN keeps stopping at the free amount). Raise `MARGIN_AI_MONTHLY_BUDGET_USD` when they meet the monthly stop.
2. A paid plan for the website: pay as you go on Northflank, or Render's `0.5c-512mb` ($7 a month).
3. Supabase Pro (from $25 a month): 8 GB, daily backups, never paused.
4. A bigger plan for the website. Keep **one** instance: the review queue lives inside it, and several would need a shared queue first.

Prices are from December 2026; check them on [render.com/pricing](https://render.com/pricing), [supabase.com/pricing](https://supabase.com/pricing), [Cloudflare's price list](https://developers.cloudflare.com/workers-ai/platform/pricing/) and [deepinfra.com/pricing](https://deepinfra.com/pricing).

## B. Your own server

One server runs everything: the website, the API, PostgreSQL, the language model, and automatic HTTPS. No AI service is billed.

### What the server needs
- Ubuntu 24.04 or Debian 12, **16 GB of memory**, 4 CPU cores and 40 GB of disk. With 8 GB the installer picks a smaller language model, whose notes are more generic.
- A graphics card is optional, and it is what makes complete reviews fast (see [Growing](#growing-on-your-own-server)).
- Ports 80 and 443 open.
- A domain is optional at first. Without one, the installer uses a free `sslip.io` address made from the server's IP, with working HTTPS. The Play Store needs a real domain (see below).

### Install
On the new server:

```bash
sudo apt-get update && sudo apt-get install -y git
git clone https://github.com/kalebdida/marginai && cd marginai
sudo ./deploy/install.sh yourdomain.com you@example.com     # or "" instead of the domain to use sslip.io
```

It installs Docker, adds 4 GB of swap if the server has less than 12 GB of memory and none yet, writes `.env` with random secrets (readable only by root), starts everything, downloads the models (about 6 GB), schedules a nightly backup, and checks that the site answers over HTTPS before it says so. At the end it prints the owner's sign-in. Change that password in **Settings**.

The email you give becomes the owner account **and** the contact address on the public privacy page. To show a different address, change `MARGIN_CONTACT_EMAIL` in `.env` and run the installer again.

**Update:** run `sudo ./deploy/install.sh` again. It fetches the newest version, updates the database and keeps your data.

### Backups
`deploy/backup.sh` runs every night at 03:17 and keeps the last 14 files in `backups/`. One file holds everything: accounts, essays, reviews, your original books, and what was learned from them. It contains private essays, so store copies somewhere private. Do copy it off the server now and then, because a backup on the same disk doesn't survive that disk.

Restore, on the same or a new server:

```bash
docker compose exec -T db pg_restore -U margin -d margin --clean --if-exists < backups/margin-….dump
docker compose restart app
```

## Moving what MARGIN has learned
Books, articles, accepted essays and the lessons read from them can be carried to another server in one file, so nothing has to be read twice. In **Admin → Send files**, press **Save everything**, then drop the `.margin` file into the same page on the other server. Its search index is rebuilt there, which takes a minute or two per book. Loading the same file twice changes nothing. Collections over 90 MB are saved in several parts.

The file contains the original texts, so keep it private. From the command line, inside the `app` container: `python -m app.services.library save FOLDER` and `python -m app.services.library load FILE`.

### What runs
| Container | Job |
|---|---|
| `caddy` | The only one open to the internet. Gets and renews the HTTPS certificate. |
| `app` | The website and API. Applies database migrations when it starts. Runs as a normal user, not root. |
| `db` | PostgreSQL 17 with pgvector: all data, the originals of every book, vectors, full-text search and the work queue. |
| `ollama` | The language model. Not reachable from outside. |

Production mode enforces a strong secret, uses secure cookies and turns off `/api/docs`. Quotas, invitation codes and feature switches are in **Admin → Site settings**.

**A database elsewhere.** To use a hosted PostgreSQL 15+ that has the pgvector extension, set `MARGIN_DATABASE_URL` in `.env`. Student essays are then stored by that company, so the privacy page has to say so, and `deploy/backup.sh` only covers the built-in database.

### Growing on your own server
- **Several students at once** is the first limit you will meet: one review runs at a time, and the others wait in line. A server with a graphics card fixes that. Either run everything on it, or set `MARGIN_OLLAMA_URL` in `.env` to that machine and raise the review concurrency in Admin → Site settings. Essays are then sent to that machine, so it must be yours and the connection private. This has not been tested yet.
- **Run one `app` container.** The review queue and the reading worker live inside it. Running several needs a shared queue first.
- **Rate limits** are kept in that process's memory.

## Android app and Google Play
MARGIN is already an installable web app: on Android, open the site in Chrome and choose **Add to Home screen**; on an iPhone, open it in Safari, then Share → **Add to Home Screen**.

`android/` is the same site in a thin wrapper (a Trusted Web Activity), for an app file (APK) that can be sent to testers, and later for Google Play. Updating the site updates the app. If the host has put the server to sleep, the app wakes it first and says so. The address and the signing key are given when it is built and aren't in the repository.

1. Once, make a signing key and keep it safe. Android only installs an update over the app if it is signed with the same key:
   `keytool -genkeypair -keystore margin-signing.jks -storetype PKCS12 -alias margin -keyalg RSA -keysize 4096 -validity 12000 -dname "CN=MARGIN AI"`.
   Write `keys.properties` beside it, with the lines `file=/full/path/margin-signing.jks`, `password=…` and `alias=margin`.
2. Build it (Java 17 or newer, Gradle 8.13 or newer, and the Android SDK):
   `cd android && gradle assembleRelease -Psite=https://your-address -Pkeys=/full/path/keys.properties`. The app file is `app/build/outputs/apk/release/app-release.apk`. For each update add `-Pnumber=2`, then 3, and so on.
3. Tell the site which app belongs to it, or the app shows the browser's address bar: set `MARGIN_ANDROID_PACKAGE=app.margin.essays` and `MARGIN_ANDROID_SHA256` to the key's fingerprint (`keytool -list -v -keystore margin-signing.jks`, the line `SHA256:`) where the site runs. It then serves `/.well-known/assetlinks.json`.

For Google Play you also need:
- a site on a **domain you own**, because the app is tied to its address;
- a Google Play developer account ($25, once). A new personal account must run a closed test with at least 12 testers for 14 days in a row before it can publish;
- `gradle bundleRelease …` instead of `assembleRelease`: Play takes an `.aab` file. If Google signs the app for you, add the fingerprint from Play Console to `MARGIN_ANDROID_SHA256` too, separated by a comma;
- `/privacy` as the privacy policy and `/privacy#delete` as the account deletion link. Google also expects AI apps to let people report bad output; every review has a rating and comment box, and the reports are in Admin → Quality.
