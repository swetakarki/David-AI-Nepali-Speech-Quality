# Nepali Speech Data Quality Pipeline

A practical demonstration of a data collection, quality assurance, and evaluation workflow. It takes raw Nepali audio, organizes it into a structured dataset, runs automated quality checks, routes flagged clips to a human review queue, and analyzes the results with SQL.

The goal is to show operational thinking: how to turn an ambiguous data-quality problem into a repeatable workflow. It is a prototype on 25 clips and the results are in [`findings.md`](findings.md).

## Why this project

David AI's public multilingual ASR benchmark ([`DAI-ASR-I18N`](https://github.com/withdavid-ai/dai-asr-i18n)) covers 21 languages—including several South Asian languages such as Bengali, Hindi, Marathi, Tamil, and Telugu—but does not currently include Nepali. I wanted to explore what public Nepali speech data exists and build a small quality evaluation pipeline for it. Working in my heritage language mirrors a realistic data-operations constraint: because I understand spoken Nepali conversationally but cannot read the script, the workflow separates audio-quality checks (which I audited by ear) from transcript sign-off (which escalates to a native reader).

## Where the data came from

- **Dataset:** OpenSLR SLR54, Large Nepali ASR training data set (https://www.openslr.org/54/).
- **License:** Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0). Attribution is required, and anything redistributed from this subset must keep the same license.
- **Citation:** Kjartansson et al., "Crowd-Sourced Speech Corpora for Javanese, Sundanese, Sinhala, Nepali, and Bangladeshi Bengali", SLTU 2018.
- **Access route:** An unofficial Hugging Face repackaging (`JeevanDai/OpenSLR54-Nepali-ASR-parquet`, tagged CC BY-SA 4.0) was streamed instead of downloading the full ~9 GB corpus. I did not verify it clip-for-clip against the official release.
- **Subset:** 25 clips, one per speaker. The sample was **stratified on purpose, not random**: 8 clips whose reference transcripts contain numerals and 17 that do not. This was done to test the numerals hypothesis in `findings.md`.
- Full source notes are in [`SOURCES.md`](SOURCES.md).

Nepali-only read speech was used. Next time, I'd like to add Nepali-English recordings of my own to study code-switching.

## How the pipeline works

Run the scripts in this order:

| Step | Script | What it does | Output |
|---|---|---|---|
| 1 | `download_sample.py` | Streams clips from the dataset into two groups (with/without numerals), one clip per speaker | `data/audio/*.flac`, `data/slr54_sample_raw.csv` |
| 2 | `build_metadata.py` | Measures durations, fills fixed columns, leaves review columns empty | `data/audio_metadata.csv` |
| 3 | `transcribe_clips.py` | Runs a pre-trained speech model (faster-whisper `small`, language forced to Nepali, CPU) on each clip. No model training. | fills `predicted_transcript` |
| 4 | `quality_check.py` | Automated checks, WER/CER, status and priority | `data/quality_results.csv` |
| 5 | `make_review_queue.py` | Exports flagged clips, worst first, with empty columns for the reviewer | `data/review_queue.csv` |
| 6 | (human) | Reviewer fills `human_reviewer`, `human_status`, `human_error_type`, `human_notes` | |
| 7 | `apply_review.py` | Validates entries, merges decisions into a separate file | `data/reviewed_results.csv` |
| 8 | `load_db.py` + `analysis.sql` | Loads results into SQLite and runs the analysis queries | `data/speech_quality.db` |

Setup: Python 3.13 in a virtual environment with `pandas`, `datasets`, `soundfile`, and `faster-whisper`. SQL runs with `sqlite3 -header -column data/speech_quality.db < analysis.sql`.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Note: The repository already contains the final data. Rerunning scripts overwrites files:
`transcribe_clips.py` replaces the predictions (rerun steps 4-7 afterwards), and
`make_review_queue.py` overwrites `review_queue.csv`, which holds the human review
decisions, so back that file up first.

## The metadata columns (`audio_metadata.csv`)

| Column | Meaning |
|---|---|
| `clip_id` | Unique ID (the dataset's utterance ID) |
| `file_path` | Where the audio file lives |
| `language_type` | Nepali, English, or Nepali-English (all `Nepali` here) |
| `duration` | Length in seconds, measured from the file |
| `speaker_id` | Anonymized speaker ID from the dataset |
| `source` | Where the clip came from |
| `reference_transcript` | The dataset's original human-written transcript, preserved unchanged |
| `predicted_transcript` | What the speech model produced |
| `review_status` | Pass, Review, or Reject |
| `error_type` | Category of issue found |
| `reviewer_notes` | Free-text observations |

`quality_check.py` adds columns such as `wer`, `cer`, `metadata_completeness`, `auto_flags`, `auto_status`, and `priority`. Raw facts (first group of columns) are kept separate from quality judgments (review columns).

## Quality checks performed

Automated, in `quality_check.py`:

1. Audio file exists and can be opened (missing or unreadable files are Rejected).
2. Required metadata fields are present; metadata completeness is scored per clip. Duplicate `clip_id`s are flagged.
3. Duration outside 1 to 15 seconds is flagged.
4. Duplicate audio is detected by hashing file contents.
5. **Word Error Rate (WER)** = (substitutions + deletions + insertions) / words in the reference. Computed with an edit-distance algorithm that also yields the counts of each error type.
6. **Character Error Rate (CER)**, the same calculation per character. Nepali endings attach to words, so a split or merged word makes WER harsh; CER is a second lens.
7. A clip is flagged for review if WER > 0.30, or if the reference contains digits and the prediction contains none.
8. Flagged clips get a review priority based on CER (for numeral clips, the lower of literal CER and CER against the unverified spelled-out reference; see Limitations): High (> 0.60), Medium (> 0.30), Low.

**Text normalization** is applied to both sides before scoring: Unicode NFC, Devanagari digits converted to regular digits, punctuation (including the Nepali danda `।`) and invisible characters such as zero-width joiners removed, spacing collapsed. Normalization does *not* convert number words to digits or the reverse, which matters for the numerals finding.

WER is not treated as the only quality signal. Metadata completeness, the automated status, and the human review outcome are tracked as separate columns.

## How human review fits in

Automated checks decide what needs a human, and human decisions are stored separately so there is an audit trail.

- **Pass:** the reference transcript matches the audio, with no significant metadata issues. *In this project a Pass requires a native Nepali reader, and the script rejects a Pass entered by anyone else.*
- **Review:** possible transcription errors, unclear audio, uncertain speaker attribution, or code-switching problems; or the reviewer cannot judge.
- **Reject:** missing, corrupted, or unusable audio.
- **Error categories:** Substitution, Deletion, Insertion, Code-switching, Audio quality, Speaker attribution, Metadata, plus one I added: Formatting (numerals).

The reviewer fills in a spreadsheet (`review_queue.csv`), `apply_review.py` checks for typos and invalid values, and merges the decisions into `reviewed_results.csv`. Each decision records who made it.

**Who reviewed:** I speak conversational Nepali but cannot read or write it, and no native reader was available. My review was therefore **listening only** (audio quality problems), on the 10 highest-priority clips. Nothing was marked Pass. This is a real constraint, and the workflow deals with it by routing transcript checks to a native reader.

## What the SQL analysis shows

Full detail and caveats are in `findings.md`. In brief, on 25 clips:

- 0 of 25 clips passed. The automated threshold flagged every clip, and 2 were rejected after listening.
- Average WER was 1.41 and average CER 0.65 (WER above 1.0 is possible because insertions count as errors).
- All 8 clips with numerals came back from the model without digits (numbers written as words). Their CER against the literal reference was far higher (1.23 vs 0.38), and lower when scored against an unverified spelled-out reference (0.65).
- No code-switching analysis was possible because no code-switched data was collected.

## Limitations

- **Tiny, non-random sample:** 25 clips, hand-stratified. Nothing here is statistically representative.
- **One model, one setup:** results describe faster-whisper `small` with the language forced to Nepali, not speech recognition in general.
- **No native-reader verification.** Reference transcripts are assumed correct (they come from a published dataset), not checked. Transcript accuracy was not independently verified for any clip.
- **The spelled-out numeral references were drafted by an AI assistant**, not verified by a native reader or confirmed by ear. Spellings may differ from standard Nepali orthography. Results that depend on them are provisional.
- **WER is saturated** (near or above 1.0 on nearly every clip), so it cannot distinguish clips well; CER is more informative here.
- **Thresholds are uncalibrated.** The 0.30 WER flag caught every clip, so on its own it does not separate good from bad with this ASR model.
- **Priority tiering used unverified spelled-out CER for numeral clips.** Ranking numeral clips by the lower of literal and spelled-out CER demoted 6 numeral clips (5 from High to Medium, 1 from Medium to Low), leaving Low-priority numeral clip `00c25a5a0e` unreviewed.
- **Error-type labels are overwritten by human labels** for reviewed clips: exactly two numeral clips (`00d614aa66`, `0061189667`) lost their `Formatting (numerals)` label to `Audio quality`, which is why the SQL count is 6 rather than 8. Auto and human labels should be separate columns.
- **Automated error categories show only the dominant edit type per clip**, not every error.
- **Length and numerals are confounded:** 6 of the 8 numeral clips fall in the 3.5-second or longer group, and the 3.5-second cut is arbitrary.

- No code-switching analysis was possible because no code-switched data was collected.

## What I would improve before scaling

1. **Compare several ASR models** and calibrate the flag thresholds against human labels, so the automated flag actually separates good clips from bad ones.
2. **Prioritize review queues on literal CER until spelled-out references are verified**, so unverified normalization drafts cannot demote clips out of the top review tier.
3. **Collect code-switched data** (with consent and a clear license) so the original question can be studied, ideally with Nepali-only clips recorded under the same conditions as a control.
4. **Handle numbers in normalization:** convert number words and digits to one form on both sides before scoring, so formatting differences stop counting as recognition errors.
6.  **Add native-reader review** with a second reviewer on a sample, to measure inter-reviewer agreement and to verify references and the numeral spellings.
7. **Sample properly:** random plus stratified draws, multiple clips per speaker to analyze speaker effects, and a larger n.
8. **Store automated and human labels in separate columns,** and log reviewer, timestamp, and time spent per clip.
9. **Replace the spreadsheet with proper review tooling** (audio playback beside the transcript, dropdown-only fields), and add schema validation at intake.

## Project structure

```text
nepali-speech-quality/
├── data/
│   ├── audio/                  # 25 FLAC clips
│   ├── slr54_sample_raw.csv
│   ├── audio_metadata.csv
│   ├── numeral_references.csv  # AI-drafted spelled-out references (unverified)
│   ├── quality_results.csv
│   ├── review_queue.csv
│   └── reviewed_results.csv
├── tools/
│   ├── inspect_results.py
│   └── play_queue.py
├── download_sample.py
├── build_metadata.py
├── transcribe_clips.py
├── quality_check.py
├── make_review_queue.py
├── apply_review.py
├── load_db.py
├── analysis.sql
├── requirements.txt
├── .gitignore
├── LICENSE
├── SOURCES.md
├── README.md
└── findings.md
```

## Attribution

Contains data from OpenSLR SLR54 (Google), used under CC BY-SA 4.0. This repository's audio subset and derived data files carry the same license and attribution.

## Licenses

- **Code:** MIT (see `LICENSE`).
- **Data in `data/`:** audio, transcripts and derived files come from OpenSLR SLR54 and are
  licensed under CC BY-SA 4.0. See `SOURCES.md` for attribution.
