#!/usr/bin/env python3
"""
主运行脚本 - 运行完整的二次规划求解系统
"""

import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

import numpy as np
import pandas as pd
import time
from datetime import datetime
import argparse

from qp_generator import QPGenerator, generate_example_problems
from ipm_solver import InteriorPointSolver
from results_writer import ResultsWriter


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='二次规划求解系统')
    
    parser.add_argument('--mode', choices=['generate', 'solve', 'full'], 
                       default='full', help='运行模式')
    parser.add_argument('--problems', type=int, default=10, 
                       help='生成的问题数量')
    parser.add_argument('--seed', type=int, default=42, 
                       help='随机种子')
    parser.add_argument('--verbose', action='store_true', 
                       help='显示详细信息')
    parser.add_argument('--parallel', action='store_true', 
                       help='并行求解')
    parser.add_argument('--output_dir', type=str, 
                       default='../results/python_results',
                       help='输出目录')
    
    return parser.parse_args()


def generate_problems(args):
    """生成QP问题"""
    print("\n" + "="*60)
    print("生成二次规划问题")
    print("="*60)
    
    # 创建生成器
    generator = QPGenerator(seed=args.seed)
    
    # 生成问题集
    problem_sets = generate_example_problems()
    
    # 如果指定了问题数量，限制问题集
    if args.problems < len(problem_sets):
        problem_sets = problem_sets[:args.problems]
    
    # 生成问题
    problems = generator.generate_problems(problem_sets)
    
    print(f"生成 {len(problems)} 个问题:")
    for i, problem in enumerate(problems):
        print(f"  问题 {i+1}: n={problem['n']}, "
              f"不等式约束={problem['m_ineq']}, "
              f"等式约束={problem['m_eq']}, "
              f"条件数={problem['cond_number']:.1e}")
    
    # 保存问题
    python_dir = '../problems/python'
    matlab_dir = '../problems/matlab'
    
    for problem in problems:
        python_file, matlab_file = generator.save_problem(
            problem, python_dir, matlab_dir
        )
        if args.verbose:
            print(f"  保存: {os.path.basename(python_file)}")
    
    print(f"\n问题文件已保存到:")
    print(f"  Python格式: {python_dir}")
    print(f"  MATLAB格式: {matlab_dir}")
    
    return problems


def solve_problems(args, problems):
    """求解QP问题"""
    print("\n" + "="*60)
    print("使用内点法求解二次规划问题")
    print("="*60)
    
    # 创建求解器
    solver = InteriorPointSolver(
        max_iter=200,
        tol=1e-6,
        verbose=args.verbose
    )
    
    # 创建结果写入器
    writer = ResultsWriter(output_dir=args.output_dir)
    
    results = []
    
    print(f"开始求解 {len(problems)} 个问题...")
    
    total_start_time = time.time()
    
    # 求解每个问题
    for i, problem in enumerate(problems):
        print(f"\n求解问题 {i+1}/{len(problems)}: "
              f"n={problem['n']}, m_ineq={problem['m_ineq']}, "
              f"m_eq={problem['m_eq']}")
        
        # 提取问题数据
        Q = problem['Q']
        c = problem['c']
        G = problem['G']
        h = problem['h']
        A = problem['A']
        b = problem['b']
        
        # 求解
        try:
            result = solver.solve(Q, c, G, h, A, b)
            results.append(result)
            
            # 显示求解结果
            status = "✓ 收敛" if result['converged'] else "✗ 未收敛"
            print(f"  状态: {status}")
            print(f"  目标值: {result['objective']:.6f}")
            print(f"  迭代次数: {result['iterations']}")
            print(f"  求解时间: {result['solve_time']:.4f} 秒")
            print(f"  原始残差: {result['primal_residual']:.2e}")
            print(f"  对偶残差: {result['dual_residual']:.2e}")
            
            # 保存单个问题的结果
            writer.write_single_problem(
                problem_id=problem['id'],
                problem_info=problem,
                solver_result=result,
                excel_file=os.path.join(
                    args.output_dir,
                    f'problem_{problem["id"]}_details.xlsx'
                )
            )
            
        except Exception as e:
            print(f"  求解失败: {str(e)}")
            # 添加空结果
            results.append({
                'objective': np.nan,
                'converged': False,
                'iterations': 0,
                'solve_time': np.nan,
                'error': str(e)
            })
    
    total_time = time.time() - total_start_time
    
    print(f"\n总求解时间: {total_time:.2f} 秒")
    print(f"平均每个问题: {total_time/len(problems):.2f} 秒")
    
    # 计算统计信息
    converged_count = sum(1 for r in results if r.get('converged', False))
    avg_time = np.mean([r.get('solve_time', np.nan) for r in results 
                       if not np.isnan(r.get('solve_time', np.nan))])
    avg_iterations = np.mean([r.get('iterations', 0) for r in results 
                            if r.get('iterations', 0) > 0])
    
    print(f"\n求解统计:")
    print(f"  收敛问题: {converged_count}/{len(problems)} "
          f"({converged_count/len(problems)*100:.1f}%)")
    print(f"  平均求解时间: {avg_time:.4f} 秒")
    print(f"  平均迭代次数: {avg_iterations:.1f}")
    
    # 保存批量结果
    summary_file = writer.write_batch_results(
        problems, results, 
        summary_file=f'summary_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    )
    
    print(f"\n结果已保存到: {args.output_dir}")
    print(f"汇总文件: {summary_file}")
    
    return results


def generate_matlab_script():
    """生成MATLAB脚本"""
    print("\n" + "="*60)
    print("生成MATLAB求解脚本")
    print("="*60)
    
    from matlab_script_generator import MatlabScriptGenerator
    
    generator = MatlabScriptGenerator()
    
    # 生成求解脚本
    solver_script = generator.generate_solver_script()
    
    # 生成比较脚本 - 修复参数错误
    comparison_script = generator.generate_comparison_script(
        python_results_dir='../results/python_results'
        # 移除了 matlab_results_file 参数
    )
    
    print(f"生成的MATLAB脚本:")
    print(f"  1. 求解脚本: {solver_script}")
    print(f"  2. 比较脚本: {comparison_script}")
    
    print("\n使用说明:")
    print("  1. 在MATLAB中运行求解脚本: run_matlab_qp.m")
    print("  2. 在MATLAB中运行比较脚本: compare_results.m")
    print("  3. 比较脚本需要Python结果目录和MATLAB结果文件")
    
    return solver_script, comparison_script


def run_comparison_analysis():
    """运行比较分析"""
    print("\n" + "="*60)
    print("运行Python-MATLAB结果比较分析")
    print("="*60)
    
    from comparison_analyzer import ComparisonAnalyzer
    
    analyzer = ComparisonAnalyzer(
        python_results_dir='../results/python_results',
        matlab_results_dir='../results/matlab_results',
        output_dir='../results/comparison'
    )
    
    report_file = analyzer.run_full_analysis()
    
    if report_file:
        print(f"\n比较分析完成!")
        print(f"报告文件: {report_file}")
        
        # 读取并显示摘要
        try:
            df_summary = pd.read_excel(report_file, sheet_name='Text_Summary')
            print("\n比较摘要:")
            for idx, row in df_summary.iterrows():
                if pd.notna(row[0]):
                    print(row[0])
        except:
            pass
    
    return report_file


def main():
    """主函数"""
    args = parse_arguments()
    
    print("二次规划求解系统")
    print("="*60)
    print(f"运行模式: {args.mode}")
    print(f"随机种子: {args.seed}")
    print(f"输出目录: {args.output_dir}")
    print("="*60)
    
    problems = []
    results = []
    
    # 根据模式运行
    if args.mode == 'generate' or args.mode == 'full':
        problems = generate_problems(args)
    
    if args.mode == 'solve' or args.mode == 'full':
        if not problems and args.mode == 'solve':
            # 如果没有问题数据，尝试从文件加载
            import glob
            import numpy as np
            
            python_dir = '../problems/python'
            problem_files = glob.glob(os.path.join(python_dir, '*.npz'))
            
            if problem_files:
                print(f"从 {python_dir} 加载 {len(problem_files)} 个问题")
                problems = []
                for i, file_path in enumerate(problem_files[:args.problems]):
                    data = np.load(file_path)
                    problem = {
                        'id': i + 1,
                        'n': data['n'],
                        'm_ineq': data['m_ineq'],
                        'm_eq': data['m_eq'],
                        'cond_number': data['cond_number'],
                        'seed': data['seed'],
                        'Q': data['Q'],
                        'c': data['c'],
                        'G': data['G'],
                        'h': data['h'],
                        'A': data['A'],
                        'b': data['b'],
                        'description': f'Loaded from {os.path.basename(file_path)}'
                    }
                    problems.append(problem)
            else:
                print("警告: 未找到问题文件，将生成新问题")
                problems = generate_problems(args)
        
        if problems:
            results = solve_problems(args, problems)
        else:
            print("错误: 没有可求解的问题")
            return
    
    if args.mode == 'full':
        # 生成MATLAB脚本
        generate_matlab_script()
        
        print("\n" + "="*60)
        print("MATLAB求解说明")
        print("="*60)
        print("请执行以下步骤:")
        print("1. 打开MATLAB")
        print("2. 切换到项目目录: cd qp_solver_project/scripts")
        print("3. 运行MATLAB求解器: run_matlab_qp")
        print("4. 运行比较分析: compare_results")
        print("5. 或返回Python运行比较分析")
        
        # 询问是否运行比较分析
        response = input("\n是否运行Python端的比较分析? (y/n): ")
        if response.lower() == 'y':
            run_comparison_analysis()
    
    print("\n" + "="*60)
    print("程序执行完成!")
    print("="*60)


if __name__ == '__main__':
    main()