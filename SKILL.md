---
name: whatsapp-detect
description: Detect phone-bearing WhatsApp contact paths in web pages and return reviewable evidence. Use when an agent needs to distinguish a real chat route from a brand mention, share link, or unreadable page.
---

# whatsapp-detect

Run `whatsapp-detect <url-or-html-file>`.

- Exit `0` means the result is `yes` or `no`.
- Exit `2` means the result is `unclear` or the input could not be read.
- Treat `unclear` as a human-review state; do not convert it to `no`.

Read the JSON evidence before making a routing decision. The detector is intentionally low-volume and does not send messages or bypass bot checks.
