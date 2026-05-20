# =============================================================
# AQU-03: Turbidity vs. DO Generation Analysis
# Author: Martin Jay Odulio
# Course: Computer Programming 1 | AY 2026
# Dataset: IoT Monitoring of Water Quality and Tilapia
#          (jocelyndumlao, Kaggle)
# Unique Filter: Low Oxygen Alert — Critical vs Safe Groups
# =============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import plotly.express as px
import plotly.graph_objects as go
import os
import warnings
warnings.filterwarnings('ignore')

# ── Directory Setup ──────────────────────────────────────────
os.makedirs('data',    exist_ok=True)
os.makedirs('outputs', exist_ok=True)

# ── Column Name Map ──────────────────────────────────────────
# Maps raw Excel headers → short internal names.
# If your Excel columns differ, update this dictionary only.
COL_MAP = {
    'Dissolved Oxygen (mg/L)': 'DO',
    'Turbidity (NTU)': 'Turbidity',
    'Temperature (°C)': 'Temperature',
    'pH': 'pH',
    'Average Fish Weight (g)': 'FishWeight',
    'Survival Rate (%)': 'SurvivalRate',
    'Disease Occurrence (Cases)': 'DiseaseOccurrence',
    'Low Oxygen Alert': 'LowOxygenAlert',
    'Thermal Risk Index': 'ThermalRiskIndex',
    'Health Status': 'HealthStatus',
    'Month': 'Month',
    'Oxygenation Interventions': 'OxygInterventions',
    'Corrective Interventions': 'CorrectiveInterventions',
    'Oxygenation Automatic': 'OxygAutomatic',
}


class AquaculturePipeline:
    """
    Object-Oriented Python pipeline for automated ingestion,
    cleaning, statistical analysis, and visualization of
    IoT-monitored aquaculture water quality telemetry.
    Analyzes turbidity vs dissolved oxygen (DO) dynamics
    across Critical and Safe low-oxygen alert states.
    """

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.df_raw = None
        self.df_clean = None
        self.df_critical = None  # LowOxygenAlert == 'Critical'
        self.df_safe = None  # LowOxygenAlert == 'Safe'
        self.stats = {}

    # =========================================================
    # MODULE 1 — DATA INGESTION
    # =========================================================
    def ingest(self) -> pd.DataFrame:
        print("[INGESTION] Starting data ingestion...")
        print(f"[INGESTION] Source: {self.filepath}")

        try:
            df = pd.read_excel(self.filepath, parse_dates=['Datetime'])
            print(f"[INGESTION] Raw rows loaded   : {len(df):,}")
            print(f"[INGESTION] Raw columns       : {list(df.columns)}")

            # Rename columns using COL_MAP
            rename_dict = {}
            for raw_col in df.columns:
                for key, val in COL_MAP.items():
                    if key.lower().strip() == str(raw_col).lower().strip():
                        rename_dict[raw_col] = val
                        break
            df.rename(columns=rename_dict, inplace=True)
            df = df.loc[:, ~df.columns.duplicated(keep='first')]
            print(f"[INGESTION] Renamed columns   : {list(df.columns)}")

            # Verify required columns
            required = ['DO', 'Turbidity', 'Temperature', 'pH']
            missing = [c for c in required if c not in df.columns]
            if missing:
                raise ValueError(f"Missing columns: {missing}")

            # Unique programmatic filter:
            # Compute alert groups using median DO as threshold.
            # DO range in dataset is 6.34–7.89 mg/L (all technically safe),
            # so we split at the median to isolate suppressed-DO vs
            # optimal-DO conditions for turbidity correlation analysis.
            do_numeric = pd.to_numeric(df['DO'], errors='coerce')
            do_median = do_numeric.median()
            df['LowOxygenAlert'] = np.where(
                do_numeric < do_median, 'Critical', 'Safe'
            )
            print(f"[INGESTION] DO median threshold: {do_median:.4f} mg/L")
            print(f"[INGESTION] Rows after filter  : {len(df):,}")

            self.df_raw = df.reset_index(drop=True)
            self.df_raw.to_csv('data/dataset_original.csv', index=False)
            print(f"[INGESTION] Saved: data/dataset_original.csv")
            print("[INGESTION] Complete.")

        except FileNotFoundError:
            print(f"[INGESTION] ERROR — File not found: {self.filepath}")
            raise

        return self.df_raw

    # =========================================================
    # MODULE 2 — AUTOMATED CLEANING
    # =========================================================
    def clean(self) -> pd.DataFrame:
        """
        Performs automated data cleaning:
        - Coerces corrupted numeric types to NaN
        - Removes duplicate records
        - Applies physical range validation for all
          aquaculture sensor channels
        - Removes residual NaN rows
        - Splits into Critical and Safe analytical groups
        Saves result as data/dataset_cleaned.csv.
        """
        print("\n[CLEANING] Starting automated cleaning...")

        if self.df_raw is None:
            raise RuntimeError("No raw data. Run ingest() first.")

        df = self.df_raw.copy()
        initial_rows = len(df)

        try:
            # Step 1 — Coerce numeric columns
            numeric_cols = [
                'DO', 'Turbidity', 'Temperature', 'pH',
                'FishWeight', 'SurvivalRate', 'DiseaseOccurrence',
                'CorrectiveInterventions'
            ]
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            # Step 2 — Remove duplicates
            dupes = df.duplicated().sum()
            df.drop_duplicates(inplace=True)
            print(f"[CLEANING] Duplicates removed  : {dupes:,}")

            # Step 3 — Physical range validation
            # (WHO / aquaculture standards)
            if 'DO' in df.columns:
                df = df[df['DO'].between(0, 20)]          # mg/L
            if 'Turbidity' in df.columns:
                df = df[df['Turbidity'].between(0, 1000)]  # NTU
            if 'Temperature' in df.columns:
                df = df[df['Temperature'].between(0, 50)]  # °C
            if 'pH' in df.columns:
                df = df[df['pH'].between(0, 14)]
            if 'SurvivalRate' in df.columns:
                df = df[df['SurvivalRate'].between(0, 100)]

            # Step 4 — Drop NaN rows
            before_drop = len(df)
            df.dropna(subset=['DO', 'Turbidity',
                              'Temperature', 'pH'], inplace=True)
            after_drop = len(df)
            print(f"[CLEANING] NaN rows removed    : "
                  f"{before_drop - after_drop:,}")

            # Step 5 — Create analytical groups
            self.df_critical = df[
                df['LowOxygenAlert'] == 'Critical'
            ].copy()
            self.df_safe = df[
                df['LowOxygenAlert'] == 'Safe'
            ].copy()

            self.df_clean = df.reset_index(drop=True)
            self.df_clean.to_csv('data/dataset_cleaned.csv', index=False)

            print(f"[CLEANING] Initial rows        : {initial_rows:,}")
            print(f"[CLEANING] Final clean rows    : {len(df):,}")
            print(f"[CLEANING] Critical group rows : "
                  f"{len(self.df_critical):,}")
            print(f"[CLEANING] Safe group rows     : "
                  f"{len(self.df_safe):,}")
            print(f"[CLEANING] Saved: data/dataset_cleaned.csv")

        except Exception as e:
            print(f"[CLEANING] ERROR — {e}")
            raise

        return self.df_clean

    # =========================================================
    # MODULE 2B — DATASET PROFILE
    # =========================================================
    def dataset_profile(self):
        """
        Generates a 3x3 dataset characterization figure:
        group distribution, individual parameter histograms,
        class balance pie chart, DO boxplot by alert group,
        and monthly DO trend.
        Saved to outputs/plot0_dataset_profile.png.
        """
        print("\n[PROFILE] Generating dataset characterization figure...")

        if self.df_clean is None:
            raise RuntimeError("No clean data. Run clean() first.")

        try:
            fig, axes = plt.subplots(3, 3, figsize=(16, 12))
            fig.suptitle(
                'Dataset Characterization — IoT Aquaculture Water Quality\n'
                'Tilapia Ponds, Montería, Colombia | Jan–Jun 2024',
                fontsize=14, fontweight='bold'
            )

            alert_counts = self.df_clean['LowOxygenAlert'].value_counts()
            crit_n = alert_counts.get('Critical', 0)
            safe_n = alert_counts.get('Safe', 0)

            # Plot 1: Alert group bar
            axes[0, 0].bar(
                ['Critical\n(DO<5)', 'Safe\n(DO≥5)'],
                [crit_n, safe_n],
                color=['#E63946', '#457B9D'], edgecolor='white'
            )
            axes[0, 0].set_title('Alert Group Distribution',
                                 fontweight='bold')
            axes[0, 0].set_ylabel('Record Count')
            for i, v in enumerate([crit_n, safe_n]):
                axes[0, 0].text(i, v + 5, f'{v:,}',
                                ha='center', fontsize=9)

            # Plot 2: DO distribution
            axes[0, 1].hist(self.df_clean['DO'], bins=40,
                            color='#2A9D8F', alpha=0.8, edgecolor='white')
            axes[0, 1].set_title('Dissolved Oxygen (mg/L)',
                                 fontweight='bold')
            axes[0, 1].axvline(5, color='red', linestyle='--',
                               label='Critical threshold (5 mg/L)')
            axes[0, 1].legend(fontsize=8)

            # Plot 3: Turbidity distribution
            axes[0, 2].hist(self.df_clean['Turbidity'], bins=40,
                            color='#E9C46A', alpha=0.8, edgecolor='white')
            axes[0, 2].set_title('Turbidity (NTU)', fontweight='bold')

            # Plot 4: Temperature distribution
            axes[1, 0].hist(self.df_clean['Temperature'], bins=40,
                            color='#F4A261', alpha=0.8, edgecolor='white')
            axes[1, 0].set_title('Temperature (°C)', fontweight='bold')

            # Plot 5: pH distribution
            axes[1, 1].hist(self.df_clean['pH'], bins=40,
                            color='#457B9D', alpha=0.8, edgecolor='white')
            axes[1, 1].set_title('pH', fontweight='bold')

            # Plot 6: Fish Weight distribution (if available)
            if 'FishWeight' in self.df_clean.columns:
                axes[1, 2].hist(self.df_clean['FishWeight'], bins=40,
                                color='#6D6875', alpha=0.8,
                                edgecolor='white')
                axes[1, 2].set_title('Fish Weight (g)', fontweight='bold')
            else:
                axes[1, 2].axis('off')

            # Plot 7: Class balance pie
            axes[2, 0].pie(
                [crit_n, safe_n],
                labels=['Critical (DO<5)', 'Safe (DO≥5)'],
                colors=['#E63946', '#457B9D'],
                autopct='%1.1f%%', startangle=90
            )
            axes[2, 0].set_title('Class Balance (%)', fontweight='bold')

            # Plot 8: DO boxplot by group
            data = [
                self.df_critical['DO'].to_numpy(),
                self.df_safe['DO'].to_numpy()
            ]
            bp = axes[2, 1].boxplot(data,
                                    labels=['Critical', 'Safe'],
                                    patch_artist=True)
            bp['boxes'][0].set_facecolor('#E63946')
            bp['boxes'][1].set_facecolor('#457B9D')
            axes[2, 1].set_title('DO Spread by Alert Group',
                                 fontweight='bold')
            axes[2, 1].set_ylabel('DO (mg/L)')

            # Plot 9: Monthly mean DO trend
            if 'Month' in self.df_clean.columns:
                monthly_do = (self.df_clean.groupby('Month')['DO']
                              .mean().reset_index())
                axes[2, 2].plot(monthly_do['Month'], monthly_do['DO'],
                                color='#2A9D8F', linewidth=2,
                                marker='o')
                axes[2, 2].set_title('Monthly Mean DO Trend',
                                     fontweight='bold')
                axes[2, 2].set_xlabel('Month')
                axes[2, 2].set_ylabel('Mean DO (mg/L)')
                axes[2, 2].axhline(5, color='red', linestyle='--', alpha=0.5)
            else:
                axes[2, 2].axis('off')

            plt.tight_layout()
            plt.savefig('outputs/plot0_dataset_profile.png', dpi=150)
            plt.close()
            print("[PROFILE] Saved: plot0_dataset_profile.png")

        except Exception as e:
            print(f"[PROFILE] ERROR — {e}")
            raise

    # =========================================================
    # MODULE 3 — STATISTICAL ANALYTICS
    # =========================================================
    def analyze(self) -> dict:
        """
        Computes engineering-grade statistical analytics:
        - Descriptive statistics per alert group (NumPy)
        - Pearson correlation matrix (Critical group)
        - IQR-based outlier detection
        All results stored in self.stats dictionary.
        """
        print("\n[ANALYSIS] Starting statistical analytics...")

        if self.df_clean is None:
            raise RuntimeError("No clean data. Run clean() first.")

        try:
            key_cols = [
                'DO', 'Turbidity', 'Temperature',
                'pH', 'FishWeight', 'SurvivalRate'
            ]
            # Only use columns that actually exist
            key_cols = [c for c in key_cols
                        if c in self.df_clean.columns]

            # ── Descriptive Statistics ────────────────────────
            for group_name, group_df in [
                ('Critical', self.df_critical),
                ('Safe',     self.df_safe)
            ]:
                group_stats = {}
                for col in key_cols:
                    arr = group_df[col].dropna().to_numpy()
                    group_stats[col] = {
                        'mean': float(np.mean(arr)),
                        'median': float(np.median(arr)),
                        'std': float(np.std(arr)),
                        'var': float(np.var(arr)),
                        'min': float(np.min(arr)),
                        'max': float(np.max(arr)),
                        'skew': float(pd.Series(arr).skew()),
                        'n': int(len(arr))
                    }
                self.stats[group_name] = group_stats

            # Print DO stats for both groups
            print("\n[ANALYSIS] Dissolved Oxygen — Descriptive Stats:")
            for group in ['Critical', 'Safe']:
                t = self.stats[group].get('DO', {})
                print(f"\n  [{group}]")
                print(f"  N      : {t.get('n', 'N/A'):,}")
                print(f"  Mean   : {t.get('mean', 0):.4f} mg/L")
                print(f"  Median : {t.get('median', 0):.4f} mg/L")
                print(f"  Std    : {t.get('std', 0):.4f}")
                print(f"  Var    : {t.get('var', 0):.4f}")
                print(f"  Skew   : {t.get('skew', 0):.4f}")

            # ── Pearson Correlation (Critical group) ──────────
            corr_matrix = {}
            for col in key_cols:
                corr_matrix[col] = {}
                for col2 in key_cols:
                    try:
                        arr1 = self.df_critical[col].dropna().to_numpy()
                        arr2 = self.df_critical[col2].dropna().to_numpy()
                        min_len = min(len(arr1), len(arr2))
                        r = float(np.corrcoef(
                            arr1[:min_len], arr2[:min_len]
                        )[0, 1])
                        corr_matrix[col][col2] = round(r, 4)
                    except Exception:
                        corr_matrix[col][col2] = None

            self.stats['correlation'] = corr_matrix

            print("\n[ANALYSIS] Pearson Correlations with DO (Critical):")
            for col in key_cols:
                if col != 'DO':
                    r = corr_matrix.get('DO', {}).get(col, None)
                    if r is not None:
                        print(f"  r(DO, {col:<20}): {r:+.4f}")

            # ── Outlier Detection (IQR method) ────────────────
            outlier_counts = {}
            for col in key_cols:
                arr = self.df_critical[col].dropna().to_numpy()
                q1 = np.percentile(arr, 25)
                q3 = np.percentile(arr, 75)
                iqr = q3 - q1
                outliers = int(np.sum(
                    (arr < q1 - 1.5 * iqr) | (arr > q3 + 1.5 * iqr)
                ))
                outlier_counts[col] = outliers

            self.stats['outliers'] = outlier_counts
            print("\n[ANALYSIS] Outlier counts (IQR, Critical group):")
            for col, count in outlier_counts.items():
                pct = (count / len(self.df_critical) * 100
                       if len(self.df_critical) > 0 else 0)
                print(f"  {col:<22}: {count:,} ({pct:.2f}%)")

            print("\n[ANALYSIS] Complete.")

        except Exception as e:
            print(f"[ANALYSIS] ERROR — {e}")
            raise

        return self.stats

    # =========================================================
    # MODULE 4 — STATIC VISUALIZATIONS
    # =========================================================
    def visualize(self):
        """
        Generates 4 static publication-quality plots:
        1. Histogram — DO distribution by alert group
        2. Boxplot — 6-variable comparison Critical vs Safe
        3. Scatter — Turbidity vs DO colored by Temperature
        4. Heatmap — Pearson correlation matrix (Critical group)
        All saved to outputs/ directory as PNG.
        """
        print("\n[VISUALIZATION] Generating static plots...")

        if self.df_clean is None:
            raise RuntimeError("No clean data. Run clean() first.")

        try:
            # ── Plot 1: DO Histogram by Alert Group ───────────
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.hist(self.df_critical['DO'], bins=40, alpha=0.7,
                    color='#E63946', label='Critical (DO<5 mg/L)',
                    edgecolor='white')
            ax.hist(self.df_safe['DO'], bins=40, alpha=0.7,
                    color='#457B9D', label='Safe (DO≥5 mg/L)',
                    edgecolor='white')
            ax.axvline(5, color='black', linestyle='--', linewidth=1.2,
                       label='Alert threshold (5 mg/L)')
            ax.set_title(
                'Distribution of Dissolved Oxygen by Alert Status\n'
                'IoT Aquaculture — Tilapia Ponds, Jan–Jun 2024',
                fontsize=13, fontweight='bold'
            )
            ax.set_xlabel('Dissolved Oxygen (mg/L)')
            ax.set_ylabel('Frequency')
            ax.legend()
            plt.tight_layout()
            plt.savefig('outputs/plot1_DO_histogram.png', dpi=150)
            plt.close()
            print("[VISUALIZATION] Saved: plot1_DO_histogram.png")

            # ── Plot 2: 6-Variable Boxplot Comparison ─────────
            available_cols = [
                c for c in ['DO', 'Turbidity', 'Temperature',
                            'pH', 'FishWeight', 'SurvivalRate']
                if c in self.df_clean.columns
            ]
            n_cols = len(available_cols)
            ncols_grid = 3
            nrows_grid = (n_cols + 2) // 3
            fig, axes = plt.subplots(nrows_grid, ncols_grid,
                                     figsize=(14, 5 * nrows_grid))
            axes = axes.flatten()

            for i, col in enumerate(available_cols):
                data = [
                    self.df_critical[col].dropna().to_numpy(),
                    self.df_safe[col].dropna().to_numpy()
                ]
                bp = axes[i].boxplot(data,
                                     labels=['Critical', 'Safe'],
                                     patch_artist=True)
                bp['boxes'][0].set_facecolor('#E63946')
                bp['boxes'][1].set_facecolor('#457B9D')
                axes[i].set_title(col, fontsize=10, fontweight='bold')
                axes[i].set_ylabel('Value')

            for j in range(n_cols, len(axes)):
                axes[j].axis('off')

            fig.suptitle(
                'Variable Distribution: Critical vs Safe Alert Groups\n'
                'IoT Aquaculture — Tilapia Ponds, Jan–Jun 2024',
                fontsize=13, fontweight='bold'
            )
            plt.tight_layout()
            plt.savefig('outputs/plot2_boxplots_comparison.png', dpi=150)
            plt.close()
            print("[VISUALIZATION] Saved: plot2_boxplots_comparison.png")

            # ── Plot 3: Scatter — Turbidity vs DO ─────────────
            fig, ax = plt.subplots(figsize=(10, 6))
            sc = ax.scatter(
                self.df_critical['Turbidity'],
                self.df_critical['DO'],
                c=self.df_critical['Temperature'],
                cmap='plasma', alpha=0.5, s=20
            )
            plt.colorbar(sc, ax=ax, label='Temperature (°C)')
            ax.axhline(5, color='red', linestyle='--', linewidth=1,
                       label='Critical threshold (5 mg/L)')
            ax.set_title(
                'Turbidity vs Dissolved Oxygen\n'
                'Colored by Temperature — Critical Alert State'
                ' (Jan–Jun 2024)',
                fontsize=12, fontweight='bold'
            )
            ax.set_xlabel('Turbidity (NTU)')
            ax.set_ylabel('Dissolved Oxygen (mg/L)')
            ax.legend()
            plt.tight_layout()
            plt.savefig('outputs/plot3_scatter_turbidity_DO.png', dpi=150)
            plt.close()
            print("[VISUALIZATION] Saved: plot3_scatter_turbidity_DO.png")

            # ── Plot 4: Pearson Correlation Heatmap ───────────
            if 'correlation' in self.stats:
                corr_df = pd.DataFrame(self.stats['correlation'])
                fig, ax = plt.subplots(figsize=(9, 7))
                im = ax.imshow(corr_df.values,
                               cmap='coolwarm', vmin=-1, vmax=1)
                plt.colorbar(im, ax=ax, label='Pearson r')
                ax.set_xticks(range(len(corr_df.columns)))
                ax.set_yticks(range(len(corr_df.index)))
                ax.set_xticklabels(corr_df.columns, rotation=45,
                                   ha='right', fontsize=9)
                ax.set_yticklabels(corr_df.index, fontsize=9)
                for i in range(len(corr_df)):
                    for j in range(len(corr_df.columns)):
                        ax.text(j, i,
                                f"{corr_df.values[i, j]:.2f}",
                                ha='center', va='center',
                                fontsize=8, color='black')
                ax.set_title(
                    'Pearson Correlation Matrix — Critical Alert Group\n'
                    'IoT Aquaculture Ponds, Jan–Jun 2024',
                    fontsize=12, fontweight='bold'
                )
                plt.tight_layout()
                plt.savefig('outputs/plot4_correlation_heatmap.png', dpi=150)
                plt.close()
                print("[VISUALIZATION] Saved: plot4_correlation_heatmap.png")

        except Exception as e:
            print(f"[VISUALIZATION] ERROR — {e}")
            raise

        print("[VISUALIZATION] All static plots complete.")

    # =========================================================
    # MODULE 5 — ANIMATED VISUALIZATIONS
    # =========================================================
    def animate(self):
        """
        Generates 2 animated visualizations:
        1. Plotly — Monthly mean DO animated line chart
           showing DO trajectory across monitoring period
        2. Matplotlib — Rolling scatter of Turbidity vs DO
           over record index (windowed animation)
        All saved to outputs/ directory.
        """
        print("\n[ANIMATION] Generating animated visualizations...")

        if self.df_clean is None:
            raise RuntimeError("No clean data. Run clean() first.")

        try:
            # ── Animation 1: Plotly Monthly DO Line ───────────
            if 'Month' in self.df_clean.columns:
                df_monthly = (
                    self.df_clean.groupby(['Month', 'LowOxygenAlert'])
                    ['DO'].mean().reset_index()
                )
                df_monthly_crit = df_monthly[
                    df_monthly['LowOxygenAlert'] == 'Critical'
                ].sort_values('Month')

                frames = []
                for i in range(1, len(df_monthly_crit) + 1):
                    sub = df_monthly_crit.iloc[:i]
                    frames.append(go.Frame(
                        data=[go.Scatter(
                            x=sub['Month'],
                            y=sub['DO'],
                            mode='lines+markers',
                            line=dict(color='#E63946', width=2),
                            marker=dict(size=8)
                        )],
                        name=str(i)
                    ))

                fig = go.Figure(
                    data=[go.Scatter(
                        x=df_monthly_crit['Month'].iloc[:1],
                        y=df_monthly_crit['DO'].iloc[:1],
                        mode='lines+markers',
                        line=dict(color='#E63946', width=2)
                    )],
                    frames=frames,
                    layout=go.Layout(
                        title=(
                            'Monthly Mean DO — Critical Alert Group<br>'
                            'IoT Aquaculture, Jan–Jun 2024'
                        ),
                        xaxis=dict(title='Month'),
                        yaxis=dict(title='Mean DO (mg/L)',
                                   range=[
                                       df_monthly_crit['DO'].min() - 0.5,
                                       df_monthly_crit['DO'].max() + 0.5
                                   ]),
                        shapes=[dict(
                            type='line', x0=1, x1=6, y0=5, y1=5,
                            line=dict(color='red', dash='dash', width=1)
                        )],
                        updatemenus=[dict(
                            type='buttons', showactive=False,
                            buttons=[
                                dict(label='Play', method='animate',
                                     args=[None, dict(
                                         frame=dict(duration=600,
                                                    redraw=True),
                                         fromcurrent=True)]),
                                dict(label='Pause', method='animate',
                                     args=[[None], dict(
                                         frame=dict(duration=0,
                                                    redraw=False),
                                         mode='immediate')])
                            ]
                        )]
                    )
                )
                fig.write_html('outputs/anim1_monthly_DO.html')
                print("[ANIMATION] Saved: anim1_monthly_DO.html")
            else:
                print("[ANIMATION] No 'Month' column — skipping Animation 1.")

            # ── Animation 2: Matplotlib Rolling Scatter ───────
            # Use full clean dataset if critical group is small
            df_source = self.df_critical if len(
                self.df_critical) > 10 else self.df_clean
            df_anim = df_source[
                ['Turbidity', 'DO', 'Temperature']
            ].dropna().reset_index(drop=True)

            if len(df_anim) == 0:
                print("[ANIMATION] No data for rolling scatter — skipping.")
                return

            # Sample to keep animation manageable
            if len(df_anim) > 500:
                df_anim = df_anim.sample(
                    500, random_state=42).reset_index(drop=True)

            # Sample to keep animation manageable
            if len(df_anim) > 500:
                df_anim = df_anim.sample(500, random_state=42
                                         ).reset_index(drop=True)

            fig2, ax2 = plt.subplots(figsize=(10, 6))
            WINDOW = 50  # rolling window of 50 records

            def update(frame):
                ax2.clear()
                start = max(0, frame - WINDOW)
                sub = df_anim.iloc[start:frame + 1]
                sc = ax2.scatter(
                    sub['Turbidity'], sub['DO'],
                    c=sub['Temperature'], cmap='plasma',
                    alpha=0.7, s=40,
                    vmin=df_anim['Temperature'].min(),
                    vmax=df_anim['Temperature'].max()
                )
                ax2.axhline(5, color='red', linestyle='--',
                            alpha=0.6, label='Critical (5 mg/L)')
                ax2.set_xlim(0, df_anim['Turbidity'].max() + 5)
                ax2.set_ylim(df_anim['DO'].min() - 0.5,
                             df_anim['DO'].max() + 0.5)
                ax2.set_xlabel('Turbidity (NTU)')
                ax2.set_ylabel('Dissolved Oxygen (mg/L)')
                ax2.set_title(
                    f'Rolling Window — Turbidity vs DO\n'
                    f'Record {frame + 1} of {len(df_anim)} '
                    f'(Critical Group)',
                    fontsize=11
                )
                ax2.legend(fontsize=8)

            ani = animation.FuncAnimation(
                fig2, update,
                frames=len(df_anim),
                interval=80, repeat=False
            )
            ani.save('outputs/anim2_rolling_turbidity_DO.gif',
                     writer='pillow', fps=12)
            plt.close()
            print("[ANIMATION] Saved: anim2_rolling_turbidity_DO.gif")

        except Exception as e:
            print(f"[ANIMATION] ERROR — {e}")
            raise

        print("[ANIMATION] All animations complete.")


# =============================================================
# PIPELINE EXECUTION
# =============================================================
if __name__ == '__main__':

    FILEPATH = ('C:\Users\marti\OneDrive\Desktop\2nd SEM\Comprog\AQU-03\iot-monitoring-of-water-quality\Data_Model_IoTMLCQ_2024.xlsx')

    pipeline = AquaculturePipeline(FILEPATH)

    pipeline.ingest()
    pipeline.clean()
    pipeline.dataset_profile()
    pipeline.analyze()
    pipeline.visualize()
    pipeline.animate()

    print("\n[PIPELINE] All modules complete.")
    print("[PIPELINE] Outputs saved to outputs/ directory.")
    print("[PIPELINE] Data saved to data/ directory.")
