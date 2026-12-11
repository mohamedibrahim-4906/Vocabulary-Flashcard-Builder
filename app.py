"""Vocabulary Flashcard Builder (AI-31): Streamlit + Pandas + Groq."""
import difflib
import html
import json
import os
import random
import re
from pathlib import Path

import pandas as pd
import streamlit as st

MODEL = "openai/gpt-oss-20b"
PROMPT_VERSION = "v2"
REQUIRED_COLUMNS = ["word", "part_of_speech", "meaning", "level", "learned"]
LEVELS = ["Basic", "Intermediate", "Advanced"]
SAMPLE_PATH = Path(__file__).parent / "data" / "word_list.csv"
MAX_WORDS = 10
MEANING_MATCH_THRESHOLD = 0.8
BLANK = "_____"
BLOCKLIST = {"damn", "hell", "shit", "fuck", "bitch", "bastard", "crap", "kill yourself", "sex", "drunk"}

SYSTEM_PROMPT = (
    "You are a careful English vocabulary tutor for students preparing for aptitude and verbal tests. "
    "Reply with one valid JSON object only: no markdown and no extra text. "
    "Keep every sentence clean, polite and suitable for school students."
)

ENRICH_PROMPT = """For each word below, use ONLY the given meaning. Never use any other meaning of the word.
Return JSON in exactly this shape:
{"results":[{"word":"<same word>","meaning_used":"<meaning you used>","sentences":["<sentence 1>","<sentence 2>"],"synonyms":["..."],"antonyms":["..."]}]}
Rules:
- Exactly 2 sentences per word, 8 to 20 words each. Every sentence must contain the word itself (or a regular form such as -s, -ed, -ing) used with the given meaning.
- meaning_used: copy the given meaning word for word if you used it. If you could not, write the different meaning you used.
- 3 to 5 synonyms and 2 to 4 antonyms that fit the given meaning and part of speech. Use [] for antonyms if none exist.
- Give one result for every word, in the same order.
Words:
<<WORDS>>"""

QUIZ_PROMPT = """Write one fill-in-the-blank quiz sentence for each word below.
Use ONLY the given meaning of the word. Replace the word with exactly five underscores (_____).
The sentence must give enough clues for a student to pick the word. Never write the word itself in the sentence.
Return JSON in exactly this shape:
{"questions":[{"word":"<same word>","sentence":"<sentence with _____>"}]}
Rules: 10 to 22 words per sentence, one blank only, one question for every word.
Words:
<<WORDS>>"""


class AIError(Exception):
    """Raised for any problem with the AI call or its output."""


# ----------------------------------------------------------------------------
# Data loading and validation (Pandas)
# ----------------------------------------------------------------------------
def validate_dataframe(raw):
    """Return (clean_df or None, errors, warnings)."""
    errors, warnings = [], []
    if raw is None or raw.empty:
        return None, ["The file has no data rows. Please upload a CSV with vocabulary words."], warnings

    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return None, [f"Missing required column(s): {', '.join(missing)}. "
                      f"Your file needs: {', '.join(REQUIRED_COLUMNS)}."], warnings

    extra = [c for c in df.columns if c not in REQUIRED_COLUMNS]
    if extra:
        warnings.append(f"Ignored extra column(s): {', '.join(extra)}.")
    df = df[REQUIRED_COLUMNS].astype(str).apply(lambda s: s.str.strip())
    df = df.replace({"nan": "", "None": ""})

    blank = df[(df == "").any(axis=1)]
    if not blank.empty:
        rows = ", ".join(str(i + 2) for i in blank.index[:8])
        errors.append(f"{len(blank)} row(s) have empty cells (file rows: {rows}). Please fill them in.")

    df["level"] = df["level"].str.title()
    bad_level = sorted(set(df.loc[~df["level"].isin(LEVELS + [""]), "level"]))
    if bad_level:
        errors.append(f"Invalid level value(s): {', '.join(bad_level)}. Use Basic, Intermediate or Advanced.")

    df["learned"] = df["learned"].str.title()
    bad_learned = sorted(set(df.loc[~df["learned"].isin(["Yes", "No", ""]), "learned"]))
    if bad_learned:
        errors.append(f"Invalid learned value(s): {', '.join(bad_learned)}. Use Yes or No.")

    if errors:
        return None, errors, warnings

    dups = df["word"].str.lower().duplicated()
    if dups.any():
        warnings.append(f"Removed {int(dups.sum())} duplicate word row(s); the first one was kept.")
        df = df[~dups]
    return df.reset_index(drop=True), errors, warnings


def read_csv_file(file_obj):
    """Read an uploaded or sample CSV and validate it. Returns (df, errors, warnings)."""
    try:
        raw = pd.read_csv(file_obj, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return None, ["The file is empty. Please upload a CSV that has a header row and words."], []
    except UnicodeDecodeError:
        return None, ["This file is not a readable text CSV. Save it as 'CSV UTF-8' and try again."], []
    except pd.errors.ParserError as exc:
        return None, [f"The CSV is badly formatted: {exc}"], []
    except Exception as exc:  # noqa: BLE001
        return None, [f"Could not read the file: {exc}"], []
    return validate_dataframe(raw)


def progress_by_level(df):
    """All progress numbers come from Pandas."""
    grp = df.groupby("level")["learned"].agg(
        Total="count", Learned=lambda s: int((s == "Yes").sum())
    ).reindex(LEVELS).fillna(0).astype(int)
    grp["Unlearned"] = grp["Total"] - grp["Learned"]
    grp["Percent learned"] = (grp["Learned"] / grp["Total"].where(grp["Total"] > 0) * 100).round(1).fillna(0.0)
    return grp


# ----------------------------------------------------------------------------
# Groq helpers
# ----------------------------------------------------------------------------
def get_api_key():
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:  # no secrets file
        key = None
    if not key:
        key = os.getenv("GROQ_API_KEY")
    if not key:
        env_file = Path(__file__).parent / ".env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("GROQ_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key or "your_groq_api_key" in key or "paste_your_real_key" in key:
        return None
    return key


def parse_json(text):
    if not text or not text.strip():
        raise AIError("The AI returned an empty answer. Please try again.")
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.S)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
    raise AIError("The AI returned invalid JSON. Please click Generate again.")


def call_groq(user_prompt):
    key = get_api_key()
    if not key:
        raise AIError("No GROQ_API_KEY found. Add it to .streamlit/secrets.toml or a .env file (see README).")
    try:
        from groq import Groq

        client = Groq(api_key=key, timeout=60)
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_prompt}],
            temperature=0.3,
            max_completion_tokens=4096,
            response_format={"type": "json_object"},
        )
        text = resp.choices[0].message.content
    except AIError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AIError(f"Could not reach the Groq API ({type(exc).__name__}). Check your key and internet, then try again.") from exc
    return parse_json(text)


def words_payload(sel_df):
    """Only the three columns the prompt needs, for the selected rows only."""
    return json.dumps(sel_df[["word", "part_of_speech", "meaning"]].to_dict("records"), ensure_ascii=False)


def norm(text):
    return re.sub(r"[^a-z ]", "", str(text).lower()).strip()


def meaning_matches(csv_meaning, ai_meaning):
    ratio = difflib.SequenceMatcher(None, norm(csv_meaning), norm(ai_meaning)).ratio()
    return ratio >= MEANING_MATCH_THRESHOLD, round(ratio, 2)


def word_in_text(word, text):
    w = word.lower()
    prefix = w[: max(3, len(w) - 3)]
    return re.search(r"\b" + re.escape(prefix), text.lower()) is not None


def is_clean(text):
    low = text.lower()
    return not any(re.search(r"\b" + re.escape(b) + r"\b", low) for b in BLOCKLIST)


def str_list(value, lo, hi):
    if not isinstance(value, list):
        return None
    items = [s.strip() for s in value if isinstance(s, str) and s.strip()]
    return items[:hi] if len(items) >= lo else None


def validate_enrichment(parsed, sel_df):
    """Verify AI output against the selected rows. Returns (entries by word, issues)."""
    issues, entries = [], {}
    results = parsed.get("results") if isinstance(parsed, dict) else None
    if not isinstance(results, list) or not results:
        raise AIError("The AI answer had no results. Please try again.")
    rows = {w.lower(): r for w, r in zip(sel_df["word"], sel_df.to_dict("records"))}
    for item in results:
        if not isinstance(item, dict) or not isinstance(item.get("word"), str):
            issues.append("Skipped an AI item without a word.")
            continue
        key = item["word"].strip().lower()
        if key not in rows:
            issues.append(f"Rejected '{item['word']}': it is not in your selected words.")
            continue
        if key in entries:
            continue
        sentences = item.get("sentences")
        sentences = [s.strip() for s in sentences if isinstance(s, str) and s.strip()] if isinstance(sentences, list) else []
        if len(sentences) != 2:
            issues.append(f"'{key}': the AI did not give exactly 2 sentences, so it was skipped.")
            continue
        if not all(word_in_text(key, s) for s in sentences):
            issues.append(f"'{key}': a sentence did not contain the word, so it was skipped.")
            continue
        if not all(is_clean(s) for s in sentences):
            issues.append(f"'{key}': a sentence failed the safety check, so it was skipped.")
            continue
        syn, ant = str_list(item.get("synonyms"), 1, 5), str_list(item.get("antonyms", []), 0, 4)
        if syn is None or ant is None:
            issues.append(f"'{key}': synonyms or antonyms were not valid lists, so it was skipped.")
            continue
        used = str(item.get("meaning_used", "")).strip()
        ok, score = meaning_matches(rows[key]["meaning"], used)
        entries[key] = {"sentences": sentences, "synonyms": syn, "antonyms": ant,
                        "meaning_used": used, "meaning_ok": ok and bool(used), "similarity": score}
    for key in rows:
        if key not in entries and not any(key in i for i in issues):
            issues.append(f"'{key}': the AI did not return this word.")
    return entries, issues


def build_quiz(parsed, sel_df, full_df):
    questions = parsed.get("questions") if isinstance(parsed, dict) else None
    if not isinstance(questions, list) or not questions:
        raise AIError("The AI answer had no quiz questions. Please try again.")
    rows = {w.lower(): r for w, r in zip(sel_df["word"], sel_df.to_dict("records"))}
    quiz, issues, seen = [], [], set()
    for q in questions:
        if not isinstance(q, dict) or not isinstance(q.get("word"), str) or not isinstance(q.get("sentence"), str):
            issues.append("Skipped a badly formed question.")
            continue
        key, sentence = q["word"].strip().lower(), q["sentence"].strip()
        if key not in rows:
            issues.append(f"Rejected question for '{q['word']}': not in your selected words.")
            continue
        if key in seen:
            continue
        pattern = re.compile(r"\b" + re.escape(key) + r"\w*", re.I)
        if sentence.count(BLANK) != 1:
            if BLANK not in sentence and len(pattern.findall(sentence)) == 1:
                sentence = pattern.sub(BLANK, sentence)
            else:
                issues.append(f"'{key}': the quiz sentence did not have exactly one blank, so it was skipped.")
                continue
        if pattern.search(sentence) or not is_clean(sentence):
            issues.append(f"'{key}': the quiz sentence gave away the answer or failed the safety check.")
            continue
        pos = rows[key]["part_of_speech"]
        others = full_df[full_df["word"].str.lower() != key]
        pool = others.loc[others["part_of_speech"] == pos, "word"].tolist()
        pool += [w for w in others["word"].tolist() if w not in pool]
        rng = random.Random(f"{PROMPT_VERSION}-{key}")
        options = rng.sample(pool[: max(len(pool), 3)], min(3, len(pool))) + [rows[key]["word"]]
        rng.shuffle(options)
        quiz.append({"word": rows[key]["word"], "sentence": sentence, "options": options})
        seen.add(key)
    if not quiz:
        raise AIError("No valid quiz questions could be built. Please try again.")
    return quiz, issues


# ----------------------------------------------------------------------------
# Session state helpers
# ----------------------------------------------------------------------------
def init_state():
    defaults = {
        "df": None, "source_key": None, "pos": 0, "flipped": False,
        "ai_cache": {}, "ai_issues": {}, "quiz": None, "quiz_issues": [],
        "quiz_result": None, "quiz_id": 0, "selected_words": None, "toast": None,
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def load_source(source, uploaded):
    """Load data only when the source changes, so learned marks are not lost on reruns."""
    if source == "Sample dataset":
        key = "sample"
        if st.session_state.source_key != key:
            df, errors, warns = read_csv_file(SAMPLE_PATH) if SAMPLE_PATH.exists() else (None, [f"Sample file not found: {SAMPLE_PATH}"], [])
            return key, df, errors, warns
        return key, None, [], []
    if uploaded is None:
        return None, None, [], []
    key = f"upload:{uploaded.name}:{uploaded.size}"
    if st.session_state.source_key != key:
        uploaded.seek(0)
        if not uploaded.name.lower().endswith(".csv"):
            return key, None, ["Please upload a file that ends with .csv."], []
        df, errors, warns = read_csv_file(uploaded)
        return key, df, errors, warns
    return key, None, [], []


def reset_study_state():
    st.session_state.update(pos=0, flipped=False, ai_cache={}, ai_issues={}, quiz=None,
                            quiz_issues=[], quiz_result=None, selected_words=None)


def mark_learned(words):
    df = st.session_state.df
    mask = df["word"].isin(words) & (df["learned"] == "No")
    count = int(mask.sum())
    df.loc[df["word"].isin(words), "learned"] = "Yes"
    st.session_state.df = df
    return count


def cache_key(sel_df, kind):
    return f"{kind}|{PROMPT_VERSION}|" + "|".join(f"{w}:{m}" for w, m in zip(sel_df["word"], sel_df["meaning"]))


# ----------------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------------
CSS = """
<style>
.block-container {max-width: 1000px; padding-top: 2rem;}
.fc {border-radius: 18px; padding: 2.2rem 1.2rem; text-align: center; min-height: 190px;
     display: flex; flex-direction: column; justify-content: center; align-items: center;
     box-shadow: 0 4px 14px rgba(0,0,0,.12); margin: .5rem 0 1rem 0;}
.fc.front {background: linear-gradient(135deg,#4f6df5,#7b5cf0); color: #fff;}
.fc.back {background: linear-gradient(135deg,#12a37f,#2dc7a0); color: #fff;}
.fc .big {font-size: clamp(1.7rem, 6vw, 2.8rem); font-weight: 700; word-break: break-word;}
.fc .small {font-size: clamp(.9rem, 3vw, 1.05rem); opacity: .9; margin-top: .4rem;}
.fc .mean {font-size: clamp(1.1rem, 4vw, 1.5rem); font-weight: 600;}
.tag {display:inline-block; padding: .1rem .6rem; border-radius: 999px; background: rgba(255,255,255,.22); font-size: .85rem; margin: .2rem;}
</style>
"""


def sidebar(df):
    st.sidebar.header("1. Choose your data")
    source = st.sidebar.radio("Word list", ["Sample dataset", "Upload my own CSV"], key="source_choice")
    uploaded = None
    if source == "Upload my own CSV":
        uploaded = st.sidebar.file_uploader("Upload CSV", type=["csv"],
                                            help="Columns: word, part_of_speech, meaning, level, learned")
    st.sidebar.header("2. Filter words")
    levels = st.sidebar.multiselect("Difficulty level", LEVELS, default=LEVELS, key="levels")
    only_unlearned = st.sidebar.checkbox("Show only unlearned words", value=True, key="only_unlearned")
    if get_api_key():
        st.sidebar.success("Groq API key found")
    else:
        st.sidebar.warning("No Groq API key. Flashcards work, but AI features need a key (see README).")
    return source, uploaded, levels, only_unlearned


def render_flashcards(deck):
    st.subheader("Flashcards")
    if deck.empty:
        st.info("No words match your filters. Change the level or untick 'Show only unlearned words'.")
        return
    n = len(deck)
    st.session_state.pos = min(st.session_state.pos, n - 1)
    row = deck.iloc[st.session_state.pos]
    st.caption(f"Card {st.session_state.pos + 1} of {n}")
    if not st.session_state.flipped:
        st.markdown(f'<div class="fc front"><div class="big">{html.escape(row.word)}</div>'
                    f'<div class="small">{html.escape(row.part_of_speech)} · {html.escape(row.level)}</div>'
                    f'<div class="small">Tap "Flip card" to see the meaning</div></div>', unsafe_allow_html=True)
    else:
        extra = ""
        entry = next((c[row.word.lower()] for c in st.session_state.ai_cache.values()
                      if row.word.lower() in c), None)
        if entry:
            extra = (f'<div class="small">“{html.escape(entry["sentences"][0])}”</div>'
                     f'<div class="small">Synonyms: {html.escape(", ".join(entry["synonyms"]))}</div>')
        st.markdown(f'<div class="fc back"><div class="small">{html.escape(row.word)} ({html.escape(row.part_of_speech)})</div>'
                    f'<div class="mean">{html.escape(row.meaning)}</div>{extra}</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("⬅ Previous", key="prev"):
        st.session_state.pos = (st.session_state.pos - 1) % n
        st.session_state.flipped = False
        st.rerun()
    if c2.button("🔄 Flip card", key="flip"):
        st.session_state.flipped = not st.session_state.flipped
        st.rerun()
    if c3.button("Next ➡", key="next"):
        st.session_state.pos = (st.session_state.pos + 1) % n
        st.session_state.flipped = False
        st.rerun()
    if c4.button("✅ I learned it", key="learn"):
        mark_learned([row.word])
        st.session_state.flipped = False
        st.session_state.toast = f"'{row.word}' marked as learned."
        st.rerun()


def render_ai_tab(sel_df):
    st.subheader("AI study help")
    st.caption("Example sentences, synonyms and antonyms for the words you picked in the sidebar.")
    if sel_df.empty:
        st.info("Pick at least one word in the sidebar (step 3).")
        return
    key = cache_key(sel_df, "enrich")
    c1, c2 = st.columns(2)
    go = c1.button("✨ Generate study help", key="gen_ai")
    redo = c2.button("🔁 Regenerate", key="regen_ai", disabled=key not in st.session_state.ai_cache)
    if (go and key not in st.session_state.ai_cache) or redo:
        with st.spinner("Asking the AI..."):
            try:
                parsed = call_groq(ENRICH_PROMPT.replace("<<WORDS>>", words_payload(sel_df)))
                entries, issues = validate_enrichment(parsed, sel_df)
                if not entries:
                    raise AIError("None of the AI answers passed the checks. Please try again.")
                st.session_state.ai_cache[key] = entries
                st.session_state.ai_issues[key] = issues
            except AIError as exc:
                st.error(str(exc))
    entries = st.session_state.ai_cache.get(key)
    if not entries:
        return
    for issue in st.session_state.ai_issues.get(key, []):
        st.warning(issue)
    for _, r in sel_df.iterrows():
        e = entries.get(r.word.lower())
        if not e:
            continue
        with st.expander(f"{r.word} ({r.part_of_speech})", expanded=len(entries) <= 3):
            st.markdown(f"**CSV meaning:** {r.meaning}")
            if e["meaning_ok"]:
                st.success("Meaning check passed: the AI used the CSV meaning.")
            else:
                st.warning(f"Possible meaning mismatch (similarity {e['similarity']}). AI used: “{e['meaning_used'] or 'nothing returned'}”. Please review the sentences.")
            st.markdown("**Example sentences**")
            for s in e["sentences"]:
                st.write(f"• {s}")
            st.markdown("**Synonyms:** " + ", ".join(e["synonyms"]))
            st.markdown("**Antonyms:** " + (", ".join(e["antonyms"]) or "none found"))
            st.json({"word": r.word, "synonyms": e["synonyms"], "antonyms": e["antonyms"]}, expanded=False)


def render_quiz_tab(sel_df, full_df):
    st.subheader("Fill-in-the-blank quiz")
    if sel_df.empty:
        st.info("Pick at least one word in the sidebar (step 3).")
        return
    if st.button("📝 Create quiz from selected words", key="make_quiz"):
        with st.spinner("Writing quiz questions..."):
            try:
                parsed = call_groq(QUIZ_PROMPT.replace("<<WORDS>>", words_payload(sel_df)))
                quiz, issues = build_quiz(parsed, sel_df, full_df)
                st.session_state.update(quiz=quiz, quiz_issues=issues, quiz_result=None,
                                        quiz_id=st.session_state.quiz_id + 1)
            except AIError as exc:
                st.error(str(exc))
    quiz = st.session_state.quiz
    if not quiz:
        st.info("Click the button to create a quiz.")
        return
    for issue in st.session_state.quiz_issues:
        st.warning(issue)
    qid = st.session_state.quiz_id
    with st.form(f"quiz_form_{qid}"):
        for i, q in enumerate(quiz):
            st.markdown(f"**Q{i + 1}.** {q['sentence']}")
            st.radio("Choose the missing word", q["options"], index=None, key=f"q_{qid}_{i}",
                     label_visibility="collapsed")
        submitted = st.form_submit_button("Check answers")
    if submitted:
        details = []
        for i, q in enumerate(quiz):
            ans = st.session_state.get(f"q_{qid}_{i}")
            details.append({"word": q["word"], "answer": ans, "correct": ans == q["word"]})
        st.session_state.quiz_result = details
    result = st.session_state.quiz_result
    if result:
        score = sum(d["correct"] for d in result)
        st.metric("Your score", f"{score} / {len(result)}", f"{round(score / len(result) * 100)}%")
        if any(d["answer"] is None for d in result):
            st.info("Unanswered questions count as incorrect.")
        for i, d in enumerate(result):
            if d["correct"]:
                st.success(f"Q{i + 1}: Correct ({d['word']})")
            else:
                st.error(f"Q{i + 1}: Your answer: {d['answer'] or 'no answer'}. Correct answer: {d['word']}")
        right = [d["word"] for d in result if d["correct"]]
        if right and st.button("Mark correct words as learned", key="learn_correct"):
            n = mark_learned(right)
            st.session_state.toast = f"{n} word(s) marked as learned."
            st.rerun()


def render_progress_tab(df):
    st.subheader("Learning progress")
    total, learned = len(df), int((df["learned"] == "Yes").sum())
    pct = learned / total * 100 if total else 0
    a, b, c, d = st.columns(4)
    a.metric("Total words", total)
    b.metric("Learned", learned)
    c.metric("Still to learn", total - learned)
    d.metric("Progress", f"{pct:.0f}%")
    st.progress(pct / 100)
    table = progress_by_level(df)
    st.dataframe(table, width="stretch")
    st.bar_chart(table[["Learned", "Unlearned"]])
    with st.expander("Mark words as learned (or not)"):
        options = df["word"].tolist()
        pick = st.multiselect("Words to mark as learned", df.loc[df["learned"] == "No", "word"].tolist(), key="bulk_learn")
        if st.button("Mark selected as learned", key="bulk_btn") and pick:
            mark_learned(pick)
            st.session_state.toast = f"{len(pick)} word(s) marked as learned."
            st.rerun()
        undo = st.multiselect("Words to move back to unlearned", df.loc[df["learned"] == "Yes", "word"].tolist(), key="bulk_unlearn")
        if st.button("Mark selected as unlearned", key="unlearn_btn") and undo:
            st.session_state.df.loc[st.session_state.df["word"].isin(undo), "learned"] = "No"
            st.rerun()
        del options
    st.download_button("⬇ Download updated CSV", df.to_csv(index=False).encode("utf-8"),
                       file_name="word_list_updated.csv", mime="text/csv", key="dl_progress")


def main():
    st.set_page_config(page_title="Vocabulary Flashcard Builder", page_icon="📚", layout="centered")
    st.markdown(CSS, unsafe_allow_html=True)
    init_state()
    st.title("📚 Vocabulary Flashcard Builder")
    st.caption("Study words with flashcards, AI example sentences and quizzes. Model: " + MODEL)

    source, uploaded, levels, only_unlearned = sidebar(st.session_state.df)
    key, new_df, errors, warns = load_source(source, uploaded)
    for e in errors:
        st.error(e)
    if new_df is not None:
        st.session_state.df = new_df
        st.session_state.source_key = key
        reset_study_state()
        for w in warns:
            st.warning(w)
    elif errors and key is not None:
        st.session_state.source_key = key  # avoid re-reading the same bad file on every rerun
    if source == "Upload my own CSV" and uploaded is None:
        st.info("Upload a CSV file in the sidebar, or switch to the sample dataset.")

    df = st.session_state.df
    if df is None:
        st.warning("No valid data loaded yet.")
        return
    if st.session_state.toast:
        st.toast(st.session_state.toast)
        st.session_state.toast = None

    mask = df["level"].isin(levels)
    if only_unlearned:
        mask &= df["learned"] == "No"
    deck = df[mask].reset_index(drop=True)

    options = deck["word"].tolist()
    if st.session_state.selected_words is None:
        st.session_state.selected_words = options[:5]
    st.session_state.selected_words = [w for w in st.session_state.selected_words if w in options]
    st.sidebar.header("3. Pick words for AI")
    picked = st.sidebar.multiselect(f"Words (max {MAX_WORDS})", options, key="selected_words",
                                    max_selections=MAX_WORDS)
    sel_df = deck[deck["word"].isin(picked)].reset_index(drop=True)
    st.sidebar.download_button("⬇ Download updated CSV", df.to_csv(index=False).encode("utf-8"),
                               file_name="word_list_updated.csv", mime="text/csv", key="dl_sidebar")

    t_data, t_cards, t_ai, t_quiz, t_prog = st.tabs(["📄 Data", "🃏 Flashcards", "✨ AI Help", "📝 Quiz", "📈 Progress"])
    with t_data:
        st.subheader("Dataset preview")
        st.write(f"{len(df)} words loaded · {len(deck)} match your filters")
        st.dataframe(df, width="stretch", hide_index=True)
    with t_cards:
        render_flashcards(deck)
    with t_ai:
        render_ai_tab(sel_df)
    with t_quiz:
        render_quiz_tab(sel_df, df)
    with t_prog:
        render_progress_tab(df)

    st.divider()
    st.caption("Responsible AI note: AI-written sentences, synonyms and quiz questions can contain mistakes. "
               "Always check them against a trusted dictionary. Do not upload personal or confidential data.")


if __name__ == "__main__":
    main()
