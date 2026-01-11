"""
结果比较分析器
比较Python内点法和MATLAB quadprog的结果
"""

import pandas as pd
import numpy as np
import os
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional


class ComparisonAnalyzer:
    """
    比较分析器 - 比较Python和MATLAB的求解结果
    """
    
    def __init__(self, python_results_dir, matlab_results_dir, 
                 output_dir='../results/comparison'):
        """
        初始化分析器
        
        参数:
        python_results_dir: Python结果目录
        matlab_results_dir: MATLAB结果目录
        output_dir: 输出目录
        """
        self.python_results_dir = python_results_dir
        self.matlab_results_dir = matlab_results_dir
        self.output_dir = output_dir
        
        os.makedirs(output_dir, exist_ok=True)
        
    def load_results(self):
        """
        加载Python和MATLAB结果
        
        返回:
        python_results, matlab_results: 加载的结果数据
        """
        # 加载Python结果
        python_summary_files = []
        python_detailed_files = []
        
        for root, dirs, files in os.walk(self.python_results_dir):
            for file in files:
                if file.endswith('.xlsx'):
                    file_path = os.path.join(root, file)
                    if 'summary' in file.lower() or 'batch' in file.lower():
                        python_summary_files.append(file_path)
                    else:
                        python_detailed_files.append(file_path)
        
        # 加载MATLAB结果
        matlab_summary_files = []
        matlab_detailed_files = []
        
        for root, dirs, files in os.walk(self.matlab_results_dir):
            for file in files:
                if file.endswith('.xlsx') or file.endswith('.xls'):
                    file_path = os.path.join(root, file)
                    if 'quadprog' in file.lower() or 'summary' in file.lower():
                        matlab_summary_files.append(file_path)
                    else:
                        matlab_detailed_files.append(file_path)
        
        # 读取数据
        python_results = self._load_excel_files(python_summary_files)
        matlab_results = self._load_excel_files(matlab_summary_files)
        
        return python_results, matlab_results
    
    def _load_excel_files(self, file_list):
        """
        加载Excel文件列表
        """
        all_results = []
        
        for file_path in file_list:
            try:
                # 尝试读取所有工作表
                excel_file = pd.ExcelFile(file_path)
                
                for sheet_name in excel_file.sheet_names:
                    try:
                        df = pd.read_excel(file_path, sheet_name=sheet_name)
                        if not df.empty:
                            # 添加文件信息
                            df['Source_File'] = os.path.basename(file_path)
                            df['Sheet_Name'] = sheet_name
                            all_results.append(df)
                    except Exception as e:
                        print(f"警告: 无法读取工作表 {sheet_name} 从 {file_path}: {e}")
                        
            except Exception as e:
                print(f"警告: 无法读取文件 {file_path}: {e}")
        
        return all_results
    
    def compare_results(self, python_results, matlab_results):
        """
        比较Python和MATLAB结果
        
        返回:
        comparison_data: 比较数据
        """
        comparison_data = []
        
        # 提取Python汇总数据
        python_summary = self._extract_summary_data(python_results, 'python')
        
        # 提取MATLAB汇总数据
        matlab_summary = self._extract_summary_data(matlab_results, 'matlab')
        
        # 匹配问题
        for python_problem in python_summary:
            python_problem_id = python_problem.get('Problem_ID', '')
            
            # 查找对应的MATLAB问题
            matlab_problem = None
            for mp in matlab_summary:
                if self._match_problems(python_problem, mp):
                    matlab_problem = mp
                    break
            
            if matlab_problem:
                # 计算比较指标
                comparison = self._compute_comparison_metrics(
                    python_problem, matlab_problem
                )
                comparison_data.append(comparison)
            else:
                print(f"警告: 未找到MATLAB对应问题: {python_problem_id}")
        
        return comparison_data
    
    def _extract_summary_data(self, results_list, solver_type):
        """
        从结果列表中提取汇总数据
        """
        summary_data = []
        
        for df in results_list:
            # 根据求解器类型和列名提取数据
            if solver_type == 'python':
                # Python结果列名
                possible_id_cols = ['Problem_ID', 'ID', 'Problem']
                possible_obj_cols = ['Objective_Value', 'Objective', 'obj_value']
                possible_time_cols = ['Solve_Time_sec', 'Time', 'solve_time']
                possible_iter_cols = ['Iterations', 'iterations', 'iters']
                possible_converged_cols = ['Converged', 'converged', 'status']
                possible_n_cols = ['Dimension_n', 'n', 'dimension']
                possible_m_ineq_cols = ['Inequality_Constraints', 'm_ineq', 'ineq_constraints']
                possible_m_eq_cols = ['Equality_Constraints', 'm_eq', 'eq_constraints']
            else:  # MATLAB
                # MATLAB结果列名
                possible_id_cols = ['Problem', 'Problem_File', 'ID']
                possible_obj_cols = ['Objective', 'fval', 'objective']
                possible_time_cols = ['Time_sec', 'Time', 'solve_time']
                possible_iter_cols = ['Iterations', 'iterations', 'iters']
                possible_converged_cols = ['Converged', 'ExitFlag', 'status']
                possible_n_cols = ['n', 'Dimension', 'dimension']
                possible_m_ineq_cols = ['m_ineq', 'Inequality_Constraints', 'ineq_constraints']
                possible_m_eq_cols = ['m_eq', 'Equality_Constraints', 'eq_constraints']
            
            # 查找列
            problem_id_col = self._find_column(df, possible_id_cols)
            obj_col = self._find_column(df, possible_obj_cols)
            time_col = self._find_column(df, possible_time_cols)
            iter_col = self._find_column(df, possible_iter_cols)
            converged_col = self._find_column(df, possible_converged_cols)
            n_col = self._find_column(df, possible_n_cols)
            m_ineq_col = self._find_column(df, possible_m_ineq_cols)
            m_eq_col = self._find_column(df, possible_m_eq_cols)
            
            if problem_id_col and obj_col:
                # 提取每一行数据
                for idx, row in df.iterrows():
                    problem_data = {
                        'Problem_ID': str(row[problem_id_col]),
                        'Objective': float(row[obj_col]) if pd.notna(row[obj_col]) else np.nan,
                        'Solver_Type': solver_type,
                        'Source_File': row.get('Source_File', ''),
                        'Sheet_Name': row.get('Sheet_Name', '')
                    }
                    
                    if time_col and pd.notna(row.get(time_col, np.nan)):
                        problem_data['Time'] = float(row[time_col])
                    
                    if iter_col and pd.notna(row.get(iter_col, np.nan)):
                        problem_data['Iterations'] = int(row[iter_col])
                    
                    if converged_col:
                        converged_val = row.get(converged_col)
                        if pd.notna(converged_val):
                            if isinstance(converged_val, bool):
                                problem_data['Converged'] = converged_val
                            elif isinstance(converged_val, (int, float)):
                                problem_data['Converged'] = converged_val == 1 or converged_val > 0
                            elif isinstance(converged_val, str):
                                problem_data['Converged'] = 'converged' in converged_val.lower() or 'success' in converged_val.lower()
                    
                    if n_col and pd.notna(row.get(n_col, np.nan)):
                        problem_data['n'] = int(row[n_col])
                    
                    if m_ineq_col and pd.notna(row.get(m_ineq_col, np.nan)):
                        problem_data['m_ineq'] = int(row[m_ineq_col])
                    
                    if m_eq_col and pd.notna(row.get(m_eq_col, np.nan)):
                        problem_data['m_eq'] = int(row[m_eq_col])
                    
                    summary_data.append(problem_data)
        
        return summary_data
    
    def _find_column(self, df, possible_names):
        """
        在DataFrame中查找列
        """
        for name in possible_names:
            if name in df.columns:
                return name
        
        # 尝试大小写不敏感匹配
        df_cols_lower = [col.lower() for col in df.columns]
        for name in possible_names:
            if name.lower() in df_cols_lower:
                return df.columns[df_cols_lower.index(name.lower())]
        
        return None
    
    def _match_problems(self, python_problem, matlab_problem):
        """
        匹配Python和MATLAB问题
        """
        # 尝试从问题ID中提取匹配信息
        python_id = str(python_problem.get('Problem_ID', ''))
        matlab_id = str(matlab_problem.get('Problem_ID', ''))
        
        # 提取数字ID或文件名
        import re
        
        # 查找数字ID
        python_numbers = re.findall(r'\d+', python_id)
        matlab_numbers = re.findall(r'\d+', matlab_id)
        
        if python_numbers and matlab_numbers:
            # 如果有数字，尝试匹配
            for p_num in python_numbers:
                for m_num in matlab_numbers:
                    if p_num == m_num:
                        return True
        
        # 尝试文件名匹配
        python_lower = python_id.lower()
        matlab_lower = matlab_id.lower()
        
        common_terms = ['qp', 'problem', 'test', 'n', 'm', 'eq']
        
        python_terms = [term for term in common_terms if term in python_lower]
        matlab_terms = [term for term in common_terms if term in matlab_lower]
        
        if python_terms and matlab_terms and set(python_terms) == set(matlab_terms):
            return True
        
        # 如果维度匹配，也认为是同一个问题
        if ('n' in python_problem and 'n' in matlab_problem and
            python_problem['n'] == matlab_problem['n']):
            return True
        
        return False
    
    def _compute_comparison_metrics(self, python_problem, matlab_problem):
        """
        计算比较指标
        """
        comparison = {
            'Problem_ID': python_problem.get('Problem_ID', 'Unknown'),
            'n': python_problem.get('n', 0),
            'm_ineq': python_problem.get('m_ineq', 0),
            'm_eq': python_problem.get('m_eq', 0),
            
            # Python结果
            'Objective_Python': python_problem.get('Objective', np.nan),
            'Time_Python': python_problem.get('Time', np.nan),
            'Iterations_Python': python_problem.get('Iterations', 0),
            'Converged_Python': python_problem.get('Converged', False),
            
            # MATLAB结果
            'Objective_Matlab': matlab_problem.get('Objective', np.nan),
            'Time_Matlab': matlab_problem.get('Time', np.nan),
            'Iterations_Matlab': matlab_problem.get('Iterations', 0),
            'Converged_Matlab': matlab_problem.get('Converged', False),
            
            # 差异计算
            'Objective_AbsDiff': np.nan,
            'Objective_RelDiff': np.nan,
            'Time_Ratio': np.nan,
            'Time_Diff': np.nan,
            'Iterations_Ratio': np.nan,
            'Iterations_Diff': np.nan,
            'Both_Converged': False
        }
        
        # 计算目标函数差异
        obj_python = comparison['Objective_Python']
        obj_matlab = comparison['Objective_Matlab']
        
        if not np.isnan(obj_python) and not np.isnan(obj_matlab):
            comparison['Objective_AbsDiff'] = abs(obj_python - obj_matlab)
            max_obj = max(abs(obj_python), abs(obj_matlab))
            if max_obj > 1e-12:
                comparison['Objective_RelDiff'] = comparison['Objective_AbsDiff'] / max_obj
        
        # 计算时间差异
        time_python = comparison['Time_Python']
        time_matlab = comparison['Time_Matlab']
        
        if not np.isnan(time_python) and not np.isnan(time_matlab) and time_matlab > 0:
            comparison['Time_Ratio'] = time_python / time_matlab
            comparison['Time_Diff'] = time_python - time_matlab
        
        # 计算迭代次数差异
        iter_python = comparison['Iterations_Python']
        iter_matlab = comparison['Iterations_Matlab']
        
        if iter_python > 0 and iter_matlab > 0:
            comparison['Iterations_Ratio'] = iter_python / iter_matlab
            comparison['Iterations_Diff'] = iter_python - iter_matlab
        
        # 收敛状态
        comparison['Both_Converged'] = (
            comparison['Converged_Python'] and 
            comparison['Converged_Matlab']
        )
        
        return comparison
    
    def create_comparison_report(self, comparison_data):
        """
        创建比较报告
        
        返回:
        report_dict: 包含报告数据的字典
        """
        if not comparison_data:
            return {'error': 'No comparison data available'}
        
        df_comparison = pd.DataFrame(comparison_data)
        
        # 计算统计摘要
        stats = {}
        
        # 目标函数差异统计
        obj_diffs = df_comparison['Objective_AbsDiff'].dropna()
        obj_rel_diffs = df_comparison['Objective_RelDiff'].dropna()
        
        stats['Objective_Difference'] = {
            'Count': len(obj_diffs),
            'Mean': np.mean(obj_diffs) if len(obj_diffs) > 0 else np.nan,
            'Std': np.std(obj_diffs) if len(obj_diffs) > 0 else np.nan,
            'Min': np.min(obj_diffs) if len(obj_diffs) > 0 else np.nan,
            'Max': np.max(obj_diffs) if len(obj_diffs) > 0 else np.nan,
            'Mean_Relative': np.mean(obj_rel_diffs) if len(obj_rel_diffs) > 0 else np.nan
        }
        
        # 求解时间统计
        time_ratios = df_comparison['Time_Ratio'].dropna()
        time_diffs = df_comparison['Time_Diff'].dropna()
        
        stats['Time_Comparison'] = {
            'Count': len(time_ratios),
            'Mean_Ratio': np.mean(time_ratios) if len(time_ratios) > 0 else np.nan,
            'Std_Ratio': np.std(time_ratios) if len(time_ratios) > 0 else np.nan,
            'Mean_Diff': np.mean(time_diffs) if len(time_diffs) > 0 else np.nan,
            'Faster_Cases': sum(time_ratios < 1) if len(time_ratios) > 0 else 0,
            'Slower_Cases': sum(time_ratios > 1) if len(time_ratios) > 0 else 0
        }
        
        # 迭代次数统计
        iter_ratios = df_comparison['Iterations_Ratio'].dropna()
        
        stats['Iterations_Comparison'] = {
            'Count': len(iter_ratios),
            'Mean_Ratio': np.mean(iter_ratios) if len(iter_ratios) > 0 else np.nan,
            'Std_Ratio': np.std(iter_ratios) if len(iter_ratios) > 0 else np.nan,
            'Fewer_Iterations': sum(iter_ratios < 1) if len(iter_ratios) > 0 else 0,
            'More_Iterations': sum(iter_ratios > 1) if len(iter_ratios) > 0 else 0
        }
        
        # 收敛性统计
        converged_python = df_comparison['Converged_Python'].sum()
        converged_matlab = df_comparison['Converged_Matlab'].sum()
        both_converged = df_comparison['Both_Converged'].sum()
        
        stats['Convergence'] = {
            'Total_Problems': len(df_comparison),
            'Python_Converged': converged_python,
            'MATLAB_Converged': converged_matlab,
            'Both_Converged': both_converged,
            'Python_Convergence_Rate': converged_python / len(df_comparison) if len(df_comparison) > 0 else 0,
            'MATLAB_Convergence_Rate': converged_matlab / len(df_comparison) if len(df_comparison) > 0 else 0
        }
        
        # 按问题规模分组统计
        if 'n' in df_comparison.columns:
            # 小规模问题 (n < 20)
            small_problems = df_comparison[df_comparison['n'] < 20]
            # 中等规模问题 (20 <= n < 50)
            medium_problems = df_comparison[(df_comparison['n'] >= 20) & (df_comparison['n'] < 50)]
            # 大规模问题 (n >= 50)
            large_problems = df_comparison[df_comparison['n'] >= 50]
            
            stats['By_Problem_Size'] = {
                'Small_Problems': {
                    'Count': len(small_problems),
                    'Mean_Time_Ratio': np.mean(small_problems['Time_Ratio'].dropna()) if len(small_problems) > 0 else np.nan,
                    'Mean_Obj_RelDiff': np.mean(small_problems['Objective_RelDiff'].dropna()) if len(small_problems) > 0 else np.nan
                },
                'Medium_Problems': {
                    'Count': len(medium_problems),
                    'Mean_Time_Ratio': np.mean(medium_problems['Time_Ratio'].dropna()) if len(medium_problems) > 0 else np.nan,
                    'Mean_Obj_RelDiff': np.mean(medium_problems['Objective_RelDiff'].dropna()) if len(medium_problems) > 0 else np.nan
                },
                'Large_Problems': {
                    'Count': len(large_problems),
                    'Mean_Time_Ratio': np.mean(large_problems['Time_Ratio'].dropna()) if len(large_problems) > 0 else np.nan,
                    'Mean_Obj_RelDiff': np.mean(large_problems['Objective_RelDiff'].dropna()) if len(large_problems) > 0 else np.nan
                }
            }
        
        report = {
            'comparison_data': df_comparison,
            'statistics': stats,
            'summary_text': self._create_summary_text(stats)
        }
        
        return report
    
    def _create_summary_text(self, stats):
        """
        创建文本摘要
        """
        summary = []
        
        summary.append("=== 二次规划求解器比较报告 ===")
        summary.append("")
        
        # 收敛性总结
        conv_stats = stats.get('Convergence', {})
        summary.append("1. 收敛性比较:")
        summary.append(f"   总问题数: {conv_stats.get('Total_Problems', 0)}")
        summary.append(f"   Python收敛: {conv_stats.get('Python_Converged', 0)} ({conv_stats.get('Python_Convergence_Rate', 0)*100:.1f}%)")
        summary.append(f"   MATLAB收敛: {conv_stats.get('MATLAB_Converged', 0)} ({conv_stats.get('MATLAB_Convergence_Rate', 0)*100:.1f}%)")
        summary.append(f"   两者都收敛: {conv_stats.get('Both_Converged', 0)}")
        summary.append("")
        
        # 目标函数差异
        obj_stats = stats.get('Objective_Difference', {})
        summary.append("2. 目标函数值差异:")
        summary.append(f"   平均绝对差异: {obj_stats.get('Mean', np.nan):.2e}")
        summary.append(f"   平均相对差异: {obj_stats.get('Mean_Relative', np.nan):.2e}")
        summary.append("")
        
        # 求解时间比较
        time_stats = stats.get('Time_Comparison', {})
        summary.append("3. 求解时间比较 (Python/MATLAB):")
        summary.append(f"   平均时间比: {time_stats.get('Mean_Ratio', np.nan):.3f}")
        summary.append(f"   Python更快的情况: {time_stats.get('Faster_Cases', 0)}")
        summary.append(f"   MATLAB更快的情况: {time_stats.get('Slower_Cases', 0)}")
        summary.append("")
        
        # 迭代次数比较
        iter_stats = stats.get('Iterations_Comparison', {})
        summary.append("4. 迭代次数比较 (Python/MATLAB):")
        summary.append(f"   平均迭代次数比: {iter_stats.get('Mean_Ratio', np.nan):.3f}")
        summary.append(f"   Python迭代更少的情况: {iter_stats.get('Fewer_Iterations', 0)}")
        summary.append(f"   MATLAB迭代更少的情况: {iter_stats.get('More_Iterations', 0)}")
        
        return "\n".join(summary)
    
    def save_comparison_report(self, report, output_file=None):
        """
        保存比较报告到Excel
        """
        if output_file is None:
            output_file = os.path.join(self.output_dir, 'comparison_report.xlsx')
        
        df_comparison = report['comparison_data']
        stats = report['statistics']
        
        # 创建工作簿
        wb = Workbook()
        
        # ===== 1. 详细比较表 =====
        ws_comparison = wb.active
        ws_comparison.title = "Detailed_Comparison"
        
        self._write_dataframe_with_styling(ws_comparison, df_comparison)
        
        # ===== 2. 统计摘要表 =====
        ws_stats = wb.create_sheet("Statistical_Summary")
        
        # 转换统计字典为DataFrame
        stats_rows = []
        for category, metrics in stats.items():
            if isinstance(metrics, dict):
                for metric, value in metrics.items():
                    if isinstance(value, dict):
                        # 嵌套字典
                        for sub_metric, sub_value in value.items():
                            stats_rows.append({
                                'Category': category,
                                'Metric': f"{metric}_{sub_metric}",
                                'Value': sub_value
                            })
                    else:
                        stats_rows.append({
                            'Category': category,
                            'Metric': metric,
                            'Value': value
                        })
        
        if stats_rows:
            df_stats = pd.DataFrame(stats_rows)
            self._write_dataframe_with_styling(ws_stats, df_stats)
        
        # ===== 3. 文本摘要表 =====
        ws_summary = wb.create_sheet("Text_Summary")
        
        summary_text = report.get('summary_text', '')
        lines = summary_text.split('\n')
        
        for i, line in enumerate(lines, 1):
            ws_summary.cell(row=i, column=1, value=line)
        
        # ===== 4. 性能对比图数据 =====
        ws_perf_data = wb.create_sheet("Performance_Data")
        
        # 准备性能对比数据
        perf_data = []
        for idx, row in df_comparison.iterrows():
            if not pd.isna(row.get('Time_Ratio')):
                perf_data.append({
                    'Problem_ID': row.get('Problem_ID', ''),
                    'Dimension_n': row.get('n', 0),
                    'Time_Ratio_Python_vs_MATLAB': row.get('Time_Ratio', np.nan),
                    'Objective_Relative_Difference': row.get('Objective_RelDiff', np.nan),
                    'Iterations_Ratio': row.get('Iterations_Ratio', np.nan),
                    'Both_Converged': row.get('Both_Converged', False)
                })
        
        if perf_data:
            df_perf = pd.DataFrame(perf_data)
            self._write_dataframe_with_styling(ws_perf_data, df_perf)
        
        # 保存工作簿
        wb.save(output_file)
        
        print(f"比较报告已保存到: {output_file}")
        
        # 生成可视化图表
        self._create_comparison_plots(df_comparison, output_file.replace('.xlsx', '_plots.png'))
        
        return output_file
    
    def _write_dataframe_with_styling(self, worksheet, dataframe):
        """
        将DataFrame写入工作表并添加样式
        """
        # 写入数据
        for r_idx, row in enumerate(dataframe_to_rows(dataframe, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                cell = worksheet.cell(row=r_idx, column=c_idx, value=value)
                
                # 表头样式
                if r_idx == 1:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                else:
                    # 数值格式化
                    if isinstance(value, float):
                        if abs(value) < 0.001:
                            cell.number_format = "0.00E+00"
                        else:
                            cell.number_format = "0.0000"
                    
                    # 交替行颜色
                    if r_idx % 2 == 0:
                        cell.fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        
        # 自动调整列宽
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    cell_length = len(str(cell.value))
                    if cell_length > max_length:
                        max_length = cell_length
                except:
                    pass
            adjusted_width = min(max_length + 2, 30)
            worksheet.column_dimensions[column_letter].width = adjusted_width
        
        # 添加边框
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row,
                                      min_col=1, max_col=worksheet.max_column):
            for cell in row:
                cell.border = thin_border
    
    def _create_comparison_plots(self, df_comparison, output_file):
        """
        创建比较图表
        """
        if df_comparison.empty:
            return
        
        plt.figure(figsize=(15, 10))
        
        # 子图1: 目标函数值比较散点图
        plt.subplot(2, 3, 1)
        valid_idx = (~df_comparison['Objective_Python'].isna() & 
                     ~df_comparison['Objective_Matlab'].isna())
        if valid_idx.any():
            plt.scatter(df_comparison.loc[valid_idx, 'Objective_Python'],
                       df_comparison.loc[valid_idx, 'Objective_Matlab'],
                       alpha=0.6)
            min_val = min(df_comparison.loc[valid_idx, 'Objective_Python'].min(),
                         df_comparison.loc[valid_idx, 'Objective_Matlab'].min())
            max_val = max(df_comparison.loc[valid_idx, 'Objective_Python'].max(),
                         df_comparison.loc[valid_idx, 'Objective_Matlab'].max())
            plt.plot([min_val, max_val], [min_val, max_val], 'r--', alpha=0.5)
            plt.xlabel('Python Objective Value')
            plt.ylabel('MATLAB Objective Value')
            plt.title('Objective Value Comparison')
            plt.grid(True, alpha=0.3)
        
        # 子图2: 求解时间比直方图
        plt.subplot(2, 3, 2)
        time_ratios = df_comparison['Time_Ratio'].dropna()
        if len(time_ratios) > 0:
            plt.hist(time_ratios, bins=20, alpha=0.7, edgecolor='black')
            plt.axvline(x=1, color='r', linestyle='--', label='Equal Time')
            plt.xlabel('Time Ratio (Python/MATLAB)')
            plt.ylabel('Frequency')
            plt.title('Time Ratio Distribution')
            plt.legend()
            plt.grid(True, alpha=0.3)
        
        # 子图3: 目标函数相对差异直方图
        plt.subplot(2, 3, 3)
        obj_rel_diffs = df_comparison['Objective_RelDiff'].dropna()
        if len(obj_rel_diffs) > 0:
            plt.hist(obj_rel_diffs, bins=20, alpha=0.7, edgecolor='black')
            plt.xlabel('Relative Objective Difference')
            plt.ylabel('Frequency')
            plt.title('Objective Difference Distribution')
            plt.grid(True, alpha=0.3)
        
        # 子图4: 收敛状态比较
        plt.subplot(2, 3, 4)
        converged_python = df_comparison['Converged_Python'].sum()
        converged_matlab = df_comparison['Converged_Matlab'].sum()
        both_converged = df_comparison['Both_Converged'].sum()
        
        labels = ['Python Only', 'MATLAB Only', 'Both', 'Neither']
        sizes = [
            converged_python - both_converged,
            converged_matlab - both_converged,
            both_converged,
            len(df_comparison) - converged_python - converged_matlab + both_converged
        ]
        
        plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
        plt.title('Convergence Status Comparison')
        
        # 子图5: 时间比 vs 问题规模
        plt.subplot(2, 3, 5)
        valid_idx = (~df_comparison['Time_Ratio'].isna() & 
                     ~df_comparison['n'].isna())
        if valid_idx.any():
            plt.scatter(df_comparison.loc[valid_idx, 'n'],
                       df_comparison.loc[valid_idx, 'Time_Ratio'],
                       alpha=0.6)
            plt.axhline(y=1, color='r', linestyle='--', alpha=0.5)
            plt.xlabel('Problem Dimension (n)')
            plt.ylabel('Time Ratio (Python/MATLAB)')
            plt.title('Time Ratio vs Problem Size')
            plt.grid(True, alpha=0.3)
        
        # 子图6: 迭代次数比较
        plt.subplot(2, 3, 6)
        valid_idx = (~df_comparison['Iterations_Python'].isna() & 
                     ~df_comparison['Iterations_Matlab'].isna())
        if valid_idx.any():
            plt.scatter(df_comparison.loc[valid_idx, 'Iterations_Python'],
                       df_comparison.loc[valid_idx, 'Iterations_Matlab'],
                       alpha=0.6)
            min_iter = min(df_comparison.loc[valid_idx, 'Iterations_Python'].min(),
                          df_comparison.loc[valid_idx, 'Iterations_Matlab'].min())
            max_iter = max(df_comparison.loc[valid_idx, 'Iterations_Python'].max(),
                          df_comparison.loc[valid_idx, 'Iterations_Matlab'].max())
            plt.plot([min_iter, max_iter], [min_iter, max_iter], 'r--', alpha=0.5)
            plt.xlabel('Python Iterations')
            plt.ylabel('MATLAB Iterations')
            plt.title('Iterations Comparison')
            plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"比较图表已保存到: {output_file}")
    
    def run_full_analysis(self):
        """
        运行完整分析流程
        """
        print("开始比较分析...")
        
        # 1. 加载结果
        print("1. 加载Python和MATLAB结果...")
        python_results, matlab_results = self.load_results()
        
        print(f"   加载的Python结果: {len(python_results)} 个文件")
        print(f"   加载的MATLAB结果: {len(matlab_results)} 个文件")
        
        # 2. 比较结果
        print("2. 比较结果...")
        comparison_data = self.compare_results(python_results, matlab_results)
        
        print(f"   成功比较 {len(comparison_data)} 个问题")
        
        if not comparison_data:
            print("警告: 没有找到可比较的数据")
            return None
        
        # 3. 创建报告
        print("3. 创建比较报告...")
        report = self.create_comparison_report(comparison_data)
        
        # 4. 保存报告
        print("4. 保存报告...")
        output_file = self.save_comparison_report(report)
        
        # 5. 打印摘要
        print("\n" + report['summary_text'])
        
        return output_file


def test_analyzer():
    """
    测试分析器
    """
    # 创建测试数据
    test_dir = './test_comparison'
    os.makedirs(test_dir, exist_ok=True)
    
    # 创建测试的Python结果
    python_results = []
    for i in range(10):
        n = 10 + i * 5
        python_results.append({
            'Problem_ID': f'python_problem_{i}',
            'n': n,
            'm_ineq': n * 2,
            'm_eq': max(1, n // 5),
            'Objective': np.random.randn() * 100,
            'Time': np.random.uniform(0.1, 2.0),
            'Iterations': np.random.randint(20, 100),
            'Converged': np.random.rand() > 0.2
        })
    
    # 创建测试的MATLAB结果
    matlab_results = []
    for i in range(10):
        n = 10 + i * 5
        matlab_results.append({
            'Problem_ID': f'matlab_problem_{i}',
            'n': n,
            'm_ineq': n * 2,
            'm_eq': max(1, n // 5),
            'Objective': np.random.randn() * 100 + 0.01,  # 稍微不同
            'Time': np.random.uniform(0.05, 1.5),
            'Iterations': np.random.randint(15, 80),
            'Converged': np.random.rand() > 0.1
        })
    
    # 保存测试数据
    import pandas as pd
    
    python_df = pd.DataFrame(python_results)
    matlab_df = pd.DataFrame(matlab_results)
    
    python_file = os.path.join(test_dir, 'python_results.xlsx')
    matlab_file = os.path.join(test_dir, 'matlab_results.xlsx')
    
    python_df.to_excel(python_file, index=False)
    matlab_df.to_excel(matlab_file, index=False)
    
    print(f"测试数据已保存到:")
    print(f"  Python: {python_file}")
    print(f"  MATLAB: {matlab_file}")
    
    # 创建分析器
    analyzer = ComparisonAnalyzer(
        python_results_dir=test_dir,
        matlab_results_dir=test_dir,
        output_dir=test_dir
    )
    
    # 运行分析
    report_file = analyzer.run_full_analysis()
    
    print(f"\n分析报告已保存到: {report_file}")
    
    return report_file


if __name__ == '__main__':
    test_analyzer()