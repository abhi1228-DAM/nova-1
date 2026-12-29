"""Regression checks on paired physics episodes and Unreal receipts."""
import json
from pathlib import Path
import unittest

DATA=Path(__file__).resolve().parents[1]/'Evidence'


class BalanceEvidence(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((DATA/'benchmark16.json').read_text())

    def test_pairing(self):
        for mode in ('standard','double'):
            group=self.data[mode]
            self.assertEqual(len(group['episodes']),100)
            for i,row in enumerate(group['episodes'],16000):
                self.assertEqual(row['PD']['seed'],i)
                self.assertEqual(row['PPO']['seed'],i)
                self.assertEqual(row['PD']['force_N'],row['PPO']['force_N'])
            for name in ('PD','PPO'):
                outcomes=[row[name]['status'] for row in group['episodes']]
                self.assertEqual(group['totals'][name],dict(held=sum(v>0 for v in outcomes),recovered=outcomes.count(1)))

    def test_live_outcomes(self):
        for mode,status in [('standard',1),('double',-1)]:
            result=json.loads((DATA/f'{mode}-16.json').read_text())
            self.assertEqual(result,self.data[mode]['episodes'][0]['PPO'])
            self.assertEqual(result['status'],status)
            log=(DATA/f'{mode}-16.log').read_text().splitlines()
            self.assertEqual(len(log),2)
            self.assertIn('BALANCE frame=55 ',log[0])
            self.assertIn(f"frame={result['steps']} tilt={result['final_deg']:.4f} drift={result['drift_cm']:.4f} force=0.00 status={status}",log[1])
