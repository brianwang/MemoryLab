import unittest
import numpy as np
import study

class TestStudy(unittest.TestCase):
    def test_clusters(self):
        # Two strata with PSU totals (1, 3) and (0, 5), including a zero-domain PSU.
        var, df = study.design_variance([1,1,2,0,5], [1,1,1,2,2], [1,2,2,1,2])
        self.assertEqual((var,df),(29,2))

    def test_reproduce_and_crosscheck(self):
        d=study.survey()
        r=study.analyze(d)
        self.assertEqual(len(r),8)
        self.assertEqual(r.n.tolist(), [3025,3025,3017,3017,2920,2920,2913,2913])
        for row in r.itertuples():
            self.assertLess(row.low, row.beta)
            self.assertGreater(row.high, row.beta)
            s=d[(d.RIDAGEYR>=60)&d.DMDEDUC2.isin(range(1,6))&
                (d.n_readings>=row.min_reads)&d[row.outcome].notna()]
            # Cross-check the coefficient using QR/SVD weighted least squares.
            x=[np.ones(len(s)),s.sbp/10]
            if row.adjusted:
                x += [s.RIDAGEYR,s.RIAGENDR,s.year-2011]+[s.DMDEDUC2==i for i in range(1,5)]
            sw=np.sqrt(s.w.to_numpy())
            beta=np.linalg.lstsq(np.column_stack(x)*sw[:,None],s[row.outcome]*sw,rcond=None)[0]
            self.assertAlmostEqual(beta[1],row.beta,places=8)

if __name__ == '__main__':
    unittest.main()
