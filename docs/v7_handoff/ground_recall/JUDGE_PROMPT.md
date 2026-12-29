# Prompt of the grounding-recall judges

Four agents (Claude Sonnet 5.5, general-purpose subagents of a Claude Code session, 2026-12-25), one per batch
`b` = 1..4, each received the text below, with its own batch number. The text is copied from the session's record;
only the working folder is replaced by `<work>` and the batch number by `<b>`. `concept_index.tsv` is written by
`make_batches.py`.

---

You are an annotator for a recall study of a concept linker. Work only with the two files named below; do not look at any other file in that folder (in particular never open sample.json, which holds the answers being tested) and do not use the web.

Files:
- <work>/batch_<b>.txt : 25 nodes (statements from arXiv papers, LaTeX), each headed "=== NODE k ===".
- <work>/concept_index.tsv : 17,023 concepts of a "foundation graph" built from 30 undergraduate/early-graduate textbooks and ProofWiki. Tab-separated columns: id, name, term, aliases, kind, sources, start of the definition. It is 4 MB: never read it whole; search it with grep (e.g. `grep -i -P "\tabelian group" file | head`, `grep -i "hilbert space" file | cut -c1-300 | head -20`). Try variants: singular/plural, adjective vs noun ("bijective"/"bijection"), with and without hyphen, a named result with and without the possessive ("Hall's theorem", "Hall theorem", "Marriage theorem").

Task, for each of the 25 nodes:
1. Read the node text and list every mathematical notion or named result that the text USES or NAMES in words and that a textbook or reference work would define: e.g. "compact", "Hilbert space", "Sylow subgroup", "random variable", "Cauchy-Schwarz inequality", "eigenvalue". Include notions written as words in the prose; ignore pure symbols/formulas with no word for the notion, ignore non-mathematical words, and ignore terms that the paper itself is only now introducing as new paper-specific notions with no standard meaning.
2. For each notion, search the index and decide whether it contains a concept for that notion IN THE SENSE THE NODE MEANS. If several concepts share the term (homonyms, e.g. "complete" graph vs metric space; "distribution function" in probability vs physics), choose the one whose definition matches the sense in the node, or none if none matches. A close-but-different notion is not a match.
3. Mark each notion as basic=true if it is everyday mathematical vocabulary that almost any technical paper uses (set, function, number, integer, sequence, sum, equation, map, element, matrix, vector, graph in the sense of a plot, ...), else basic=false.

Write the result to <work>/judge_<b>.json as a JSON list with one object per node:
{"node": <k as in the header>, "notions": [{"notion": "<words as in the node>", "concept_id": "<C1234 or null if the index has no concept for this sense>", "concept_name": "<name column or null>", "basic": true|false, "note": "<optional, short: e.g. homonym resolved, only a close variant exists>"}]}
A node with no such notion gets an empty list. Be thorough: missing a notion that is in the text is the main error to avoid, and so is assigning a concept in the wrong sense. Verify every concept_id you write actually appears in the index with that name. When done, validate that the file parses as JSON and has 25 entries, and reply with one line: the number of nodes, the total number of notions, and how many have a concept_id.
