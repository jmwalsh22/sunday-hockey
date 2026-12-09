import unittest
from sync import parse_schedule,parse_standings,validate
class ParserTests(unittest.TestCase):
    def test_schedule(self):
        html="""<table><tr><td colspan="7">Sunday, December 6, 2026</td></tr><tr><td>A</td></tr>
        <tr><td>9:00 pm</td><td>Tin Cans</td><td>2 L</td><td>vs.</td><td>Kings</td><td>7 W</td><td>Teen Ranch Ice Corral</td></tr>
        <tr><td>10:00 pm</td><td>Dad Bods</td><td>&nbsp;</td><td>vs.</td><td>Jets</td><td>&nbsp;</td><td>Teen Ranch Ice Corral</td></tr>
        <tr><td>Tuesday, December 8, 2026</td></tr><tr><td>8:00 pm</td><td>Ducks</td><td>1 L</td><td>vs.</td><td>Leafs</td><td>5 W</td><td>Teen Ranch Ice Corral</td></tr></table>"""
        games=parse_schedule(html)
        self.assertEqual(len(games),2);self.assertEqual(games[0]["as"],7);self.assertIsNone(games[1]["hs"])
    def test_standings(self):
        self.assertEqual(parse_standings("<table><tr><td>Kings</td><td>9-0-1</td><td>-</td><td>3-0-1</td><td>6-0</td><td>19</td><td>66</td><td>14</td></tr></table>"),{"Kings":[9,0,1,19,66,14]})
    def test_incomplete(self):
        with self.assertRaises(ValueError): validate([], {})
if __name__=="__main__":unittest.main()
