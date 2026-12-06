import unittest
from dataclasses import replace
import numpy as np
from scipy.linalg import expm
from model import Parameters, simulate
from app import app


class ModelTests(unittest.TestCase):
    def test_baseline_against_matrix_exponential(self):
        p = Parameters()
        r = simulate(p)
        A = np.array([[-1/p.ta, -1/p.ta], [1/p.tm, 0]])
        for moment in [2.01, 2.1, 3.0, 6.2, 10.0]:
            if moment < p.load_time:
                eq = np.array([0., 1.])
                expected = eq + expm(A*(moment-p.voltage_time)) @ (-eq)
            else:
                at_load = np.array([0., 1.])+expm(A*(p.load_time-p.voltage_time)) @ np.array([0., -1.])
                eq = np.array([p.load, 1-p.load])
                expected = eq+expm(A*(moment-p.load_time))@(at_load-eq)
            actual = [np.interp(moment, r['t'], r[key]) for key in ['current','speed']]
            np.testing.assert_allclose(actual, expected, atol=2e-6)

    def test_current_limit_and_equilibrium(self):
        r = simulate(limited=True, samples=24001)
        self.assertLessEqual(max(r['current']), .81000001)
        self.assertEqual(len(r['switches']), 4)
        self.assertTrue(r['metrics']['resistor_removed'])
        self.assertAlmostEqual(r['metrics']['final_current'], .81, places=7)
        self.assertAlmostEqual(r['metrics']['final_speed'], .19, places=7)
        self.assertGreater(simulate()['metrics']['startup_peak'], .85)

    def test_load_modes_and_step_times(self):
        for load in [0.2, 0.4, 0.6, 0.81]:
            r = simulate(replace(Parameters(), load=load))
            self.assertAlmostEqual(r['metrics']['final_speed'], 1-load, places=7)
            self.assertAlmostEqual(r['metrics']['final_current'], load, places=7)
            self.assertIn(6., r['t'])
            self.assertEqual(r['current'][0], 0)

    def test_api(self):
        with app.test_client() as client:
            self.assertEqual(client.get('/').status_code, 200)
            self.assertEqual(client.post('/api/simulate', json={}).status_code, 200)
            for body in [{'ta':0}, {'load_time':1}, {'end_time':6.1}, {'tm':'nan'}, {'bad':1}, {'load': True}]:
                self.assertEqual(client.post('/api/simulate', json=body).status_code, 400)


if __name__ == '__main__':
    unittest.main()
