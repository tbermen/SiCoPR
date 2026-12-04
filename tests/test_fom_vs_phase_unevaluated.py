"""FOM against sampling phase must not warn when a phase was never evaluated.

Found 2026-12-04 retaking the README's GUI screenshot. Under COM 4p18p0 the
itick local search runs in full-sweep (Local Search = 2 in every corpus
workbook): after the first equalizer setting only phases near the best so far
are tried, so some phases are never evaluated at all. Their FOM_TRACKER column
is all zeros, read as all-NaN, and np.nanmax over it printed
"RuntimeWarning: All-NaN slice encountered" twice per run: once from the
s4_fom_vs_phase figure (com_plots) and once from the .mat export
(com_mat_export). The values were right; the console looked broken.

Checked here: neither reduction warns, a never-evaluated phase comes out NaN
(not plotted, NaN in the .mat), and every evaluated phase keeps its best FOM.

Run: python tests/test_fom_vs_phase_unevaluated.py
"""
# Copyright 2026 Todd Bermensolo
# SPDX-License-Identifier: BSD-3-Clause

import os
import sys
import tempfile
import warnings
from types import SimpleNamespace

import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _here)
sys.path.insert(0, os.path.dirname(_here))

from audit_check import check, finish  # noqa: E402
import com_mat_export as cme  # noqa: E402

# FOM_TRACKER [gffe, ctle, g_DC_HP, txffe, itick]: 2 CTLE x 3 Tx FFE settings,
# 5 phases. Phase index 3 was never evaluated (all zeros, as optimize_fom leaves
# it); phase 1 only in one setting.
rng = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
ft = np.zeros((1, 2, 1, 3, 5))
ft[0, :, 0, :, 0] = [[10.0, 10.5, 9.0], [11.0, 8.0, 9.5]]
ft[0, 1, 0, 2, 1] = 12.25
ft[0, :, 0, :, 2] = [[12.0, 12.5, 11.0], [12.75, 10.0, 11.5]]
ft[0, :, 0, :, 4] = [[7.0, 7.5, 6.0], [8.0, 6.5, 7.25]]
want = np.array([11.0, 12.25, 12.75, np.nan, 8.0])
fom = SimpleNamespace(FOM_TRACKER=ft, sample_range=rng, itick=0.0)

# 1. the .mat export
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always')
    fvp = cme._fom_vs_phase(fom)
check('mat_export_fom_vs_phase_does_not_warn_on_an_unevaluated_phase', not caught,
      '; '.join(str(w.message) for w in caught))
check('mat_export_fom_vs_phase_values', fvp is not None and
      np.array_equal(fvp['FOM_dB'], want, equal_nan=True) and np.array_equal(fvp['itick'], rng),
      'got %r' % (None if fvp is None else fvp['FOM_dB']))
check('mat_export_fom_vs_phase_absent_tracker_is_none',
      cme._fom_vs_phase(SimpleNamespace()) is None)

# 2. the figure (needs matplotlib, an optional extra)
try:
    import matplotlib
    matplotlib.use('Agg')
    import com_plots
except ImportError:
    print('SKIP figure checks: matplotlib not installed')
else:
    out = tempfile.mkdtemp(prefix='sicopr_fvp_')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        com_plots._fig_fom_vs_phase(out, fom, SimpleNamespace())
    nan_warn = [w for w in caught if 'All-NaN' in str(w.message)]
    check('figure_fom_vs_phase_does_not_warn_on_an_unevaluated_phase', not nan_warn,
          '; '.join(str(w.message) for w in nan_warn))
    check('figure_fom_vs_phase_is_written',
          any(f.startswith('s4_') and f.endswith('.png') for f in os.listdir(out)),
          'files: %s' % os.listdir(out))

finish()
