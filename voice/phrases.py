"""Cut the model's streamed answer into phrases the voice can say while the model keeps writing."""

ENDS = (".", "?", "!", ",")


def phrases(pieces, max_words=12):
    """pieces: the small bits of text a streamed reply arrives in. Yields one phrase at a time."""
    buffer = ""
    for piece in pieces:
        buffer += piece
        if buffer.rstrip().endswith(ENDS) or len(buffer.split()) >= max_words:
            phrase = buffer.strip()
            if phrase:
                yield phrase
            buffer = ""
    phrase = buffer.strip()
    if phrase:
        yield phrase
