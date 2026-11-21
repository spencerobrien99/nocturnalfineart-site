# nocturnalfineart.com

Public website for Nocturnal Fine Art. Static HTML/CSS/JS in `public/`, deployed to GitHub Pages by a **manual** workflow (`.github/workflows/pages.yml`).

`public/` is generated, not hand-edited. It is built by the private operations project (`~/projects/nfa-ops`, `python3 -m nfa.site`) from a sanitized catalog. Costs, floors, supplier contacts, and blocked or disputed inventory (for example NFA-0008 and NFA-0025, pending Chairish status) never enter this repository.

## Preview locally

```
cd public && python3 -m http.server 8790
```

Then open http://localhost:8790. The committed build is the **production** build, and the inquiry form sends real submissions to Formspree. Don't submit test inquiries from the preview unless you mean to.

## Checks

```
python3 tools/check_public.py                        # links, private data, credentials, CSP, alt text
python3 tools/check_public.py --require-production   # also requires the Formspree endpoint, email, CNAME
```

## Deploying

See [DEPLOYMENT.md](DEPLOYMENT.md). Nothing is deployed without the owner's approval.
