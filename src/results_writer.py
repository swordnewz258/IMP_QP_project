"""
结果写入器 - 将求解结果保存到Excel文件
"""

import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
import os
from typing import Dict, List, Any
import json


class ResultsWriter:
    """
    将QP求解结果写入Excel文件
    """
    
    def __init__(self, output_dir='../results/python_results'):
        """
        初始化写入器
        
        参数:
        output_dir: 输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
    def write_single_problem(self, problem_id, problem_info, solver_result, 
                            excel_file=None):
        """
        将单个问题的结果写入Excel
        
        参数:
        problem_id: 问题ID
        problem_info: 问题信息字典
        solver_result: 求解器结果字典
        excel_file: Excel文件名 (可选)
        
        返回:
        excel_file: 保存的文件路径
        """
        if excel_file is None:
            excel_file = os.path.join(
                self.output_dir, 
                f'qp_result_{problem_id}.xlsx'
            )
        
        # 创建工作簿
        wb = Workbook()
        
        # ===== 1. 汇总表 (Summary) =====
        ws_summary = wb.active
        ws_summary.title = "Summary"
        
        summary_data = self._create_summary_data(
            problem_id, problem_info, solver_result
        )
        
        # 写入汇总数据
        self._write_dataframe_to_sheet(ws_summary, summary_data)
        
        # ===== 2. 问题详情表 (Problem_Details) =====
        ws_details = wb.create_sheet("Problem_Details")
        details_data = self._create_problem_details_data(problem_info)
        self._write_dataframe_to_sheet(ws_details, details_data)
        
        # ===== 3. 迭代历史表 (Iteration_History) =====
        if 'history' in solver_result and solver_result['history']:
            ws_history = wb.create_sheet(f"Iteration_History_{problem_id}")
            history_data = self._create_iteration_history_data(solver_result['history'])
            self._write_dataframe_to_sheet(ws_history, history_data)
            
            # 添加收敛图数据
            ws_convergence = wb.create_sheet(f"Convergence_{problem_id}")
            convergence_data = self._create_convergence_data(solver_result['history'])
            self._write_dataframe_to_sheet(ws_convergence, convergence_data)
        
        # ===== 4. 解详情表 (Solution_Details) =====
        ws_solution = wb.create_sheet("Solution_Details")
        solution_data = self._create_solution_data(solver_result, problem_info)
        self._write_dataframe_to_sheet(ws_solution, solution_data)
        
        # ===== 5. 性能分析表 (Performance_Analysis) =====
        ws_perf = wb.create_sheet("Performance_Analysis")
        perf_data = self._create_performance_analysis(solver_result)
        self._write_dataframe_to_sheet(ws_perf, perf_data)
        
        # 保存工作簿
        wb.save(excel_file)
        print(f"结果已保存到: {excel_file}")
        
        return excel_file
    
    def write_batch_results(self, problems, results, summary_file='summary.xlsx'):
        """
        将批量问题的结果写入Excel
        
        参数:
        problems: 问题列表
        results: 求解结果列表
        summary_file: 汇总文件名
        """
        summary_file = os.path.join(self.output_dir, summary_file)
        
        # 创建工作簿
        wb = Workbook()
        
        # ===== 1. 批量汇总表 (Batch_Summary) =====
        ws_batch = wb.active
        ws_batch.title = "Batch_Summary"
        
        batch_summary_data = self._create_batch_summary_data(problems, results)
        self._write_dataframe_to_sheet(ws_batch, batch_summary_data)
        
        # ===== 2. 详细比较表 (Detailed_Comparison) =====
        ws_compare = wb.create_sheet("Detailed_Comparison")
        compare_data = self._create_detailed_comparison_data(problems, results)
        self._write_dataframe_to_sheet(ws_compare, compare_data)
        
        # ===== 3. 性能统计表 (Performance_Statistics) =====
        ws_stats = wb.create_sheet("Performance_Statistics")
        stats_data = self._create_performance_statistics(problems, results)
        self._write_dataframe_to_sheet(ws_stats, stats_data)
        
        # ===== 4. 收敛性分析表 (Convergence_Analysis) =====
        ws_conv = wb.create_sheet("Convergence_Analysis")
        conv_data = self._create_convergence_analysis(problems, results)
        self._write_dataframe_to_sheet(ws_conv, conv_data)
        
        # 保存工作簿
        wb.save(summary_file)
        print(f"批量结果已保存到: {summary_file}")
        
        # 同时为每个问题创建单独的文件
        for i, (problem, result) in enumerate(zip(problems, results)):
            prob_id = problem.get('id', i+1)
            self.write_single_problem(
                prob_id, problem, result,
                excel_file=os.path.join(self.output_dir, f'problem_{prob_id}_details.xlsx')
            )
        
        return summary_file
    
    def _create_summary_data(self, problem_id, problem_info, solver_result):
        """
        创建汇总数据表
        """
        summary = {
            'Problem_ID': [problem_id],
            'Dimension_n': [problem_info.get('n', 0)],
            'Inequality_Constraints': [problem_info.get('m_ineq', 0)],
            'Equality_Constraints': [problem_info.get('m_eq', 0)],
            'Condition_Number': [problem_info.get('cond_number', 0)],
            'Converged': [solver_result.get('converged', False)],
            'Objective_Value': [solver_result.get('objective', np.nan)],
            'Primal_Residual': [solver_result.get('primal_residual', np.nan)],
            'Dual_Residual': [solver_result.get('dual_residual', np.nan)],
            'Duality_Gap': [solver_result.get('gap', np.nan)],
            'Iterations': [solver_result.get('iterations', 0)],
            'Solve_Time_sec': [solver_result.get('solve_time', np.nan)],
            'Feasibility_Error': [self._compute_feasibility_error(
                problem_info, solver_result)],
            'Optimality_Error': [self._compute_optimality_error(solver_result)],
        }
        
        return pd.DataFrame(summary)
    
    def _create_problem_details_data(self, problem_info):
        """
        创建问题详情数据表
        """
        details = {
            'Parameter': [],
            'Value': [],
            'Description': []
        }
        
        # 基本信息
        details['Parameter'].extend([
            'Problem_ID', 'Dimension_n', 'Inequality_Constraints',
            'Equality_Constraints', 'Random_Seed', 'Condition_Number'
        ])
        details['Value'].extend([
            problem_info.get('id', 'N/A'),
            problem_info.get('n', 'N/A'),
            problem_info.get('m_ineq', 'N/A'),
            problem_info.get('m_eq', 'N/A'),
            problem_info.get('seed', 'N/A'),
            f"{problem_info.get('cond_number', 'N/A'):.2e}"
        ])
        details['Description'].extend([
            'Unique problem identifier',
            'Number of variables',
            'Number of inequality constraints',
            'Number of equality constraints',
            'Random seed for reproducibility',
            'Condition number of Q matrix'
        ])
        
        # 矩阵信息
        if 'Q' in problem_info:
            Q = problem_info['Q']
            details['Parameter'].append('Q_Matrix_Shape')
            details['Value'].append(str(Q.shape))
            details['Description'].append('Shape of Q matrix')
            
            details['Parameter'].append('Q_Matrix_Norm')
            details['Value'].append(f"{np.linalg.norm(Q):.4e}")
            details['Description'].append('Frobenius norm of Q')
            
            eigvals = np.linalg.eigvalsh(Q)
            details['Parameter'].append('Q_Eigenvalues_Min')
            details['Value'].append(f"{np.min(eigvals):.4e}")
            details['Description'].append('Minimum eigenvalue of Q')
            
            details['Parameter'].append('Q_Eigenvalues_Max')
            details['Value'].append(f"{np.max(eigvals):.4e}")
            details['Description'].append('Maximum eigenvalue of Q')
            
            details['Parameter'].append('Q_Eigenvalues_Ratio')
            details['Value'].append(f"{np.max(eigvals)/np.min(eigvals):.4e}")
            details['Description'].append('Eigenvalue ratio (condition number)')
        
        return pd.DataFrame(details)
    
    def _create_iteration_history_data(self, history):
        """
        创建迭代历史数据表
        """
        if not history or not history['iter']:
            return pd.DataFrame({'Message': ['No iteration history available']})
        
        # 确保所有列表长度相同
        min_len = min(len(history[key]) for key in history.keys() if isinstance(history[key], list))
        
        data = {
            'Iteration': history['iter'][:min_len],
            'Objective_Value': history['objective'][:min_len],
            'Primal_Residual': history['primal_residual'][:min_len],
            'Dual_Residual': history['dual_residual'][:min_len],
            'Duality_Gap': history['gap'][:min_len],
            'Centering_Parameter_mu': history['mu'][:min_len],
            'Primal_Step_Size': history['step_pri'][:min_len],
            'Dual_Step_Size': history['step_dual'][:min_len],
            'Cumulative_Time_sec': history['time'][:min_len]
        }
        
        # 添加收敛指标
        data['Total_Residual'] = [
            np.sqrt(p**2 + d**2) for p, d in 
            zip(data['Primal_Residual'], data['Dual_Residual'])
        ]
        
        return pd.DataFrame(data)
    
    def _create_convergence_data(self, history):
        """
        创建收敛性分析数据表
        """
        if not history or not history['iter']:
            return pd.DataFrame({'Message': ['No convergence data available']})
        
        df_history = self._create_iteration_history_data(history)
        
        # 计算收敛速度
        residuals = df_history['Total_Residual'].values
        gaps = df_history['Duality_Gap'].values
        
        convergence_rates = []
        for i in range(1, len(residuals)):
            if residuals[i-1] > 1e-12 and residuals[i] > 1e-12:
                rate = np.log(residuals[i]) / np.log(residuals[i-1])
                convergence_rates.append(rate)
        
        data = {
            'Metric': [],
            'Value': [],
            'Description': []
        }
        
        if convergence_rates:
            data['Metric'].extend([
                'Avg_Convergence_Rate',
                'Min_Convergence_Rate',
                'Max_Convergence_Rate',
                'Final_Convergence_Rate'
            ])
            data['Value'].extend([
                f"{np.mean(convergence_rates):.4f}",
                f"{np.min(convergence_rates):.4f}",
                f"{np.max(convergence_rates):.4f}",
                f"{convergence_rates[-1] if convergence_rates else 'N/A':.4f}"
            ])
            data['Description'].extend([
                'Average convergence rate (log scale)',
                'Minimum convergence rate',
                'Maximum convergence rate',
                'Final convergence rate'
            ])
        
        return pd.DataFrame(data)
    
    def _create_solution_data(self, solver_result, problem_info):
        """
        创建解详情数据表
        """
        data = {
            'Variable': [],
            'Value': [],
            'Description': []
        }
        
        # 原始变量
        x = solver_result.get('x', [])
        for i, val in enumerate(x):
            data['Variable'].append(f'x[{i}]')
            data['Value'].append(f"{val:.6f}")
            data['Description'].append(f'Primal variable {i}')
        
        # 对偶变量 (不等式)
        z = solver_result.get('z', [])
        for i, val in enumerate(z):
            data['Variable'].append(f'z[{i}]')
            data['Value'].append(f"{val:.6f}")
            data['Description'].append(f'Dual variable for inequality {i}')
        
        # 对偶变量 (等式)
        y = solver_result.get('y', [])
        for i, val in enumerate(y):
            data['Variable'].append(f'y[{i}]')
            data['Value'].append(f"{val:.6f}")
            data['Description'].append(f'Dual variable for equality {i}')
        
        # 松弛变量
        s = solver_result.get('s', [])
        for i, val in enumerate(s):
            data['Variable'].append(f's[{i}]')
            data['Value'].append(f"{val:.6f}")
            data['Description'].append(f'Slack variable for inequality {i}')
        
        return pd.DataFrame(data)
    
    def _create_performance_analysis(self, solver_result):
        """
        创建性能分析数据表
        """
        data = {
            'Performance_Metric': [],
            'Value': [],
            'Unit': [],
            'Description': []
        }
        
        solve_time = solver_result.get('solve_time', np.nan)
        iterations = solver_result.get('iterations', 0)
        
        data['Performance_Metric'].extend([
            'Total_Solve_Time',
            'Average_Time_per_Iteration',
            'Iterations_to_Converge',
            'Convergence_Status',
            'Final_Optimality_Error',
            'Final_Feasibility_Error'
        ])
        
        data['Value'].extend([
            f"{solve_time:.4f}",
            f"{solve_time/max(iterations, 1):.4f}",
            iterations,
            'Converged' if solver_result.get('converged', False) else 'Not Converged',
            f"{self._compute_optimality_error(solver_result):.2e}",
            f"{self._compute_feasibility_error({}, solver_result):.2e}"
        ])
        
        data['Unit'].extend([
            'seconds',
            'seconds/iteration',
            'count',
            'status',
            'unitless',
            'unitless'
        ])
        
        data['Description'].extend([
            'Total time to solve the problem',
            'Average time per iteration',
            'Number of iterations performed',
            'Whether the solver converged',
            'Final optimality error (KKT violation)',
            'Final feasibility error (constraint violation)'
        ])
        
        return pd.DataFrame(data)
    
    def _create_batch_summary_data(self, problems, results):
        """
        创建批量汇总数据表
        """
        batch_data = []
        
        for i, (problem, result) in enumerate(zip(problems, results)):
            prob_id = problem.get('id', i+1)
            
            summary = {
                'Problem_ID': prob_id,
                'Dimension_n': problem.get('n', 0),
                'Inequality_Constraints': problem.get('m_ineq', 0),
                'Equality_Constraints': problem.get('m_eq', 0),
                'Condition_Number': problem.get('cond_number', 0),
                'Converged': result.get('converged', False),
                'Objective_Value': result.get('objective', np.nan),
                'Primal_Residual': result.get('primal_residual', np.nan),
                'Dual_Residual': result.get('dual_residual', np.nan),
                'Duality_Gap': result.get('gap', np.nan),
                'Iterations': result.get('iterations', 0),
                'Solve_Time_sec': result.get('solve_time', np.nan),
                'Feasibility_Error': self._compute_feasibility_error(problem, result),
                'Optimality_Error': self._compute_optimality_error(result),
                'Time_per_Iteration': result.get('solve_time', np.nan) / 
                                   max(result.get('iterations', 1), 1)
            }
            batch_data.append(summary)
        
        return pd.DataFrame(batch_data)
    
    def _create_detailed_comparison_data(self, problems, results):
        """
        创建详细比较数据表
        """
        # 这里可以添加与其他求解器的比较数据
        # 目前只显示内部求解器的结果
        return self._create_batch_summary_data(problems, results)
    
    def _create_performance_statistics(self, problems, results):
        """
        创建性能统计数据表
        """
        if not results:
            return pd.DataFrame({'Message': ['No results available']})
        
        # 收集所有问题的性能指标
        solve_times = [r.get('solve_time', np.nan) for r in results]
        iterations = [r.get('iterations', 0) for r in results]
        objectives = [r.get('objective', np.nan) for r in results]
        converged = [r.get('converged', False) for r in results]
        
        # 过滤有效数据
        valid_times = [t for t in solve_times if not np.isnan(t)]
        valid_iter = [i for i in iterations if i > 0]
        valid_obj = [obj for obj in objectives if not np.isnan(obj)]
        
        stats = {
            'Statistic': [
                'Total_Problems',
                'Problems_Converged',
                'Convergence_Rate',
                'Avg_Solve_Time',
                'Std_Solve_Time',
                'Min_Solve_Time',
                'Max_Solve_Time',
                'Avg_Iterations',
                'Std_Iterations',
                'Min_Iterations',
                'Max_Iterations',
                'Avg_Objective',
                'Std_Objective',
                'Min_Objective',
                'Max_Objective'
            ],
            'Value': [
                len(problems),
                sum(converged),
                f"{sum(converged)/len(problems)*100:.1f}%" if problems else "N/A",
                f"{np.mean(valid_times):.4f}" if valid_times else "N/A",
                f"{np.std(valid_times):.4f}" if len(valid_times) > 1 else "N/A",
                f"{np.min(valid_times):.4f}" if valid_times else "N/A",
                f"{np.max(valid_times):.4f}" if valid_times else "N/A",
                f"{np.mean(valid_iter):.1f}" if valid_iter else "N/A",
                f"{np.std(valid_iter):.1f}" if len(valid_iter) > 1 else "N/A",
                f"{np.min(valid_iter):.0f}" if valid_iter else "N/A",
                f"{np.max(valid_iter):.0f}" if valid_iter else "N/A",
                f"{np.mean(valid_obj):.6f}" if valid_obj else "N/A",
                f"{np.std(valid_obj):.6f}" if len(valid_obj) > 1 else "N/A",
                f"{np.min(valid_obj):.6f}" if valid_obj else "N/A",
                f"{np.max(valid_obj):.6f}" if valid_obj else "N/A"
            ],
            'Description': [
                'Total number of problems solved',
                'Number of problems that converged',
                'Percentage of problems that converged',
                'Average solve time across all problems',
                'Standard deviation of solve times',
                'Minimum solve time',
                'Maximum solve time',
                'Average number of iterations',
                'Standard deviation of iterations',
                'Minimum number of iterations',
                'Maximum number of iterations',
                'Average objective function value',
                'Standard deviation of objective values',
                'Minimum objective function value',
                'Maximum objective function value'
            ]
        }
        
        return pd.DataFrame(stats)
    
    def _create_convergence_analysis(self, problems, results):
        """
        创建收敛性分析数据表
        """
        conv_data = []
        
        for i, (problem, result) in enumerate(zip(problems, results)):
            prob_id = problem.get('id', i+1)
            history = result.get('history', {})
            
            if history and history.get('iter'):
                # 计算收敛速度
                residuals = history.get('primal_residual', [])
                if len(residuals) >= 2:
                    # 计算最后几次迭代的收敛率
                    last_n = min(5, len(residuals))
                    rates = []
                    for j in range(1, last_n):
                        if residuals[-j] > 1e-12 and residuals[-j-1] > 1e-12:
                            rate = np.log(residuals[-j]) / np.log(residuals[-j-1])
                            rates.append(rate)
                    
                    avg_rate = np.mean(rates) if rates else np.nan
                    
                    conv_data.append({
                        'Problem_ID': prob_id,
                        'Dimension_n': problem.get('n', 0),
                        'Iterations': len(history['iter']),
                        'Final_Residual': residuals[-1] if residuals else np.nan,
                        'Convergence_Rate': avg_rate,
                        'Linear_Convergence': abs(avg_rate - 1.0) < 0.1 if not np.isnan(avg_rate) else False,
                        'Quadratic_Convergence': abs(avg_rate - 2.0) < 0.1 if not np.isnan(avg_rate) else False
                    })
        
        return pd.DataFrame(conv_data)
    
    def _compute_feasibility_error(self, problem_info, solver_result):
        """
        计算可行性误差
        """
        if 'x' not in solver_result:
            return np.nan
            
        x = solver_result['x']
        
        # 等式约束违反
        eq_error = 0.0
        if 'A' in problem_info and 'b' in problem_info:
            A = problem_info['A']
            b = problem_info['b']
            if A.shape[0] > 0:
                eq_error = np.linalg.norm(A @ x - b, np.inf)
        
        # 不等式约束违反
        ineq_error = 0.0
        if 'G' in problem_info and 'h' in problem_info:
            G = problem_info['G']
            h = problem_info['h']
            if G.shape[0] > 0:
                violations = G @ x - h
                ineq_error = max(0, np.max(violations))
        
        return max(eq_error, ineq_error)
    
    def _compute_optimality_error(self, solver_result):
        """
        计算最优性误差
        """
        primal_res = solver_result.get('primal_residual', np.nan)
        dual_res = solver_result.get('dual_residual', np.nan)
        gap = solver_result.get('gap', np.nan)
        
        if np.isnan(primal_res) or np.isnan(dual_res) or np.isnan(gap):
            return np.nan
            
        return np.sqrt(primal_res**2 + dual_res**2 + gap**2)
    
    def _write_dataframe_to_sheet(self, worksheet, dataframe):
        """
        将DataFrame写入Excel工作表
        """
        # 写入表头
        for r_idx, row in enumerate(dataframe_to_rows(dataframe, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                worksheet.cell(row=r_idx, column=c_idx, value=value)
        
        # 自动调整列宽
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width


def test_writer():
    """
    测试结果写入器
    """
    # 创建测试数据
    np.random.seed(42)
    
    # 模拟问题信息
    problem_info = {
        'id': 1,
        'n': 5,
        'm_ineq': 3,
        'm_eq': 2,
        'seed': 42,
        'cond_number': 1000.0,
        'Q': np.random.randn(5, 5),
        'c': np.random.randn(5),
        'G': np.random.randn(3, 5),
        'h': np.random.randn(3),
        'A': np.random.randn(2, 5),
        'b': np.random.randn(2)
    }
    
    # 模拟求解结果
    solver_result = {
        'x': np.random.randn(5),
        'y': np.random.randn(2),
        'z': np.random.rand(3),
        's': np.random.rand(3),
        'objective': 12.345,
        'primal_residual': 1e-6,
        'dual_residual': 2e-6,
        'gap': 3e-6,
        'converged': True,
        'iterations': 25,
        'solve_time': 0.123,
        'history': {
            'iter': list(range(25)),
            'objective': np.random.rand(25) * 10 + 10,
            'primal_residual': np.exp(-np.linspace(0, 5, 25)) + 1e-6,
            'dual_residual': np.exp(-np.linspace(0, 5, 25)) * 2 + 1e-6,
            'gap': np.exp(-np.linspace(0, 5, 25)) * 3 + 1e-6,
            'mu': np.exp(-np.linspace(0, 5, 25)),
            'step_pri': np.ones(25) * 0.9,
            'step_dual': np.ones(25) * 0.9,
            'time': np.linspace(0, 0.123, 25)
        }
    }
    
    # 创建写入器并写入结果
    writer = ResultsWriter(output_dir='./test_results')
    excel_file = writer.write_single_problem(1, problem_info, solver_result)
    
    print(f"测试结果已保存到: {excel_file}")
    
    # 测试批量写入
    problems = [problem_info, problem_info]
    results = [solver_result, solver_result]
    
    batch_file = writer.write_batch_results(problems, results, 'batch_summary.xlsx')
    print(f"批量结果已保存到: {batch_file}")
    
    return excel_file, batch_file


if __name__ == '__main__':
    test_writer()