---
title: Privacy
description: What Health Data Guides records when you read it, and what it does not.
template: splash
---

Health Data Guides has no accounts, no forms, no advertising and no cookies, and your reading progress never leaves your browser. It counts page views without identifying anyone, and the company that hosts it keeps standard server logs. This page explains both, and what stays in your own browser.

## Page view counts

The site uses [Cloudflare Web Analytics](https://www.cloudflare.com/web-analytics/) to count how often each page is read, so we can see which guides are useful and which need work. Each page loads a small script from Cloudflare that reports the page view. Cloudflare says the service does not use cookies or local storage to count visitors, and does not fingerprint people by their IP address, browser details or anything else.

A page view report includes:

- the page address, without any query string;
- the site you came from, if your browser sends it;
- your approximate country, and your browser, operating system and type of device;
- how fast the page loaded.

We see these only as totals, such as "120 page views of this page yesterday, 30 of them from search engines". We cannot see who you are, or follow one reader from page to page.

We keep a copy of the daily totals per page, so the history is not lost when Cloudflare deletes older data. For readers who arrive from another site, the copy keeps only that site's name, not the address of the page they came from. We may one day publish totals per guide, such as the number of readers. How Cloudflare handles the data it receives is set out in [Cloudflare's privacy policy](https://www.cloudflare.com/privacypolicy/).

You can block the script with a content blocker; the site works exactly the same without it.

## Hosting

The site is hosted on [GitHub Pages](https://docs.github.com/en/pages). GitHub records visitors' IP addresses in its server logs for security purposes, as it does for every GitHub Pages site. We cannot see those logs. See the [GitHub Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

## What stays in your browser

- **Search** runs entirely in your browser. What you type is never sent anywhere.
- **Reading progress**: the pages you have opened and marked as done, and the last page you read, are saved in your browser's local storage. They are never sent to us or anyone else. The [Your progress](/progress/) page shows them and can clear them. If you move your progress to another device with its link or code, the list of finished pages travels in the part of the link after “#”, which browsers do not send to websites; the site removes it from the address bar as soon as the page opens. A backup file stays wherever you save it.
- **Light or dark theme**: your choice is saved in your browser's local storage, so the site remembers it. It is never sent to us.
- **Sidebar state**: which sidebar sections are open, and how far the sidebar is scrolled, are kept in your browser's session storage while you move between pages, and cleared when you close the tab.
- **Fonts, images and diagrams** are served from this site. Nothing is loaded from other sites except the Cloudflare script above.

## Links and examples

Links to other sites, including "Edit page" links to GitHub, take you to sites with their own privacy policies.

Some examples in the guides send requests to public test servers, such as the HAPI FHIR test server, tx.fhir.org and the DHIS2 demo. Anything you send to them is visible to their operators and often to everyone, so **never send real patient data or other personal information to a test server**. Each guide's Sources page lists the terms of the servers it uses.

## Questions

Open an [issue on GitHub](https://github.com/samhq/guides/issues) if you have a question about this page. If the site starts recording anything new, this page will say so first.
