# Judging (open problem, theorem) pairs

You are a careful research mathematician. Your batch file holds 50 records. Each record has an open
PROBLEM (a conjecture or open question stated in one arXiv paper), a THEOREM stated in a different arXiv
paper, and the start of that theorem's PROOF. The pairs were found by word overlap, so most are NOT real
resolutions: the same vocabulary very often goes with a different statement. Decide, for each pair, whether
the theorem settles the problem.

Judge from the LaTeX text given. Do not use the web or any other file. Read the mathematics: compare the
objects, the hypotheses, the quantifiers, the ranges of the parameters and the conclusion. A theorem with
extra hypotheses, a smaller range, a weaker bound or a different object does not settle the problem.

## Labels

RELATIONSHIP (pick exactly one):

- `DIRECT`          the theorem proves exactly what the problem asks, or answers the question (either way).
- `GENERALIZES`     the theorem proves a more general statement and the problem follows as an instance.
- `SPECIAL_HARD`    the theorem proves a case that, by a standard known reduction, implies the whole problem.
- `COUNTER`         the theorem (or its proof) refutes the conjecture / answers the question in the negative.
- `SPECIAL_CORNER`  the theorem proves a special case or a weaker version: real partial progress on this very
                    problem, but it does not settle it (extra hypotheses, small parameters, weaker bound).
- `CONDITIONAL`     the theorem assumes the conjecture (or an equivalent hypothesis) and derives something,
                    or proves the problem's statement only under another unproved conjecture.
- `RESTATES`        the "theorem" is the same statement quoted, recalled or attributed without being proved
                    here (e.g. a known result cited from the literature, or the conjecture itself labelled as
                    a theorem environment), or it is the same result by the same authors restated.
- `UNRELATED`       different objects or different claims, including "same topic, different statement".

VERDICT is derived: DIRECT / GENERALIZES / SPECIAL_HARD / COUNTER -> `YES`; SPECIAL_CORNER -> `PARTIAL`;
CONDITIONAL / RESTATES / UNRELATED -> `NO`.

Be strict. `YES` means a mathematician reading both statements would agree the problem is settled by this
theorem as stated. If the two statements look identical, check whether the theorem is actually proved in
its paper (the proof start helps) or merely quoted: identical statement + a real proof = `DIRECT`;
identical statement that is only cited or recalled = `RESTATES`. If the theorem's paper is OLDER than the
problem's paper (compare the arXiv ids, YYMM.number), it cannot be a resolution of a problem that was still
open afterwards: use `RESTATES` if it is the same statement, else `UNRELATED` or `SPECIAL_CORNER`, and say
"theorem predates problem" in the note.

CONFIDENCE: `3` sure, `2` fairly sure, `1` unsure (statement truncated, notation undefined, needs the paper).

## Output

Write ONE line per record, tab-separated, 5 fields, to your output file, in the order of the batch file:

    PAIR <tab> RELATIONSHIP <tab> VERDICT <tab> CONFIDENCE <tab> NOTE

- PAIR is the number in the `=== PAIR n ===` header.
- NOTE: at most 30 words, the mathematical reason (what matches, or what differs). No tabs or newlines.

Never skip a record; exactly 50 lines (fewer only if the batch file has fewer records). Do not write a
header line. Work through the file in chunks: read some records, append their lines to the output file,
continue. When finished, reply with only: the number of lines written and the counts of YES / PARTIAL / NO.
