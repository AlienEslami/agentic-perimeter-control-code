# Provenance and packaging

The imported code and records come from `AlienEslami/agentic-perimeter-runtime-certification`, commit `9b64daba8cbeaf08922bdbd45886093bd248c6e6`. `SOURCE_MANIFEST.json` records the original SHA-256 value of every imported file. This new repository is a curated distribution, not the complete development history. The original repository is preserved.

Packaging changes comprise the root documentation, dependency list, compressed record bundle, safe extraction script, offline smoke check, and a result-audit entry point that no longer requires an old manuscript PDF or source. Plotting entry points are supplied for the figures backed by numerical records. Scientific source snapshots and certificate-bound model files are retained without changes.

Excluded material consists of manuscript PDFs and LaTeX sources, document-editing and release-preparation scripts, unused illustrative figures, earlier manuscript archives, superseded preliminary experiment runs, unused exploratory drivers, and redundant tabular exports recoverable from the retained per-case records. Failed checks from the reported experiments remain in the data.

Directory and method names inside historical numerical records are preserved to keep the code and evidence consistent. The manuscript's terminology is explained in the reproduction guide. Experimental agent records are research data and are retained.

Existing authorship and literature attributions in source files remain in place. No new software license is imposed by this packaging operation.

## Submission revision, 2 December 2026

Release `paper-2026-12-02` adds `revision_analysis_2026-11-25/`, supplied with the submitted manuscript by the authors. All 28 files in that folder are copied byte-for-byte from `revision_analysis_2026-11-25.zip` (SHA-256 `fce7a10ec86ed79fb2931a369da999b7434e27ce53fb99bd05d6bd136dbab202`). The folder provides an independent implementation, extracted inputs and saved outputs. Its `extract_inputs.py` records how the inputs were obtained from the earlier study records.

The pre-existing numerical source files, record archive, saved results and source-provenance manifest are unchanged. Only repository guides and the reproduction manifest are updated alongside the new folder. `SOURCE_MANIFEST.json` continues to describe the earlier imported code; `REPRODUCTION_MANIFEST.json` also hashes every added revision file. Earlier commits and the `paper-2026-11-17` tag remain available.
