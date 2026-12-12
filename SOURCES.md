# Sources and licenses

## Primary dataset
- **Name:** Large Nepali ASR training data set (OpenSLR SLR54)
- **Original source:** https://www.openslr.org/54/
- **License:** Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
- **Citation:** Kjartansson et al., "Crowd-Sourced Speech Corpora for Javanese,
  Sundanese, Sinhala, Nepali, and Bangladeshi Bengali", SLTU 2018.
- **Access route:** Unofficial parquet repackaging at
  https://huggingface.co/datasets/JeevanDai/OpenSLR54-Nepali-ASR-parquet
  (tagged CC BY-SA 4.0; audio bytes unchanged from the original release).
- **Subset used:** 25 clips, one per speaker, stratified on purpose: 8 whose reference transcripts contain numerals and 17 that don't (chosen to test the numerals hypothesis; not a random sample). Accessed 2026-12-11.
- **Modifications:** None to the audio. Metadata was added in audio_metadata.csv.
- **Share-alike note:** Anything redistributed from this subset must keep
  the same CC BY-SA 4.0 license and attribution.

## Self-recorded clips (to be added)
- 5-10 Nepali-English conversational recordings made by the project author.
- Speakers have consented; no third-party platform content is used.