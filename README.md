# whatsapp-detect

[![tests](https://github.com/Ravishankerchaturvedi/whatsapp-detect/actions/workflows/tests.yml/badge.svg)](https://github.com/Ravishankerchaturvedi/whatsapp-detect/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

**Find real WhatsApp contact paths in web pages, with evidence you can review and without mistaking a share button for a chat route.**

## Problem

A page can mention WhatsApp, show a share link, or load a chat widget without giving visitors a usable contact path. `whatsapp-detect` makes that distinction explicit: it checks phone-bearing chat URLs, configured widgets, labelled numbers, a contact page, and a bounded set of same-origin JavaScript bundles. It reports `yes`, `no`, or `unclear` rather than guessing when a page is blocked or too thin to read.

## Install

Python 3.10 or newer. The runtime uses only the standard library; `pytest` is used for tests.

```bash
pip install -e .[test]
```

## Quickstart

Run the included fixture, which uses a public URL shape documented in [docs/index.html](docs/index.html):

```bash
whatsapp-detect examples/site-with-chat.html
```

Real output from that command (run on 2026-12-11):

```
{
  "evidence": [
    "link: https://wa.link/coffee (examples/site-with-chat.html)"
  ],
  "pages": {
    "examples/site-with-chat.html": {
      "error": null,
      "state": "thin"
    }
  },
  "status": "yes"
}
```

For a live page, pass its HTTP(S) URL. The tool makes one bounded page request, and only follows a discovered contact page or same-origin scripts when needed.

## How it works

The detector recognises phone-bearing `wa.me`, `api.whatsapp.com`, `web.whatsapp.com`, and `whatsapp://` chat paths, plus non-share `wa.link` paths. It also recognises known widget markers only when a phone is configured, and visible numbers only when they are labelled WhatsApp. Pages that return an error, contain a bot-check marker, or have fewer than 500 readable characters are `unclear` unless positive evidence was found.

The output keeps the source URL and a short evidence string for each positive finding. It never submits a message, bypasses a CAPTCHA, or crawls beyond 20 same-origin JavaScript bundles.

## Use it with AI agents

Run it before an agent decides whether a site has a contact-ready WhatsApp path. Exit code `0` means the result is `yes` or `no`; exit code `2` means the result is `unclear` or the input could not be read. Agents should treat `unclear` as a review queue, not as a negative result.

```text
$ whatsapp-detect examples/site-with-chat.html >/dev/null; echo $?
0
$ whatsapp-detect examples/__not_a_real_file__.html >/dev/null; echo $?
2
```

## Limits

- HTML is inspected as delivered; this is not a full browser and cannot execute client-side rendering.
- A widget is positive only when its page source carries a recognisable configured number; custom integrations may be missed.
- A readable page without evidence is `no`, but a blocked or thin page is `unclear`.
- The detector does not validate whether a discovered number is reachable or consented to receive messages.

## About

Built by Ravi Shanker Chaturvedi at RAD Media, Mumbai. This comes from distilling a low-volume website contact audit into a generic, inspectable tool; we build AI systems for growing businesses. Questions, bugs or a custom build: open an issue.

## License

Code is available under the [MIT License](LICENSE). Documentation is available under [CC BY 4.0](LICENSE-CC-BY-4.0).
