import math
import tempfile
import unittest
from pathlib import Path
from analyze import ahp, pairwise_matrix, topsis, run

class DecisionModelTest(unittest.TestCase):
    def test_exact_ratio_matrix(self):
        target=[0.6,0.3,0.1]
        a=[[i/j for j in target] for i in target]
        w,lam,ci,cr=ahp(a)
        for actual,expected in zip(w,target): self.assertAlmostEqual(actual,expected,places=9)
        self.assertAlmostEqual(lam,3,places=8)
        self.assertAlmostEqual(cr,0,places=8)

    def test_cost_benefit_ideals(self):
        rows=[{"supplier":"A","country":"X","cost":1,"benefit":10},
              {"supplier":"B","country":"Y","cost":10,"benefit":1}]
        result=topsis(rows,["cost","benefit"],["cost","benefit"],[0.5,0.5])
        self.assertEqual(result[0]["supplier"],"A")
        self.assertAlmostEqual(result[0]["score"],1.0)
        self.assertAlmostEqual(result[1]["score"],0.0)

    def test_missing_comparison_fails(self):
        with self.assertRaises(ValueError): pairwise_matrix(["x","y"],[])

    def test_case_study(self):
        with tempfile.TemporaryDirectory() as temp:
            payload=run(output=Path(temp))
            self.assertEqual(len(payload["matrix"]),5)
            self.assertEqual(len(payload["rankings"]),15)
            self.assertEqual(len(payload["sensitivity"]),85)
            for row in payload["consistency"]: self.assertLessEqual(row["cr"],0.10)
            for name in {r["scenario"] for r in payload["weights"]}:
                self.assertAlmostEqual(sum(r["weight"] for r in payload["weights"] if r["scenario"]==name),1)
            self.assertTrue(all(0<=r["score"]<=1 for r in payload["rankings"]))

if __name__=="__main__": unittest.main()
