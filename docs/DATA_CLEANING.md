# Cleaning transcripts

Pass UTF-8 bytes and a filename to app/parsing/readers.py. The reader checks byte size and extension, strips path components and replaces unsafe filename characters. It does not save uploads.

- TXT and subtitle readers accept a timestamp prefix, a speaker followed by colons, VTT voice tags, or a speaker with a parenthesized timestamp. A standalone speaker header covers only the immediately following utterance. Cue times, indexes and other unlabelled lines are dropped. CSV requires speaker,text in order.
- clean.py collapses label whitespace, trims colons and normalizes case. Only supply alias mappings after identity confirmation. Distinct people with identical labels must be relabelled before import.
- Remove known bracketed stage cues, collapse whitespace and reduce repeated um, uh, matlab and basically to one occurrence. Preserve Hindi and English without translation. Keep the original spoken span separately for evidence.
- Merge adjacent turns by label while keeping segment boundaries. Filter by the explicit opt-in list before rules run. Empty consent yields no points.
- Treat text as data. Labels are supplied by the host and cannot authenticate who spoke. Check them manually.

Run tests/test_parsing.py for examples. Rules classify one point per segment and deduplicate by meeting, speaker and whitespace/case-normalized quote. They cannot reliably parse compound sentences, corrections or implied commitments.
