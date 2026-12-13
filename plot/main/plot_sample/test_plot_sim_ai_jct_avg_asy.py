#!/usr/bin/env python3

import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).with_name("plot_sim_ai_jct_avg_asy.py")
MONOREPO_ROOT = SCRIPT_PATH.parents[2]


def load_module():
    sys.path.insert(0, str(MONOREPO_ROOT))
    spec = importlib.util.spec_from_file_location("plot_sim_ai_jct_avg_asy", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PlotSimAiJctAvgAsymmetricTest(unittest.TestCase):
    def test_scenario_styles_survive_conga_removal_and_reordering(self):
        module = load_module()

        def render_styles(order):
            plot = module.plot.BarPlot()
            for lb in order:
                plot.insert_yvals([1, 2], label=lb,
                                  **module._scenario_bar_style(lb))
            containers = plot.plot(xlabels=['S1', 'S2'])
            result = {}
            for lb, container in zip(order, containers):
                bar = container.patches[0]
                result[lb] = (bar.get_facecolor(), bar.get_edgecolor(),
                              bar.get_hatch(), bar.get_fill())
            module.plt.close(plot.fig)
            return result

        reference = render_styles(['ECMP', 'CONGA', 'ConWeave', 'RPS',
                                   'AR', 'DRILL', 'SGLB'])
        lossy = ['ECMP', 'ConWeave', 'RPS', 'AR', 'DRILL', 'SGLB']
        for order in (lossy, list(reversed(lossy))):
            actual = render_styles(order)
            for lb in order:
                self.assertEqual(actual[lb], reference[lb], lb)
        self.assertEqual(module._scenario_bar_style('DRILLGroup'),
                         module._scenario_bar_style('DRILL'))

    def test_figure17a_legend_is_placed_on_the_left(self):
        module = load_module()

        self.assertEqual(module._scenario_legend_location("Alltoall"), "upper left")
        self.assertEqual(module._scenario_legend_location("RingAllreduce"), "best")

    def test_drill_source_follows_asymmetric_scenario(self):
        module = load_module()
        series = [
            {"load_balancing_mode": "DRILL", "value": "drill"},
            {"load_balancing_mode": "DRILLGroup", "value": "drillgroup"},
        ]

        failure = module._apply_scenario_drill_policy({
            "metadata": {"topology": "leafspine_L8_S16_100G_AsymFail1pct_OS1"},
            "data_series": series,
        })
        bandwidth = module._apply_scenario_drill_policy({
            "metadata": {"topology": "leafspine_L8_S16_100G_AsymBw10pct_R0.5_OS1"},
            "data_series": series,
        })

        self.assertEqual(
            failure["data_series"],
            [{"load_balancing_mode": "DRILL", "value": "drill"}],
        )
        self.assertEqual(
            bandwidth["data_series"],
            [{"load_balancing_mode": "DRILL", "value": "drillgroup"}],
        )


if __name__ == "__main__":
    unittest.main()
