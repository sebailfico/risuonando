"""Pinyin con i segni dei toni per i nomi dei 361 punti.

Uso:  python -I tools/build_pinyin.py      (scrive data/pinyin.json)

data/points.json (Acu361) ha il pinyin senza toni. Qui ogni carattere ha la sua lettura con il tono,
scelta per i nomi dei punti (per esempio 俞 shū, 少 shào, 曲 qū, 都 dū, 藏 cáng). Lo script allinea i caratteri
al pinyin di Acu361 e si ferma se una sillaba non corrisponde: così una lettura sbagliata non passa inosservata.
"""
import json
import os
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# carattere -> letture con il tono (più di una solo dove il pinyin di Acu361 ne usa più d'una)
TONES = {
    '中': 'zhōng', '府': 'fǔ', '云': 'yún', '门': 'mén', '天': 'tiān', '侠': 'xiá', '白': 'bái', '尺': 'chǐ',
    '泽': 'zé', '孔': 'kǒng', '最': 'zuì', '列': 'liè', '缺': 'quē', '经': 'jīng', '渠': 'qú', '太': 'tài',
    '渊': 'yuān', '鱼': 'yú', '际': 'jì', '少': 'shào', '商': 'shāng',
    '阳': 'yáng', '二': 'èr', '间': 'jiān', '三': 'sān', '合': 'hé', '谷': 'gǔ', '溪': 'xī', '偏': 'piān',
    '历': 'lì', '温': 'wēn', '溜': 'liū', '下': 'xià', '廉': 'lián', '上': 'shàng', '手': 'shǒu', '里': 'lǐ',
    '曲': 'qū', '池': 'chí', '肘': 'zhǒu', '髎': 'liáo', '五': 'wǔ', '臂': 'bì', '臑': 'nào', '肩': 'jiān',
    '髃': 'yú', '巨': 'jù', '骨': 'gǔ', '鼎': 'dǐng', '扶': 'fú', '突': 'tū', '口': 'kǒu', '禾': 'hé',
    '迎': 'yíng', '香': 'xiāng',
    '承': 'chéng', '泣': 'qì', '四': 'sì', '地': 'dì', '仓': 'cāng', '大': 'dà', '颊': 'jiá', '车': 'chē',
    '关': 'guān', '头': 'tóu', '维': 'wéi', '人': 'rén', '水': 'shuǐ', '气': 'qì', '舍': 'shè', '盆': 'pén',
    '户': 'hù', '库': 'kù', '房': 'fáng', '屋': 'wū', '翳': 'yì', '膺': 'yīng', '窗': 'chuāng', '乳': 'rǔ',
    '根': 'gēn', '不': 'bù', '容': 'róng', '满': 'mǎn', '梁': 'liáng', '乙': 'yǐ', '滑': 'huá', '肉': 'ròu',
    '枢': 'shū', '外': 'wài', '陵': 'líng', '道': 'dào', '归': 'guī', '来': 'lái', '冲': 'chōng', '髀': 'bì',
    '伏': 'fú', '兔': 'tù', '阴': 'yīn', '市': 'shì', '丘': 'qiū', '犊': 'dú', '鼻': 'bí', '足': 'zú',
    '虚': 'xū', '条': 'tiáo', '丰': 'fēng', '隆': 'lóng', '解': 'jiě', '陷': 'xiàn', '内': 'nèi', '庭': 'tíng',
    '厉': 'lì', '兑': 'duì',
    '隐': 'yǐn', '都': 'dū', '公': 'gōng', '孙': 'sūn', '交': 'jiāo', '漏': 'lòu', '机': 'jī', '泉': 'quán',
    '血': 'xuè', '海': 'hǎi', '箕': 'jī', '腹': 'fù', '结': 'jié', '横': 'héng', '哀': 'āi', '食': 'shí',
    '窦': 'dòu', '胸': 'xiōng', '乡': 'xiāng', '周': 'zhōu', '荣': 'róng', '包': 'bāo',
    '极': 'jí', '青': 'qīng', '灵': 'líng', '通': 'tōng', '郄': 'xì', '神': 'shén',
    '前': 'qián', '后': 'hòu', '腕': 'wàn', '养': 'yǎng', '老': 'lǎo', '支': 'zhī', '正': 'zhèng', '小': 'xiǎo',
    '贞': 'zhēn', '俞': 'shū', '宗': 'zōng', '秉': 'bǐng', '风': 'fēng', '垣': 'yuán', '颧': 'quán',
    '听': 'tīng', '宫': 'gōng',
    '睛': 'jīng', '明': 'míng', '攒': 'zǎn', '竹': 'zhú', '眉': 'méi', '差': 'chā', '处': 'chù', '光': 'guāng',
    '络': 'luò', '却': 'què', '玉': 'yù', '枕': 'zhěn', '柱': 'zhù', '杼': 'zhù', '肺': 'fèi', '厥': 'jué',
    '心': 'xīn', '督': 'dū', '膈': 'gé', '肝': 'gān', '胆': 'dǎn', '脾': 'pí', '胃': 'wèi', '焦': 'jiāo',
    '肾': 'shèn', '肠': 'cháng', '元': 'yuán', '膀': 'páng', '胱': 'guāng', '膂': 'lǚ', '环': 'huán',
    '次': 'cì', '会': 'huì', '殷': 'yīn', '浮': 'fú', '委': 'wěi', '附': 'fù', '分': 'fēn', '魄': 'pò',
    '膏': 'gāo', '肓': 'huāng', '堂': 'táng', '譩': 'yì', '譆': 'xǐ', '魂': 'hún', '纲': 'gāng', '意': 'yì',
    '志': 'zhì', '室': 'shì', '胞': 'bāo', '秩': 'zhì', '边': 'biān', '筋': 'jīn', '山': 'shān', '飞': 'fēi',
    '扬': 'yáng', '跗': 'fū', '昆': 'kūn', '仑': 'lún', '仆': 'pú', '参': ('cān', 'shēn'), '申': 'shēn',
    '脉': 'mài', '金': 'jīn', '京': 'jīng', '束': 'shù', '至': 'zhì',
    '涌': 'yǒng', '然': 'rán', '钟': 'zhōng', '照': 'zhào', '复': 'fù', '信': 'xìn', '筑': 'zhù', '宾': 'bīn',
    '赫': 'hè', '穴': 'xué', '注': 'zhù', '石': 'shí', '幽': 'yōu', '步': 'bù', '廊': 'láng', '封': 'fēng',
    '墟': 'xū', '藏': 'cáng', '彧': 'yù',
    '劳': 'láo', '使': 'shǐ',
    '液': 'yè', '渚': 'zhǔ', '沟': 'gōu', '渎': 'dú', '井': 'jǐng', '清': 'qīng', '冷': 'lěng', '消': 'xiāo',
    '泺': 'luò', '牖': 'yǒu', '瘈': ('chì', 'qì'), '颅': 'lú', '息': 'xī', '角': 'jiǎo', '耳': 'ěr', '和': 'hé',
    '丝': 'sī', '空': 'kōng',
    '瞳': 'tóng', '子': 'zǐ', '颔': 'hàn', '厌': 'yàn', '悬': 'xuán', '厘': 'lí', '鬓': 'bìn', '率': 'shuài',
    '窍': 'qiào', '完': 'wán', '本': 'běn', '临': 'lín', '目': 'mù', '营': 'yíng', '脑': 'nǎo', '腋': 'yè',
    '辄': 'zhé', '日': 'rì', '月': 'yuè', '带': 'dài', '居': 'jū', '跳': 'tiào', '膝': 'xī', '辅': 'fǔ',
    '敦': 'dūn', '行': 'xíng', '蠡': 'lí', '急': 'jí', '章': 'zhāng', '期': 'qī',
    '长': 'cháng', '强': 'qiáng', '腰': 'yāo', '命': 'mìng', '脊': 'jǐ', '缩': 'suō', '台': 'tái', '身': 'shēn',
    '陶': 'táo', '椎': 'zhuī', '哑': 'yǎ', '顶': 'dǐng', '百': 'bǎi', '囟': 'xìn', '星': 'xīng', '素': 'sù',
    '龈': 'yín', '端': 'duān',
    '脘': 'wǎn', '建': 'jiàn', '阙': 'què', '鸠': 'jiū', '尾': 'wěi', '膻': 'tán', '紫': 'zǐ', '华': 'huá',
    '盖': 'gài', '璇': 'xuán', '玑': 'jī', '浆': 'jiāng',
}

# nomi che non si allineano ai caratteri
OVERRIDE = {
    'KI23': 'Shénfēng',            # 神封: in Acu361 «Shengfeng», refuso
    'GV26': 'Shuǐgōu, Rénzhōng',   # 水沟, detto anche 人中
    'BL32': 'Cìliáo',              # 次髎: in Acu361 «Chiliao», refuso
}


def plain(s):
    return ''.join(ch for ch in unicodedata.normalize('NFD', s) if not unicodedata.combining(ch)).lower()


def toned(zh, py):
    """Allinea i caratteri di zh al pinyin senza toni py; None se non si allineano."""
    rest, out = py.lower(), []
    for ch in zh:
        opts = TONES[ch] if isinstance(TONES[ch], tuple) else (TONES[ch],)
        hit = [o for o in opts if rest.startswith(plain(o))]
        if not hit:
            return None
        hit.sort(key=lambda o: -len(plain(o)))  # la sillaba più lunga che combacia
        # apostrofo davanti a una sillaba che comincia per a, o, e (Fù'āi)
        out.append(("'" if out and plain(hit[0])[0] in 'aoe' else '') + hit[0])
        rest = rest[len(plain(hit[0])):]
    if rest:
        return None
    s = ''.join(out)
    return s[0].upper() + s[1:]


def main():
    data = json.load(open(os.path.join(ROOT, 'data', 'points.json'), encoding='utf-8'))
    names = {}
    for p in data['points']:
        names.setdefault(p['code'], (p['name_pinyin'], p['name_zh']))
    missing = sorted({ch for _, zh in names.values() for ch in zh if ch not in TONES})
    if missing:
        sys.exit('caratteri senza lettura: ' + ' '.join(missing))
    out, bad = {}, []
    for code, (py, zh) in names.items():
        if code in OVERRIDE:
            out[code] = OVERRIDE[code]
            continue
        alts = [toned(zh, a.strip()) for a in py.split(',')]
        if None in alts:
            bad.append(f'{code} {py} {zh}')
            continue
        out[code] = ', '.join(alts)
    if bad:
        sys.exit('non allineati:\n' + '\n'.join(bad))
    doc = {
        'description': 'Hanyu Pinyin with tone marks for the names of the 361 points, keyed by WHO code. '
                       'Written for this atlas from the Chinese names in data/points.json (Acu361); '
                       'readings chosen for acupoint names (e.g. 俞 shū, 少 shào, 曲 qū).',
        'names': out,
    }
    path = os.path.join(ROOT, 'data', 'pinyin.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
        f.write('\n')
    print(f'{len(out)} nomi in {path}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
