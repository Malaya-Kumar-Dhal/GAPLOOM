# Evaluation report

Executed `python evaluation.py` against four independently specified synthetic database cases. **4/4 passed** for expected evidence debt, contradiction presence, and top recommended requirement. The latest measured snapshot execution times are recorded per case in `evaluation-results.json`. These are local in-process timings, not end-to-end latency.

The active heuristic selected a different first requirement from a sequential checklist in 2 of 4 cases. This comparison measures ordering only; it does **not** establish fewer collection steps or better task outcomes. Full case-level outputs are in `evaluation-results.json`.

No broad OCR precision/recall, image quality accuracy, model cost, or unseen-pack generalization metric was measured. The small fixture checks below do not establish general performance.

## Measured media evaluation

The local run in `media-results.json` used generated gauge images with independently specified labels, a generated PDF, a synthetic English speech clip, a noise-only clip, and two human Hindi recordings with dataset transcripts. The readable image scored **1394.8** on the Laplacian blur heuristic and the blurred image **0.8**; both matched their expected quality class. Tesseract found **2/2 required fields** (`PX-17`, `4.0`) in the readable image and none in the blurred image. pypdf extracted the expected asset and pressure lines.

Local faster-whisper small detected no speech in the noise clip. Word error rate from the supplied reference sentences was **0.211** on the Hindi clip and **0.826** on the Hindi-English clip. The synthetic English clip scored **0.667 WER** under exact word matching because the reference spells “P X seventeen” while the model writes “PX17” and converts “four point zero” to “4.0”; the semantic value was captured, but the exact metric remains reported. These samples are far too small to establish general language accuracy. The code-mixed result is a material failure case.
