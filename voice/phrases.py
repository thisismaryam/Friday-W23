"""Cut the model's streamed answer into phrases the voice can say while the model keeps writing.

Every phrase ends at , . ? ! or after max_words words. The first phrase may also end sooner, at a
natural pause, because Piper's time to the first sound grows with the phrase's length (measured: 60-220 ms
for 4-5 words, 80-380 ms for the whole first clause) while the model streams the words in a few ms. So FRIDAY starts talking sooner. To sound natural, the early cut is made only where a speaker would pause
anyway: after a word ending in : ; . ! ? (also inside quotes: "merci."), or, after at least first_words words,
just before a word that starts a new part of the sentence ("and", "with", "to", "is", "that", ...) and never
right after a word that leads into the next one ("a", "the", "your", ...). With no such place the
first phrase ends at punctuation as usual.
"""
import re

ENDS = (".", "?", "!", ",")
FIRST_WORDS = 4
# words a spoken phrase should not stop on: they lead straight into the next word
LEADS_ON = {
    "a", "an", "the", "and", "but", "or", "nor", "so", "to", "of", "for", "with", "in", "on", "at", "by", "from",
    "into", "about", "than", "as", "if", "that", "this", "these", "those", "my", "your", "our", "their", "his",
    "her", "its", "is", "are", "was", "were", "be", "am", "can", "could", "will", "would", "should", "may",
    "might", "must", "do", "does", "did", "have", "has", "had", "not", "very", "really", "just", "i", "you",
    "we", "they", "he", "she", "it", "there", "um", "uh",
}
# words a new part of the sentence starts with: a natural place to pause just before them
STARTS_PART = {
    "and", "but", "or", "so", "because", "with", "without", "in", "on", "at", "by", "for", "from", "to", "into",
    "about", "of", "that", "which", "who", "where", "when", "while", "is", "are", "was", "were", "if", "than",
    "like", "after", "before", "until", "since", "then",
}
PAUSES = (":", ";", ".", "!", "?")         # inside the text, maybe before a closing quote
QUOTES = "\"'“”‘’()"


def split_first(buffer, first_words=FIRST_WORDS):
    """(phrase, rest) at the first natural pause in buffer that a whole word follows, else None.

    The pause is after a word ending in : ; . ! ? (quotes aside), or, from word first_words on, before a whole
    word from STARTS_PART, as long as the phrase does not end on a word from LEADS_ON.
    A word is whole once something follows it: text that ends without a space may still be streaming
    ("Wh" + "isk" + "ers")."""
    words = list(re.finditer(r"\S+", buffer))
    whole = len(words) if buffer[-1:].isspace() else len(words) - 1
    plain = [w.group().strip(QUOTES).lower() for w in words]
    for n in range(1, whole):                    # word n ends the phrase, word n + 1 must be whole too
        if plain[n - 1].endswith(PAUSES) or (     # "stretch:" or "merci." with its quotes: a pause already
                n >= first_words and plain[n - 1] not in LEADS_ON and plain[n] in STARTS_PART):
            end = words[n - 1].end()
            return buffer[:end].strip(), buffer[end:]
    return None


def phrases(pieces, max_words=12, first_words=FIRST_WORDS):
    """pieces: the small bits of text a streamed reply arrives in. Yields one phrase at a time.

    first_words=None keeps the first phrase to the same rule as the rest."""
    buffer, first = "", first_words is not None
    for piece in pieces:
        buffer += piece
        if buffer.rstrip().endswith(ENDS) or len(buffer.split()) >= max_words:
            phrase = buffer.strip()
            if phrase:
                yield phrase
                first = False
            buffer = ""
        elif first and (cut := split_first(buffer, first_words)):
            yield cut[0]
            buffer, first = cut[1], False
    phrase = buffer.strip()
    if phrase:
        yield phrase
