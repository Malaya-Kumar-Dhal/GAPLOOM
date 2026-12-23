# Genuine limitations

- The sandbox denies loopback client connections, so real browser verification could not be completed here. In-process API tests passed.
- Pillow, pypdf, and faster-whisper are bundled. Tesseract must be installed on the target Windows machine by the setup script; the language data is bundled. A machine without that executable reports OCR unavailable.
- Local Whisper small produced WER 0.211 on one human Hindi clip and 0.826 on a Hindi-English clip in this limited evaluation. It is not reliable enough for unconfirmed field readings. Odia speech was not evaluated.
- Browser speech recognition and text to speech vary by browser, device, installed voices, and potentially vendor services. The local Whisper path does not send evidence to a cloud provider.
- The graph uses actual task data with pan, zoom, and selection; large graphs lack clustering and advanced filters.
- The recommendation engine is a deterministic weighted heuristic. No learned information gain or multi-requirement optimization is claimed.
- No professional safety determination is made. Qualified reviewers retain responsibility.
- Public hosting needs authentication, TLS, rate limits, upload scanning, and privacy review.
