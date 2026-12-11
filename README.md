# Vocabulary Flashcard Builder (AI-31)

**Live app:** _Add your link here after you deploy (for example `https://your-app-name.streamlit.app`)._

## 1. Project objective
Help students preparing for aptitude and verbal tests turn a word list into flip flashcards, AI example sentences, synonyms/antonyms and fill-in-the-blank quizzes, while tracking learning progress.

## 2. Dataset source and structure
`data/word_list.csv` is **synthetic**, created by `generate_data.py`. Meanings were written in plain dictionary style; please spot check them against a trusted dictionary.
- 100 unique words: 30 Basic, 40 Intermediate, 30 Advanced; 10 learned, 90 unlearned; shuffled order.
- Columns: `word`, `part_of_speech`, `meaning`, `level` (Basic/Intermediate/Advanced), `learned` (Yes/No).
- Multiple-meaning words (bank, bark, scale, novel) each have ONE specified meaning (for example, bank = river bank).
- No personal or confidential data.

## 3. Features
CSV upload or sample data; Pandas preview; validation (empty file, missing columns, bad values, duplicates); level and unlearned filters; flip flashcards (`st.session_state`); 2 example sentences per word; synonyms and antonyms as JSON; meaning-mismatch flag; word verification against the selection; fill-in-the-blank quiz with scoring; mark as learned; progress dashboard; download updated CSV; friendly error handling.

## 4. Technologies
Python, Streamlit, Pandas, Groq API (`groq` package), CSV.

## 5. Application architecture
Everything is in `app.py`. Streamlit is the UI. Pandas loads, validates, filters and counts. Groq is called only for sentences/synonyms/antonyms and quiz sentences. Python then checks every AI answer before showing it.

## 6. AI workflow
1. Pandas filters words (level, unlearned) and you pick up to 10.
2. Only those rows and only 3 columns (word, part_of_speech, meaning) go to Groq.
3. Groq returns strict JSON: 2 sentences, synonyms, antonyms and `meaning_used`.
4. Python checks: word is in your selection, exactly 2 sentences, each contains the word, lists are valid, no blocked words.
5. `meaning_used` is compared with the CSV meaning (text similarity of 0.8 or more passes); otherwise a **mismatch warning** is shown.
6. Quiz: Groq writes one blank sentence per word; Python checks exactly one blank and no answer given away; wrong options come from the dataset using Pandas.
7. Results are cached in `st.session_state`, so repeated clicks do not repeat API calls.

Prompts are in `prompts/prompts.md`.

## 7. Model
`openai/gpt-oss-20b` through the Groq API.

## 8. Install and run (Windows, VS Code terminal)
```
pip install -r requirements.txt
streamlit run app.py
```
Optional: `python generate_data.py` rebuilds the sample CSV.

## 9. API key configuration
Get a free key at console.groq.com. Then either:
- Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key inside, or
- Copy `.env.example` to `.env` and put your key inside.

Never commit these real files (`.gitignore` blocks them). Never put a key in `app.py`.

## 10. Testing results
See `test-log.md`. Offline tests (data validation, error handling, AI-output checks with a mocked API, UI flow) passed. Live-AI tests, the 10-word dictionary check and the cloud test are marked **Pending** because they need a real key/account.

## 11. Prompt improvement
v1 to v2 made the prompt stricter about using only the CSV meaning, including the word in each sentence, and copying the meaning word for word. Live re-test is pending (see `test-log.md`); update this section with the honest result.

## 12. Responsible AI checks
- Prompts ask for clean, school-friendly sentences, and Python blocks a small list of unsafe words.
- AI output is validated and never trusted blindly; meaning mismatches are flagged.
- Only needed rows/columns are sent to the AI.
- No personal data; API key stored only in secrets or `.env`.
- Synonyms should be checked against a trusted dictionary (see `test-log.md`).

## 13. GitHub and Streamlit deployment
1. Create a public repository on github.com.
2. Upload all files and folders (`app.py`, `generate_data.py`, `requirements.txt`, `.env.example`, `.gitignore`, `test-log.md`, `README.md`, `data/`, `prompts/`, `.streamlit/secrets.toml.example`). Do NOT upload `.streamlit/secrets.toml` or `.env`. Make several meaningful commits.
3. Go to share.streamlit.io, sign in with GitHub, click **Create app**, choose your repo, branch `main`, file `app.py`.
4. Click **Advanced settings**, paste `GROQ_API_KEY = "gsk_your_real_key_here"` into Secrets, then **Deploy**.
5. Paste the live link at the top of this README.
