# AQU-03: Turbidity vs. Dissolved Oxygen Generation Analysis

**Author:** Martin Jay Odulio  
**Course:** Computer Programming 1 | AY 2026  
**Institution:** Department of Electronics Engineering, Technological University of the Philippines, Manila  

---

## Overview

This program implements an automated, object-oriented Python data pipeline for analyzing IoT-monitored water quality telemetry from tilapia (*Oreochromis niloticus*) aquaculture ponds in Montería, Colombia (January–June 2024). It ingests an Excel dataset of 4,383 hourly sensor records, cleans the data, computes descriptive statistics and Pearson correlations, and produces both static and animated visualizations to characterize the relationship between **turbidity** and **dissolved oxygen (DO)** across two operational states: *Critical* (suppressed-DO) and *Safe* (optimal-DO).

---

## Requirements

### Python Version
Python 3.8 or higher is recommended.

### Dependencies
Install all required packages via pip:

```bash
pip install pandas numpy matplotlib plotly openpyxl pillow
```

| Package      | Purpose                                      |
|--------------|----------------------------------------------|
| `pandas`     | Data ingestion, cleaning, and tabular ops    |
| `numpy`      | Descriptive stats, correlation, outlier detection |
| `matplotlib` | Static plots and animated GIF generation     |
| `plotly`     | Interactive animated HTML chart              |
| `openpyxl`   | Reading `.xlsx` Excel files via pandas       |
| `pillow`     | GIF animation writer for Matplotlib          |

---

## Dataset

Download the source dataset from Kaggle:

> **IoT Monitoring of Water Quality and Tilapia**  
> Published by Baena-Navarro & Carriazo-Regino (2024)  
> [https://www.kaggle.com/datasets/jocelyndumlao/iot-monitoring-of-water-quality-and-tilapia](https://www.kaggle.com/datasets/jocelyndumlao/iot-monitoring-of-water-quality-and-tilapia)

The file you need is: `Data_Model_IoTMLCQ_2024.xlsx`

---

## Setup & Execution

### 1. Clone or download the project files
Place `main.py` in your working directory.

### 2. Update the dataset file path
Open `main.py` and locate the `FILEPATH` variable near the bottom of the file:

```python
FILEPATH = ('C:\\Users\\marti\\OneDrive\\Desktop\\2nd SEM\\Comprog\\AQU-03\\iot-monitoring-of-water-quality\\Data_Model_IoTMLCQ_2024.xlsx')
```

Replace this with the actual path to the downloaded `.xlsx` file on your system. Examples:

```python
# Windows
FILEPATH = r'C:\Users\YourName\Downloads\Data_Model_IoTMLCQ_2024.xlsx'

# macOS / Linux
FILEPATH = '/home/yourname/Downloads/Data_Model_IoTMLCQ_2024.xlsx'
```

### 3. Run the program

```bash
python main.py
```

The pipeline will execute all six modules sequentially and print progress logs to the terminal.

---

## Output Files

The program automatically creates two directories:

```
data/
  dataset_original.csv       ← Raw ingested dataset (renamed columns)
  dataset_cleaned.csv        ← Cleaned dataset after validation

outputs/
  plot0_dataset_profile.png  ← 9-panel dataset characterization overview
  plot1_DO_histogram.png     ← DO distribution by alert group
  plot2_boxplots_comparison.png ← 6-variable boxplot: Critical vs Safe
  plot3_scatter_turbidity_DO.png ← Turbidity vs DO scatter (colored by Temperature)
  plot4_correlation_heatmap.png  ← Pearson correlation matrix (Critical group)
  anim1_monthly_DO.html      ← Animated monthly DO line chart (Plotly, open in browser)
  anim2_rolling_turbidity_DO.gif ← Rolling scatter animation (Matplotlib)
```

---

## Pipeline Module Summary

| Module              | Method                  | Description |
|---------------------|-------------------------|-------------|
| **1. Ingestion**    | `ingest()`              | Reads the Excel file, standardizes column names, computes the median-based LowOxygenAlert classification, and saves the raw CSV. |
| **2. Cleaning**     | `clean()`               | Coerces numeric types, removes duplicates, applies physical range validation, drops NaN rows, and splits data into Critical and Safe groups. |
| **2B. Profile**     | `dataset_profile()`     | Generates a 9-panel figure: alert group counts, parameter histograms, class balance pie, DO boxplot by group, and monthly DO trend. |
| **3. Analysis**     | `analyze()`             | Computes descriptive statistics (mean, median, std, variance, skew) per group, a 6×6 Pearson correlation matrix for the Critical group, and IQR-based outlier counts. |
| **4. Visualization**| `visualize()`           | Produces four static publication-quality plots: DO histogram, multi-variable boxplots, turbidity vs DO scatter, and a correlation heatmap. |
| **5. Animation**    | `animate()`             | Generates a Plotly interactive monthly DO animation (HTML) and a Matplotlib rolling 50-record scatter animation (GIF). |

---

## Key Design: Median-Based Alert Filter

Rather than using an external threshold, the program partitions all records using the **dataset-wide median DO concentration** as the threshold. For this dataset, the computed median is **6.68 mg/L**.

- **Critical group** — records where `DO < 6.68 mg/L` (n = 2,137; 48.8%)
- **Safe group** — records where `DO ≥ 6.68 mg/L` (n = 2,246; 51.2%)

This produces a statistically balanced ~50/50 split while preserving the directional meaning of suppressed-DO versus optimal-DO states. To modify column name mappings (e.g., if using a different dataset), update the `COL_MAP` dictionary at the top of `main.py`.

---

## Expected Terminal Output (Abbreviated)

```
[INGESTION] Starting data ingestion...
[INGESTION] DO median threshold: 6.6800 mg/L
[INGESTION] Rows after filter  : 4,383
[INGESTION] Saved: data/dataset_original.csv

[CLEANING] Duplicates removed  : 0
[CLEANING] Final clean rows    : 4,383
[CLEANING] Critical group rows : 2,137
[CLEANING] Safe group rows     : 2,246

[ANALYSIS] Pearson Correlations with DO (Critical):
  r(DO, pH                  ): -0.7698
  r(DO, Temperature         ): -0.7290
  r(DO, SurvivalRate        ): -0.7138
  r(DO, Turbidity           ): -0.4311
  r(DO, FishWeight          ): +0.0743

[PIPELINE] All modules complete.
```

---

## Paper Summary: What the Research Found

The accompanying IEEE-format paper (*"An Object-Oriented Python Pipeline for IoT Aquaculture Telemetry: Pearson Correlation Analysis of Turbidity–Dissolved Oxygen Suppression Dynamics"*) documents the full scientific analysis. Below is a thorough explanation of its contents.

---

### Background & Motivation

Dissolved oxygen (DO) is the most critical water quality parameter in aquaculture — tilapia show growth suppression and immune compromise when DO falls below ~5 mg/L, and acute mortality can occur within hours of severe hypoxia. Traditional manual sampling (once or twice daily) cannot capture rapid intra-day DO crashes. IoT sensor platforms that sample every hour generate far more useful data, but require a software pipeline to extract actionable insights. The paper fills this gap.

Turbidity, measured in NTU via low-cost optical sensors, was chosen as the focal variable because it suppresses DO through **two simultaneous mechanisms**:
1. It attenuates sunlight penetration, reducing phytoplankton photosynthesis and the oxygen this produces during daylight hours.
2. The suspended organic particles that cause turbidity feed heterotrophic bacteria, whose aerobic respiration consumes oxygen — especially overnight when photosynthesis stops.

---

### Dataset

The study uses a publicly available Kaggle dataset from Baena-Navarro & Carriazo-Regino (2024): 4,383 hourly records from tilapia ponds in Montería, Colombia from January to June 2024, capturing the transition from peak dry season into the rainy season. The six primary channels analyzed are: Dissolved Oxygen (mg/L), Turbidity (NTU), Temperature (°C), pH, Average Fish Weight (g), and Survival Rate (%).

---

### Pipeline Architecture

The pipeline is a single Python class (`AquaculturePipeline`) with six methods. This object-oriented design provides: **separation of concerns** (each method does one job), **state persistence** (cleaned data and computed stats are stored as attributes and reused), and **modular testability** (any stage can be re-run independently). All statistical calculations use NumPy arrays for computational efficiency.

---

### Data Cleaning Findings

The five-step cleaning protocol found **zero duplicates, zero physical range violations, and zero NaN values** across all 4,383 records — confirming complete IoT data transmission integrity over the six-month deployment. The cleaned dataset spans: DO 6.34–7.89 mg/L, Turbidity 2.8–4.0 NTU, Temperature 26.5–28.25°C, pH 7.35–8.0, and Fish Weight 263–286 g.

---

### Key Statistical Results

#### Descriptive Statistics (Dissolved Oxygen)

| Statistic  | Critical Group | Safe Group |
|------------|----------------|------------|
| N          | 2,137          | 2,246      |
| Mean       | 6.41 mg/L      | 7.43 mg/L  |
| Std Dev    | 0.061 mg/L     | 0.515 mg/L |
| Skewness   | +0.84 (right)  | −0.66 (left) |

The Critical group is **remarkably stable** — its tiny standard deviation (0.061 mg/L) means suppressed-DO conditions are a sustained, consistent state, not intermittent spikes. Once the pond enters a low-DO regime, it tends to stay there. The Safe group is far more variable, covering both transitional recovery periods and fully oxygenated conditions.

#### Pearson Correlations with DO (Critical Group)

| Variable      | r with DO | Interpretation |
|---------------|-----------|----------------|
| pH            | −0.7698   | Strong negative |
| Temperature   | −0.7290   | Strong negative |
| Survival Rate | −0.7138   | Strong negative |
| Turbidity     | −0.4311   | Moderate negative |
| Fish Weight   | +0.0743   | Negligible |

The seemingly counterintuitive **strong negative pH–DO correlation** (higher pH = lower DO in Critical conditions) is explained by decomposition dynamics: organic matter decomposition elevates biological alkalinity and raises pH while simultaneously consuming oxygen — a recognized phenomenon in organically loaded tropical ponds.

The **negligible fish weight correlation** is expected: weight changes over weeks to months and is driven by feeding rate and stocking density, not hourly DO fluctuations.

---

### Central Finding: The Composite Stress Syndrome

The most important discovery is **not** turbidity's direct correlation with DO — it is the strong intercorrelations among turbidity, temperature, and pH:

| Pair                   | r      |
|------------------------|--------|
| Temperature ↔ pH       | +0.95  |
| Turbidity ↔ Temperature| +0.91  |
| Turbidity ↔ pH         | +0.76  |

These three variables are not independent — they form a **composite biological stress cluster** that acts as a unified suppression mechanism. The feedback loop works as follows: organic loading raises suspended matter (↑ turbidity) → turbidity blocks sunlight and reduces photosynthesis → reduced photosynthesis lowers DO while temperature suppresses solubility further → anaerobic activity at the sediment releases alkalinity (↑ pH) → elevated pH promotes phytoplankton bloom cycles that sustain turbidity. Each stressor amplifies the others.

This means **turbidity's total influence on DO is much larger than r = −0.43 implies**, because it co-varies with the two strongest DO suppressors. A multivariate alert system combining all three would be substantially more sensitive than any single-parameter threshold.

---

### Turbidity as a Leading Indicator

Despite its moderate direct correlation, turbidity has **unique early-warning value**:
- It is **causally upstream** in the stress sequence — a turbidity spike from organic loading precedes detectable DO decline, providing a window for preemptive aeration.
- Optical turbidity sensors are among the most robust and cost-effective IoT instruments in field aquaculture, less susceptible to fouling than electrochemical DO sensors.

---

### Biological Impact: Survival Rate

The strong negative correlation between DO and Survival Rate (r = −0.7138) in the Critical group directly links suppressed-DO states to reduced fish survival. Chronic sub-optimal DO reduces tilapia immunocompetence, suppresses appetite, and increases susceptibility to pathogens. This validates that the Critical classification is not just a statistical construct — it has real consequences for stock health outcomes.

---

### Scatter & Animation Analysis

The Turbidity vs. DO scatter plot (colored by temperature) reveals **temperature-stratified linear clusters**: the same turbidity level produces greater DO suppression at higher temperatures. This confirms that turbidity and temperature are co-suppressors, acting multiplicatively rather than independently.

The animated visualizations reveal:
- **Seasonal pattern**: Critical-group DO is lowest in January (peak dry season, high thermal loading) and recovers toward March as rainy season approaches.
- **Temporal stability**: The turbidity–DO negative relationship is consistently observable at hourly resolution throughout the monitoring period — it is not an artifact of time-averaging.

---

### Limitations & Future Work

- The median-based threshold (6.68 mg/L) was required because all 4,383 records fall between 6.34–7.89 mg/L — the automated oxygenation system kept DO above the physiological 5 mg/L danger threshold throughout. A future study should isolate **pre-intervention** readings to study natural DO dynamics.
- Future extensions could integrate real-time SCADA streams and machine learning models using the identified Turbidity + Temperature + pH composite feature set as a predictor for proactive DO alerts.

---

## Citation

> M. J. Odulio, "An Object-Oriented Python Pipeline for IoT Aquaculture Telemetry: Pearson Correlation Analysis of Turbidity–Dissolved Oxygen Suppression Dynamics," Undergraduate Research Paper, Dept. of Electronics Engineering, Technological University of the Philippines, 2026.
