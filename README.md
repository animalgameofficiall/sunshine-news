# Sunshine News

Local English and Turkish positive news reader with editorial approval. Run Baslat.cmd on Windows with Python 3.11–3.13 and curl.exe. First run installs requirements and downloads the OPUS-MT English–Turkish model (~240 MB). Keep the console open. Only loopback is supported. The editor has no authentication.

- Reader http://127.0.0.1:8765/
- Editor http://127.0.0.1:8765/editor

The server scans Good News Network, The Better India, Happy Eco News and The Optimist Daily on startup and every six hours. It checks up to 30 feed entries per source. Refresh the editor after the first scan. Entries are deduplicated by URL. Review tone, facts, translation and reproduction permissions before publishing. Third-party embeds and unsupported image hosts are excluded.

## Languages

English is the original. Auto mode uses the Istanbul time zone or Turkish browser locale, with English elsewhere. No GPS or IP lookup. The footer language preference is stored in localStorage. Turkish articles use local CTranslate2 inference and a paragraph cache. First access can be slow. Open the editor in the desired language to correct that version. Publication status is shared across languages. Review saved Turkish overrides again after changing English content.

## API

GET /api/news and /api/news/{id} default to English. Append ?lang=tr for Turkish. The language field identifies the returned text. Category keys are stable Turkish strings with localized interface labels. photos[].after counts preceding paragraphs. /haber/{id} is the reader route.

Local news.json, images/, models/ and translations/ are excluded from Git. Back up local data separately. New installations start empty.


The English wordmark is Sunshine News and the Turkish wordmark is Gün Işığı Haber. Use the language selector at the bottom of any page.

Translation runs locally with [OPUS-MT TC Big EN-TR](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-tr) using the [CTranslate2 conversion](https://huggingface.co/VoragoStudios/gct-opus-mt-tc-big-en-tr-ct2). The installer pins a revision and checks the model binary SHA-256. No weights, downloaded news, translations or images are distributed in this repository. Machine translation can misstate names, numbers or context. Check stories before publication.
