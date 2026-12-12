# Findings: Nepali speech quality prototype

**Read this first:** 25 clips, hand-stratified, one speech model, no native-reader verification. These are descriptive observations from a small sample, not statistically representative results. Each section separates what was **observed** from what is **interpretation** or **untested**.

## Setup in one paragraph

25 Nepali clips from OpenSLR SLR54 (one per speaker): 8 whose reference transcripts contain numerals and 17 that do not, chosen on purpose to study numerals. Transcripts were generated with faster-whisper `small` (language forced to Nepali). Each clip was scored with WER and CER after text normalization, given an automated status, and the 10 highest-priority flagged clips got a listening-only review by the operator (who cannot read Nepali). No native reader reviewed any clip.

## Observed results

| Measure | Result |
|---|---|
| Clips | 25 (all Nepali) |
| Automated Pass | 0 of 25 (0%) |
| Final status | 0 Pass, 23 Review, 2 Reject |
| Reviewed by a human | 10 of 25 (all 4 High-priority, 6 of 10 Medium); 15 not yet reviewed |
| Average WER | 1.41 |
| Average CER | 0.65 |
| Total word-level errors | 79 substitutions, 0 deletions, 35 insertions |
| Highest WER | 2.0 on three clips |
| Metadata completeness | 1.0 for all clips; 0 duplicate audio files |
| Labeled error categories (clips) | Substitution 22, Formatting (numerals) 6, Audio quality 3; Insertion, Deletion, Metadata, Speaker attribution, Code-switching 0 |

Notes on reading this table:
- WER above 1.0 is possible because insertions count as errors. Nearly every clip is at or above 1.0, so WER is **saturated** and separates clips poorly here.
- The automated flag (WER above 0.30) caught every clip, so with this ASR model it did not distinguish good from bad clips. The priority tiers (based on CER) were needed to order the review queue.
- Error-category counts show only the dominant edit type per clip, so insertions appear in the totals (35) but not as a category. For human-reviewed clips, the human label replaced the automated one: exactly two numeral clips (`00d614aa66` and `0061189667`) lost their automated `Formatting (numerals)` label when labeled `Audio quality` during listening review, which is why the count is 6 rather than 8.
- Priority ranking for numeral clips used the lower of literal CER and CER against the unverified spelled-out references. That demoted 6 numeral clips (5 from High to Medium, and 1 from Medium to Low), leaving Low-priority numeral clip `00c25a5a0e` outside the top-10 listening pass.
- The 3 "Audio quality" labels and the 2 Rejects came from the listening-only review.
- 0 Pass is accurate but should not be read as "all clips are bad": Pass requires a native-reader check, which did not happen.

## Hypothesis: numerals

**Original question (dropped):** does Nepali-English code-switching create extra transcription challenges compared with Nepali-only speech? This could not be tested, because the dataset is Nepali-only and no code-switched recordings were collected. The code-switching query returns 0 clips and 0 flags, which reflects missing data, not a finding.

**Replacement hypothesis:** clips whose reference transcripts contain numbers have a higher error rate than clips without numbers, and much of that gap comes from digit-vs-word formatting rather than mishearing.

### Observed

| Group | Clips | Avg WER | Avg CER | Avg CER vs spelled-out reference* |
|---|---|---|---|---|
| No numerals | 17 | 1.41 | 0.38 | n/a |
| Has numerals | 8 | 1.40 | 1.23 | 0.65 |

\*Based on spelled-out references drafted by an AI assistant. Not verified by a native reader or confirmed by ear. See below.

- **All 8 numeral clips** came back from the model with no digits at all; numbers were written as words. For example, the reference `तर श्री ५ बाट` came back as `तो रस्टी पाच बाटा`, and `४ ओभरमा १ सय ३२` as `च्यार अवर मा एक साई बतिस`.
- **WER did not differ** between the groups (1.40 vs 1.41). It cannot show an effect when nearly every clip is already at or above 1.0.
- **CER was much higher** for numeral clips on the literal reference (1.23 vs 0.38). Part of this is arithmetic: one digit is one character, while the spelled-out word is several.
- **Sensitivity checks:** Excluding the 2 rejected clips (one of which is a numeral clip with cut-off audio), mean CER is 1.31 for numeral clips (n=7) vs 0.34 for non-numeral clips (n=16), and 0.68 against the spelled-out reference. Because one garbled outlier (`00a03a6d0a`, CER 3.0) pulls the means up, medians are also informative. Across all 25 clips, median CER for numeral clips is 1.16 literal and 0.46 spelled-out, vs 0.29 for non-numeral clips—making the remaining post-normalization gap smaller than the means suggest.

### Suggestive, not confirmed

- Scoring numeral clips against a spelled-out reference lowered their average CER from 1.23 to 0.65 (and median from 1.16 to 0.46), which is consistent with formatting explaining a large share of the gap. This depends entirely on spelled-out references that nobody on this project verified, so it should be treated as provisional.
- The remaining gap (0.65 vs 0.38 mean; 0.46 vs 0.29 median) could reflect real difficulty with numbers, spelling differences in the drafted references, or something else about these particular clips. The data cannot separate these explanations.

### Not shown

- That numeral clips have higher **WER**. They did not.
- That the effect generalizes beyond this model, this sample, or this stratified selection (8 vs 17 chosen to include numerals, not random).

## Secondary check: short vs long clips

| Group | Clips | Avg WER | Avg CER |
|---|---|---|---|
| Under 3.5 s | 10 | 1.33 | 0.54 |
| 3.5 s or longer | 15 | 1.46 | 0.73 |

Observed: slightly lower error on the shorter clips. However, the 3.5-second cut is arbitrary, the groups are small, and length is confounded with numerals: 6 of the 8 numeral clips fall in the 3.5 s or longer group. Among non-numeral clips alone, CER is 0.33 (3.5 s or longer, n=9) vs 0.43 (shorter, n=8), so the higher CER in the longer group appears to come from the numeral clips, and CER shows no length effect among the others. No conclusion is drawn about clip length.

## What this suggests operationally (interpretation)

- An automated threshold that flags 100% of clips is not a filter. Before scaling, thresholds need calibrating against human labels, and review capacity should be spent in priority order.
- A scoring artifact (digits vs words) can make a subset of clips look worse than they are and inflate the review queue. Normalizing numbers before scoring, and tracking formatting errors as their own category, would separate those cases from recognition errors.
- Review needs the right people. Listening-only review can catch audio problems but cannot validate transcripts, so the workflow needs a native-reader step before any clip is labeled Pass.

## Caveats

- 25 clips, hand-stratified, one speaker each; no statistical testing was done.
- One model and one configuration (faster-whisper `small`, Nepali forced).
- Reference transcripts come from a public dataset and were assumed correct, not checked.
- Human review was limited to 10 clips and to audio quality by a non-reader of Nepali.
- Spelled-out numeral references are unverified AI drafts; 0 of 8 were confirmed by ear.
- Review priority for numeral clips used the lower of literal and spelled-out CER, demoting 6 numeral clips before the spelled-out references were verified.

## Next steps

1. Have a native Nepali reader verify the references and the spelled-out numerals, and review the remaining 15 queued clips.
2. Prioritize review queues on literal CER until spelled-out references are verified.
3. Normalize numbers on both sides and re-score, to measure the formatting effect directly.
4. Re-run with larger samples, random plus stratified draws, and at least one additional ASR model.
5. Collect consented, licensed Nepali-English recordings plus a Nepali-only control recorded under the same conditions, to actually test code-switching.
