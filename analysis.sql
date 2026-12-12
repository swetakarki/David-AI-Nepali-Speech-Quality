-- analysis.sql: questions about the Nepali speech quality sample.
-- Data: one table called "clips", one row per recording.
-- "auto_status" is the script's verdict; "review_status" is the final status
-- after any human decision. Sample size is 25, so read everything as descriptive.

-- Q1. What percentage of recordings passed quality checks?
-- COUNT(*) counts rows; SUM(condition) counts rows where the condition is true.
-- We check both the automated status and the final (post-human) status.
SELECT
  COUNT(*) AS total_clips,
  SUM(auto_status = 'Pass') AS auto_pass,
  ROUND(100.0 * SUM(auto_status = 'Pass') / COUNT(*), 1) AS auto_pass_pct,
  SUM(review_status = 'Pass') AS final_pass,
  ROUND(100.0 * SUM(review_status = 'Pass') / COUNT(*), 1) AS final_pass_pct,
  SUM(review_status = 'Reject') AS final_reject
FROM clips;

-- Q2. Which language types have the most transcription issues?
-- GROUP BY makes one result row per language type.
-- In this sample every clip is 'Nepali', so there is only one row.
SELECT
  language_type,
  COUNT(*) AS clips,
  SUM(auto_status <> 'Pass') AS flagged_clips,
  ROUND(AVG(wer), 2) AS avg_wer,
  ROUND(AVG(cer), 2) AS avg_cer
FROM clips
GROUP BY language_type;

-- Q3. What are the most common error categories?
-- error_type can hold several categories in one cell (e.g. "Substitution; Formatting (numerals)"),
-- so LIKE '%word%' checks whether a category appears inside the text.
-- Note: for clips a human labelled with an error type, the human label replaced the automated one.
-- Categories with 0 are listed on purpose: they show which parts of the taxonomy had no data.
SELECT 'Substitution' AS error_category, SUM(error_type LIKE '%Substitution%') AS clips FROM clips
UNION ALL SELECT 'Insertion', SUM(error_type LIKE '%Insertion%') FROM clips
UNION ALL SELECT 'Deletion', SUM(error_type LIKE '%Deletion%') FROM clips
UNION ALL SELECT 'Formatting (numerals)', SUM(error_type LIKE '%Formatting (numerals)%') FROM clips
UNION ALL SELECT 'Audio quality', SUM(error_type LIKE '%Audio quality%') FROM clips
UNION ALL SELECT 'Metadata', SUM(error_type LIKE '%Metadata%') FROM clips
UNION ALL SELECT 'Speaker attribution', SUM(error_type LIKE '%Speaker attribution%') FROM clips
UNION ALL SELECT 'Code-switching', SUM(error_type LIKE '%Code-switching%') FROM clips
ORDER BY clips DESC;

-- Q4. How many recordings require human review, and how much has been done?
-- Only clips the automation flagged (not Pass) enter the queue.
-- human_reviewed = 1 means the operator listened; the rest are still waiting.
SELECT
  priority,
  COUNT(*) AS clips_in_queue,
  SUM(human_reviewed = 1) AS operator_reviewed,
  SUM(human_reviewed = 0) AS not_yet_reviewed
FROM clips
WHERE auto_status <> 'Pass'
GROUP BY priority
ORDER BY CASE priority WHEN 'Reject' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;

-- Q4b. Final status of every clip: how many still need a native reader?
SELECT review_status, COUNT(*) AS clips
FROM clips
GROUP BY review_status;

-- Q5. Which recordings have the highest WER?
-- ORDER BY ... DESC sorts biggest first; LIMIT 5 keeps the top five.
-- WER can exceed 1.0 because insertions count as errors too.
SELECT clip_id, ROUND(wer, 2) AS wer, ROUND(cer, 2) AS cer, has_numeral, duration
FROM clips
ORDER BY wer DESC
LIMIT 5;

-- Q6. Are there recurring issues with Nepali-English code-switching?
-- This sample has no code-switched clips, so this should return zeros.
-- The query is kept so it works unchanged once such data is added.
SELECT
  SUM(language_type = 'Nepali-English') AS code_switched_clips,
  SUM(error_type LIKE '%Code-switching%') AS code_switching_flags
FROM clips;

-- Q7. HYPOTHESIS: do clips with numerals score worse than clips without?
-- avg_cer_vs_spelled_out uses my UNVERIFIED spelled-out references,
-- so treat that column as suggestive only. It is blank for the no-numeral group.
SELECT
  CASE has_numeral WHEN 1 THEN 'has numerals' ELSE 'no numerals' END AS clip_group,
  COUNT(*) AS clips,
  ROUND(AVG(wer), 2) AS avg_wer,
  ROUND(AVG(cer), 2) AS avg_cer,
  ROUND(AVG(cer_spelled), 2) AS avg_cer_vs_spelled_out
FROM clips
GROUP BY has_numeral;

-- Q8. For clips whose reference has digits, how often did the model output no digits at all?
SELECT
  COUNT(*) AS numeral_clips,
  SUM(auto_flags LIKE '%number-format mismatch%') AS prediction_had_no_digits
FROM clips
WHERE has_numeral = 1;

-- Q9. Secondary check: does error differ for shorter vs longer clips?
-- The 3.5 second cut is arbitrary. 
SELECT
  CASE WHEN duration < 3.5 THEN 'under 3.5s' ELSE '3.5s or longer' END AS length_group,
  COUNT(*) AS clips,
  ROUND(AVG(wer), 2) AS avg_wer,
  ROUND(AVG(cer), 2) AS avg_cer
FROM clips
GROUP BY length_group;

-- Q10. WER is not the only quality indicator: metadata completeness is tracked separately.
-- 1.0 means every required field is filled in.
SELECT
  ROUND(AVG(metadata_completeness), 2) AS avg_completeness,
  SUM(metadata_completeness < 1) AS clips_with_missing_fields,
  SUM(duplicate_audio = 'True') AS duplicate_audio_clips
FROM clips;