"""Invented-data checks for chronology, scoring and label-budget isolation."""
import sys
from pathlib import Path
import unittest
import copy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from models import metrics, predict, FEATURES, ranks
from prepare_table import split, purchase


def fixture():
    return [{'person':p,'day':d,'outcome':float(d%2),
             'features':{c:float(d) for c in FEATURES}}
            for p in ['fixture-a','fixture-b'] for d in range(1,26)]


class PipelineTests(unittest.TestCase):
    def test_future_split_has_calendar_gap_and_disjoint_keys(self):
        train,test,gap=split(fixture())
        keys=lambda rows:{(r['person'],r['day']) for r in rows}
        self.assertFalse(keys(train)&keys(test))
        self.assertFalse(keys(gap)&keys(train))
        for p in ['fixture-a','fixture-b']:
            self.assertLess(max(r['day'] for r in train if r['person']==p)+1,
                            min(r['day'] for r in test if r['person']==p))

    def test_query_plan_does_not_depend_on_labels(self):
        rows=fixture()
        first=[(r['person'],r['day']) for r in purchase(rows)]
        for r in rows:r['outcome']=1-r['outcome']
        self.assertEqual(first,[(r['person'],r['day']) for r in purchase(rows)])

    def test_missing_features_do_not_use_test_outcomes(self):
        train,test,_=split(fixture())
        for r in train+test:r['features']['steps']=None
        for method in ['ridge_sleep','logistic_sleep','ridge_full','logistic_full']:
            a=predict(purchase(train),test,method)
            altered=copy.deepcopy(test)
            for r in altered:r['outcome']=1-r['outcome']
            np.testing.assert_allclose(a,predict(purchase(train),altered,method))
            self.assertTrue(np.all((a>=0)&(a<=1)))

    def test_perfect_and_constant_scores(self):
        rows=fixture()
        actual=[r['outcome'] for r in rows]
        perfect=metrics(rows,actual)
        self.assertAlmostEqual(perfect['within_person_rank'],1)
        self.assertEqual(perfect['brier'],0)
        self.assertEqual(perfect['accuracy'],1)
        constant=metrics(rows,np.full(len(rows),.5))
        self.assertEqual(constant['within_person_rank'],0)
        self.assertEqual(constant['brier'],.25)

    def test_tied_ranks_are_average_ranks(self):
        np.testing.assert_array_equal(ranks([8,4,4,12]),[2,.5,.5,3])

    def test_predict_does_not_mutate_feature_records(self):
        train,test,_=split(fixture())
        before=copy.deepcopy((train,test))
        predict(purchase(train),test,'logistic_full')
        self.assertEqual((train,test),before)


if __name__=='__main__':unittest.main()
