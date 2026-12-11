"""Creates data/word_list.csv with 100 unique vocabulary records.

Run:  python generate_data.py
"""
import os

import pandas as pd

# (word, part_of_speech, meaning, level)
BASIC = [
    ("bank", "Noun", "The sloping land alongside a river or stream", "Basic"),
    ("happy", "Adjective", "Feeling or showing pleasure or contentment", "Basic"),
    ("brave", "Adjective", "Ready to face danger or pain without showing fear", "Basic"),
    ("quick", "Adjective", "Moving fast or doing something in a short time", "Basic"),
    ("begin", "Verb", "To start to do something", "Basic"),
    ("gather", "Verb", "To bring or come together in one place", "Basic"),
    ("huge", "Adjective", "Extremely large in size or amount", "Basic"),
    ("silent", "Adjective", "Making no sound; completely quiet", "Basic"),
    ("borrow", "Verb", "To take something with the intention of giving it back", "Basic"),
    ("journey", "Noun", "An act of travelling from one place to another", "Basic"),
    ("neighbor", "Noun", "A person who lives near or next door to another", "Basic"),
    ("enemy", "Noun", "A person or group actively opposed to another", "Basic"),
    ("simple", "Adjective", "Easily understood or done; not complicated", "Basic"),
    ("repair", "Verb", "To fix something that is broken or damaged", "Basic"),
    ("ancient", "Adjective", "Belonging to the very distant past", "Basic"),
    ("wise", "Adjective", "Having good judgment based on knowledge and experience", "Basic"),
    ("crowd", "Noun", "A large number of people gathered together", "Basic"),
    ("delicious", "Adjective", "Having a very pleasant taste or smell", "Basic"),
    ("whisper", "Verb", "To speak very softly using the breath rather than the voice", "Basic"),
    ("empty", "Adjective", "Containing nothing; not filled", "Basic"),
    ("careful", "Adjective", "Taking care to avoid harm or mistakes", "Basic"),
    ("promise", "Verb", "To tell someone that you will definitely do something", "Basic"),
    ("shelter", "Noun", "A place giving protection from bad weather or danger", "Basic"),
    ("tiny", "Adjective", "Very small", "Basic"),
    ("choose", "Verb", "To pick someone or something from a number of options", "Basic"),
    ("guest", "Noun", "A person invited to visit or stay at another person's home", "Basic"),
    ("rough", "Adjective", "Having an uneven surface; not smooth", "Basic"),
    ("argue", "Verb", "To give reasons for or against something, often angrily", "Basic"),
    ("safe", "Adjective", "Protected from danger or harm", "Basic"),
    ("bark", "Noun", "The tough outer covering of the trunk and branches of a tree", "Basic"),
]

INTERMEDIATE = [
    ("abundant", "Adjective", "Existing in large quantities; plentiful", "Intermediate"),
    ("reluctant", "Adjective", "Unwilling and hesitant to do something", "Intermediate"),
    ("diligent", "Adjective", "Showing careful and steady effort in work or duties", "Intermediate"),
    ("consequence", "Noun", "A result or effect of an action or situation", "Intermediate"),
    ("hinder", "Verb", "To make it difficult for something to happen or progress", "Intermediate"),
    ("genuine", "Adjective", "Truly what it is said to be; authentic", "Intermediate"),
    ("inevitable", "Adjective", "Certain to happen; unavoidable", "Intermediate"),
    ("fragile", "Adjective", "Easily broken or damaged", "Intermediate"),
    ("persuade", "Verb", "To cause someone to do something by reasoning or argument", "Intermediate"),
    ("vivid", "Adjective", "Producing clear and powerful images in the mind", "Intermediate"),
    ("scarce", "Adjective", "Not enough to meet the demand; in short supply", "Intermediate"),
    ("hostile", "Adjective", "Unfriendly and showing opposition", "Intermediate"),
    ("compassion", "Noun", "Sympathetic concern for the suffering of others", "Intermediate"),
    ("ambiguous", "Adjective", "Open to more than one interpretation; unclear", "Intermediate"),
    ("contradict", "Verb", "To say the opposite of what someone else has said", "Intermediate"),
    ("eloquent", "Adjective", "Fluent and persuasive in speaking or writing", "Intermediate"),
    ("novel", "Adjective", "New and original, not like anything seen before", "Intermediate"),
    ("trivial", "Adjective", "Of little value or importance", "Intermediate"),
    ("benevolent", "Adjective", "Well meaning and kind", "Intermediate"),
    ("candid", "Adjective", "Truthful and straightforward; frank", "Intermediate"),
    ("obsolete", "Adjective", "No longer produced or used; out of date", "Intermediate"),
    ("prudent", "Adjective", "Acting with care and thought for the future", "Intermediate"),
    ("refuge", "Noun", "Shelter or protection from danger or trouble", "Intermediate"),
    ("sustain", "Verb", "To keep something going over a period of time", "Intermediate"),
    ("vulnerable", "Adjective", "Open to the possibility of being attacked or harmed", "Intermediate"),
    ("adapt", "Verb", "To change to suit new conditions", "Intermediate"),
    ("aggravate", "Verb", "To make a problem or injury worse", "Intermediate"),
    ("allocate", "Verb", "To give out resources or duties for a particular purpose", "Intermediate"),
    ("bias", "Noun", "Unfair preference for or against one person or group", "Intermediate"),
    ("conceal", "Verb", "To keep something from being seen or known", "Intermediate"),
    ("deteriorate", "Verb", "To become progressively worse", "Intermediate"),
    ("enhance", "Verb", "To improve the quality or value of something", "Intermediate"),
    ("feasible", "Adjective", "Possible and practical to do", "Intermediate"),
    ("incentive", "Noun", "Something that encourages a person to do something", "Intermediate"),
    ("scale", "Noun", "One of the small overlapping plates that cover the skin of a fish or reptile", "Intermediate"),
    ("notorious", "Adjective", "Famous or well known for something bad", "Intermediate"),
    ("ponder", "Verb", "To think about something carefully before deciding", "Intermediate"),
    ("resilient", "Adjective", "Able to recover quickly from difficulties", "Intermediate"),
    ("skeptical", "Adjective", "Not easily convinced; having doubts", "Intermediate"),
    ("tedious", "Adjective", "Too long, slow or dull; tiresome", "Intermediate"),
]

ADVANCED = [
    ("ephemeral", "Adjective", "Lasting for a very short time", "Advanced"),
    ("ubiquitous", "Adjective", "Present or found everywhere", "Advanced"),
    ("pragmatic", "Adjective", "Dealing with things sensibly and realistically", "Advanced"),
    ("ostentatious", "Adjective", "Designed to impress or attract notice; showy", "Advanced"),
    ("meticulous", "Adjective", "Showing great attention to detail; very careful and precise", "Advanced"),
    ("sycophant", "Noun", "A person who flatters someone important to gain an advantage", "Advanced"),
    ("obfuscate", "Verb", "To make something unclear or difficult to understand", "Advanced"),
    ("magnanimous", "Adjective", "Generous or forgiving, especially toward a rival", "Advanced"),
    ("pernicious", "Adjective", "Having a harmful effect, especially in a gradual or hidden way", "Advanced"),
    ("laconic", "Adjective", "Using very few words", "Advanced"),
    ("capricious", "Adjective", "Given to sudden and unexplained changes of mood or behavior", "Advanced"),
    ("ameliorate", "Verb", "To make something bad or unsatisfactory better", "Advanced"),
    ("clandestine", "Adjective", "Kept secret or done secretively", "Advanced"),
    ("enigma", "Noun", "A person or thing that is mysterious and difficult to understand", "Advanced"),
    ("gregarious", "Adjective", "Fond of company; sociable", "Advanced"),
    ("inexorable", "Adjective", "Impossible to stop or prevent", "Advanced"),
    ("juxtapose", "Verb", "To place close together for contrasting effect", "Advanced"),
    ("loquacious", "Adjective", "Tending to talk a great deal", "Advanced"),
    ("mitigate", "Verb", "To make less severe, serious or painful", "Advanced"),
    ("nefarious", "Adjective", "Wicked or criminal", "Advanced"),
    ("paragon", "Noun", "A person or thing regarded as a perfect example of a quality", "Advanced"),
    ("recalcitrant", "Adjective", "Stubbornly uncooperative toward authority or rules", "Advanced"),
    ("sanguine", "Adjective", "Optimistic or positive, especially in a difficult situation", "Advanced"),
    ("truculent", "Adjective", "Eager or quick to argue or fight; aggressively defiant", "Advanced"),
    ("vacillate", "Verb", "To keep changing between different opinions or actions; be indecisive", "Advanced"),
    ("zealous", "Adjective", "Having or showing great energy and enthusiasm for a cause", "Advanced"),
    ("acrimony", "Noun", "Bitterness or ill feeling in speech or manner", "Advanced"),
    ("benign", "Adjective", "Gentle and kind; not harmful", "Advanced"),
    ("cacophony", "Noun", "A harsh, unpleasant mixture of loud sounds", "Advanced"),
    ("fastidious", "Adjective", "Very concerned about accuracy and detail; hard to please", "Advanced"),
]

LEARNED_WORDS = {
    "happy", "brave", "begin", "huge",
    "abundant", "genuine", "fragile", "adapt",
    "ephemeral", "benign",
}


def main():
    rows = BASIC + INTERMEDIATE + ADVANCED
    df = pd.DataFrame(rows, columns=["word", "part_of_speech", "meaning", "level"])
    df["learned"] = df["word"].apply(lambda w: "Yes" if w in LEARNED_WORDS else "No")
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)

    assert len(df) == 100, "Expected 100 rows"
    assert df["word"].is_unique, "Words must be unique"
    assert df["level"].value_counts().to_dict() == {"Basic": 30, "Intermediate": 40, "Advanced": 30}
    assert (df["learned"] == "Yes").sum() == 10

    os.makedirs("data", exist_ok=True)
    df[["word", "part_of_speech", "meaning", "level", "learned"]].to_csv(
        "data/word_list.csv", index=False, encoding="utf-8"
    )
    print("Success! Created 100 records in data/word_list.csv")


if __name__ == "__main__":
    main()
