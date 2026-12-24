"""What every part uses: the seeded generator, the log's checksum, the game's table (T_) and field (F_) names."""


# >> pairs per log line; lines are cut at 4096 bytes <<
PAIRS_PER_LINE = 10
MASK64 = (1 << 64) - 1
T_PERSON, T_JOB, T_ITEM, T_SKILL, T_PLACE = "個人", "兵種", "アイテム", "スキル", "配置"   # [person], [class], [item], [ability], [placement]
# >> Person.bin <<
F_NAME, F_IDENT, F_GENDER, F_AID, F_REUSE, F_CLASS = "名前", "識別子", "性別", "アセットフラグ", "アセット流用", "兵種"   # [name], [identifier], [sex], [asset flag], [borrowed asset], [class]
F_EARLY, F_ITEMS, F_LISTS, F_FORCED = "前期デフォルト兵種", "初期アイテム", "技能習得", "強制スキル"   # [early default class], [starting items], [skill learning], [forced abilities]
# >> a map's placements <<
F_PERSON = "個人"   # [person]
F_CARRY = ["アイテム１", "アイテム２", "アイテム３", "アイテム４", "アイテム５"]   # [item 1-5]


class SplitMix64:
    def __init__(self, seed):
        self.s = seed & MASK64

    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & MASK64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        return z ^ (z >> 31)


def fnv1a64(data):
    h = 0xCBF29CE484222325
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & MASK64
    return h
