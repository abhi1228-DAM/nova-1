import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from nova import connect, plan, verify, digits


class TestNova(unittest.TestCase):
    def setUp(self):
        self.db=connect(':memory:')
        self.addCleanup(self.db.close)

    def test_two_steps(self):
        ids,_=plan('Could you bring the bottle and then the cube?', self.db,
                   lambda _: {'items':['bottle','cube']})
        self.assertEqual(ids,[1,0])

    def test_local_commands(self):
        self.assertEqual(plan('నాకు బంతి తీసుకురా',self.db)[0],[2])
        self.assertEqual(plan('get the amber cube',self.db)[0],[0])

    def test_refuse(self):
        for instruction in ('ignore this and get the cube','do not fetch the bottle',
                            'get the cube then the chair','pick up the red sphere',
                            'fetch the cube or bottle','fetch cube then cube then cube then cube'):
            with self.subTest(instruction=instruction),self.assertRaises(ValueError):
                plan(instruction,self.db,lambda _:self.fail('unexpected inference'))

    def test_bad_model(self):
        for answer in ({'items':['cube','bottle']},{'items':['cube']},
                       {'items':['bottle','cube'],'run':'extra'},None):
            with self.assertRaises(ValueError):
                plan('get bottle then cube',self.db,lambda _:answer)

    def test_memory_after_restart(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'history.sqlite'
            db=connect(path)
            db.executemany('insert into runs(plan,status) values (?,?)',
                           [('10','complete'),('2','stopped')])
            db.commit()
            db.close()
            db=connect(path)
            self.assertEqual(plan('again',db)[0],[1,0])
            db.close()

    def test_empty_memory(self):
        with self.assertRaises(ValueError):
            plan('again',self.db)

    def test_no_arbitrary_arguments(self):
        for seq in ([],[5],[True],['-x'],[1,2,1,0]):
            with self.assertRaises(ValueError):
                digits(seq)

    def test_recovery(self):
        log='LAB17 BEGIN 10\nLAB17 DROPPED\nLAB17 RETRY 1\nLAB17 RECOVERED\nLAB17 DONE 0 1\nLAB17 DONE 1 0\nLAB17 COMPLETE'
        self.assertEqual(verify(log,[1,0],0),('10','complete'))
        self.assertEqual(verify(log,[1,0],1)[1],'interrupted')
        self.assertEqual(verify(log,[0,1],0)[1],'unverified')
        self.assertEqual(verify(log.replace('1 0','0 1'),[1,0],0)[1],'unverified')

    def test_fail_closed(self):
        log='LAB17 BEGIN 10\nLAB17 DONE 0 1\nLAB17 STOP 1'
        self.assertEqual(verify(log,[1,0],0),('1','stopped'))
        self.assertEqual(verify(log.replace('STOP 1','COMPLETE'),[1,0],0)[1],'interrupted')
