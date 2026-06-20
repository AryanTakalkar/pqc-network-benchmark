#!/usr/bin/env python3
"""
Post-Quantum Cryptography Network Performance Analyzer
Research-Grade Analysis and Publication-Ready Results Generator

This script analyzes PQC algorithm performance under various network conditions
and generates comprehensive reports suitable for academic publication.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import json
from datetime import datetime
from scipy import stats
from scipy.stats import kruskal, mannwhitneyu, pearsonr
import warnings
warnings.filterwarnings('ignore')

# Set publication-ready plot style
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

class PQCNetworkAnalyzer:
    def __init__(self, data_file=None):
        """Initialize analyzer with data file"""
        self.data_file = data_file or self._find_latest_data_file()
        self.df = None
        self.results_dir = Path("analysis_results")
        self.results_dir.mkdir(exist_ok=True)
        
        # Algorithm categories for analysis
        self.pqc_kems = ["Kyber512", "Kyber768", "Kyber1024"]
        self.pqc_sigs = ["Dilithium2", "Dilithium3", "Dilithium5"]
        self.classical_sigs = ["RSA2048", "ECDSA256"]
        
        # Network condition mappings
        self.network_labels = {
            (0, 0.0, 0.0): "Ideal",
            (5, 0.0, 0.5): "LAN",
            (25, 0.1, 2.0): "Metro",
            (75, 0.3, 8.0): "Regional",
            (150, 0.8, 15.0): "Continental",
            (300, 1.5, 30.0): "Intercontinental",
            (600, 3.0, 60.0): "Satellite",
            (200, 8.0, 50.0): "Poor Mobile"
        }
        
    def _find_latest_data_file(self):
        """Find the most recent data file"""
        data_files = list(Path("data").glob("pqc_network_performance_results.csv"))
        if not data_files:
            raise FileNotFoundError("No data files found in data/ directory")
        return max(data_files, key=lambda x: x.stat().st_mtime)
    
    def load_data(self):
        """Load and preprocess the benchmark data"""
        print(f"Loading data from: {self.data_file}")
        self.df = pd.read_csv(self.data_file)
        
        # Add network condition labels
        self.df['network_condition'] = self.df.apply(
            lambda row: self.network_labels.get(
                (row['latency_ms'], row['loss_percent'], row['jitter_ms']), 
                "Unknown"
            ), axis=1
        )
        
        # Add algorithm categories
        self.df['algorithm_category'] = self.df['algorithm'].apply(self._categorize_algorithm)
        
        # Calculate derived metrics
        self.df['latency_overhead'] = self.df['total_time_ms'] - self.df['crypto_time_ms']
        self.df['efficiency_ratio'] = self.df['crypto_time_ms'] / self.df['total_time_ms']
        
        # Filter successful operations for most analyses
        self.df_success = self.df[self.df['success'] == True].copy()
        
        print(f"✓ Loaded {len(self.df)} total measurements")
        print(f"✓ {len(self.df_success)} successful operations")
        print(f"✓ Success rate: {len(self.df_success)/len(self.df)*100:.1f}%")
        
    def _categorize_algorithm(self, alg_name):
        """Categorize algorithms for analysis"""
        if alg_name in self.pqc_kems:
            return "PQC-KEM"
        elif alg_name in self.pqc_sigs:
            return "PQC-Signature"
        elif alg_name in self.classical_sigs:
            return "Classical-Signature"
        else:
            return "Unknown"
    
    def generate_summary_statistics(self):
        """Generate comprehensive summary statistics"""
        print("\n=== Generating Summary Statistics ===")
        
        # Overall performance summary
        summary = {}
        
        for alg in self.df['algorithm'].unique():
            alg_data = self.df_success[self.df_success['algorithm'] == alg]
            if len(alg_data) > 0:
                summary[alg] = {
                    'mean_crypto_time_ms': alg_data['crypto_time_ms'].mean(),
                    'std_crypto_time_ms': alg_data['crypto_time_ms'].std(),
                    'median_crypto_time_ms': alg_data['crypto_time_ms'].median(),
                    'mean_throughput_ops_sec': alg_data['throughput_ops_per_sec'].mean(),
                    'std_throughput_ops_sec': alg_data['throughput_ops_per_sec'].std(),
                    'mean_packet_size_bytes': alg_data['packet_size_bytes'].mean(),
                    'success_rate': len(alg_data) / len(self.df[self.df['algorithm'] == alg]) * 100,
                    'total_measurements': len(self.df[self.df['algorithm'] == alg]),
                    'successful_measurements': len(alg_data)
                }
        
        # Network condition analysis
        network_summary = {}
        for condition in self.df['network_condition'].unique():
            cond_data = self.df_success[self.df_success['network_condition'] == condition]
            if len(cond_data) > 0:
                network_summary[condition] = {
                    'mean_total_time_ms': cond_data['total_time_ms'].mean(),
                    'mean_latency_overhead_ms': cond_data['latency_overhead'].mean(),
                    'mean_efficiency_ratio': cond_data['efficiency_ratio'].mean(),
                    'success_rate': len(cond_data) / len(self.df[self.df['network_condition'] == condition]) * 100
                }
        
        # Save summaries
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(self.results_dir / f"algorithm_summary_{timestamp}.json", 'w') as f:
            json.dump(summary, f, indent=2)
        
        with open(self.results_dir / f"network_summary_{timestamp}.json", 'w') as f:
            json.dump(network_summary, f, indent=2)
        
        return summary, network_summary
    
    def statistical_analysis(self):
        """Perform statistical tests and analysis"""
        print("\n=== Performing Statistical Analysis ===")
        
        stats_results = {}
        
        # 1. Kruskal-Wallis test for algorithm performance differences
        algorithm_groups = [
            self.df_success[self.df_success['algorithm'] == alg]['crypto_time_ms'].values
            for alg in self.df_success['algorithm'].unique()
        ]
        
        if len(algorithm_groups) > 1:
            kw_stat, kw_p = kruskal(*algorithm_groups)
            stats_results['kruskal_wallis_algorithms'] = {
                'statistic': float(kw_stat),
                'p_value': float(kw_p),
                'significant': kw_p < 0.05
            }
        
        # 2. Network condition impact analysis
        network_groups = [
            self.df_success[self.df_success['network_condition'] == cond]['total_time_ms'].values
            for cond in self.df_success['network_condition'].unique()
        ]
        
        if len(network_groups) > 1:
            kw_net_stat, kw_net_p = kruskal(*network_groups)
            stats_results['kruskal_wallis_network'] = {
                'statistic': float(kw_net_stat),
                'p_value': float(kw_net_p),
                'significant': kw_net_p < 0.05
            }
        
        # 3. Pairwise comparisons (PQC vs Classical)
        pqc_data = self.df_success[self.df_success['algorithm_category'].str.startswith('PQC')]
        classical_data = self.df_success[self.df_success['algorithm_category'] == 'Classical-Signature']
        
        if len(pqc_data) > 0 and len(classical_data) > 0:
            mw_stat, mw_p = mannwhitneyu(
                pqc_data['crypto_time_ms'].values,
                classical_data['crypto_time_ms'].values,
                alternative='two-sided'
            )
            stats_results['mannwhitney_pqc_vs_classical'] = {
                'statistic': float(mw_stat),
                'p_value': float(mw_p),
                'significant': mw_p < 0.05
            }
        
        # 4. Correlation analysis
        numeric_columns = ['latency_ms', 'loss_percent', 'jitter_ms', 'crypto_time_ms', 'total_time_ms']
        correlation_matrix = self.df_success[numeric_columns].corr()
        
        stats_results['correlation_analysis'] = {
            'latency_crypto_time': {
                'correlation': float(correlation_matrix.loc['latency_ms', 'crypto_time_ms']),
                'p_value': float(pearsonr(self.df_success['latency_ms'], self.df_success['crypto_time_ms'])[1])
            },
            'packet_loss_total_time': {
                'correlation': float(correlation_matrix.loc['loss_percent', 'total_time_ms']),
                'p_value': float(pearsonr(self.df_success['loss_percent'], self.df_success['total_time_ms'])[1])
            }
        }
        
        # Save statistical results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(self.results_dir / f"statistical_analysis_{timestamp}.json", 'w') as f:
            json.dump(stats_results, f, indent=2)
        
        return stats_results
    
    def create_publication_plots(self):
        """Generate publication-ready plots"""
        print("\n=== Creating Publication-Ready Plots ===")
        
        # Set up the plotting style
        plt.rcParams.update({
            'font.size': 12,
            'axes.titlesize': 14,
            'axes.labelsize': 13,
            'xtick.labelsize': 11,
            'ytick.labelsize': 11,
            'legend.fontsize': 11,
            'figure.titlesize': 16,
            'figure.dpi': 300
        })
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. Algorithm Performance Comparison
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Post-Quantum Cryptography Network Performance Analysis', fontsize=16, fontweight='bold')
        
        # Crypto operation time comparison
        sns.boxplot(data=self.df_success, x='algorithm', y='crypto_time_ms', ax=ax1)
        ax1.set_title('Cryptographic Operation Time by Algorithm')
        ax1.set_xlabel('Algorithm')
        ax1.set_ylabel('Crypto Time (ms)')
        ax1.tick_params(axis='x', rotation=45)
        
        # Throughput comparison
        sns.barplot(data=self.df_success.groupby('algorithm')['throughput_ops_per_sec'].mean().reset_index(), 
                   x='algorithm', y='throughput_ops_per_sec', ax=ax2)
        ax2.set_title('Average Throughput by Algorithm')
        ax2.set_xlabel('Algorithm')
        ax2.set_ylabel('Throughput (ops/sec)')
        ax2.tick_params(axis='x', rotation=45)
        
        # Network condition impact
        sns.boxplot(data=self.df_success, x='network_condition', y='total_time_ms', ax=ax3)
        ax3.set_title('Total Operation Time by Network Condition')
        ax3.set_xlabel('Network Condition')
        ax3.set_ylabel('Total Time (ms)')
        ax3.tick_params(axis='x', rotation=45)
        
        # Packet size vs performance
        sns.scatterplot(data=self.df_success, x='packet_size_bytes', y='crypto_time_ms', 
                       hue='algorithm_category', ax=ax4)
        ax4.set_title('Packet Size vs Cryptographic Time')
        ax4.set_xlabel('Packet Size (bytes)')
        ax4.set_ylabel('Crypto Time (ms)')
        
        plt.tight_layout()
        plt.savefig(self.results_dir / f"pqc_performance_overview_{timestamp}.png", 
                   dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. Network Condition Heatmap
        fig, ax = plt.subplots(figsize=(14, 10))
        
        # Create pivot table for heatmap
        heatmap_data = self.df_success.groupby(['algorithm', 'network_condition'])['crypto_time_ms'].mean().unstack()
        
        sns.heatmap(heatmap_data, annot=True, fmt='.2f', cmap='YlOrRd', ax=ax)
        ax.set_title('Mean Cryptographic Time by Algorithm and Network Condition', fontsize=14, fontweight='bold')
        ax.set_xlabel('Network Condition')
        ax.set_ylabel('Algorithm')
        
        plt.tight_layout()
        plt.savefig(self.results_dir / f"network_condition_heatmap_{timestamp}.png", 
                   dpi=300, bbox_inches='tight')
        plt.close()
        
        # 3. Success Rate Analysis
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # Success rate by algorithm
        success_by_alg = self.df.groupby('algorithm').agg({
            'success': ['count', 'sum']
        }).round(3)
        success_by_alg.columns = ['total', 'successful']
        success_by_alg['success_rate'] = success_by_alg['successful'] / success_by_alg['total'] * 100
        
        success_by_alg['success_rate'].plot(kind='bar', ax=ax1)
        ax1.set_title('Success Rate by Algorithm')
        ax1.set_xlabel('Algorithm')
        ax1.set_ylabel('Success Rate (%)')
        ax1.tick_params(axis='x', rotation=45)
        ax1.grid(True, alpha=0.3)
        
        # Success rate by network condition
        success_by_net = self.df.groupby('network_condition').agg({
            'success': ['count', 'sum']
        }).round(3)
        success_by_net.columns = ['total', 'successful']
        success_by_net['success_rate'] = success_by_net['successful'] / success_by_net['total'] * 100
        
        success_by_net['success_rate'].plot(kind='bar', ax=ax2)
        ax2.set_title('Success Rate by Network Condition')
        ax2.set_xlabel('Network Condition')
        ax2.set_ylabel('Success Rate (%)')
        ax2.tick_params(axis='x', rotation=45)
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.results_dir / f"success_rate_analysis_{timestamp}.png", 
                   dpi=300, bbox_inches='tight')
        plt.close()
        
        # 4. Efficiency Analysis
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Network efficiency by algorithm and condition
        efficiency_data = self.df_success.groupby(['algorithm', 'network_condition'])['efficiency_ratio'].mean().unstack()
        
        sns.heatmap(efficiency_data, annot=True, fmt='.3f', cmap='RdYlGn', ax=ax)
        ax.set_title('Network Efficiency Ratio by Algorithm and Network Condition', fontsize=14, fontweight='bold')
        ax.set_xlabel('Network Condition')
        ax.set_ylabel('Algorithm')
        
        plt.tight_layout()
        plt.savefig(self.results_dir / f"network_efficiency_analysis_{timestamp}.png", 
                   dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✓ Publication plots saved to {self.results_dir}")
        
    def generate_latex_tables(self):
        """Generate LaTeX tables for publication"""
        print("\n=== Generating LaTeX Tables ===")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Algorithm performance summary table
        alg_summary = self.df_success.groupby('algorithm').agg({
            'crypto_time_ms': ['mean', 'std', 'median'],
            'throughput_ops_per_sec': ['mean', 'std'],
            'packet_size_bytes': 'first'
        }).round(3)
        
        alg_summary.columns = ['Crypto_Time_Mean', 'Crypto_Time_Std', 'Crypto_Time_Median',
                              'Throughput_Mean', 'Throughput_Std', 'Packet_Size']
        
        latex_table1 = alg_summary.to_latex(
            caption="Performance Summary by Algorithm",
            label="tab:algorithm_performance",
            column_format="l|rrr|rr|r",
            escape=False
        )
        
        # Network condition impact table
        net_summary = self.df_success.groupby('network_condition').agg({
            'total_time_ms': ['mean', 'std'],
            'latency_overhead': ['mean', 'std'],
            'efficiency_ratio': ['mean', 'std']
        }).round(3)
        
        net_summary.columns = ['Total_Time_Mean', 'Total_Time_Std', 'Latency_Overhead_Mean',
                              'Latency_Overhead_Std', 'Efficiency_Mean', 'Efficiency_Std']
        
        latex_table2 = net_summary.to_latex(
            caption="Network Condition Impact Analysis",
            label="tab:network_impact",
            column_format="l|rr|rr|rr",
            escape=False
        )
        
        # Save LaTeX tables
        with open(self.results_dir / f"latex_tables_{timestamp}.tex", 'w') as f:
            f.write("% Algorithm Performance Table\n")
            f.write(latex_table1)
            f.write("\n\n% Network Condition Impact Table\n")
            f.write(latex_table2)
        
        print(f"✓ LaTeX tables saved to {self.results_dir}")
        
    def generate_research_report(self):
        """Generate comprehensive research report"""
        print("\n=== Generating Research Report ===")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Get summary statistics
        alg_summary, net_summary = self.generate_summary_statistics()
        stats_results = self.statistical_analysis()
        
        report_content = f"""
# Post-Quantum Cryptography Network Performance Analysis Report
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Executive Summary

This report presents a comprehensive analysis of Post-Quantum Cryptography (PQC) algorithm performance under various network conditions. The analysis covers {len(self.df)} total measurements across {len(self.df['algorithm'].unique())} algorithms and {len(self.df['network_condition'].unique())} network conditions.

### Key Findings:

1. **Overall Success Rate**: {len(self.df_success)/len(self.df)*100:.1f}%
2. **Best Performing Algorithm**: {self.df_success.groupby('algorithm')['throughput_ops_per_sec'].mean().idxmax()}
3. **Most Reliable Network Condition**: {self.df.groupby('network_condition')['success'].mean().idxmax()}

## Algorithm Performance Analysis

### Cryptographic Operation Times (ms)
"""
        
        for alg, data in alg_summary.items():
            report_content += f"\n**{alg}**:\n"
            report_content += f"- Mean: {data['mean_crypto_time_ms']:.3f} ms\n"
            report_content += f"- Std Dev: {data['std_crypto_time_ms']:.3f} ms\n"
            report_content += f"- Throughput: {data['mean_throughput_ops_sec']:.1f} ops/sec\n"
            report_content += f"- Packet Size: {data['mean_packet_size_bytes']:.0f} bytes\n"
            report_content += f"- Success Rate: {data['success_rate']:.1f}%\n"
        
        report_content += f"""
## Network Condition Impact Analysis

### Performance by Network Condition
"""
        
        for condition, data in net_summary.items():
            report_content += f"\n**{condition}**:\n"
            report_content += f"- Mean Total Time: {data['mean_total_time_ms']:.3f} ms\n"
            report_content += f"- Latency Overhead: {data['mean_latency_overhead_ms']:.3f} ms\n"
            report_content += f"- Efficiency Ratio: {data['mean_efficiency_ratio']:.3f}\n"
            report_content += f"- Success Rate: {data['success_rate']:.1f}%\n"
        
        report_content += f"""
## Statistical Analysis Results

### Algorithm Performance Differences
- Kruskal-Wallis Test: H = {stats_results.get('kruskal_wallis_algorithms', {}).get('statistic', 'N/A'):.3f}
- P-value: {stats_results.get('kruskal_wallis_algorithms', {}).get('p_value', 'N/A'):.6f}
- Significant: {stats_results.get('kruskal_wallis_algorithms', {}).get('significant', 'N/A')}

### Network Condition Impact
- Kruskal-Wallis Test: H = {stats_results.get('kruskal_wallis_network', {}).get('statistic', 'N/A'):.3f}
- P-value: {stats_results.get('kruskal_wallis_network', {}).get('p_value', 'N/A'):.6f}
- Significant: {stats_results.get('kruskal_wallis_network', {}).get('significant', 'N/A')}

### PQC vs Classical Comparison
- Mann-Whitney U Test: U = {stats_results.get('mannwhitney_pqc_vs_classical', {}).get('statistic', 'N/A'):.3f}
- P-value: {stats_results.get('mannwhitney_pqc_vs_classical', {}).get('p_value', 'N/A'):.6f}
- Significant: {stats_results.get('mannwhitney_pqc_vs_classical', {}).get('significant', 'N/A')}

## Recommendations

1. **Algorithm Selection**: Based on throughput analysis, {self.df_success.groupby('algorithm')['throughput_ops_per_sec'].mean().idxmax()} shows the best performance under network conditions.

2. **Network Optimization**: Focus on optimizing for {self.df.groupby('network_condition')['success'].mean().idxmin()} conditions which show the lowest success rates.

3. **Implementation Considerations**: 
   - Packet size optimization is crucial for network performance
   - Consider adaptive algorithms based on network conditions
   - Implement robust error handling for poor network conditions

## Methodology

- **Total Measurements**: {len(self.df)}
- **Successful Operations**: {len(self.df_success)}
- **Algorithms Tested**: {', '.join(self.df['algorithm'].unique())}
- **Network Conditions**: {', '.join(self.df['network_condition'].unique())}
- **Statistical Tests**: Kruskal-Wallis, Mann-Whitney U, Pearson correlation

## Data Files Generated

- Algorithm summary statistics
- Network condition analysis
- Statistical test results
- Publication-ready plots
- LaTeX tables for academic papers

---
Report generated by PQC Network Performance Analyzer
"""
        
        # Save report
        with open(self.results_dir / f"research_report_{timestamp}.md", 'w') as f:
            f.write(report_content)
        
        print(f"✓ Research report saved to {self.results_dir}")
        
    def run_complete_analysis(self):
        """Run the complete analysis pipeline"""
        print("=== PQC Network Performance Analysis ===")
        print(f"Analyzing data from: {self.data_file}")
        
        # Load and preprocess data
        self.load_data()
        
        # Generate all analyses
        self.generate_summary_statistics()
        self.statistical_analysis()
        self.create_publication_plots()
        self.generate_latex_tables()
        self.generate_research_report()
        
        print(f"\n🎉 Complete analysis finished!")
        print(f"📁 Results saved to: {self.results_dir}")
        print("📊 Publication-ready materials generated:")
        print("   - Statistical analysis results")
        print("   - High-resolution plots")
        print("   - LaTeX tables")
        print("   - Comprehensive research report")

def main():
    """Main function"""
    print("PQC Network Performance Analyzer")
    print("Research-Grade Analysis Tool")
    
    # Check for data files
    data_path = Path("data")
    if not data_path.exists():
        print("❌ No data directory found. Please run the benchmark first.")
        return
    
    data_files = list(data_path.glob("pqc_network_performance_results.csv"))
    if not data_files:
        print("❌ No benchmark data found. Please run pqc_benchmark.py first.")
        return
    
    # Select data file
    if len(data_files) == 1:
        data_file = data_files[0]
        print(f"📊 Using data file: {data_file}")
    else:
        print("📊 Multiple data files found:")
        for i, file in enumerate(data_files):
            print(f"  {i+1}. {file.name} ({file.stat().st_mtime})")
        
        try:
            choice = int(input("Select file (1-{}): ".format(len(data_files)))) - 1
            data_file = data_files[choice]
        except (ValueError, IndexError):
            print("Using most recent file...")
            data_file = max(data_files, key=lambda x: x.stat().st_mtime)
    
    # Run analysis
    try:
        analyzer = PQCNetworkAnalyzer(data_file)
        analyzer.run_complete_analysis()
        
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()