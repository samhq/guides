"""A small HL7 version 2 parser, written to show how the format works (FHIR guide, "HL7 v2 to FHIR").

    msg = parse(text)
    msg.segments("OBX")            # every OBX segment
    msg["PID"].get(5, 1, 1)        # PID-5.1.1: first repetition, first component (family name)
    msg["PID"].repeats(3)          # every repetition of PID-3, each as a list of components
    ack(msg, "AA")                 # an acknowledgement message for msg

Positions are counted from 1, as in the v2 standard: PID-5.2 is the fifth field, second component.
For real work use a maintained library (the guide names some); this one handles the common cases:
segments, fields, repetitions, components, subcomponents and escape sequences.
"""
import datetime

SEGMENT_END = "\r"


class Message:
    def __init__(self, segments, separators):
        self._segments = segments
        self.sep = separators        # field, component, repetition, escape, subcomponent

    def segments(self, name):
        return [s for s in self._segments if s.name == name]

    def __getitem__(self, name):
        found = self.segments(name)
        if not found:
            raise KeyError(f"no {name} segment")
        return found[0]

    @property
    def type(self):
        """The message type, such as ADT^A04, from MSH-9."""
        return f"{self['MSH'].get(9, 1, 1)}^{self['MSH'].get(9, 1, 2)}"

    @property
    def control_id(self):
        return self["MSH"].get(10)


class Segment:
    def __init__(self, name, fields, sep):
        self.name, self._fields, self._sep = name, fields, sep

    def raw(self, field):
        """Field n exactly as sent, or "" if it is not there."""
        return self._fields[field] if field < len(self._fields) else ""

    def repeats(self, field):
        """Every repetition of a field, each as a list of unescaped components."""
        f, c, r, e, s = self._sep
        value = self.raw(field)
        if value == "" or (self.name == "MSH" and field <= 2):
            return [[value]] if value else []
        return [[unescape(comp, self._sep) for comp in rep.split(c)] for rep in value.split(r)]

    def get(self, field, repetition=1, component=1, subcomponent=None):
        """One value: field, repetition, component (and subcomponent), counted from 1."""
        reps = self.repeats(field)
        if repetition > len(reps) or component > len(reps[repetition - 1]):
            return ""
        value = reps[repetition - 1][component - 1]
        if subcomponent:
            parts = value.split(self._sep[4])
            return parts[subcomponent - 1] if subcomponent <= len(parts) else ""
        return value


def escape(text, sep):
    """The reverse of unescape: free text that contains a separator, made safe to put in a field."""
    f, c, r, e, s = sep
    table = {e: "E", f: "F", c: "S", s: "T", r: "R"}             # the escape character first
    return "".join(f"{e}{table[ch]}{e}" if ch in table else ch for ch in text)


def unescape(text, sep):
    """Replaces v2 escape sequences: \\F\\ field, \\S\\ component, \\T\\ subcomponent,
    \\R\\ repetition, \\E\\ escape. (Formatting escapes such as \\.br\\ are left alone.)"""
    f, c, r, e, s = sep
    table = {"F": f, "S": c, "T": s, "R": r, "E": e}
    out, i = [], 0
    while i < len(text):
        if text[i] == e:
            end = text.find(e, i + 1)
            if end > i and text[i + 1:end] in table:
                out.append(table[text[i + 1:end]])
                i = end + 1
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def parse(text):
    """Parses one message. Segments end with a carriage return; a newline is accepted too,
    because messages pasted into files often have them."""
    text = text.replace("\r\n", "\r").replace("\n", "\r").strip("\r")
    if not text.startswith("MSH"):
        raise ValueError("a message must start with an MSH segment")
    field_sep = text[3]
    encoding = text[4:8]                       # usually ^~\&
    sep = (field_sep, encoding[0], encoding[1], encoding[2], encoding[3])
    segments = []
    for line in text.split(SEGMENT_END):
        if not line:
            continue
        parts = line.split(field_sep)
        if parts[0] == "MSH":
            # MSH-1 is the field separator itself, so MSH fields are shifted by one.
            parts = ["MSH", field_sep] + parts[1:]
        segments.append(Segment(parts[0], parts, sep))
    return Message(segments, sep)


def v2_datetime(value):
    """A v2 date or date-time (YYYYMMDD[HHMM[SS]][+ZZZZ]) as a FHIR date or dateTime."""
    if not value:
        return None
    tz = ""
    for sign in "+-":
        if sign in value[8:]:
            value, zone = value[:8] + value[8:].split(sign)[0], value[8:].split(sign)[1]
            tz = f"{sign}{zone[:2]}:{zone[2:4]}"
    digits = value.split(".")[0]
    if len(digits) == 8:
        datetime.date(int(digits[:4]), int(digits[4:6]), int(digits[6:8]))   # raises if not a real date
        return f"{digits[:4]}-{digits[4:6]}-{digits[6:8]}"
    if len(digits) not in (12, 14):
        raise ValueError(f"not a v2 date-time: {value}")
    seconds = digits[12:14] or "00"
    datetime.datetime(int(digits[:4]), int(digits[4:6]), int(digits[6:8]), int(digits[8:10]), int(digits[10:12]), int(seconds))
    return f"{digits[:4]}-{digits[4:6]}-{digits[6:8]}T{digits[8:10]}:{digits[10:12]}:{seconds}{tz}"


def ack(msg, code, text="", sending=("CLINIC", "RIVERSIDE"), error=("207", "Application internal error")):
    """An ACK for msg: AA accepted; AE error, the receiver could not process this message;
    AR rejected, the receiver does not take this kind of message (type, event, version or
    processing id) or cannot take any now. error is the ERR-3 code from table 0357."""
    f = msg.sep[0]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S+0000")
    msh = msg["MSH"]
    lines = [
        f"MSH{f}{msg['MSH'].raw(2)}{f}{sending[0]}{f}{sending[1]}{f}{msh.raw(3)}{f}{msh.raw(4)}{f}{now}{f}{f}"
        f"ACK^{msh.get(9, 1, 2)}^ACK{f}ACK-{msg.control_id}{f}P{f}{msh.raw(12)}",
        f"MSA{f}{code}{f}{msg.control_id}",
    ]
    if code != "AA" and text:
        # ERR-3: the error code (table 0357: 207 "application internal error", 200
        # "unsupported message type"), ERR-4: severity E (error), ERR-7: the details.
        lines.append(f"ERR{f}{f}{f}{error[0]}^{error[1]}^HL70357{f}E{f}{f}{f}{escape(text, msg.sep)}")
    return SEGMENT_END.join(lines) + SEGMENT_END
