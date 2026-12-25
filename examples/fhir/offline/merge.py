"""A three-way merge of two edits to one FHIR resource: the answer to the 'Something to write' step.

base   = the server's copy when the device last synced it
mine   = the device's copy, edited offline
theirs = the server's copy now, edited by someone else

It works on top-level elements (telecom, address, name...). An element changed on one side only
takes that side's value. An element changed on both sides to different values is a conflict,
which a person must resolve: the function never picks a winner itself.
"""

IGNORED = {"meta", "text"}


def merge(base: dict, mine: dict, theirs: dict) -> tuple[dict, list[str]]:
    merged, conflicts = dict(theirs), []
    for key in sorted((set(base) | set(mine) | set(theirs)) - IGNORED):
        b, m, t = base.get(key), mine.get(key), theirs.get(key)
        if m == b or m == t:
            continue                 # I did not change it, or we made the same change
        if t == b:
            if m is None:
                merged.pop(key, None)  # only I changed it: I removed it
            else:
                merged[key] = m        # only I changed it: take mine
        else:
            conflicts.append(key)    # we both changed it, differently
    return merged, conflicts
