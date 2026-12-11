# Test Log

Honest status: **Passed** = actually run on 2026-12-09 in the build environment. **Pending** = needs your computer, internet or Groq key, and has NOT been run.
Local tests used the real app code. The Groq API was **mocked** (no live AI calls were made), so AI-quality tests are pending.

## Test cases

| # | Test | Input | Expected | Status | Notes |
|---|------|-------|----------|--------|-------|
| 1 | Load sample CSV | data/word_list.csv | 100 rows, 30/40/30 levels, 10 learned | Pass | Checked with Pandas |
| 2 | Empty file | 0-byte CSV | Clear error, app does not crash | Pass | |
| 3 | Missing columns | CSV with only `word,meaning` | Error naming missing columns | Pass | |
| 4 | Invalid values | level = "Hard", learned = "Maybe", empty meaning cell | Clear error for each | Pass | |
| 5 | Binary / unreadable file | Random bytes | Friendly error | Pass | |
| 6 | Duplicate word + extra column + messy header case | `Word,...,x` with two "A" rows | Duplicate removed, warnings shown | Pass | |
| 7 | No API key | Click Generate / Create quiz | Friendly "No GROQ_API_KEY" message | Pass | UI tested with AppTest |
| 8 | API failure | Groq client raises an error | Friendly error, key not shown | Pass | Mocked failure |
| 9 | Invalid JSON / empty AI output | "not json", "", empty results | AIError message, no crash | Pass | |
| 10 | Hallucinated word | AI returns a word not selected | Rejected with a warning | Pass | Mocked AI |
| 11 | Wrong number of sentences | AI returns 1 sentence | Item skipped with warning | Pass | Mocked AI |
| 12 | Multiple-meaning words (bank, bark, scale, novel) | Mocked AI says it used another meaning | Mismatch flagged | Pass | Flag logic only; live model behaviour is pending |
| 13 | Quiz build and scoring | Mocked quiz, answer all | 4 unique options, score shown, blank enforced | Pass | |
| 14 | Repeated clicks | Click Generate twice | Only 1 API call (session cache) | Pass | |
| 15 | Only needed data sent | Inspect prompt | 5 rows, 3 columns only | Pass | |
| 16 | Flip card + mark learned | Click Flip, then "I learned it" | Card flips, learned count 10 to 11 | Pass | AppTest |
| 17 | Live example sentences | Real Groq key, words: bank, bark, scale, novel | 2 sentences each in the CSV meaning | **Pending** | Needs your key |
| 18 | Misspelled word | Upload CSV containing "recieve" | Mismatch flag or odd output visible to user | **Pending** | Needs your key |
| 19 | Live quiz | Real Groq key | Valid quiz, no answer given away | **Pending** | Needs your key |
| 20 | Streamlit Cloud run | Deployed app on sample CSV | Works end to end | **Pending** | Needs your account |

## Synonym check against a dictionary (10 words) - Pending
Not done: no trusted dictionary was checked by me. After generating synonyms for these words, check each at merriam-webster.com or dictionary.cambridge.org and record the result.

| Word | AI synonyms | Dictionary agrees? |
|------|-------------|--------------------|
| bank | pending | pending |
| gather | pending | pending |
| brave | pending | pending |
| abundant | pending | pending |
| reluctant | pending | pending |
| fragile | pending | pending |
| eloquent | pending | pending |
| meticulous | pending | pending |
| ephemeral | pending | pending |
| laconic | pending | pending |

## Prompt improvement and re-test
- Change made (v1 to v2): the sentence prompt now says "Never use any other meaning", "Every sentence must contain the word itself", and "copy the given meaning word for word if you used it".
- Result: **Pending.** I could not run the live model, so I cannot say whether it helped. Re-run test 17 and test 12 with your key and write 2 honest lines here: (1) how many sentences used the wrong meaning before/after, (2) whether the mismatch flags were useful.
