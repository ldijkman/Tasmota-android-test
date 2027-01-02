"""Minimal Kokoro TTS (onnxruntime only): misaki dictionaries for G2P, af_heart voice.
kokoro_onnx / espeak are not installable in this sandbox, so this is the same model
with a dictionary phonemizer and hand-written IPA for the special words."""
import json, re, sys, wave
import numpy as np, onnxruntime as rt

K = '/home/claude/kokoro/'   # kokoro-v1.0.int8.onnx + voices-v1.0.bin (GitHub thewh1teagle/kokoro-onnx, tag model-files-v1.0); src/ = that repo; misaki/ = github.com/hexgrad/misaki
VOCAB = json.load(open(K + 'src/src/kokoro_onnx/config.json'))['vocab']
GOLD = json.load(open(K + 'misaki/misaki/data/us_gold.json'))
SILVER = json.load(open(K + 'misaki/misaki/data/us_silver.json'))
OWN = {  # words not in the dictionaries (or said our way)
    'tapo': 'tˈɑpO', 'kasa': 'kˈɑsə', 'ikea': 'Ikˈiə', 'tasmota': 'tæzmˈOtə', 'shelly': 'ʃˈɛli', 'hue': 'hjˈu',
    'bilresa': 'bɪlɹˈɛsə', 'dirigera': 'dˌɪɹɪɡˈɛɹə', 'innr': 'ˈɪnəɹ',
    'loo-bairt': 'lˈubɛɹt', 'dike-mun': 'dˈIkmən', 'claude': 'klˈɔd',
    'anthropic': 'ænθɹˈɑpɪk', 'lubèrth': 'lˈubɛɹt', 'app': 'ˈæp',
    'twenty-eight': 'twˈɛnti ˈAt', 'fifty-seven': 'fˈɪfti sˈɛvən', 'colour': 'kˈʌləɹ',
    'wi-fi': 'wˈIfI', 'android': 'ˈændɹɔɪd', 'sixty': 'sˈɪksti', 'philips': 'fˈɪlɪps', 'tailscale': 'tˈAlskAl',
    'pc': 'pˌisˈi', 'temperatures': 'tˈɛmpɹəʧəɹz', 'averages': 'ˈævəɹɪʤᵻz',
    'openbeken': 'ˈOpᵊnbˌɛkən', 'autoexec': 'ˌɔtOɛɡzˈɛk', 'lsc': 'ˌɛlˌɛssˈi', 'github': 'ɡˈɪthˌʌb',
    'schedules': 'skˈɛʤˌulz', 'minutes': 'mˈɪnəts', 'discussions': 'dəskˈʌʃənz',
    'cameras': 'kˈæməɹəz', 'carries': 'kˈɛɹiz', 'characters': 'kˈɛɹəktəɹz', 'denied': 'dənˈId', 'opens': 'ˈOpᵊnz',
    'recorders': 'ɹəkˈɔɹdəɹz', 'resets': 'ɹisˈɛts', 'wanted': 'wˈɑntᵻd', 'dialout': 'dˈIᵊlˌWt', 'gigahertz': 'ɡˈɪɡəhˌɜɹts',
    'opened': 'ˈOpᵊnd', 'autostart': 'ˈɔtOstˌɑɹt', 'commands': 'kəmˈændz', 'pcs': 'pˌisˈiz', 'start-up': 'stˈɑɹtˌʌp', 'switches': 'swˈɪʧᵻz', 'sleeps': 'slˈips', 'starts': 'stˈɑɹts',
    'tuya': 'tˈujə', 'rene': 'ɹənˈA', 'zeldenthuis': 'zˈɛldᵊnthˌWs',
    'devices': 'dəvˈIsᵻz', 'apps': 'ˈæps', 'gets': 'ɡˈɛts', 'makes': 'mˈAks', 'releases': 'ɹəlˈisᵻz',
    'kilobytes': 'kˈɪləbˌIts', 'sasha': 'sˈɑʃə', 'kotlyar': 'kˈɑtljɑɹ',
    'mood': 'mˈud', 'moods': 'mˈudz',
    'applications': 'ˌæpləkˈAʃənz', 'subnets': 'sˈʌbnˌɛts', 'inet': 'ˈInˌɛt', 'openwrt': 'ˌOpᵊn dˌʌbᵊljuˌɑɹtˈi', 'advertise': 'ˈædvəɹtˌIz',
    'sd': 'ˌɛsdˈi', 'digits': 'dˈɪʤəts', 'passwords': 'pˈæswˌɜɹdz',
    'samsung': 'sˈæmsʌŋ', 'encrypted': 'ɛnkɹˈɪptᵻd', "loo-bairt's": 'lˈubɛɹts', 'wav': 'wˈæv', 'babies': 'bˈAbiz', 'listeners': 'lˈɪsᵊnəɹz', 'videos': 'vˈɪdiˌOz', 'qr': 'kjˌuˈɑɹ', 'zigbee': 'zˈɪɡbi',
}
import os
# full.onnx = kokoro-v1.0.onnx of the same release (310 MB): cleaner sound than the small int8 one
SESS = rt.InferenceSession(K + ('full.onnx' if os.path.exists(K + 'full.onnx') else 'kokoro-v1.0.int8.onnx'), providers=['CPUExecutionProvider'])
INS = {i.name: i for i in SESS.get_inputs()}
TOK = 'input_ids' if 'input_ids' in INS else 'tokens'
VOICE = np.load(K + 'voices-v1.0.bin')['af_heart']
VOWELS = set('aeiouAEIOUæɑɒɔəɛɪʊʌɜᵻ')


def word(w, nxt=''):
    lw = w.lower()
    if lw == 'the':
        return 'ði' if nxt[:1] in VOWELS else 'ðə'
    if lw == 'a':
        return 'ɐ'
    for d in (OWN,):
        if lw in d:
            return d[lw]
    for d in (GOLD, SILVER):
        for k in (w, lw, w.capitalize()):
            if k in d:
                v = d[k]
                return v['DEFAULT'] if isinstance(v, dict) else v
    if lw.endswith("'s") and lw[:-2] in GOLD:
        return word(lw[:-2]) + 'z'
    if '-' in lw:
        return ' '.join(word(p) for p in lw.split('-') if p)
    raise KeyError(w)


def g2p(text):
    parts = re.findall(r"[A-Za-zÀ-ÿ'][A-Za-zÀ-ÿ'\-]*|\d+|[.,!?;:]", text)
    out, missing = [], []
    for i in range(len(parts) - 1, -1, -1):  # backwards, so 'the' sees the next phonemes
        p = parts[i]
        if p in '.,!?;:':
            out.insert(0, p)
            continue
        try:
            ph = word(p, out[0] if out else '')
        except KeyError:
            missing.append(p); ph = ''
        out.insert(0, ph)
    s = ''
    for p in out:
        s += p if p in '.,!?;:' else (' ' if s else '') + p
    return s, missing


def speak(text, speed=0.9):
    """Sentence by sentence (the model takes max 510 tokens), 24 kHz float audio."""
    chunks = []
    for sent in re.split(r'(?<=[.!?])\s+', text.strip()):
        ph, miss = g2p(sent)
        if miss:
            raise SystemExit('missing words: %s' % miss)
        toks = [VOCAB[c] for c in ph if c in VOCAB][:510]
        style = VOICE[len(toks) - 1][None, :] if VOICE.ndim == 3 else VOICE[len(toks) - 1]
        inp = {TOK: np.array([[0, *toks, 0]], dtype=np.int64),
               'style': np.asarray(style, dtype=np.float32).reshape(1, -1),
               'speed': np.array([speed], dtype=np.float32 if INS['speed'].type == 'tensor(float)' else np.int32)}
        a = np.asarray(SESS.run(None, inp)[0]).ravel()
        chunks += [a, np.zeros(int(24000 * 0.18), np.float32)]
    return np.concatenate(chunks[:-1])


def save(path, audio):
    a = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(a.tobytes())


if __name__ == '__main__':
    t = ' '.join(sys.argv[1:]) or 'One IKEA button. It now switches your Tasmota lights.'
    print(g2p(t))
    save('/tmp/test.wav', speak(t))
