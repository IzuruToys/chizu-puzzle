# -*- coding: utf-8 -*-
"""都道府県の歌を作る。歌声は VOICEVOX（ずんだもん）、伴奏はこのスクリプトが合成する。

    VOICEVOX を起動しておいて    python song/make_song.py
    → song.mp3（歌）と data/song.json（歌のどの時刻にどの県を光らせるか）

歌詞は「地方の名前 → 県の名前を番号順に → 県の数」を８地方ぶん。メロディは自作。
"""
import json
import math
import pathlib
import sys
import urllib.request
import wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'song' / 'out'
ENGINE = 'http://127.0.0.1:50021'
TEACHER = 6000        # 楽譜から歌い方（音の高さのゆれ・音量）を作る役
SINGER = 3003         # ずんだもん（ノーマル）
BPM = 126
SR = 48000
FPS = 93.75           # VOICEVOX の歌声のフレーム数（1秒あたり）
BEAT = 60 / BPM
INTRO_BARS = 2

# 和音ごとの「２拍ぶんの音の並び」（前半・後半）。８分音符４つぶん
CELLS = {
    'C': ([64, 64, 67, 67], [72, 72, 67, 67]),
    'Am': ([69, 69, 72, 72], [69, 69, 64, 64]),
    'F': ([65, 65, 69, 69], [72, 72, 69, 69]),
    'Dm': ([62, 62, 65, 65], [69, 69, 65, 65]),
    'G': ([67, 67, 71, 71], [74, 74, 71, 67]),
}
LONG_G = [67, 71, 74, 71]          # 地方の最後の県を１小節にのばすとき
TAG_A, TAG_B = [64, 64, 67, 67], [67, 67, 72, 72]
PROG = {1: ['C'], 3: ['C', 'F', 'G'], 4: ['C', 'Am', 'F', 'G'], 5: ['C', 'Am', 'F', 'Dm', 'G']}
# 伴奏：(ベースの音, 和音の３音)
VOICING = {'C': (48, [55, 60, 64]), 'Am': (45, [57, 60, 64]), 'F': (41, [57, 60, 65]),
           'Dm': (50, [57, 62, 65]), 'G': (43, [55, 59, 62])}

# リズムの型：(音の並びの何番目か / None は休み, ８分音符いくつぶん)
RH = {
    '4': [(0, 1), (1, 1), (2, 1), (3, 1)],
    '3': [(0, 1), (1, 1), (2, 2)],
    '2': [(0, 2), (2, 2)],
    'L3': [(0, 2), (2, 1), (3, 1)],            # おーさか
    'LL': [(0, 2), (2, 2)],                    # とーきょー
    'S4': [(0, 1), (None, 1), (2, 1), (3, 1)],  # とっとり（っ は休み）
    'S3': [(0, 1), (None, 1), (2, 2)],         # いっと
    'E2': [(0, 1), (1, 1), (None, 2)],
}

PREFS = {
    2: ('あおもり', 'あ お も り', '4'), 3: ('いわて', 'い わ て', '3'), 4: ('みやぎ', 'み や ぎ', '3'),
    5: ('あきた', 'あ き た', '3'), 6: ('やまがた', 'や ま が た', '4'), 7: ('ふくしま', 'ふ く し ま', '4'),
    8: ('いばらき', 'い ば ら き', '4'), 9: ('とちぎ', 'と ち ぎ', '3'), 10: ('ぐんま', 'ぐ ん ま', '3'),
    11: ('さいたま', 'さ い た ま', '4'), 12: ('ちば', 'ち ば', '2'), 13: ('とうきょう', 'と きょ', 'LL'),
    14: ('かながわ', 'か な が わ', '4'),
    15: ('にいがた', 'に が た', 'L3'), 16: ('とやま', 'と や ま', '3'), 17: ('いしかわ', 'い し か わ', '4'),
    18: ('ふくい', 'ふ く い', '3'), 19: ('やまなし', 'や ま な し', '4'), 20: ('ながの', 'な が の', '3'),
    21: ('ぎふ', 'ぎ ふ', '2'), 22: ('しずおか', 'し ず お か', '4'), 23: ('あいち', 'あ い ち', '3'),
    24: ('みえ', 'み え', '2'), 25: ('しが', 'し が', '2'), 26: ('きょうと', 'きょ と', 'LL'),
    27: ('おおさか', 'お さ か', 'L3'), 28: ('ひょうご', 'ひょ ご', 'LL'), 29: ('なら', 'な ら', '2'),
    30: ('わかやま', 'わ か や ま', '4'),
    31: ('とっとり', 'と と り', 'S4'), 32: ('しまね', 'し ま ね', '3'), 33: ('おかやま', 'お か や ま', '4'),
    34: ('ひろしま', 'ひ ろ し ま', '4'), 35: ('やまぐち', 'や ま ぐ ち', '4'),
    36: ('とくしま', 'と く し ま', '4'), 37: ('かがわ', 'か が わ', '3'), 38: ('えひめ', 'え ひ め', '3'),
    39: ('こうち', 'こ ち', 'LL'),
    40: ('ふくおか', 'ふ く お か', '4'), 41: ('さが', 'さ が', '2'), 42: ('ながさき', 'な が さ き', '4'),
    43: ('くまもと', 'く ま も と', '4'), 44: ('おおいた', 'お い た', 'L3'), 45: ('みやざき', 'み や ざ き', '4'),
    46: ('かごしま', 'か ご し ま', '4'), 47: ('おきなわ', 'お き な わ', '4'),
}
# 地方：(はじめに歌う名前, 県の番号, しめの「県の数」)
REGIONS = [
    (None, [1], [('い ち ど', '3')]),
    (('と ほ く', 'L3'), [2, 3, 4, 5, 6, 7], [('ろ け ん', 'S4')]),
    (('か ん と', '3'), [8, 9, 10, 11, 12, 13, 14], [('い と', 'S3'), ('ろ け ん', 'S4')]),
    (('ちゅ ぶ', 'LL'), [15, 16, 17, 18, 19, 20, 21, 22, 23], [('きゅ け ん', 'L3')]),
    (('き ん き', '3'), [24, 25, 26, 27, 28, 29, 30], [('に ふ', '2'), ('ご け ん', '3')]),
    (('ちゅ ご く', 'L3'), [31, 32, 33, 34, 35], [('ご け ん', '3')]),
    (('し こ く', '3'), [36, 37, 38, 39], [('よ ん け ん', '4')]),
    (('きゅ しゅ', 'LL'), [40, 41, 42, 43, 44, 45, 46, 47], [('は け ん', 'S4')]),
]


def build():
    """楽譜を作る。返すもの：音符 [(はじまりの拍, 長さの拍, 音の高さ/None, 歌詞)]、小節ごとの和音、光らせる時刻"""
    notes, chords, events = [], [], []
    bar = INTRO_BARS
    chords += ['C', 'G']

    def unit(beat, cell, lyr, rh, stretch=1):
        toks = lyr.split()
        b = beat
        for slot, n in RH[rh]:
            d = n * 0.5 * stretch
            if slot is not None:
                notes.append((b, d, cell[slot], toks.pop(0)))
            b += d
        assert not toks, lyr

    for ri, (head, ids, tag) in enumerate(REGIONS):
        t0 = bar * 4
        if head is None:                                   # 北海道：ほっ かい どー で１小節
            events.append(dict(t=t0, k='h', r=ri))
            events.append(dict(t=t0, k='p', id=1))
            for b, d, key, ly in [(0, .5, 64, 'ほ'), (1, .5, 67, 'か'), (1.5, .5, 67, 'い'), (2, 2, 72, 'ど')]:
                notes.append((t0 + b, d, key, ly))
            chords.append('C')
            bar += 1
        else:
            units = [('h', None, head[0], head[1])] + [('p', i, PREFS[i][1], PREFS[i][2]) for i in ids]
            long_last = len(units) % 2 == 1                # 半端が出る地方は、最後の県を１小節にのばす
            nb = (len(units) + 1) // 2
            prog = PROG[nb]
            chords += prog
            for ui, (kind, pid, lyr, rh) in enumerate(units):
                beat = t0 + ui * 2
                ch = prog[ui // 2]
                events.append(dict(t=beat, k='h', r=ri) if kind == 'h' else dict(t=beat, k='p', id=pid))
                if long_last and ui == len(units) - 1:
                    unit(beat, LONG_G, lyr, rh, stretch=2)
                else:
                    unit(beat, CELLS[ch][ui % 2], lyr, rh)
            bar += nb
        tb = bar * 4                                       # しめの小節：県の数
        events.append(dict(t=tb, k='t', r=ri))
        if len(tag) == 1:
            unit(tb, TAG_B, tag[0][0], tag[0][1])
        else:
            unit(tb, TAG_A, tag[0][0], tag[0][1])
            unit(tb + 2, TAG_B, tag[1][0], tag[1][1])
        chords.append('C')
        bar += 1

    ob = bar * 4                                           # おわり：ぜんぶで よんじゅうなな とどうふけん にっぽん
    events.append(dict(t=ob, k='o'))
    unit(ob, CELLS['F'][0], 'ぜ ん ぶ で', '4')
    unit(ob + 2, CELLS['F'][1], 'よ ん じゅ う', '4')
    unit(ob + 4, CELLS['G'][0], 'な な', '2')
    unit(ob + 8, [67, 67, 69, 71], 'と ど お ふ', '4')
    unit(ob + 10, [74, 74, 0, 0], 'け ん', 'E2')
    for b, d, key, ly in [(12, .5, 72, 'に'), (13, 1, 67, 'ぽ'), (14, 1.5, 72, 'ん')]:
        notes.append((ob + b, d, key, ly))
    chords += ['F', 'G', 'G', 'C', 'C']
    bar += 5
    events.append(dict(t=ob + 16, k='e'))
    return notes, chords, events, bar


# ── 歌声（VOICEVOX） ──
def post(path, body):
    req = urllib.request.Request(ENGINE + path, data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def sing(notes, total_beats, tsec=None, name='vocal'):
    """tsec は「拍 → 秒」。はねるリズムの曲は、ここで裏拍をおくらせる"""
    tsec = tsec or (lambda beat: beat * BEAT)
    fr = lambda beat: int(round(tsec(beat) * FPS))
    score, cur = [], 0.0
    for b, d, key, ly in notes:
        if b > cur + 1e-9:
            score.append(dict(key=None, frame_length=fr(b) - fr(cur), lyric=''))
        score.append(dict(key=key, frame_length=fr(b + d) - fr(b), lyric=ly))
        cur = b + d
    score.append(dict(key=None, frame_length=fr(total_beats) - fr(cur), lyric=''))
    q = json.loads(post('/sing_frame_audio_query?speaker=%d' % TEACHER, dict(notes=score)))
    # 短い音符だと、歌い方のお手本が楽譜の高さに届かないまま次へ行く（半音〜１オクターブ低い）。
    # 楽譜の高さをなめらかにつないだ線を基準にして、お手本のゆれは ±35 セントまでだけ残す。
    f0 = np.array(q['f0'], dtype=np.float64)
    tgt = np.zeros(len(f0))
    for b, d, key, _ in notes:
        tgt[fr(b):fr(b + d)] = math.log2(hz(key))
    idx = np.where(tgt > 0, np.arange(len(tgt)), 0)
    np.maximum.accumulate(idx, out=idx)
    tgt = tgt[idx]                                          # 休みのあいだは前の音の高さを持ちこす
    tgt[tgt == 0] = tgt[tgt > 0][0]
    pad = np.concatenate([np.full(2, tgt[0]), tgt, np.full(2, tgt[-1])])
    tgt = np.convolve(pad, np.ones(5) / 5, mode='valid')    # 音のうつり目を約 50 ミリ秒でつなぐ
    voiced = f0 > 0
    dev = np.clip(np.log2(np.where(voiced, f0, 1)) - tgt, -35 / 1200, 35 / 1200)
    q['f0'] = np.where(voiced, 2 ** (tgt + dev), 0).tolist()
    vol = np.array(json.loads(post('/sing_frame_volume?speaker=%d' % TEACHER, dict(score=dict(notes=score), frame_audio_query=q))))
    mid = [float(vol[fr(b + d * .25):max(fr(b + d * .25) + 1, fr(b + d * .9))].mean()) for b, d, _, _ in notes]
    med = float(np.median(mid))
    for (b, d, _, _), m in zip(notes, mid):                 # 「ん」や句の終わりで声が消えかける音を持ち上げる
        if m < med * .6:
            vol[fr(b):fr(b + d)] *= med * .6 / max(m, 1e-6)
    q['volume'] = vol.tolist()
    q['outputSamplingRate'] = SR
    (OUT / (name + '.json')).write_text(json.dumps(q), encoding='utf-8')
    wav = post('/frame_synthesis?speaker=%d' % SINGER, q)
    (OUT / (name + '.wav')).write_bytes(wav)
    with wave.open(str(OUT / (name + '.wav'))) as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, (w.getframerate(), w.getsampwidth())
        x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768
        if w.getnchannels() == 2:
            x = x.reshape(-1, 2).mean(axis=1)
    return x


# ── 伴奏 ──
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tone(freq, dur, partials, decay, attack=0.004):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = sum(a * np.sin(2 * math.pi * freq * k * t) for k, a in partials)
    env = np.exp(-t / decay) * np.minimum(1, t / attack)
    tail = min(n, int(0.01 * SR))
    env[-tail:] *= np.linspace(1, 0, tail)
    return y * env


def add(buf, at, y, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    y = y[:len(buf) - i]
    buf[i:i + len(y)] += y * gain


def backing(notes, chords, total_sec):
    rng = np.random.default_rng(7)
    buf = np.zeros(int(total_sec * SR) + SR)
    bell = [(1, 1.0), (2, .35), (3, .12)]
    for bi, ch in enumerate(chords):
        t0 = bi * 4 * BEAT
        last = bi == len(chords) - 1
        bass, tri = VOICING[ch]
        if last:                                           # 最後は和音をひとつ鳴らして終わる
            add(buf, t0, tone(hz(bass), 2.2, [(1, 1), (2, .5), (3, .25)], .9), .30)
            for m in tri + [tri[0] + 12]:
                add(buf, t0, tone(hz(m), 2.2, bell, .8), .11)
            continue
        for beat in range(4):
            tb = t0 + beat * BEAT
            if beat in (0, 2):                             # ベース
                add(buf, tb, tone(hz(bass + (0 if beat == 0 else 7)), BEAT * .9, [(1, 1), (2, .55), (3, .3), (4, .12)], .28), .30)
                n = int(.13 * SR)                          # バスドラム
                t = np.arange(n) / SR
                add(buf, tb, np.sin(2 * math.pi * (55 * t + 45 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / .05), .42)
            else:                                          # 手びょうし風
                n = int(.09 * SR)
                t = np.arange(n) / SR
                nz = rng.standard_normal(n)
                nz = np.diff(nz, prepend=0)
                add(buf, tb, (nz * .5 + np.sin(2 * math.pi * 190 * t) * .5) * np.exp(-t / .028), .20)
            for m in tri:                                  # うら拍の和音
                add(buf, tb + BEAT / 2, tone(hz(m), .22, [(1, 1), (2, .3), (4, .08)], .07), .085)
            for half in (0, 1):                            # きざみ
                n = int(.03 * SR)
                nz = np.diff(np.diff(rng.standard_normal(n), prepend=0), prepend=0)
                add(buf, tb + half * BEAT / 2, nz * np.exp(-np.arange(n) / SR / .008), .035 if half else .02)
    # 前そう：これから歌うメロディの出だしを鈴の音で
    for i, m in enumerate([64, 64, 67, 67, 72, 72, 67, 67, 67, 67, 71, 71, 74]):
        add(buf, i * BEAT / 2, tone(hz(m + 12), .5 if i < 12 else 1.2, bell, .22 if i < 12 else .5), .16)
    # 歌のメロディを鈴の音でうすく重ねる（音の高さが聞きとりやすくなる）
    for b, d, key, _ in notes:
        add(buf, b * BEAT, tone(hz(key + 12), max(.2, d * BEAT), bell, .16), .055)
    return buf


def to_mp3(pcm):
    import lameenc
    enc = lameenc.Encoder()
    enc.set_bit_rate(96)
    enc.set_in_sample_rate(SR)
    enc.set_channels(1)
    enc.set_quality(2)
    return bytes(enc.encode(pcm.tobytes())) + bytes(enc.flush())


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    OUT.mkdir(parents=True, exist_ok=True)
    notes, chords, events, bars = build()
    total_beats = bars * 4
    total_sec = total_beats * BEAT
    print('bars', bars, 'notes', len(notes), 'sec %.1f' % total_sec)
    if '--dry' in sys.argv:
        for e in events:
            print(e)
        return
    vocal = sing(notes, total_beats)
    back = backing(notes, chords, total_sec)
    n = max(len(vocal), len(back))
    mix = np.zeros(n)
    mix[:len(vocal)] += vocal / max(1e-9, np.abs(vocal).max()) * .78
    mix[:len(back)] += back * .45
    mix = mix[:int((total_sec + .4) * SR)]
    mix = np.tanh(mix * 1.15)
    mix = mix / np.abs(mix).max() * .94
    pcm = (mix * 32767).astype('<i2')
    with wave.open(str(OUT / 'mix.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    mp3 = to_mp3(pcm)
    (ROOT / 'song.mp3').write_bytes(mp3)
    data = dict(len=round(total_sec, 3),
                kana={str(i): v[0] for i, v in PREFS.items()} | {'1': 'ほっかいどう'},
                ev=[dict(e, t=round(e['t'] * BEAT, 3)) for e in events])
    (ROOT / 'data' / 'song.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8', newline='\n')
    print('song.mp3 %d KB' % (len(mp3) // 1024), 'events', len(events))


if __name__ == '__main__':
    main()
