# Putting MARGIN AI online

One server runs everything: the website, the API, PostgreSQL, the language model, and automatic HTTPS. Nothing runs on your own computer, and no AI service is billed.

## What the server needs
- Ubuntu 24.04 or Debian 12, **16 GB of memory**, 4 CPU cores and 40 GB of disk. With 8 GB the installer picks a smaller language model, whose notes are more generic.
- A graphics card is optional, and it is what makes complete reviews fast (see [Growing](#growing)).
- Ports 80 and 443 open.
- A domain is optional at first. Without one, the installer uses a free `sslip.io` address made from the server's IP, with working HTTPS. The Play Store needs a real domain (see below).

## Install
On the new server:

```bash
sudo apt-get update && sudo apt-get install -y git
git clone https://github.com/kalebdida/marginai && cd marginai
sudo ./deploy/install.sh yourdomain.com you@example.com     # or "" instead of the domain to use sslip.io
```

It installs Docker, adds 4 GB of swap if the server has less than 12 GB of memory and none yet, writes `.env` with random secrets (readable only by root), starts everything, downloads the models (about 6 GB), schedules a nightly backup, and checks that the site answers over HTTPS before it says so. At the end it prints the owner's sign-in. Change that password in **Settings**.

The email you give becomes the owner account **and** the contact address on the public privacy page. To show a different address, change `MARGIN_CONTACT_EMAIL` in `.env` and run the installer again.

**Update:** run `sudo ./deploy/install.sh` again. It fetches the newest version, updates the database and keeps your data.

## Backups
`deploy/backup.sh` runs every night at 03:17 and keeps the last 14 files in `backups/`. One file holds everything: accounts, essays, reviews, your original books, and what was learned from them. It contains private essays, so store copies somewhere private. Do copy it off the server now and then, because a backup on the same disk doesn't survive that disk.

Restore, on the same or a new server:

```bash
docker compose exec -T db pg_restore -U margin -d margin --clean --if-exists < backups/margin-….dump
docker compose restart app
```

## Moving what MARGIN has learned
Books, articles, accepted essays and the lessons read from them can be carried to another server in one file, so nothing has to be read twice. In **Admin → Send files**, press **Save everything**, then drop the `.margin` file into the same page on the other server. Its search index is rebuilt there, which takes a minute or two per book. Loading the same file twice changes nothing. Collections over 90 MB are saved in several parts.

The file contains the original texts, so keep it private. From the command line, inside the `app` container: `python -m app.services.library save FOLDER` and `python -m app.services.library load FILE`.

## What runs
| Container | Job |
|---|---|
| `caddy` | The only one open to the internet. Gets and renews the HTTPS certificate. |
| `app` | The website and API. Applies database migrations when it starts. Runs as a normal user, not root. |
| `db` | PostgreSQL 17 with pgvector: all data, the originals of every book, vectors, full-text search and the work queue. |
| `ollama` | The language model. Not reachable from outside. |

Production mode enforces a strong secret, uses secure cookies and turns off `/api/docs`. Quotas, invitation codes and feature switches are in **Admin → Settings**.

**A database elsewhere.** To use a hosted PostgreSQL 15+ that has the pgvector extension (Supabase, Neon, RDS and others offer it), set `MARGIN_DATABASE_URL` in `.env`. Check two things first: student essays would then be stored by that company, so the privacy page has to say so, and `deploy/backup.sh` only covers the built-in database. This setup hasn't been tested against a hosted provider.

## Growing
- **Several students at once** is the first limit you will meet: one review runs at a time, and the others wait in line. A server with a graphics card fixes that. Either run everything on it, or set `MARGIN_OLLAMA_URL` in `.env` to that machine and raise the review concurrency in Admin → Settings. Essays are then sent to that machine, so it must be yours and the connection private. This has not been tested yet.
- **Run one `app` container.** The review queue and the reading worker live inside it. Running several needs a shared queue first.
- **Rate limits** are kept in that process's memory.

## Android app and Google Play
MARGIN is already an installable web app: on Android, open the site in Chrome and choose **Add to Home screen**. The Play Store version is the same site in a thin wrapper (a Trusted Web Activity), so updating the site updates the app.

You need the site live on a **domain you own** first, because the app is tied to it. Then:
1. Open a Google Play developer account ($25, once). A new personal account must run a closed test with at least 12 testers for 14 days in a row before it can publish.
2. Package the site at [pwabuilder.com](https://www.pwabuilder.com) or with Bubblewrap. That gives you the app file, a signing key (keep it safe) and its SHA-256 fingerprint.
3. Put `MARGIN_ANDROID_PACKAGE` and `MARGIN_ANDROID_SHA256` in `.env` and run the installer again. The site then serves `/.well-known/assetlinks.json`, which proves the app and the site belong together. If Google signs the app for you, add the fingerprint from Play Console too, separated by a comma.
4. In Play Console, use `/privacy` as the privacy policy and `/privacy#delete` as the account deletion link. Google also expects AI apps to let people report bad output; every review has a rating and comment box, and the reports are in Admin → Quality.

**Not done yet:** no Android package has been built or submitted. That needs the live domain and your developer account.
