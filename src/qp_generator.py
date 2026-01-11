"""
QP问题生成器
生成随机凸二次规划问题
"""

import numpy as np
import scipy.linalg as la
from sklearn.datasets import make_spd_matrix
import os
import scipy.io as sio

class QPGenerator:
    """
    随机二次规划问题生成器
    """
    
    def __init__(self, seed=None):
        """
        初始化生成器
        
        参数:
        seed: 随机种子
        """
        if seed is not None:
            np.random.seed(seed)
            
    def generate_qp(self, n, m_ineq, m_eq=0, cond_number=1e3, density=0.7, seed=None):
        """
        生成随机凸二次规划问题
        
        参数:
        n: 变量维度
        m_ineq: 不等式约束数量
        m_eq: 等式约束数量 (默认为0)
        cond_number: 目标函数矩阵条件数
        density: 约束矩阵密度 (0-1)
        seed: 随机种子
        
        返回:
        Q, c, G, h, A, b: QP问题的参数
        """
        if seed is not None:
            np.random.seed(seed)
            
        # 1. 生成正定矩阵Q (控制条件数)
        Q = self._generate_spd_matrix(n, cond_number)
        
        # 2. 生成线性项c
        c = np.random.randn(n)
        
        # 3. 生成不等式约束 Gx <= h
        if m_ineq > 0:
            # 生成随机矩阵，控制密度
            G_dense = np.random.randn(m_ineq, n)
            mask = np.random.rand(m_ineq, n) < density
            G = G_dense * mask
            
            # 确保可行性：生成一个可行点x0，然后计算h = Gx0 + abs(rand)
            x0 = np.random.randn(n) * 0.5
            h = G @ x0 + np.abs(np.random.randn(m_ineq)) + 0.1
        else:
            G = np.zeros((0, n))
            h = np.zeros(0)
            
        # 4. 生成等式约束 Ax = b
        if m_eq > 0:
            A_dense = np.random.randn(m_eq, n)
            mask = np.random.rand(m_eq, n) < density
            A = A_dense * mask
            
            # 确保行满秩
            if m_eq > 0 and np.linalg.matrix_rank(A) < min(m_eq, n):
                # 添加微小扰动确保满秩
                A = A + 1e-3 * np.eye(m_eq, n)
                
            # 生成随机点x1，计算b = A @ x1
            x1 = np.random.randn(n) * 0.5
            b = A @ x1
        else:
            A = np.zeros((0, n))
            b = np.zeros(0)
            
        return Q, c, G, h, A, b
    
    def _generate_spd_matrix(self, n, cond_number):
        """
        生成对称正定矩阵
        
        参数:
        n: 矩阵维度
        cond_number: 条件数
        
        返回:
        对称正定矩阵
        """
        # 方法1: 使用sklearn的make_spd_matrix
        try:
            Q = make_spd_matrix(n)
            # 调整条件数
            U, S, Vt = np.linalg.svd(Q)
            S = np.linspace(1, cond_number, n)
            Q = U @ np.diag(S) @ Vt
        except:
            # 方法2: 随机生成
            A = np.random.randn(n, n)
            Q = A.T @ A + 0.1 * np.eye(n)
            # 调整条件数
            eigvals = np.linalg.eigvalsh(Q)
            current_cond = eigvals[-1] / eigvals[0]
            if current_cond > cond_number:
                # 如果当前条件数太大，缩小
                scale = cond_number / current_cond
                Q = Q / scale
            else:
                # 调整到目标条件数
                target_min = 1.0
                target_max = cond_number
                current_min, current_max = eigvals[0], eigvals[-1]
                Q = (Q - current_min * np.eye(n)) / (current_max - current_min)
                Q = Q * (target_max - target_min) + target_min * np.eye(n)
                
        return 0.5 * (Q + Q.T)  # 确保对称
    
    def generate_problems(self, problem_sets, base_seed=114514):
        """
        批量生成问题
        
        参数:
        problem_sets: 问题配置列表，每个元素为 (n, m_ineq, m_eq, cond_number)
        base_seed: 基础随机种子
        
        返回:
        问题字典列表
        """
        problems = []
        
        for i, (n, m_ineq, m_eq, cond_number) in enumerate(problem_sets):
            seed = base_seed + i
            Q, c, G, h, A, b = self.generate_qp(
                n=n, m_ineq=m_ineq, m_eq=m_eq, 
                cond_number=cond_number, seed=seed
            )
            
            problem = {
                'id': i + 1,
                'n': n,
                'm_ineq': m_ineq,
                'm_eq': m_eq,
                'cond_number': cond_number,
                'seed': seed,
                'Q': Q,
                'c': c,
                'G': G,
                'h': h,
                'A': A,
                'b': b,
                'description': f'QP problem n={n}, m_ineq={m_ineq}, m_eq={m_eq}'
            }
            problems.append(problem)
            
        return problems
    
    def save_problem(self, problem, python_dir, matlab_dir):
        """
        保存问题到文件
        
        参数:
        problem: 问题字典
        python_dir: Python格式保存目录
        matlab_dir: MATLAB格式保存目录
        """
        # 创建目录
        os.makedirs(python_dir, exist_ok=True)
        os.makedirs(matlab_dir, exist_ok=True)
        
        # 生成文件名
        n = problem['n']
        m_ineq = problem['m_ineq']
        m_eq = problem['m_eq']
        seed = problem['seed']
        
        base_name = f'qp_n{n}_m{m_ineq}_eq{m_eq}_seed{seed}'
        
        # 保存为Python格式 (.npz)
        python_file = os.path.join(python_dir, f'{base_name}.npz')
        np.savez(
            python_file,
            Q=problem['Q'],
            c=problem['c'],
            G=problem['G'],
            h=problem['h'],
            A=problem['A'],
            b=problem['b'],
            n=problem['n'],
            m_ineq=problem['m_ineq'],
            m_eq=problem['m_eq'],
            seed=problem['seed'],
            cond_number=problem['cond_number']
        )
        
        # 保存为MATLAB格式 (.mat)
        matlab_file = os.path.join(matlab_dir, f'{base_name}.mat')
        sio.savemat(
            matlab_file,
            {
                'Q': problem['Q'],
                'c': problem['c'],
                'G': problem['G'],
                'h': problem['h'],
                'A': problem['A'],
                'b': problem['b'],
                'n': problem['n'],
                'm_ineq': problem['m_ineq'],
                'm_eq': problem['m_eq'],
                'seed': problem['seed'],
                'cond_number': problem['cond_number']
            }
        )
        
        return python_file, matlab_file


def generate_example_problems():
    """
    生成示例问题集
    """
    # 定义问题集: 小规模、中等规模、大规模
    problem_sets = [
        # 小规模问题 (无等式约束)
        (5, 10, 0, 20),     # n=5, m_ineq=10, m_eq=0
        (8, 15, 0, 20),     # n=8, m_ineq=15
        (10, 20, 0, 200),    # n=10, m_ineq=20

        # 小规模问题 (有等式约束)
        (6, 8, 2, 20),      # n=6, m_ineq=8, m_eq=2
        (10, 15, 3, 200),    # n=10, m_ineq=15, m_eq=3
        
        # 中等规模问题
        (20, 30, 0, 1e3),    # n=20, m_ineq=30
        (30, 50, 0, 1e4),    # n=30, m_ineq=50
        (25, 40, 5, 1e3),    # n=25, m_ineq=40, m_eq=5
        (40, 60, 8, 1e4),    # n=40, m_ineq=60, m_eq=8
        
        # 大规模问题
        (50, 80, 0, 1e4),    # n=50, m_ineq=80
        (70, 100, 0, 1e5),   # n=70, m_ineq=100
        (60, 90, 10, 1e4),   # n=60, m_ineq=90, m_eq=10
        (80, 120, 15, 1e5),  # n=80, m_ineq=120, m_eq=15
        (100, 150, 20, 1e5), # n=100, m_ineq=150, m_eq=20
    ]
    
    return problem_sets


if __name__ == '__main__':
    # 示例用法
    generator = QPGenerator(seed=42)
    problem_sets = generate_example_problems()
    problems = generator.generate_problems(problem_sets)
    
    # 保存问题
    python_dir = '../problems/python'
    matlab_dir = '../problems/matlab'
    
    for problem in problems:
        python_file, matlab_file = generator.save_problem(
            problem, python_dir, matlab_dir
        )
        print(f'Generated: {python_file}')