"""Turn typed English text into a voice-over, on this PC, with the Kokoro voice model.

Run directly with a .json request (text, voice, speed), it downloads the voices
the first time and adds the speech to data/sound/files/.
"""

import json
import os
import re
import sys
import tempfile
import unicodedata
import wave
from functools import lru_cache
from pathlib import Path

try:
    import runtime
    import sound
    import speech_model
    from fetch import BASE_DIR, log
except ImportError:
    from scripts import runtime, sound, speech_model
    from scripts.fetch import BASE_DIR, log

FOLDER = "roman-voice"
SOUNDS_FILE = BASE_DIR / "data" / "say_words.json"
RATE = 24000
MOST_SOUNDS = 400
MAX_TEXT = 2000
SPEED_MIN, SPEED_MAX = 0.7, 1.4
VOICES = {
    "af_heart": "Heart", "af_bella": "Bella", "af_sarah": "Sarah", "am_michael": "Michael", "am_fenrir": "Fenrir",
    "am_puck": "Puck", "bf_emma": "Emma", "bm_george": "George", "bm_fable": "Fable",
}
STANDARD_VOICE = "am_michael"
NOTHING_TO_SAY = "Type something for the voice to say."
_KOKORO = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231"
_WORDS = "https://raw.githubusercontent.com/hexgrad/misaki/fba1236595f2d2bf21d414ba6e57d25256afada3/misaki/data"
_GUESS = "https://raw.githubusercontent.com/Kyubyong/g2p/c6439c274c42b9724a7fee1dc07ca6a4c68a0538/g2p_en"
FILES = [
    {"name": name, "url": url, "size": size, "sha256": sha256} for name, url, size, sha256 in (
        ("model.onnx", f"{_KOKORO}/onnx/model_quantized.onnx", 92361116, "fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478"),
        ("tokenizer.json", f"{_KOKORO}/tokenizer.json", 3497, "77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34"),
        ("af_heart.bin", f"{_KOKORO}/voices/af_heart.bin", 522240, "d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b"),
        ("af_bella.bin", f"{_KOKORO}/voices/af_bella.bin", 522240, "f69d836209b78eb8c66e75e3cda491e26ea838a3674257e9d4e5703cbaf55c8b"),
        ("af_sarah.bin", f"{_KOKORO}/voices/af_sarah.bin", 522240, "4409fbc125afabacc615d94db5398d847006a737b0247d6892b7a9a0007a2f0a"),
        ("am_michael.bin", f"{_KOKORO}/voices/am_michael.bin", 522240, "1d1f21dd8da39c30705cd4c75d039d265e9bc4a2a93ed09bc9e1b1225eb95ba1"),
        ("am_fenrir.bin", f"{_KOKORO}/voices/am_fenrir.bin", 522240, "c27989f741f7ee34d273a39d8a595cc0837d35f5ced9a29b7cc162614616df43"),
        ("am_puck.bin", f"{_KOKORO}/voices/am_puck.bin", 522240, "fcf73c989033e9233e0b98713eca600c8c74dcc1614b37009d5450ff4a2274a0"),
        ("bf_emma.bin", f"{_KOKORO}/voices/bf_emma.bin", 522240, "669fe0647f9dd04fcab92f1439a40eeb4c8b4ab1f82e4996fe3d918ce4a63b73"),
        ("bm_george.bin", f"{_KOKORO}/voices/bm_george.bin", 522240, "c4b235a4c1f2cd3b939fed08b899ce9385638b763f7b73a59616c4fc9bd6c9bc"),
        ("bm_fable.bin", f"{_KOKORO}/voices/bm_fable.bin", 522240, "f889083196807b4adb15e9204252165f503b8d33d3982e681c52443c49d798f1"),
        ("us_gold.json", f"{_WORDS}/us_gold.json", 3000469, "dc414872a49a28ae6c141463d502fd945f3b2fde040484fdc47d00cc4612686f"),
        ("us_silver.json", f"{_WORDS}/us_silver.json", 3099517, "de8f67be911bb6c659187b4a65fd966b6a30e56350e0f790d763210b053ac475"),
        ("gb_gold.json", f"{_WORDS}/gb_gold.json", 2838552, "29e62f4b60261c88f7f3c2c7811ca3825978948090b72d2b27d565b729282f71"),
        ("gb_silver.json", f"{_WORDS}/gb_silver.json", 3663898, "48131e2d92ccc41655f4543e87e0f938e71463eb5a54be7f0693bb712ebb6bce"),
        ("checkpoint20.npz", f"{_GUESS}/checkpoint20.npz", 3342298, "b8af35e4596d8dd5836dfd3fe9b2ba4f97b9c311efe8879544cbcfcbd566d8c6"),
    )
]

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
MARKS = ";:,.!?…"
VOWELS = "AIOQWYaiuæɑɒɔəɛɜɪʊʌᵻ"
US_SOUNDS = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AH0": "ə", "AO": "ɔ", "AW": "W", "AY": "I", "B": "b", "CH": "ʧ", "D": "d", "DH": "ð", "EH": "ɛ",
    "ER": "ɜɹ", "ER0": "əɹ", "EY": "A", "F": "f", "G": "ɡ", "HH": "h", "IH": "ɪ", "IY": "i", "JH": "ʤ", "K": "k", "L": "l", "M": "m",
    "N": "n", "NG": "ŋ", "OW": "O", "OY": "Y", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "UH": "ʊ", "UW": "u",
    "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}
GB_SOUNDS = {**US_SOUNDS, "AA": "ɑː", "AO": "ɔː", "ER": "ɜː", "ER0": "ə", "IY": "iː", "OW": "Q", "UW": "uː"}
GUESSED = (
    "<pad> <unk> <s> </s> AA0 AA1 AA2 AE0 AE1 AE2 AH0 AH1 AH2 AO0 AO1 AO2 AW0 AW1 AW2 AY0 AY1 AY2 B CH D DH EH0 EH1 EH2 ER0 ER1 ER2 "
    "EY0 EY1 EY2 F G HH IH0 IH1 IH2 IY0 IY1 IY2 JH K L M N NG OW0 OW1 OW2 OY0 OY1 OY2 P R S SH T TH UH0 UH1 UH2 UW UW0 UW1 UW2 V W Y Z ZH"
).split()


def folder():
    return runtime.whisper_home() / FOLDER


def installed():
    return (folder() / "model.onnx").is_file()


def number_words(number):
    """Say a whole number in words."""
    if number < 20:
        return ONES[number]
    if number < 100:
        return TENS[number // 10] + (f" {ONES[number % 10]}" if number % 10 else "")
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if number >= size:
            return f"{number_words(number // size)} {name}" + (f" {number_words(number % size)}" if number % size else "")
    return ""


def _year_words(number):
    first, last = divmod(number, 100)
    if number % 1000 < 10:
        return number_words(number)
    return f"{number_words(first)} " + ("hundred" if not last else f"oh {ONES[last]}" if last < 10 else number_words(last))


def _say_number(match):
    text, ending = match.group(1).replace(",", ""), (match.group(2) or "").lower()
    whole, _, rest = text.partition(".")
    if len(whole) > 12:
        words = " ".join(ONES[int(digit)] for digit in whole)
    elif len(match.group(1)) == 4 and not rest and not ending and 1100 <= int(whole) < 2100:
        words = _year_words(int(whole))
    else:
        words = number_words(int(whole))
    if rest:
        words += " point " + " ".join(ONES[int(digit)] for digit in rest)
    if ending:
        start, _, last = words.rpartition(" ")
        last = ORDINALS.get(last) or (f"{last[:-1]}ieth" if last.endswith("y") else f"{last}th")
        words = f"{start} {last}".strip()
    return f" {words} "


def spoken_text(text, sounds=None):
    """Write numbers and signs as words, and use the user's own spelling for difficult names."""
    text = unicodedata.normalize("NFKC", str(text or "")).translate({0x2018: "'", 0x2019: "'", 0x2014: ",", 0x2013: "-"})
    for word, sound in sorted((sounds or {}).items(), key=lambda item: -len(item[0])):
        text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", lambda _: sound, text, flags=re.IGNORECASE)
    for sign, names in (("$", "dollar dollars"), ("£", "pound pounds"), ("€", "euro euros")):
        one, many = names.split()
        text = re.sub(rf"{re.escape(sign)}\s?(\d[\d,]*(?:\.\d+)?)", lambda m: f"{m.group(1)} {one if m.group(1) == '1' else many}", text)
    for sign, word in (("&", " and "), ("%", " percent "), ("+", " plus "), ("=", " equals "), ("@", " at ")):
        text = text.replace(sign, word)
    text = re.sub(r"#(?=\d)", "number ", text)
    text = re.sub(r"(\d(?:[\d,]*\d)?(?:\.\d+)?)(st|nd|rd|th)?(?![\d])", _say_number, text, flags=re.IGNORECASE)
    text = re.sub(r"[-_/]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=2)
def _words(british):
    known = {}
    for name in ("silver", "gold"):
        for word, sound in json.loads((folder() / f"{'gb' if british else 'us'}_{name}.json").read_text(encoding="utf-8")).items():
            sound = sound if isinstance(sound, str) else sound.get("DEFAULT")
            if sound:
                known[word] = sound
                if len(word) > 1 and word[0].isupper() and word[1:].islower():
                    known.setdefault(word.lower(), sound)
    return known


@lru_cache(maxsize=1)
def _guesser():
    import numpy as np

    with np.load(folder() / "checkpoint20.npz") as saved:
        return {name: saved[name] for name in saved.files}


def _guess(word, british):
    """Guess how an unknown word sounds from its letters, with a small network made for that."""
    import numpy as np

    net = _guesser()

    def cell(x, h, side):
        a = net[f"{side}_w_ih"] @ x + net[f"{side}_b_ih"]
        b = net[f"{side}_w_hh"] @ h + net[f"{side}_b_hh"]
        size = len(h)
        reset, update = (1 / (1 + np.exp(-(a[part] + b[part]))) for part in (slice(0, size), slice(size, 2 * size)))
        return (1 - update) * np.tanh(a[2 * size:] + reset * b[2 * size:]) + update * h

    state = np.zeros(net["enc_w_hh"].shape[1], np.float32)
    for index in [ord(letter) - ord("a") + 3 for letter in word] + [2]:
        state = cell(net["enc_emb"][index], state, "enc")
    last, result, table = 2, "", GB_SOUNDS if british else US_SOUNDS
    for _ in range(3 * len(word) + 5):
        state = cell(net["dec_emb"][last], state, "dec")
        last = int(np.argmax(net["fc_w"] @ state + net["fc_b"]))
        if last == 3:
            break
        name = GUESSED[last].rstrip("012")
        stress = {"1": "ˈ", "2": "ˌ"}.get(GUESSED[last][-1], "")
        result += stress + (table.get(GUESSED[last]) or table.get(name, ""))
    return result


def _ending(sound, kind, british):
    short = "ɪ" if british else "ᵻ"
    if kind == "s":
        return sound + ("s" if sound[-1] in "ptkfθ" else f"{short}z" if sound[-1] in "szʃʒʧʤ" else "z")
    if kind == "ed":
        return sound + (f"{short}d" if sound[-1] in "td" else "t" if sound[-1] in "pkfθʃsʧ" else "d")
    return sound + "ɪŋ"


def word_sounds(word, british=False):
    """How one word sounds, in the alphabet Kokoro was trained with."""
    known = _words(british)
    plain = "".join(letter for letter in unicodedata.normalize("NFD", word) if not unicodedata.combining(letter))
    for form in (plain, plain.lower()):
        if form in known:
            return known[form]
    if len(plain) == 1 or (plain.isupper() and len(plain) <= 5):
        letters = [known.get(letter.upper(), "") for letter in plain if letter.isalpha()]
        return "".join(letter.replace("ˈ", "ˌ") for letter in letters[:-1]) + "".join(letters[-1:])
    lower = plain.lower()
    for kind, ends in (("s", (("'s", ""), ("ies", "y"), ("es", ""), ("s", ""))), ("ed", (("ied", "y"), ("ed", ""), ("ed", "e"))), ("ing", (("ing", ""), ("ing", "e")))):
        for ending, back in ends:
            stem = lower[:-len(ending)] + back
            if lower.endswith(ending) and len(stem) > 1 and not (ending == "s" and stem.endswith("s")):
                doubled = stem[:-1] if kind != "s" and not back and stem[-1:] == stem[-2:-1] else ""
                for form in (stem, doubled):
                    if form in known:
                        return _ending(known[form], kind, british)
    letters = re.sub(r"[^a-z]", "", lower)
    return _guess(letters, british) if letters else ""


def sounds_of(text, british=False):
    """Turn cleaned text into the sounds of Kokoro's alphabet, with the punctuation kept."""
    pieces = re.findall(rf"[^\W\d_]+(?:'[^\W\d_]+)*|[{re.escape(MARKS)}]+", text)
    result = ""
    for index, piece in enumerate(pieces):
        if piece[0] in MARKS:
            result = result.rstrip() + piece[0] + " "
            continue
        word = piece.lower()
        following = next((other for other in pieces[index + 1:index + 2] if other[0] not in MARKS), "")
        after = word_sounds(following, british).lstrip("ˈˌ")[:1] if word in ("the", "to") and following else ""
        special = {
            "a": "ɐ", "an": "ɐn", "i": "ˌI", "the": "ði" if after and after in VOWELS else "ðə",
            "to": "tʊ" if after and after in VOWELS else "tə" if following else "",
        }.get(word)
        result += (special or word_sounds(piece, british)) + " "
    return result.strip()


def _parts(sounds):
    """Split long text at sentence ends, then at commas, then between words."""
    parts = []
    for sentence in re.findall(r"[^.!?…]+[.!?…]*", sounds):
        sentence = sentence.strip()
        while len(sentence) > MOST_SOUNDS:
            at = max(sentence.rfind(mark, 0, MOST_SOUNDS) for mark in ",;:")
            at = at + 1 if at > MOST_SOUNDS // 3 else sentence.rfind(" ", 0, MOST_SOUNDS)
            at = at if at > 0 else MOST_SOUNDS
            parts.append(sentence[:at].strip())
            sentence = sentence[at:].strip()
        if parts and len(parts[-1]) + len(sentence) < 60:
            parts[-1] += f" {sentence}"
        elif sentence:
            parts.append(sentence)
    return parts


def read_sounds():
    """The user's own spellings: how difficult words should sound."""
    try:
        saved = json.loads(SOUNDS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(word): str(sound) for word, sound in saved.items()} if isinstance(saved, dict) else {}


def save_sounds(sounds):
    clean = {}
    for word, sound in (sounds or {}).items():
        word, sound = (" ".join(str(value or "").split())[:60] for value in (word, sound))
        if word and sound:
            clean[word] = sound
    part = SOUNDS_FILE.with_suffix(".json.part")
    try:
        SOUNDS_FILE.parent.mkdir(parents=True, exist_ok=True)
        part.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(part, SOUNDS_FILE)
    finally:
        part.unlink(missing_ok=True)
    return clean


def clean_speed(speed):
    try:
        speed = float(speed)
    except (TypeError, ValueError):
        return 1.0
    return round(max(SPEED_MIN, min(SPEED_MAX, speed)), 2) if speed == speed else 1.0


def speak(text, voice, speed, output, progress=lambda percent: None):
    """Write the text as speech to a .wav file and return its length in seconds."""
    import numpy as np
    import onnxruntime

    voice = voice if voice in VOICES else STANDARD_VOICE
    british = voice.startswith("b")
    parts = _parts(sounds_of(spoken_text(str(text or "")[:MAX_TEXT], read_sounds()), british))
    if not any(letter.isalpha() for part in parts for letter in part):
        raise ValueError(NOTHING_TO_SAY)
    alphabet = json.loads((folder() / "tokenizer.json").read_text(encoding="utf-8"))["model"]["vocab"]
    styles = np.fromfile(folder() / f"{voice}.bin", dtype=np.float32).reshape(-1, 1, 256)
    session = onnxruntime.InferenceSession(str(folder() / "model.onnx"), providers=["CPUExecutionProvider"])
    sound = []
    for number, part in enumerate(parts):
        ids = [alphabet[letter] for letter in part if letter in alphabet][:510]
        if not ids:
            continue
        result = session.run(None, {
            "input_ids": np.array([[0, *ids, 0]], dtype=np.int64), "style": styles[min(len(ids), len(styles) - 1)],
            "speed": np.array([clean_speed(speed)], dtype=np.float32),
        })[0]
        sound.append(np.asarray(result, dtype=np.float32).reshape(-1))
        progress(int(100 * (number + 1) / len(parts)))
    samples = np.concatenate(sound)
    loud = np.flatnonzero(np.abs(samples) > 0.01)
    if len(loud):
        samples = samples[max(0, loud[0] - RATE // 20):loud[-1] + RATE // 5]
    peak = float(np.abs(samples).max()) or 1.0
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    part_file = output.with_name(f"_{output.name}.part")
    try:
        with wave.open(str(part_file), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(RATE)
            handle.writeframes((samples * min(3.0, 0.89 / peak) * 32767).astype("<i2").tobytes())
        os.replace(part_file, output)
    finally:
        part_file.unlink(missing_ok=True)
    return round(len(samples) / RATE, 3)


def prepare():
    """Download the voices the first time, showing the progress in the window."""
    if installed():
        return
    log("Downloading the voices (about 115 MB, only once)...")
    print("ROMAN_STAGE voice", flush=True)
    speech_model.download_files(FILES, folder(), lambda percent: print(f"ROMAN_PROGRESS {percent}", flush=True))
    print("ROMAN_STAGE", flush=True)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    request = json.loads(Path((argv or sys.argv[1:])[0]).read_text(encoding="utf-8"))
    name = " ".join(str(request.get("text") or "").split())[:60]
    try:
        prepare()
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "voice.wav"
            speak(request["text"], request.get("voice"), request.get("speed"), output, lambda percent: print(f"ROMAN_PROGRESS {percent}", flush=True))
            added = sound.add_file(output, "trial", name)
        result = {"name": name, "status": "spoken", "reason": "", "detail": added}
        log(f"Voice-over ready: {added['file']} ({added['seconds']:.1f}s)")
    except speech_model.SpeechModelError as exc:
        log(f"ERROR: the voices could not be downloaded ({exc})")
        result = {"name": name, "status": "sound_tool", "reason": str(exc), "detail": ""}
    except Exception as exc:
        log(f"ERROR: could not make the voice-over: {exc}")
        result = {"name": name, "status": "unspoken", "reason": "", "detail": str(exc)}
    print("ROMAN_RESULT " + json.dumps(result, ensure_ascii=False), flush=True)
    return 0 if result["status"] == "spoken" else 1


if __name__ == "__main__":
    sys.exit(main())
