import unittest
from services.search_index import build_index, career_matches

def role(id, **changes):
    return dict({"id":id,"title":"Summer 2027 MBA Marketing Intern","company":"Fictional test employer","location":"Boston, MA","description":"Currently pursuing an MBA degree. Minimum 2 years of experience.","url":"https://example.com/jobs/123","active":True,"deadline":"Not stated"}, **changes)

class SearchIndexTests(unittest.TestCase):
    def test_index_preserves_strict_gate_and_prefers_verified_feed(self):
        lead=role("lead",verification="Unconfirmed")
        feed=role("feed")
        unrelated=role("other",title="Summer 2027 Engineering Intern",description="Bachelor students only",url="https://example.com/jobs/456")
        inactive=role("inactive",active=False,url="https://example.com/jobs/789")
        jobs,index=build_index([lead,feed,unrelated,inactive])
        self.assertEqual([j["id"] for j in jobs],["feed"])
        self.assertEqual(index["feed"]["places"],{("United States","Boston")})
        self.assertIn("Marketing",index["feed"]["categories"])
        self.assertIn("boston",index["feed"]["searchable"])
        self.assertEqual(index["feed"]["details"][2],2)
        self.assertEqual(career_matches(jobs,("Marketing",))["feed"][0],["Marketing"])
        self.assertTrue(lead["active"])

if __name__=="__main__":
    unittest.main()
