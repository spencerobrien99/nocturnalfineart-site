# Deploying nocturnalfineart.com (GitHub Pages + Squarespace DNS)

Every remaining step changes something outside this computer, so each needs your go-ahead. Work through them in order.

## Status (21 Nov 2026)

| Item | State |
|---|---|
| Production build in `public/` | **Done.** Endpoint `https://formspree.io/f/mjywabkr`, email `inquiries@nocturnalfineart.com`, CNAME `nocturnalfineart.com`. Checker passes `--require-production`. |
| Live form test | **Done.** One labelled submission ("TEST LEAD - NFA go-live check", 2026-11-21T17:04:23Z) was accepted by Formspree (HTTP 200, `ok: true`). Inbox delivery not yet confirmed: owner to check. |
| GitHub repository | `spencerobrien99/nocturnalfineart-site` (public) holds the site source. Pages is **not enabled**, and the deploy workflow has not been run. |
| Email forwarding for `inquiries@` | Rule added. MX `mxa/mxb.mailgun.org`, SPF `include:mailgun.org`, and DMARC `p=reject` are published. End-to-end delivery not yet confirmed: send one test email to the address and check the destination inbox. |
| Formspree "Restrict to Domain" | Appeared off at the 21 Nov test (a `localhost` submission was accepted). Turn it on and recheck after launch. |
| DNS | Unchanged: still the Squarespace Defaults. |

## Current DNS (read from public DNS, 21 Nov 2026)

| Record | Value now | Meaning |
|---|---|---|
| `@` A | 198.185.159.144, 198.185.159.145, 198.49.23.144, 198.49.23.145 | Squarespace Defaults (parking page) |
| `www` CNAME | ext-sq.squarespace.com | Squarespace Defaults |
| `@` TXT | `v=spf1 include:mailgun.org ~all` | Added by Squarespace email forwarding. Keep it. |
| MX | 10 mxa.mailgun.org, 10 mxb.mailgun.org | Squarespace email forwarding. Keep it. |
| `_dmarc` TXT | `v=DMARC1; p=reject; …` | Added by forwarding. Keep it. |
| Name servers | ns-cloud-a1…a4.googledomains.com | Squarespace-managed DNS (inherited from Google Domains). Don't change. |

## 1. Accounts and services (free; you set these up)

### 1a. Email forwarding: `inquiries@nocturnalfineart.com`
Squarespace includes forwarding at no cost for domains it manages (up to 100 aliases).
1. Squarespace → **Domains** → `nocturnalfineart.com` → **Email** → **Email Forwarding** → **Add rule**.
2. Forward from `inquiries`, and forward to the inbox you read (a real mailbox, not another forwarder).
3. Click the verification link Squarespace emails to that inbox. Forwarding starts within 24–48 hours.
4. Squarespace adds its own MX, SPF, and DMARC records for this (now published). Keep them when changing the web records.

### 1b. Inquiry form: Formspree
1. The form exists. Check that its notification email goes to a mailbox that works today. Until forwarding is live, `inquiries@nocturnalfineart.com` is not one.
2. In the form's settings, turn on **Restrict to Domain** with `nocturnalfineart.com` and keep the honeypot (`_gotcha`).
3. Endpoint: `https://formspree.io/f/mjywabkr` (already built into `public/`).
4. **Quota:** the free plan allows 50 submissions a month per account. Watch the quota emails.

### 1c. GitHub repository
1. Created: `spencerobrien99/nocturnalfineart-site`, public. GitHub Pages is free for public repositories.
2. The repository contains only the public site (`public/`), the deploy workflow, and the checker. No inventory data, costs, or tools.

## 2. Verify the domain with GitHub (do this before DNS points at GitHub)

Verifying stops anyone else's GitHub account from claiming the domain.
1. GitHub → your avatar → **Settings** → **Pages** → **Add a domain** → enter `nocturnalfineart.com`.
2. GitHub shows a TXT record. Add it in Squarespace (step 3, record T1) and click **Verify** once it has propagated.

## 3. Squarespace DNS changes (exact)

Squarespace → **Domains** → `nocturnalfineart.com` → **DNS** → **DNS Settings**.

1. **Delete the "Squarespace Defaults" preset** with its trash icon. The domain can't point elsewhere while it exists, and preset records can't be edited, only deleted. The parking page goes offline at this point.
2. Under **Custom records** → **Add record**, add each record below (re-enter your password or 2FA when asked):

| # | Type | Host / Name | Data / Value | Notes |
|---|---|---|---|---|
| T1 | TXT | `_github-pages-challenge-spencerobrien99` | *(value shown by GitHub in step 2)* | Domain verification. Keep it permanently. |
| A1 | A | `@` | `185.199.108.153` | GitHub Pages |
| A2 | A | `@` | `185.199.109.153` | GitHub Pages |
| A3 | A | `@` | `185.199.110.153` | GitHub Pages |
| A4 | A | `@` | `185.199.111.153` | GitHub Pages |
| Q1 | AAAA | `@` | `2606:50c0:8000::153` | IPv6 (optional, recommended) |
| Q2 | AAAA | `@` | `2606:50c0:8001::153` | |
| Q3 | AAAA | `@` | `2606:50c0:8002::153` | |
| Q4 | AAAA | `@` | `2606:50c0:8003::153` | |
| W1 | CNAME | `www` | `spencerobrien99.github.io` | No trailing path. GitHub redirects www to the apex. |

3. **Keep** the MX records, the `@` SPF TXT record, and `_dmarc` TXT. They carry the email forwarding.
4. **Do not add** any other A, AAAA, or ALIAS record on `@`, or any wildcard (`*`) record. Extra apex records block the HTTPS certificate.

Check propagation (24–48 hours worst case):
```
dig nocturnalfineart.com +noall +answer -t A        # the four 185.199.x.153 addresses only
dig www.nocturnalfineart.com +noall +answer -t CNAME  # spencerobrien99.github.io.
dig _github-pages-challenge-spencerobrien99.nocturnalfineart.com +noall +answer -t TXT
```

## 4. Push (from this computer, after approval)

The production build is already committed. To rebuild after inventory changes:
```
cd ~/projects/nfa-ops && python3 -m nfa run --refresh
NFA_FORM_ENDPOINT=https://formspree.io/f/mjywabkr NFA_SITE_EMAIL=inquiries@nocturnalfineart.com \
  NFA_SITE_DOMAIN=https://nocturnalfineart.com python3 -m nfa.site --out ~/projects/nfa-site/public --production
cd ~/projects/nfa-site && python3 tools/check_public.py --require-production   # must print 0 problem(s)
git add -A && git commit -m "Rebuild"
```
To push a rebuild:
```
cd ~/projects/nfa-site
python3 tools/check_public.py --require-production
git push origin main             # does not publish; the deploy workflow is manual
```

A production build refuses to run without the Formspree endpoint and email, and the checker refuses a preview build.

## 5. GitHub Pages settings

1. Repository → **Settings** → **Pages** → **Build and deployment** → Source: **GitHub Actions**.
2. **Custom domain:** `nocturnalfineart.com` → **Save**. Wait for "DNS check successful". (With an Actions deployment, GitHub uses this setting; the `CNAME` file in `public/` is harmless.)
3. **Deploy:** Repository → **Actions** → "Deploy nocturnalfineart.com to GitHub Pages" → **Run workflow**. The workflow is manual-only: pushing never publishes. It runs the checker first and stops on any problem.
4. Once the certificate is issued (minutes to a day), tick **Enforce HTTPS**.

## 6. After launch: verify

- https://nocturnalfineart.com and https://www.nocturnalfineart.com both load (www redirects), with a valid certificate.
- Send one labelled test inquiry ("TEST LEAD - go-live check") and confirm it reaches the inbox and Formspree.
- `python3 tools/check_public.py --require-production` still passes on `main`.

## Rollback

- **Site:** re-run the workflow on an earlier commit, or untick Pages to take the site down.
- **DNS:** delete records A1–A4, Q1–Q4, and W1, then re-add the Squarespace Defaults preset (DNS → **Add preset** → **Squarespace defaults**).

## Sources

- GitHub Docs: [Managing a custom domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site), [Verifying your custom domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages), [Securing your site with HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https)
- Squarespace: [DNS records for web hosting](https://support.squarespace.com/hc/en-us/articles/31119879125645-DNS-records-for-web-hosting), [Point a Squarespace domain to another site](https://support.squarespace.com/hc/en-us/articles/215744668-Pointing-a-Squarespace-domain), [Email forwarding with a Squarespace domain](https://support.squarespace.com/hc/en-us/articles/19000909092237-Email-forwarding-with-a-Squarespace-domain)
