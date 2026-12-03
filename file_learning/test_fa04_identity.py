"""FA04-D01 negative and compatibility tests, no learner writes."""
import unittest
from copy import deepcopy
from file_learning.records import canonical
from file_learning.sync_identity import inventory, review

V="knowledge/vocabulary/topics/education_and_learning.json"
C="knowledge/collocations/topics/education_and_learning.json"
P="knowledge/paraphrases/topics/education_and_learning.json"
G="knowledge/grammar/topics/education_and_learning.json"
U="library/private/knowledge/vocabulary/by-unit/vocabulary/SYN-U001.jsonl"

def row(i="SYN-1"):
    return {"item_id":i,"expression":"allocate","pos":"verb","sense_key":"assign",
            "meaning_en":"assign resources","example_en":"Allocate time."}

def doc(rows, key="items"):
    return canonical({"item_count":len(rows),key:rows})

def check(path,old,new):
    return review({path:None if new is None else {"mode":"100644"}},lambda _:old,lambda _:new)

class IdentityReviewTests(unittest.TestCase):
    def test_safe_edits_and_addition(self):
        a=row(); b={**a,"example_en":"Allocate a room."}
        report=check(V,doc([a]),doc([b,row("SYN-2")]))
        self.assertFalse(report["review_required"])
        self.assertEqual(report["added"],1)
        self.assertEqual(report["removed"],0)

    def test_vocabulary_rekey_and_removal(self):
        a=row()
        for field,value in [("expression","assign"),("pos","noun"),("sense_key","distribute"),
                            ("meaning_en","divide"),("item_id","SYN-NEW")]:
            with self.subTest(field=field):
                r=check(V,doc([a]),doc([{**a,field:value}]))
                self.assertTrue(r["review_required"])
                self.assertEqual(r["removed"]+r["identity_changed"],1)
        self.assertEqual(check(V,doc([a]),doc([]))["removed"],1)
        self.assertEqual(check(V,doc([a]),None)["deleted_files"],1)
        self.assertTrue(check(V,doc([a]),None)["review_required"])

    def test_collocation_and_paraphrase_and_grammar(self):
        a={"collocation_id":"C1","expression":"allocate resources","collocation_type":"verb+noun"}
        self.assertTrue(check(C,doc([a],"collocations"),doc([{**a,"expression":"assign resources"}],"collocations"))["review_required"])
        a={"paraphrase_id":"P1","original_expression":"allocate","paraphrase_variants":["assign","apportion"]}
        self.assertFalse(check(P,doc([a],"paraphrases"),doc([{**a,"paraphrase_variants":["assign","apportion","distribute"]}],"paraphrases"))["review_required"])
        self.assertTrue(check(P,doc([a],"paraphrases"),doc([{**a,"paraphrase_variants":["assign"]}],"paraphrases"))["review_required"])
        a={"item_id":"SYN-1","pattern":"allocate X to Y","expression":"allocate"}
        self.assertTrue(check(G,doc([a],"patterns"),doc([{**a,"pattern":"allocate X for Y"}],"patterns"))["review_required"])
        self.assertFalse(check(G,doc([a],"patterns"),doc([a,{**a,"pattern":"allocate X for Y"}],"patterns"))["review_required"])

    def test_jsonl_and_unknown_format(self):
        a=row()
        self.assertTrue(check(U,canonical(a)+b"\n",canonical({**a,"sense_key":"new"})+b"\n")["review_required"])
        with self.assertRaises(ValueError): inventory(V,doc([a,a]))
        with self.assertRaises(ValueError): inventory(V,b'{"items":[],"item_count":1}')
        with self.assertRaises(ValueError): inventory(V,doc([{"item_id":"x"}]))
        with self.assertRaises(ValueError): inventory("knowledge/idioms/topics/fixture.json",b"{}")
        with self.assertRaises(ValueError): inventory(U,b'{"item_id":"x"}')
        self.assertFalse(check("knowledge/fixture.md",b"old",None)["review_required"])

    def test_legacy_blank_pos_is_preserved_not_repaired(self):
        a={**row(),"pos":"","entry_key":"allocate||legacy"}
        raw=canonical(a)+b"\n"
        self.assertFalse(check(U,raw,canonical({**a,"example_en":"Allocate space."})+b"\n")["review_required"])
        self.assertTrue(check(U,raw,canonical({**a,"pos":"verb"})+b"\n")["review_required"])
        self.assertTrue(check(U,raw,canonical({k:v for k,v in a.items() if k!="pos"})+b"\n")["review_required"])
        with self.assertRaises(ValueError): inventory(V,doc([a]))

    def test_bounded_report_and_move(self):
        rows=[row(str(i)) for i in range(50)]
        a=check(V,doc(rows),doc([]))
        self.assertEqual(a["removed"],50)
        self.assertTrue(a["events_truncated"])
        self.assertLessEqual(len(a["sample_events"]),20)
        self.assertEqual(a["event_digest"],check(V,doc(rows),doc([]))["event_digest"])
        other=V.replace("education_and_learning","work_and_careers")
        r=review({V:None,other:{}},lambda p:doc(rows) if p==V else None,lambda p:doc(rows))
        self.assertTrue(r["review_required"])
        self.assertEqual((r["removed"],r["added"]),(50,50))
