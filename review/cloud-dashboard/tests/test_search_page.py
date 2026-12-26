"""Offline SQL-semantics fixture: SQLite in-memory with only placeholder/LEFT syntax adaptation.
Native PostgreSQL fixture and actual scoped reader EXPLAIN separately verify the actual SQL.
"""
import sqlite3,unittest
from p34.search_page import literal_page
class SearchPageTests(unittest.TestCase):
 def setUp(self):
  self.db=sqlite3.connect(':memory:')
  self.db.execute("ATTACH DATABASE ':memory:' AS p34")
  self.db.create_function('strpos',2,lambda s,q:s.find(q)+1)
  self.db.execute('CREATE TABLE p34.messages(conversation_id text,node_id text,author_role text,body_sha256 text,body_text text,PRIMARY KEY(conversation_id,node_id))')
  self.db.execute('CREATE TABLE p34.conversations(conversation_id text PRIMARY KEY,title text)')
  self.db.execute("INSERT INTO p34.conversations VALUES('c','Synthetic title')")
  rows=[('c',f'{i:05d}','user','a'*64,('हिंदी COMMON %_' if i<35 else 'Rare हिंदी tail' if i==4199 else 'filler')) for i in range(4200)]
  self.db.executemany('INSERT INTO p34.messages VALUES(?,?,?,?,?)',rows)
 def tearDown(self):self.db.close()
 def rows(self,sql,params):return self.db.execute(sql.replace('%s','?').replace("left(coalesce(n.body_text,''),500)","substr(coalesce(n.body_text,''),1,500)"),params).fetchall()
 def query(self,q,cursor=None):return literal_page(self.rows,'search',{'q':q,**({'cursor':cursor} if cursor else {})})
 def test_exact_match_overflow_cursor_no_duplicate_or_skipped(self):
  a=self.query('common');self.assertEqual(len(a['evidence']),30);self.assertEqual(a['scanned_nodes'],30);self.assertEqual(a['next_cursor'],{'conversation_id':'c','node_id':'00029'})
  b=self.query('COMMON',a['next_cursor']);self.assertEqual(len(b['evidence']),5);self.assertEqual(b['scanned_nodes'],4096);self.assertEqual(b['next_cursor']['node_id'],'04125')
  c=self.query('common',b['next_cursor']);self.assertEqual(c['scanned_nodes'],74);self.assertTrue(c['end_of_archive']);self.assertEqual(c['evidence'],[])
  self.assertEqual([r['node_id'] for r in a['evidence']+b['evidence']],[f'{i:05d}' for i in range(35)])
  self.assertEqual(a['scanned_nodes']+b['scanned_nodes']+c['scanned_nodes'],4200)
 def test_rare_hindi_literal_no_match_window_then_tail(self):
  a=self.query('Rare हिंदी');self.assertEqual(a['evidence'],[]);self.assertEqual(a['status'],'NO_MATCH_IN_THIS_WINDOW');self.assertTrue(a['has_more']);self.assertFalse(a['search_coverage_complete']);self.assertEqual(a['next_cursor']['node_id'],'04095')
  b=self.query('Rare हिंदी',a['next_cursor']);self.assertEqual([r['node_id'] for r in b['evidence']],['04199']);self.assertTrue(b['end_of_archive'])
 def test_wildcard_is_literal_and_no_match_not_global_until_end(self):
  a=self.query('%_');self.assertEqual(len(a['evidence']),30);b=self.query('%_',a['next_cursor']);self.assertEqual(len(b['evidence']),5)
  a=self.query('not present');self.assertTrue(a['has_more']);b=self.query('not present',a['next_cursor']);self.assertTrue(b['end_of_archive']);self.assertFalse(b['search_coverage_complete']);self.assertEqual(b['status'],'NO_MATCH_IN_THIS_FINAL_WINDOW')
if __name__=='__main__':unittest.main()
