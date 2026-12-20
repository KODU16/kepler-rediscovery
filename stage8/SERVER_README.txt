Kepler masked-observation fit package

Purpose
-------
This package fits periodic Earth and Mars paths with incomplete historical
observations. It uses masked Mars declination, Mars right ascension, historical
solar longitude, and available Regulus/Spica angular separations. Clock
uncertainty is represented by time_min/time_max and evaluated at five nodes.

Recommended server run
----------------------
Create a clean virtual environment and install numpy, pandas, scipy, and
pyarrow if desired. From the package root run:

  python stage8/prepare_weighted.py
  set MASKED_WORKERS=8
  set MASKED_MAX_NFEV=800
  python stage8/masked_fit.py

On Linux use:

  export MASKED_WORKERS=8
  export MASKED_MAX_NFEV=800
  python stage8/prepare_weighted.py
  python stage8/masked_fit.py

Set MASKED_WORKERS to the number of independent processes. Each process sets
BLAS thread counts to one. Do not set this larger than the number of physical
cores available to the job. Increase MASKED_MAX_NFEV only after a baseline run.

Inputs
------
data/D4_v2 contains the curated historical tables. results/stage7/
historical_models.json supplies the initialization model. The scripts create
data/D4_v2/weighted_observations.csv and results/stage8/masked_fit.csv.

Expected runtime
----------------
The interval and angular-separation version is substantially slower than the
previous midpoint-only fit. Use a short baseline with MASKED_MAX_NFEV=150,
then run the full configuration. Save stdout, masked_fit.csv, and the host
CPU/memory information with the result archive.

Interpretation
--------------
The fitted period is exploratory. Historical solar table values are not
guaranteed to be simultaneous with Mars observations, and the reference-star
coordinates are fixed catalog inputs. Do not treat the output as a complete
historical derivation of Kepler's laws without further validation.

Validation study
----------------
Run the larger validation package with:

  export VALIDATION_WORKERS=8
  export VALIDATION_MAX_NFEV=300
  export VALIDATION_STARTS=8
  export VALIDATION_FOLDS=5
  python stage8/validation_study.py

This disables both period priors in every validation fit. It performs four
dispute treatments, eight randomized starts per treatment, and five contiguous
date-block holdouts per treatment. All same-date records remain in one fold.
The expected output is results/stage8/validation/runs.csv and summary.csv.
For a short smoke test, set MAX_NFEV=2, STARTS=1, FOLDS=2, WORKERS=2.
The smoke test verifies wiring only and is not a scientific result.
