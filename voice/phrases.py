"""Cut the model's streamed answer into phrases the voice can say while the model keeps writing."""

ENDS = (".", "?", "!", ",")


def phrases(pieces, max_words=12):
    """pieces: the small bits of text a streamed reply arrives in. Yields one phrase at a time."""
    # TODO 4 (s6-w23-d1, note "Stream the model, speak in phrases"): keep a buffer. Add each piece to it.
    #   When the buffer (with spaces stripped from its end) ends with one of ENDS, or holds max_words words
    #   or more, yield it stripped and start a new, empty buffer. After the loop, yield whatever is left,
    #   unless it is only spaces. Right now FRIDAY waits for the whole answer: no streaming at all.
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
