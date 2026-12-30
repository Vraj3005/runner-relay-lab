import unittest
from relay import *

class Checks(unittest.TestCase):
    def setUp(self):
        self.s=apply(initial(),'a',1,map(tick,range(1,CUT+1)))

    def test_every_boundary(self):
        for i in (0,1,9,10,19,20,459,460,479,480,499,500,501,899,900,901,N):
            a=apply(initial(),'a',1,map(tick,range(1,i+1)))
            b=transfer(a,('a',1,i),True)
            verify(apply(b,'b',2,map(tick,range(max(1,i-80),N+1))))

    def test_gap_and_replay(self):
        b=transfer(self.s,('a',1,CUT),True)
        with self.assertRaises(Gap): apply(b,'b',2,[tick(481),tick(483)])
        self.assertEqual(b['cursor'],CUT)
        verify(apply(b,'b',2,map(tick,range(481,N+1))))

    def test_stale(self):
        with self.assertRaises(Conflict): transfer(self.s,('a',1,459),True)
        with self.assertRaises(Conflict): transfer(self.s,('a',1,CUT),False)
        b=transfer(self.s,('a',1,CUT),True)
        with self.assertRaises(Conflict): apply(b,'a',1,[tick(481)])

    def test_revision(self):
        with self.assertRaises(Conflict): apply(self.s,'a',1,[(480,0,0)])

    def test_restart_after_exit(self):
        b=transfer(self.s,('a',1,CUT),True)
        out=apply(b,'b',2,map(tick,range(481,600)))
        verify(apply(json.loads(json.dumps(out)),'b',2,map(tick,range(481,N+1))))

if __name__=='__main__': unittest.main()
