import unittest
from urllib.parse import unquote_plus
from branch_review import queue, siblings, audit, variants, nyc, partner


class TestBranch(unittest.TestCase):
    def row(self, shared, **extra):
        return [r['state'] for r in siblings(dict(holder='C', citation='book p.2',
            parents={'mother':'M','father':'F'}, siblings=[dict(id='A', shared=shared, **extra)]))]

    def test_siblings(self):
        proposal='review proposed link'
        self.assertEqual(self.row('both',basis='will'),[proposal,proposal])
        self.assertEqual(self.row('mother',basis='will'),[proposal,'do not transfer'])
        self.assertEqual(self.row('father',basis='will'),['do not transfer',proposal])
        self.assertEqual(self.row('both'),['test shared parent']*2)
        self.assertEqual(self.row('unknown',basis='same address'),['test shared parent']*2)
        self.assertEqual(self.row('step',basis='will'),['do not transfer']*2)
        self.assertEqual(self.row('both',basis='will',known={'father':'G'}),[proposal,'resolve conflict'])

    def test_search(self):
        self.assertIn('mueller',variants('Müller'))
        self.assertIn("year=1900",unquote_plus(nyc('death',"O'Neil",1900)['index']))
        self.assertIn("O''NEIL",unquote_plus(nyc('birth',"O'Neil",1900)['index']))
        self.assertIn("year='1900'",unquote_plus(nyc('marriage','X',1900)['index']))
        self.assertIn('coverage',nyc('birth','X',1911))
        self.assertIn('number=007',partner('Bronx',1912,'007'))

    def test_review(self):
        sample={'people':[dict(id='A',name='Jo',b=[1900,1900],d=[1890,1890],
            recorded={'B':['one','two']},parents=['B'])], 'origins':{'one':'book','two':'book'}}
        self.assertEqual({r[0] for r in audit(sample)},
            {'death before birth','missing parent ID','same record repeated'})

    def test_queue(self):
        people=[dict(id='A',living=False,parents=['M']),dict(id='B',living=False,parents=['M','F']),
                dict(id='C',living=True,parents=['M']),dict(id='D',parents=['M']),dict(id='F',living=False)]
        rows=queue(dict(people=people))
        self.assertEqual([x['sibling'] for x in rows[0]['routes']],['B'])
        self.assertEqual(rows[0]['routes'][0]['check_only'][0]['parent'],'F')
        self.assertEqual(people[0]['parents'],['M'])
