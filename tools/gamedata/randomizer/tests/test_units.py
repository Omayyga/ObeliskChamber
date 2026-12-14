# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the unit swap (randomizer/units.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # tools/gamedata
import gamedata_bin as gb  # noqa: E402
from randomizer import units as ru, assets as ra  # noqa: E402
from randomizer.tests.builders import ROMFS, ROWS, person  # noqa: E402


class TestMapping(unittest.TestCase):
    def setUp(self):
        self.data = person(ROWS)
        self.p = ru.Person(self.data)

    def test_characters(self):
        # base records only: an AID of their own and nothing borrowed; the mob stand-in has no identifier
        self.assertEqual([c.ident for c in self.p.chars], ["Kai", "Tro", "Lin", "Ism", "Dag"])

    def test_find(self):
        for n in ("Kai", "kai", "MPID_Troja", "troja", "PID_リンド", "リンド"):
            self.assertIsNotNone(self.p.find(n), n)
        self.assertEqual(self.p.find("Lindo").ident, "Lin")
        self.assertIsNone(self.p.find("Anatolia"))

    POOL = ["Kai", "Tro", "Lin", "Dag"]

    def idents(self, m):
        return [(o.ident, r.ident) for o, r in m]

    def test_shuffle_seeded_and_never_self(self):
        seen = set()
        for seed in range(200):
            m, warn = ru.make_mapping(self.p, seed, self.POOL)
            self.assertEqual(warn, [])
            self.assertEqual([o.ident for o, _ in m], ["Kai", "Tro", "Lin", "Dag"])      # Person.bin's order
            reps = [r.ident for _, r in m]
            self.assertEqual(sorted(reps), sorted(self.POOL))                           # a shuffle of the pool: Ism never drawn
            self.assertTrue(all(o.ident != r.ident for o, r in m), (seed, reps))
            self.assertEqual(m, ru.make_mapping(self.p, seed, self.POOL)[0])
            seen.add(tuple(reps))
        self.assertEqual(len(seen), 9)                                                  # every derangement of four turns up

    def test_draw_is_even(self):
        # each of the 9 derangements of four about equally often (a fix-up that hands a self-draw to a neighbour skews this)
        counts = {}
        for seed in range(2700):
            reps = tuple(r.ident for _, r in ru.make_mapping(self.p, seed, self.POOL)[0])
            counts[reps] = counts.get(reps, 0) + 1
        self.assertEqual(len(counts), 9)
        self.assertTrue(all(220 <= c <= 380 for c in counts.values()), counts)

    def test_one_left_keeps_itself(self):
        self.assertEqual(self.idents(ru.make_mapping(self.p, 3, ["Kai"])[0]), [("Kai", "Kai")])

    def test_force(self):
        m, warn = ru.make_mapping(self.p, 7, self.POOL, ru.parse_force("Lindo=Troy, Kai=Dagda")[0])
        self.assertEqual(len(warn), 1)                       # "Troy" is not a name the data knows (Troja is)
        m, warn = ru.make_mapping(self.p, 7, self.POOL, ru.parse_force("Lindo=Troja, Kai=Dag, Tro=Dag")[0])
        self.assertEqual(len(warn), 1)                       # Dag is taken
        pairs = self.idents(m)
        self.assertEqual(pairs[:2], [("Lin", "Tro"), ("Kai", "Dag")])
        self.assertEqual([o for o, _ in pairs[2:]], ["Tro", "Dag"])          # the rest share what is left
        self.assertEqual(sorted(r for _, r in pairs[2:]), ["Kai", "Lin"])
        self.assertEqual(ru.parse_force(" Kai , Lin = Tro,"), ([("Lin", "Tro")], ['randomize_force: "Kai" is not original=replacement']))

    def test_force_self(self):
        m, _ = ru.make_mapping(self.p, 7, self.POOL, ru.parse_force("Kai=Kai")[0])
        self.assertEqual(self.idents(m)[0], ("Kai", "Kai"))
        self.assertEqual(len(m), 4)

    def test_force_outside_pool(self):
        m, _ = ru.make_mapping(self.p, 1, [], ru.parse_force("Dag=Kai")[0])
        self.assertEqual(self.idents(m), [("Dag", "Kai")])
        for seed in range(20):   # Tro is the one original left and Kai a spare candidate: Tro never draws itself
            m, warn = ru.make_mapping(self.p, seed, ["Kai", "Tro"], ru.parse_force("Kai=Ism")[0])
            self.assertEqual((self.idents(m), warn), ([("Kai", "Ism"), ("Tro", "Kai")], []))
        m, warn = ru.make_mapping(self.p, 1, ["Kai", "Tro"], ru.parse_force("Ism=Kai")[0])   # one candidate (Tro) for two
        self.assertEqual(self.idents(m)[0], ("Ism", "Kai"))
        self.assertEqual(len(m), 2)
        self.assertEqual(warn, ["pool: no replacement left for Tro"] if m[1][0].ident == "Kai" else ["pool: no replacement left for Kai"])

    def test_missing_pool_name(self):
        _, warn = ru.make_mapping(self.p, 1, ["Kai", "Tro", "Xyz"])
        self.assertEqual(warn, ["pool: no character Xyz in Person.bin"])

    def test_pool_list(self):
        self.assertEqual(len(ru.POOL), 113)
        self.assertEqual(len(set(ru.POOL)), 113)
        for out in ("Ism", "Bal", "Oct", "Ger", "Lan"):   # Eshmel, no model (Balor, Oktar), generic (Gervasio), stock model (Randa)
            self.assertNotIn(out, ru.POOL)
        self.assertEqual(len(ra.LIVING_LOOKS), 7)                 # the pool's Underworld-only looks
        self.assertEqual(len(ra.UNDERWORLD_FORMS), 75)            # the pool characters with no Underworld form
        self.assertEqual(len(set(ra.UNDERWORLD_FORMS)), 75)
        self.assertTrue(all(x.endswith("冥闘士") for x in ra.LIVING_LOOKS))
        for kept in ("Ara", "Ban", "Dra", "Kat"):         # portraits on Underworld entries (Arago, Vandahl, Drake); Katarina
            self.assertIn(kept, ru.POOL)
        self.assertIn("Ma\uff44", ru.POOL)


class TestApply(unittest.TestCase):
    def setUp(self):
        self.data = person(ROWS)
        self.p = ru.Person(self.data)

    def pair(self, a, b):
        return (self.p.by_ident[a], self.p.by_ident[b])

    def rec(self, data, key):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        for r in t.records():
            if b.key(r) == key:
                return b.record(t, r)
        raise KeyError(key)

    def look(self, data, key):
        """The model a record shows: its own AID, else the AID of the record it borrows from."""
        r = self.rec(data, key)
        return r.get("アセットフラグ") or self.rec(data, r["アセット流用"]).get("アセットフラグ")

    def test_swap(self):
        out, changed, skipped = ru.apply(self.data, [self.pair("Kai", "Tro"), self.pair("Tro", "Lin")])
        self.assertEqual(len(out), len(self.data))
        kai = self.rec(out, "PID_カイ")
        self.assertEqual((kai["名前"], kai["アセットフラグ"], kai["性別"], kai["識別子"], kai["兵種"]),
                         ("MPID_Troja", "AID_トロイア", 2, "Kai", "JID_無職"))
        sc = self.rec(out, "PID_SC00_05_カイ")
        self.assertEqual((sc["名前"], sc["アセット流用"], sc["兵種"]), ("MPID_Troja", "PID_カイ", "JID_オリハルディア"))
        tro = self.rec(out, "PID_トロイア")       # Troy takes Lind's look; Cai still got Troy's own
        self.assertEqual((tro["名前"], tro["アセットフラグ"], tro["性別"]), ("MPID_Lindo", "AID_リンド", 1))
        self.assertEqual(self.rec(out, "PID_リンド")["名前"], "MPID_Lindo")   # not in the mapping
        self.assertEqual([k for k, _ in changed], ["PID_カイ", "PID_トロイア", "PID_SC00_05_カイ"])
        self.assertEqual(dict(changed)["PID_SC00_05_カイ"], ["name"])      # it keeps borrowing PID_カイ, which now looks like Troy
        self.assertEqual(skipped, [])

    def test_chain_keeps_each_look(self):
        # The in-game seed 5664321453894125683 had Lin -> Tro and Tro -> Mhm: Lind's story slot borrowed PID_トロイア, which by then
        # looked like Mahadu. Every slot must show its own replacement's original model, however the pairs chain.
        before = {k: self.look(self.data, k) for k in ("PID_カイ", "PID_トロイア", "PID_リンド")}
        m = [self.pair("Lin", "Tro"), self.pair("Tro", "Kai"), self.pair("Kai", "Lin")]
        out, _, _ = ru.apply(self.data, m)
        self.assertEqual(self.look(out, "PID_SC00_05_リンド"), before["PID_トロイア"])
        self.assertEqual(self.look(out, "PID_リンド"), before["PID_トロイア"])
        self.assertEqual(self.look(out, "PID_トロイア"), before["PID_カイ"])
        self.assertEqual(self.look(out, "PID_SC00_05_カイ"), before["PID_リンド"])
        self.assertEqual(self.look(out, "PID_カイ"), before["PID_リンド"])
        odd = self.rec(out, "PID_SC11_05_リンド代")       # borrowed Cai's base: now its own (Lind's), which looks like Troy
        self.assertEqual((odd["アセット流用"], self.look(out, "PID_SC11_05_リンド代"), odd["名前"]),
                         ("PID_リンド", before["PID_トロイア"], "MPID_Troja"))

    def test_dragon_left_alone(self):
        out, changed, skipped = ru.apply(self.data, [self.pair("Dag", "Kai")])
        self.assertEqual(skipped, ["PID_SC00_06_ダグザ竜"])
        dragon = self.rec(out, "PID_SC00_06_ダグザ竜")
        self.assertEqual((dragon["名前"], dragon["性別"]), ("MPID_Dagda", 0))
        human = self.rec(out, "PID_SC00_06_ダグザ")
        self.assertEqual((human["名前"], human["アセット流用"], human["アセットフラグ"]), ("MPID_Kai", "PID_ダグザ", "AID_カイ"))
        self.assertEqual(self.look(out, "PID_ダグザ"), "AID_カイ")
        self.assertEqual(dict(changed)["PID_SC00_06_ダグザ"], ["name", "model"])

    def test_only_those_bytes(self):
        out, _, _ = ru.apply(self.data, [self.pair("Lin", "Kai")])
        diff = [i for i in range(len(out)) if out[i] != self.data[i]]
        b = gb.GameDataBin(self.data)
        t = b.table("個人")
        allowed = set()
        for r in t.records():
            if b.string(r + 0x28) == "Lin":
                for off, n in ((0x20, 8), (0x30, 1), (0x48, 8), (0x58, 8)):
                    allowed.update(range(gb.HEADER + r + off, gb.HEADER + r + off + n))
        self.assertTrue(diff)
        self.assertTrue(set(diff) <= allowed)

    def test_borrower_without_identifier(self):
        # Hannibal's Trial (PID_SC12_08_ハンニバル): no 識別子, borrows a pool character's base. It already wears the replacement through
        # that base; its name and gender follow, nothing else (owner, 2026-12-05)
        data = person(ROWS + [("PID_SC12_08_リンド", "MPID_Lindo", None, 1, "JID_戦象兵", "PID_リンド", None)])
        p = ru.Person(data)
        out, changed, _ = ru.apply(data, [(p.by_ident["Lin"], p.by_ident["Tro"])])
        rec = self.rec(out, "PID_SC12_08_リンド")
        self.assertEqual((rec["名前"], rec["性別"], rec["アセット流用"], rec["兵種"], rec.get("識別子")),
                         ("MPID_Troja", 2, "PID_リンド", "JID_戦象兵", None))
        self.assertEqual(self.look(out, "PID_SC12_08_リンド"), "AID_トロイア")
        self.assertEqual(dict(changed)["PID_SC12_08_リンド"], ["name"])
        out, changed, _ = ru.apply(data, [(p.by_ident["Kai"], p.by_ident["Tro"])])     # its character not replaced: as it was
        self.assertEqual(self.rec(out, "PID_SC12_08_リンド"), self.rec(data, "PID_SC12_08_リンド"))
        self.assertNotIn("PID_SC12_08_リンド", dict(changed))

    def test_underworld_generals(self):
        # PID_冥将_カイ: no 識別子, nothing borrowed, Cai's model: a speaker record that follows Cai's replacement (name, model, sex);
        # the dragon one (PID_竜化_...) and a general of a character not replaced stay as they are
        rows = ROWS + [("PID_冥将_カイ", "MPID_Kai", None, 1, None, None, "AID_カイ"),
                       ("PID_冥将_リンド", "MPID_Lindo", None, 1, None, None, "AID_リンド"),
                       ("PID_竜化_ダグザ冥将", "MPID_Dagda", None, 1, None, None, "AID_ダグザ")]
        data = person(rows)
        p = ru.Person(data)
        mapping = [(p.by_ident["Kai"], p.by_ident["Tro"]), (p.by_ident["Dag"], p.by_ident["Kai"])]
        out, changed, _ = ru.apply(data, mapping)
        rec = self.rec(out, "PID_冥将_カイ")
        self.assertEqual((rec["名前"], rec["アセットフラグ"], rec["性別"], rec.get("識別子")), ("MPID_Troja", "AID_トロイア", 2, None))
        self.assertEqual(dict(changed)["PID_冥将_カイ"], ["name", "model"])
        self.assertEqual(self.rec(out, "PID_冥将_リンド"), self.rec(data, "PID_冥将_リンド"))
        self.assertEqual(self.rec(out, "PID_竜化_ダグザ冥将"), self.rec(data, "PID_竜化_ダグザ冥将"))
        self.assertEqual(ru.generals(data, mapping), {"PID_冥将_カイ": "AID_カイ"})

    def test_hub_copies(self):
        # PID_拠点_止まり木フォトナ: no 識別子, nothing borrowed, a model of its own, オリジナル = a character's base: follows that
        # character's replacement (name, model, sex); one whose character is not replaced, and one with no model (borrows), stay
        rows = ROWS + [("PID_拠点_止まり木カイ", "MPID_Kai", None, 1, None, None, "AID_止まり木カイ", "PID_カイ"),
                       ("PID_拠点_対戦前リンド", "MPID_Lindo", None, 1, None, None, "AID_リンド", "PID_リンド"),
                       ("PID_拠点_借りカイ", "MPID_Kai", None, 1, None, "PID_カイ", None, "PID_カイ")]
        data = person(rows)
        p = ru.Person(data)
        mapping = [(p.by_ident["Kai"], p.by_ident["Tro"]), (p.by_ident["Tro"], p.by_ident["Kai"])]
        out, changed, _ = ru.apply(data, mapping)
        rec = self.rec(out, "PID_拠点_止まり木カイ")
        self.assertEqual((rec["名前"], rec["アセットフラグ"], rec["性別"], rec["オリジナル"]), ("MPID_Troja", "AID_トロイア", 2, "PID_カイ"))
        self.assertEqual(dict(changed)["PID_拠点_止まり木カイ"], ["name", "model"])
        self.assertEqual(self.rec(out, "PID_拠点_対戦前リンド"), self.rec(data, "PID_拠点_対戦前リンド"))
        self.assertIsNone(self.rec(out, "PID_拠点_借りカイ").get("アセットフラグ"))
        self.assertEqual(self.rec(out, "PID_拠点_借りカイ")["アセット流用"], "PID_カイ")

    def test_self_and_empty(self):
        out, changed, _ = ru.apply(self.data, [self.pair("Kai", "Kai")])
        self.assertEqual((out, changed), (self.data, []))

    def test_lines(self):
        m = [self.pair("Kai", "Tro")]
        self.assertEqual(ru.mapping_lines(5, m), ["randomizer: seed 5: 1 pairs", "randomizer:   Kai(Kai) -> Tro(Troja)"])
        lines = ru.mapping_lines(5, m * 21)
        self.assertEqual([len(x.split(" -> ")) - 1 for x in lines[1:]], [10, 10, 1])
        self.assertEqual(lines[0], "randomizer: seed 5: 21 pairs")
        out, changed, skipped = ru.apply(self.data, m)
        self.assertRegex(ru.summary_line(changed, skipped, out), r"^randomizer: Person.bin: 2 records changed, 0 dragon forms left as "
                                                                 r"they are \(fnv1a64 [0-9a-f]{16}\)$")



@unittest.skipUnless(ROMFS and os.path.isdir(ROMFS or ""), "set FEFW_ROMFS to a RomFS dump to check the game's own files")
class TestHubCopiesInGame(unittest.TestCase):
    """The two hub copies (units.original_records): the perch Fortuna of Part 3 Dagsion and the pre-match Alexandra."""
    COPIES = {"PID_拠点_止まり木フォトナ": "Fot", "PID_拠点_対戦前アレキサンドラ": "Ale"}

    @staticmethod
    def records(data):
        b = gb.GameDataBin(data)
        t = b.table("個人")
        return {b.key(r): b.record(t, r) for r in t.records()}

    def test_person(self):
        with open(os.path.join(ROMFS, "GameData", "Person.bin"), "rb") as fh:
            data = fh.read()
        p = ru.Person(data)
        self.assertEqual({p.b.key(rec): o.ident for rec, o, _ in ru.original_records(p, {c.ident: (c, c) for c in p.chars})},
                         self.COPIES)                                                    # exactly these two in the game's files
        mapping = [(p.by_ident["Fot"], p.by_ident["Yan"]), (p.by_ident["Ale"], p.by_ident["Cat"])]
        out, changed, _ = ru.apply(data, mapping)
        before, after = self.records(data), self.records(out)
        self.assertEqual({k for k in after if after[k] != before[k] and not after[k].get("識別子")}, set(self.COPIES))   # no other
        for key, (aid, gender) in {"PID_拠点_止まり木フォトナ": ("AID_ヨーカイ", 1), "PID_拠点_対戦前アレキサンドラ": ("AID_カターニャ", 2)}.items():
            name = after["PID_" + {"Fot": "ヨーカイ", "Ale": "カターニャ"}[self.COPIES[key]]]["名前"]
            self.assertEqual((after[key]["名前"], after[key]["アセットフラグ"], after[key]["性別"]), (name, aid, gender))
            self.assertEqual(dict(changed)[key], ["name", "model"])
        # the second Eshmel as the replacement: her new name and model strings
        k = ru.kasumi_character(ru.draw_kasumi(1, hood=True))
        out, _, _ = ru.apply(data, [(p.by_ident["Fot"], k)])
        rec = self.records(out)["PID_拠点_止まり木フォトナ"]
        self.assertEqual((rec["名前"], rec["アセットフラグ"], rec["性別"]), (k.mpid, k.aid, k.gender))


if __name__ == "__main__":
    unittest.main()
