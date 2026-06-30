# DLD Device Designer: data and machine learning training code

This repository contains the **dataset-generation code, machine learning
training code, and trained model artifacts** for the study *Generative
AI-Assisted Design and Multi-Objective Optimization of Deterministic Lateral
Displacement Microfluidic Devices for Circulating Tumor Cell Separation*
(under review at *Lab on a Chip*).

Scope is deliberately limited to what is needed to **reproduce the machine
learning models** that underpin the framework: a Random Forest trajectory
regressor and a multilayer perceptron (MLP) bumped/zigzag mode classifier,
both trained on COMSOL-simulated DLD particle trajectories. The optimization,
CAD-generation, and figure code are part of the wider project and are not
included here, but the generated device files (OpenSCAD and STL) for the
demonstrated designs are provided under `output/`.

## Contents

| Path | Description |
|------|-------------|
| `Raw Data/Dld_simulation_file.py` | COMSOL simulation script used to generate the trajectory dataset |
| `Raw Data/data_analysis_and_regression_models.ipynb` | Trajectory regression model training and analysis |
| `Raw Data/classification_1_design_param.ipynb`, `classification_2_design_params.ipynb` | Mode-classifier training and class-imbalance handling |
| `Raw Data/DLD_trajectory_and_critical_diameter_analysis_FIXED3.ipynb` | Trajectory and critical-diameter analysis |
| `Raw Data/DLD_Model_Evaluation_Publication_Figures.ipynb` | Model evaluation metrics |
| `models/data_loader.py` | Loads and partitions the trajectory CSVs (config-level train/test split) |
| `models/trajectory_regressor.py` | Random Forest trajectory regressor |
| `models/mode_classifier.py` | MLP mode classifier (with synthetic near-transition augmentation) |
| `models/critical_diameter.py` | Bisection critical-diameter estimator with Davis fallback |
| `data/data_registry.py` | File registry and filename-to-metadata parsing for the dataset |
| `models/saved/mode_classifier_mlp_augmented.pkl` | Trained MLP used in the paper (augmented dataset) |
| `models/saved/mode_classifier_mlp.pkl`, `mode_classifier_mlp_original.pkl` | MLP variants |
| `output/` | Generated OpenSCAD (`.scad`) and STL device files for the optimal design (N = 24, G = 37.5 um) and comparison designs, with top/front/isometric renders |
| `requirements.txt` | Python dependencies |

## Data and large model (external, Zenodo)

Two artifacts are too large for GitHub and are archived on Zenodo:

- **Raw trajectory dataset** (~3.1 GB, 6,652 CSV files): the labeled and
  unlabeled COMSOL trajectory sweeps.
- **`trajectory_rf.pkl`** (~4.9 GB): the serialized Random Forest regressor.

**Zenodo DOI: [to be added]**

To reproduce, download the dataset from Zenodo and place the two folders so the
paths become:

```
Raw Data/DLD Data Labeled/...
Raw Data/DLD Data Unlabeled/...
```

The trained Random Forest can then be regenerated from the data with
`models/trajectory_regressor.py`, or downloaded from the same Zenodo record.

## Reproducing the models

```bash
pip install -r requirements.txt
```

Then run the training notebooks in `Raw Data/`, or use the `models/` package
directly:

```python
from models.data_loader import DLDDataLoader
from models.trajectory_regressor import TrajectoryRegressor
from models.mode_classifier import ModeClassifier
```

The included MLP pickles in `models/saved/` allow the mode classifier and the
bisection critical-diameter estimator to run without retraining.

## Citation

Citation details for the associated manuscript will be added on acceptance.
