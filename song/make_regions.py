# -*- coding: utf-8 -*-
"""地方ごとの「場所でおぼえるうた」を作る（８曲）。歌声は VOICEVOX（ずんだもん）、伴奏はここで合成する。

    VOICEVOX を起動しておいて    python song/make_regions.py [地方の番号 …]
    → song-r0.mp3 〜 song-r7.mp3 と data/song_r.json

歌詞は「どの県が どの県の 上下左右にあるか」を歌う。メロディと伴奏は自作で、地方ごとに曲調を変えてある。

楽譜の書き方：１行＝２小節＝８分音符 16 個。
  units … ２拍ずつ４つ。'あ お も り' のように８分音符４つぶんを書く。'-' は休み、'~' は前の音をのばす
  mel   … 同じ 16 個ぶんの音の高さ（ハ長調／イ短調で書き、key で移調する）。'.' は使わない場所
  ch    … 和音。２つなら小節ごと、４つなら２拍ごと
  lit   … 何番目の unit で どの県を光らせるか
units は聞こえるとおりに書く（助詞の「は」は 'わ'、「むこうに」は 'む こ お に'）。画面に出す歌詞は text。
"""
import json
import math
import pathlib
import sys
import wave

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make_song as ms   # noqa: E402

ROOT, OUT, SR = ms.ROOT, ms.OUT, ms.SR
PC = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
TRIAD = {'C': (0, 4, 7), 'G': (7, 11, 14), 'Am': (9, 12, 16), 'F': (5, 9, 12), 'Dm': (2, 5, 9), 'E': (4, 8, 11)}
TAG = 'd5 d5 b4 g4 c5 ~ . .'      # 「おぼえたよ」の節は、どの地方でも同じ

SONGS = [
    dict(r=0, bpm=126, key=0, style='fanfare', lines=[
        dict(text='いちばん 北の 大きな島', units=['い ち ば ん', 'き た の ~', 'お お き な', 'し ~ ま ~'],
             mel='c4 e4 g4 g4 c5 c5 g4 ~ a4 a4 c5 c5 d5 ~ b4 ~', ch=['C', 'C', 'F', 'G'], lit={2: 1}),
        dict(text='北海道は でっかいどう', units=['ほ - か い', 'ど ~ ~ わ', 'で - か い', 'ど ~ ~ ~'],
             mel='e4 . g4 g4 c5 ~ ~ c5 d5 . d5 b4 g4 ~ ~ ~', ch=['C', 'G']),
        dict(text='県庁所在地 札幌市', units=['け ん ちょ ~', 'しょ ざ い ち', 'さ - ぽ ろ', 'し ~ - -'],
             mel='a4 a4 a4 ~ c5 c5 a4 a4 g4 . b4 d5 c5 ~ . .', ch=['F', 'F', 'G', 'C'], tag=True),
    ]),
    dict(r=1, bpm=132, key=-2, style='march', lines=[
        dict(text='てっぺん 青森 りんごの国', units=['て - ぺ ん', 'あ お も り', 'り ん ご の', 'く ~ に ~'],
             mel='g4 . g4 g4 c5 c5 b4 a4 g4 g4 a4 b4 d5 ~ b4 ~', ch=['C', 'G'], lit={1: 2}),
        dict(text='左に 秋田　右は 岩手', units=['ひ だ り に', 'あ き た ~', 'み ぎ わ ~', 'い わ て ~'],
             mel='a4 a4 c5 c5 b4 a4 e4 ~ f4 f4 a4 ~ g4 a4 b4 ~', ch=['Am', 'Am', 'F', 'G'], lit={1: 5, 3: 3}),
        dict(text='その下 山形　右は 宮城', units=['そ の し た', 'や ま が た', 'み ぎ わ ~', 'み や ぎ ~'],
             mel='a4 a4 c5 c5 b4 a4 e4 e4 f4 f4 a4 ~ g4 a4 b4 ~', ch=['Am', 'Am', 'F', 'G'], lit={1: 6, 3: 4}),
        dict(text='いちばん 下は 福島だ', units=['い ち ば ん', 'し た わ ~', 'ふ く し ま', 'だ ~ ~ ~'],
             mel='e5 e5 d5 c5 a4 a4 c5 ~ b4 b4 d5 d5 c5 ~ ~ ~', ch=['C', 'F', 'G', 'C'], lit={2: 7}),
        dict(text='東北 ６県 おぼえたよ', units=['と ~ ほ く', 'ろ - け ん', 'お ぼ え た', 'よ ~ - -'],
             mel='g4 ~ e4 g4 c5 . c5 c5 ' + TAG, ch=['C', 'C', 'G', 'C'], tag=True),
    ]),
    dict(r=2, bpm=150, key=0, style='fast', lines=[
        dict(text='北に 群馬　栃木　茨城', units=['き た に ~', 'ぐ ん ま ~', 'と ち ぎ ~', 'い ば ら き'],
             mel='e4 e4 g4 ~ g4 a4 g4 ~ a4 a4 c5 ~ c5 b4 a4 g4', ch=['C', 'Am'], lit={1: 10, 2: 9, 3: 8}),
        dict(text='まんなか 埼玉　その下 東京', units=['ま ん な か', 'さ い た ま', 'そ の し た', 'と ~ きょ ~'],
             mel='f4 f4 a4 a4 a4 g4 f4 a4 g4 g4 b4 b4 d5 ~ b4 ~', ch=['F', 'G'], lit={1: 11, 3: 13}),
        dict(text='右に つきでた 千葉の半島', units=['み ぎ に ~', 'つ き で た', 'ち ば の ~', 'は ん と ~'],
             mel='e4 e4 g4 ~ g4 a4 g4 e4 a4 a4 c5 ~ c5 b4 a4 ~', ch=['C', 'Am'], lit={2: 12}),
        dict(text='東京の 下は 神奈川だ', units=['と ~ きょ の', 'し た わ ~', 'か な が わ', 'だ ~ - -'],
             mel='f4 ~ a4 a4 g4 g4 b4 ~ c5 c5 d5 e5 c5 ~ . .', ch=['F', 'G', 'C', 'C'], lit={2: 14}),
        dict(text='関東　１都 ６県', units=['か ん と ~', 'い - と ~', 'ろ - け ん', '- - - -'],
             mel='a4 a4 c5 ~ b4 . d5 ~ e5 . d5 c5 . . . .', ch=['F', 'G', 'C', 'C'], tag=True),
    ]),
    dict(r=3, bpm=116, key=2, style='swing', lines=[
        dict(text='日本海がわ　新潟　富山', units=['に ほ ん か', 'い が わ ~', 'に ~ が た', 'と や ま ~'],
             mel='g4 g4 a4 c5 c5 a4 g4 ~ f4 ~ a4 c5 c5 a4 f4 ~', ch=['C', 'F'], lit={2: 15, 3: 16}),
        dict(text='石川　福井　北陸だ', units=['い し か わ', 'ふ く い ~', 'ほ く り く', 'だ ~ - -'],
             mel='e4 g4 a4 g4 e4 d4 c4 ~ g4 g4 b4 b4 d5 ~ . .', ch=['C', 'G'], lit={0: 17, 1: 18}),
        dict(text='海のない県　長野　山梨', units=['う み の ~', 'な い け ん', 'な が の ~', 'や ま な し'],
             mel='a4 a4 c5 ~ c5 b4 a4 a4 f4 f4 a4 ~ a4 c5 a4 f4', ch=['Am', 'F'], lit={2: 20, 3: 19}),
        dict(text='それから 岐阜　海なし ３県', units=['そ れ か ら', 'ぎ ~ ふ ~', 'う み な し', 'さ ん け ん'],
             mel='d4 f4 a4 a4 a4 ~ f4 ~ g4 g4 b4 b4 d5 d5 b4 g4', ch=['Dm', 'G'], lit={1: 21}),
        dict(text='太平洋がわ　静岡　愛知', units=['た い へ い', 'よ ~ が わ', 'し ず お か', 'あ い ち ~'],
             mel='g4 g4 a4 c5 c5 ~ a4 g4 f4 f4 a4 c5 c5 a4 f4 ~', ch=['C', 'F'], lit={2: 22, 3: 23}),
        dict(text='中部 ９県　３つのグループ', units=['ちゅ ~ ぶ ~', 'きゅ ~ け ん', 'み - つ の', 'ぐ る ~ ぷ'],
             mel='f4 ~ a4 ~ g4 ~ b4 b4 c5 . c5 e5 d5 c5 ~ c5', ch=['Dm', 'G', 'C', 'C'], tag=True),
    ]),
    dict(r=4, bpm=126, key=-2, style='sneaky', lines=[
        dict(text='びわ湖の 滋賀は 海がない', units=['び わ こ の', 'し が わ ~', 'う み が ~', 'な い ~ ~'],
             mel='a4 b4 c5 a4 e4 e4 a4 ~ g#4 g#4 b4 ~ e4 e4 ~ ~', ch=['Am', 'E'], lit={1: 25}),
        dict(text='となりの 京都　都のまち', units=['と な り の', 'きょ ~ と ~', 'み や こ の', 'ま ち ~ ~'],
             mel='a4 b4 c5 a4 c5 ~ a4 ~ b4 b4 g#4 e4 a4 a4 ~ ~', ch=['Am', 'Am', 'E', 'Am'], lit={1: 26}),
        dict(text='西に 大きな 兵庫県', units=['に し に ~', 'お お き な', 'ひょ ~ ご ~', 'け ん ~ ~'],
             mel='a4 a4 c5 ~ c5 c5 a4 f4 b4 ~ d5 ~ d5 b4 ~ ~', ch=['F', 'G'], lit={2: 28}),
        dict(text='まんなか 小さな 大阪府', units=['ま ん な か', 'ち い さ な', 'お ~ さ か', 'ふ ~ - -'],
             mel='a4 a4 c5 c5 c5 c5 a4 f4 e4 ~ g#4 b4 g#4 ~ . .', ch=['F', 'E'], lit={2: 27}),
        dict(text='海なし 奈良　東の 三重', units=['う み な し', 'な ~ ら ~', 'ひ が し の', 'み ~ え ~'],
             mel='a4 b4 c5 a4 e4 ~ a4 ~ g#4 g#4 b4 b4 e4 ~ e4 ~', ch=['Am', 'E'], lit={1: 29, 3: 24}),
        dict(text='南の はしは 和歌山だ', units=['み な み の', 'は し わ ~', 'わ か や ま', 'だ ~ - -'],
             mel='a4 b4 c5 a4 c5 c5 a4 ~ b4 b4 g#4 e4 a4 ~ . .', ch=['Am', 'Am', 'E', 'Am'], lit={2: 30}),
        dict(text='近畿　２府 ５県', units=['き ん き ~', 'に ~ ふ ~', 'ご け ん ~', '- - - -'],
             mel='f4 a4 c5 ~ g4 ~ b4 ~ c5 b4 a4 ~ . . . .', ch=['F', 'G', 'Am', 'Am'], tag=True),
    ]),
    dict(r=5, bpm=108, key=-5, style='gentle', lines=[
        dict(text='日本海がわ　山陰だ', units=['に ほ ん か', 'い が わ ~', 'さ ん い ん', 'だ ~ - -'],
             mel='e4 e4 g4 g4 a4 g4 e4 ~ d4 d4 g4 g4 b4 ~ . .', ch=['C', 'G']),
        dict(text='右が 鳥取　左が 島根', units=['み ぎ が ~', 'と - と り', 'ひ だ り が', 'し ま ね ~'],
             mel='a4 a4 c5 ~ c5 . a4 f4 g4 g4 e4 e4 g4 e4 c4 ~', ch=['F', 'C'], lit={1: 31, 3: 32}),
        dict(text='瀬戸内がわは　山陽だ', units=['せ と う ち', 'が わ わ ~', 'さ ん よ ~', 'だ ~ - -'],
             mel='e4 e4 g4 g4 a4 g4 e4 ~ d4 d4 g4 ~ b4 ~ . .', ch=['C', 'G']),
        dict(text='右が 岡山　左が 広島', units=['み ぎ が ~', 'お か や ま', 'ひ だ り が', 'ひ ろ し ま'],
             mel='a4 a4 c5 ~ c5 c5 a4 f4 g4 g4 e4 e4 g4 g4 e4 c4', ch=['F', 'C'], lit={1: 33, 3: 34}),
        dict(text='いちばん 西は 山口だ', units=['い ち ば ん', 'に し わ ~', 'や ま ぐ ち', 'だ ~ - -'],
             mel='a4 a4 c5 c5 b4 b4 d5 ~ d5 d5 b4 g4 c5 ~ . .', ch=['F', 'G', 'G', 'C'], lit={2: 35}),
        dict(text='中国 ５県 おぼえたよ', units=['ちゅ ~ ご く', 'ご け ん ~', 'お ぼ え た', 'よ ~ - -'],
             mel='a4 ~ c5 c5 b4 b4 d5 ~ ' + TAG, ch=['F', 'G', 'G', 'C'], tag=True),
    ]),
    dict(r=6, bpm=120, key=-3, style='latin', lines=[
        dict(text='上の 小さな 香川県', units=['う え の ~', 'ち い さ な', 'か が わ ~', 'け ん ~ ~'],
             mel='c5 c5 g4 ~ e4 e4 g4 g4 g4 g4 b4 ~ d5 b4 ~ ~', ch=['C', 'G'], lit={2: 37}),
        dict(text='左の 愛媛は みかんの国', units=['ひ だ り の', 'え ひ め わ', 'み か ん の', 'く に ~ ~'],
             mel='a4 a4 c5 c5 c5 b4 a4 a4 f4 f4 a4 a4 c5 a4 ~ ~', ch=['Am', 'F'], lit={1: 38}),
        dict(text='右は 徳島　阿波おどり', units=['み ぎ わ ~', 'と く し ま', 'あ わ お ど', 'り ~ - -'],
             mel='c5 c5 g4 ~ e4 e4 g4 g4 g4 g4 b4 b4 d5 ~ . .', ch=['C', 'G'], lit={1: 36}),
        dict(text='下に ひろがる 高知県', units=['し た に ~', 'ひ ろ が る', 'こ ~ ち ~', 'け ん ~ ~'],
             mel='a4 a4 c5 ~ c5 b4 a4 a4 f4 ~ a4 ~ b4 g4 ~ ~', ch=['Am', 'Am', 'F', 'G'], lit={2: 39}),
        dict(text='四国 ４県 おぼえたよ', units=['し こ く ~', 'よ ん け ん', 'お ぼ え た', 'よ ~ - -'],
             mel='a4 a4 c5 ~ b4 b4 d5 d5 ' + TAG, ch=['F', 'G', 'G', 'C'], tag=True),
    ]),
    dict(r=7, bpm=144, key=0, style='rock', lines=[
        dict(text='いちばん 上は 福岡だ', units=['い ち ば ん', 'う え わ ~', 'ふ く お か', 'だ ~ - -'],
             mel='a4 a4 c5 c5 d5 d5 c5 ~ b4 b4 d5 d5 b4 ~ . .', ch=['Am', 'G'], lit={2: 40}),
        dict(text='左に 佐賀　その先 長崎', units=['ひ だ り に', 'さ ~ が ~', 'そ の さ き', 'な が さ き'],
             mel='a4 a4 c5 c5 a4 ~ f4 ~ g#4 g#4 b4 b4 b4 b4 g#4 e4', ch=['F', 'E'], lit={1: 41, 3: 42}),
        dict(text='まんなか 熊本　右は 大分', units=['ま ん な か', 'く ま も と', 'み ぎ わ ~', 'お ~ い た'],
             mel='a4 a4 c5 c5 d5 d5 c5 a4 b4 b4 d5 ~ d5 ~ b4 g4', ch=['Am', 'G'], lit={1: 43, 3: 44}),
        dict(text='右下 宮崎　下は 鹿児島', units=['み ぎ し た', 'み や ざ き', 'し た わ ~', 'か ご し ま'],
             mel='a4 a4 c5 c5 a4 a4 f4 f4 g#4 g#4 b4 ~ b4 b4 g#4 e4', ch=['F', 'E'], lit={1: 45, 3: 46}),
        dict(text='海の むこうに 沖縄だ', units=['う み の ~', 'む こ お に', 'お き な わ', 'だ ~ - -'],
             mel='f4 f4 a4 ~ g4 g4 b4 b4 c5 b4 a4 c5 a4 ~ . .', ch=['F', 'G', 'Am', 'Am'], lit={2: 47}),
        dict(text='九州 ８県 おぼえたよ', units=['きゅ ~ しゅ ~', 'は - け ん', 'お ぼ え た', 'よ ~ - -'],
             mel='c5 ~ c5 ~ b4 . d5 d5 ' + TAG, ch=['F', 'G', 'G', 'C'], tag=True),
    ]),
]

# 伴奏の型（２拍ぶん）。位置は拍。bass=(位置, 根音からの半音), ほかは鳴らす位置
STYLES = {
    'fanfare': dict(bass=[(0, 0), (1, 7)], bw='tri', bd=.3, stab=[.5, 1.5], sw='pulse', sd=.09, kick=[0], snare=[1], hat=[0, .5, 1, 1.5], lead='pulse'),
    'march': dict(bass=[(0, 0), (1, 7)], bw='tri', bd=.26, stab=[.5, 1.5], sw='square', sd=.07, kick=[0], snare=[1], hat=[0, .5, 1, 1.5], lead='bell'),
    'fast': dict(bass=[(0, 0), (.5, 0), (1, 12), (1.5, 0)], bw='tri', bd=.13, stab=[.5, 1.5], sw='pulse', sd=.06, kick=[0, 1], snare=[1], hat=[0, .5, 1, 1.5], lead='pulse'),
    'swing': dict(bass=[(0, 0), (1, 7)], bw='tri', bd=.3, stab=[.5, 1.5], sw='bell', sd=.12, kick=[0], snare=[1], hat=[0, .5, 1, 1.5], lead='bell', swing=.64),
    'sneaky': dict(bass=[(0, 0), (1, 7)], bw='square', bd=.07, stab=[.5, 1.5], sw='pulse', sd=.035, kick=[], snare=[1], hat=[.5, 1.5], lead='square'),
    'gentle': dict(bass=[(0, 0)], bw='tri', bd=.7, arp=[0, .5, 1, 1.5], sw='bell', sd=.3, kick=[], snare=[], hat=[.5, 1.5], lead='bell'),
    'latin': dict(bass=[(0, 0), (.75, 7), (1.5, 12)], bw='tri', bd=.2, stab=[.5, 1.25], sw='bell', sd=.1, kick=[0], snare=[.75, 1.5], hat=[0, .25, .5, .75, 1, 1.25, 1.5, 1.75], lead='bell'),
    'rock': dict(bass=[(0, 0), (.5, 0), (1, 0), (1.5, 0)], bw='saw', bd=.12, power=True, sw='square', sd=.5, kick=[0, 1.5], snare=[1], hat=[0, .5, 1, 1.5], lead='pulse'),
}


def midi(tok, key):
    return 12 * (int(tok[-1]) + 1) + PC[tok[0]] + (1 if '#' in tok else 0) + key


def build(song):
    """返すもの：音符 [(拍, 長さ, 高さ, 歌詞)]、２拍ごとの和音、光らせる時刻（拍）、全体の拍数"""
    notes, chords, events = [], ['C', 'G'], [dict(t=0, k='h', r=song['r'])]
    beat = 4.0                                    # 前そう１小節
    for ln in song['lines']:
        mel = ln['mel'].split()
        assert len(mel) == 16, ln['text']
        ch = ln['ch'] if len(ln['ch']) == 4 else [ln['ch'][0]] * 2 + [ln['ch'][1]] * 2
        chords += ch
        events.append(dict(t=beat, k='l', s=ln['text']))
        if ln.get('tag'):
            events.append(dict(t=beat, k='t', r=song['r']))
        for ui, u in enumerate(ln['units']):
            slots = u.split()
            assert len(slots) == 4, u
            if ui in ln.get('lit', {}):
                events.append(dict(t=beat + ui * 2, k='p', id=ln['lit'][ui]))
            i = 0
            while i < 4:
                if slots[i] in '-~':
                    i += 1
                    continue
                j = i + 1
                while j < 4 and slots[j] == '~':
                    j += 1
                notes.append((beat + ui * 2 + i * .5, (j - i) * .5, midi(mel[ui * 4 + i], song['key']), slots[i]))
                i = j
        beat += 8
    chords += ['C', 'C']
    events.append(dict(t=beat, k='e'))
    return notes, chords, events, beat + 4


def wav_of(kind, freq, t):
    if kind == 'bell':
        return np.sin(2 * math.pi * freq * t) + .35 * np.sin(4 * math.pi * freq * t) + .12 * np.sin(6 * math.pi * freq * t)
    y = np.zeros(len(t))
    k = 1
    while k * freq < 9000 and k < 40:
        if kind == 'tri':
            a = (1 / k ** 2) * (-1) ** ((k - 1) // 2) if k % 2 else 0
        elif kind == 'square':
            a = 1 / k if k % 2 else 0
        elif kind == 'pulse':
            a = math.sin(math.pi * k * .25) / k
        else:
            a = 1 / k
        if a:
            y += a * np.sin(2 * math.pi * freq * k * t)
        k += 1
    return y


def note(kind, m, dur, decay):
    n = max(8, int(dur * SR))
    t = np.arange(n) / SR
    env = np.exp(-t / decay) * np.minimum(1, t / .004)
    tail = min(n, int(.008 * SR))
    env[-tail:] *= np.linspace(1, 0, tail)
    return wav_of(kind, ms.hz(m), t) * env


def backing(song, notes, chords, tsec, total_beats):
    st = STYLES[song['style']]
    key = song['key']
    rng = np.random.default_rng(11 + song['r'])
    beat_s = 60 / song['bpm']
    buf = np.zeros(int(tsec(total_beats) * SR) + SR)
    add = ms.add
    lead = st['lead']
    for ui, ch in enumerate(chords):
        u0 = ui * 2
        tri = [p + key for p in TRIAD[ch]]
        root = 36 + (tri[0] - 36) % 12
        if root > 47:
            root -= 12
        mid = [55 + (p - 55) % 12 for p in tri]
        if ui >= len(chords) - 2:                             # 最後の小節：和音をのばして終わる
            if ui == len(chords) - 2:
                add(buf, tsec(u0), note(st['bw'], root, 2.0, .8), .32)
                for m in mid + [mid[0] + 12]:
                    add(buf, tsec(u0), note('bell', m, 2.0, .7), .1)
            continue
        for pos, iv in st['bass']:
            add(buf, tsec(u0 + pos), note(st['bw'], root + iv, beat_s * .9, st['bd']), .3 if st['bw'] == 'tri' else .12)
        for pos in st.get('stab', []):
            for m in mid:
                add(buf, tsec(u0 + pos), note(st['sw'], m, .25, st['sd']), .07 if st['sw'] == 'bell' else .035)
        for k, pos in enumerate(st.get('arp', [])):
            m = (mid + [mid[0] + 12])[k % 4]
            add(buf, tsec(u0 + pos), note(st['sw'], m + 12, .6, st['sd']), .075)
        if st.get('power'):
            for m in (root + 12, root + 19):
                add(buf, tsec(u0), note(st['sw'], m, beat_s * 1.9, st['sd']), .035)
        for pos in st['kick']:
            n = int(.13 * SR)
            t = np.arange(n) / SR
            add(buf, tsec(u0 + pos), np.sin(2 * math.pi * (55 * t + 45 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / .05), .42)
        for pos in st['snare']:
            n = int(.09 * SR)
            t = np.arange(n) / SR
            nz = np.diff(rng.standard_normal(n), prepend=0)
            add(buf, tsec(u0 + pos), (nz * .5 + np.sin(2 * math.pi * 190 * t) * .5) * np.exp(-t / .028), .2)
        for pos in st['hat']:
            n = int(.03 * SR)
            nz = np.diff(np.diff(rng.standard_normal(n), prepend=0), prepend=0)
            add(buf, tsec(u0 + pos), nz * np.exp(-np.arange(n) / SR / .008), .03 if pos % 1 else .018)
    lg = .16 if lead == 'bell' else .06
    first = [n for n in notes if n[0] < 8]                  # 前そう：歌い出しの１小節を楽器で先に鳴らす
    for b, d, m, _ in first:
        add(buf, tsec(b - 4), note(lead, m + 12, max(.2, d * beat_s), .22), lg)
    for b, d, m, _ in notes:                                # 歌のメロディをうすく重ねる
        add(buf, tsec(b), note(lead, m + 12, max(.2, d * beat_s), .16), lg * .35)
    return buf


def make(song):
    beat_s = 60 / song['bpm']
    sw = STYLES[song['style']].get('swing', .5)

    def tsec(beat):                                           # はねるリズム：裏拍をおくらせる
        b = math.floor(beat + 1e-9)
        f = beat - b
        f = f * 2 * sw if f < .5 else sw + (f - .5) * 2 * (1 - sw)
        return (b + f) * beat_s

    notes, chords, events, total = build(song)
    name = 'r%d' % song['r']
    vocal = ms.sing(notes, total, tsec, name)
    back = backing(song, notes, chords, tsec, total)
    n = int((tsec(total) + .3) * SR)
    mix = np.zeros(n)
    v = vocal[:n] / max(1e-9, np.abs(vocal).max()) * .78
    mix[:len(v)] += v
    b = back[:n]
    b = b * (.5 * np.sqrt((v ** 2).mean()) / max(1e-9, np.sqrt((b ** 2).mean())))   # 伴奏は歌の半分の大きさに
    mix[:len(b)] += b
    mix = np.tanh(mix * 1.15)
    mix = mix / np.abs(mix).max() * .94
    pcm = (mix * 32767).astype('<i2')
    with wave.open(str(OUT / (name + '-mix.wav')), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    (ROOT / ('song-%s.mp3' % name)).write_bytes(ms.to_mp3(pcm))
    return dict(r=song['r'], len=round(tsec(total), 3), file='song-%s.mp3' % name,
                ev=[dict(e, t=round(tsec(e['t']), 3)) for e in events])


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    OUT.mkdir(parents=True, exist_ok=True)
    for s in SONGS:                                           # 楽譜の書きまちがいを先に全部見つける
        build(s)
    path = ROOT / 'data' / 'song_r.json'
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else [None] * 8
    want = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(range(8))
    for s in SONGS:
        if s['r'] in want:
            data[s['r']] = make(s)
            print(s['r'], s['style'], '%.1f sec' % data[s['r']]['len'], len(s['lines']), 'lines')
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
