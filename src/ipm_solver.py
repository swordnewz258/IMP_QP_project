"""
纯内点法求解器 (Primal-Dual Interior Point Method)
实现预测-校正方法 (Predictor-Corrector)

修复版本：2026-01-11
主要修复：
1. 鲁棒的初始点生成策略 (Robust Initialization)
2. 线性方程组求解器改为 LU 分解 (移除 Cholesky)
3. 步长计算增加除零保护
"""

import numpy as np
import scipy.linalg as la
import time
from typing import Dict, List, Tuple, Optional

class InteriorPointSolver:
    """
    原始-对偶内点法求解器
    """
    
    def __init__(self, max_iter=200, tol=1e-6, verbose=False):
        """
        初始化求解器
        """
        self.max_iter = max_iter
        self.tol = tol
        self.verbose = verbose
        
        # 迭代历史记录
        self.history = {
            'iter': [],
            'objective': [],
            'primal_residual': [],
            'dual_residual': [],
            'gap': [],
            'mu': [],
            'step_pri': [],
            'step_dual': [],
            'time': []
        }
        
    def solve(self, Q, c, G=None, h=None, A=None, b=None, x0=None):
        """
        求解二次规划问题
        Minimize: 0.5 * x^T Q x + c^T x
        Subject to: Gx <= h
                    Ax = b
        """
        start_time = time.time()
        
        # --- 1. 问题标准化与维度提取 ---
        n = Q.shape[0]
        
        if G is None:
            G = np.zeros((0, n))
            h = np.zeros(0)
        if A is None:
            A = np.zeros((0, n))
            b = np.zeros(0)
            
        m_ineq = G.shape[0]
        m_eq = A.shape[0]
        
        # --- 2. 初始点生成 (关键修复) ---
        # 如果没有提供 x0，计算最小范数解作为起点
        if x0 is None:
            x = self._initial_point(Q, c, G, h, A, b)
        else:
            x = x0.copy()
            
        # 初始化松弛变量 s 和对偶变量 z
        if m_ineq > 0:
            s = h - G @ x
            # 确保 s 严格为正，防止由于不可行导致的算法停滞
            min_s = np.min(s) if len(s) > 0 else 0
            if min_s < 1e-4:
                # 如果 s 有负值或太小，整体平移
                s_shift = -min_s + 1.0 
                s = s + s_shift
            
            # 初始化对偶变量 z
            # [Fix 1] 不要使用 1/m_ineq，这会导致初始 gap 太小，步长受限
            # 使用更稳健的初始值，例如 1.0 或根据 c 的范数调整
            z = np.ones(m_ineq) 
            
            # 也可以使用 Mehrotra 的启发式策略来平衡 s 和 z (这里简化处理，确保足够大)
            # 保持 s 和 z 不至于相差几个数量级
        else:
            s = np.zeros(0)
            z = np.zeros(0)
            
        # 等式约束乘子
        y = np.zeros(m_eq)
            
        # 重置历史
        self.history = {key: [] for key in self.history.keys()}
        
        # --- 3. 主迭代循环 ---
        converged = False
        iter_info = {}
        
        for k in range(self.max_iter):
            iter_start_time = time.time()
            
            # 3.1 计算当前残差
            r_dual, r_pri, r_cent = self._compute_residuals(
                Q, c, G, h, A, b, x, y, z, s
            )
            
            # 3.2 计算统计量
            gap = np.dot(s, z) if m_ineq > 0 else 0.0
            mu = gap / m_ineq if m_ineq > 0 else 0.0
            objective = 0.5 * x.T @ Q @ x + c.T @ x
            
            # 归一化残差用于判断收敛
            pri_res_norm = la.norm(r_pri, np.inf)
            dual_res_norm = la.norm(r_dual, np.inf)
            
            # 3.3 记录历史
            self._record_iteration(
                k, objective, pri_res_norm, dual_res_norm, gap, mu, 
                0.0, 0.0, # 步长稍后更新
                iter_start_time - start_time
            )
            
            # 3.4 检查收敛性
            # 注意：对于二次规划，Gap 需要归一化或者直接判断绝对值
            if (pri_res_norm < self.tol and 
                dual_res_norm < self.tol and 
                gap < self.tol * max(1.0, abs(objective))): # 相对误差判据
                
                converged = True
                iter_info = {'status': 'converged', 'iter': k}
                break
            
            if abs(objective) > 1e10: # 发散保护
                iter_info = {'status': 'diverged', 'iter': k}
                break
                
            # 3.5 预测步骤 (Affine Step)
            # [Fix 2] KKT 求解改为直接求解，不用 Cholesky
            dx_aff, dy_aff, dz_aff, ds_aff = self._solve_kkt(
                Q, G, A, s, z, r_dual, r_pri, r_cent
            )
            
            # 3.6 计算仿射步长
            alpha_aff_pri, alpha_aff_dual = self._compute_step_sizes(
                s, ds_aff, z, dz_aff, 1.0
            )
            
            # 3.7 计算中心化参数 sigma
            if m_ineq > 0:
                mu_aff = np.dot(s + alpha_aff_pri * ds_aff, 
                               z + alpha_aff_dual * dz_aff) / m_ineq
                sigma = (mu_aff / mu) ** 3 if mu > 1e-16 else 0.0
            else:
                sigma = 0.0
                
            # 3.8 校正步骤 (Corrector Step)
            # 构建右端项的修正部分
            if m_ineq > 0:
                r_cent_corr = s * z + ds_aff * dz_aff - sigma * mu * np.ones(m_ineq)
            else:
                r_cent_corr = np.zeros(0)
                
            # 求解校正方向
            dx, dy, dz, ds = self._solve_kkt(
                Q, G, A, s, z, r_dual, r_pri, r_cent_corr
            )
            
            # 3.9 计算最终步长
            # eta 参数稍微小于1，保证始终在可行域内部
            eta = 0.9995
            alpha_pri, alpha_dual = self._compute_step_sizes(
                s, ds, z, dz, eta
            )
            
            # 3.10 更新变量
            x += alpha_pri * dx
            if m_eq > 0:
                y += alpha_dual * dy
            if m_ineq > 0:
                z += alpha_dual * dz
                s += alpha_pri * ds
                
            # 更新历史记录中的步长
            self.history['step_pri'][-1] = alpha_pri
            self.history['step_dual'][-1] = alpha_dual
            
            if self.verbose and k % 10 == 0:
                print(f'Iter {k:3d}: obj={objective:10.5f}, '
                      f'pri={pri_res_norm:8.2e}, '
                      f'dual={dual_res_norm:8.2e}, '
                      f'gap={gap:8.2e}')
        
        # --- 4. 整理结果 ---
        # 再次计算最终指标
        r_dual, r_pri, _ = self._compute_residuals(Q, c, G, h, A, b, x, y, z, s)
        gap = np.dot(s, z) if m_ineq > 0 else 0.0
        objective = 0.5 * x.T @ Q @ x + c.T @ x
        
        result = {
            'x': x, 'y': y, 'z': z, 's': s,
            'objective': objective,
            'primal_residual': la.norm(r_pri, np.inf),
            'dual_residual': la.norm(r_dual, np.inf),
            'gap': gap,
            'converged': converged,
            'iterations': k + 1,
            'solve_time': time.time() - start_time,
            'history': self.history,
            'iter_info': iter_info
        }
        
        return result
    
    def _solve_kkt(self, Q, G, A, s, z, r_dual, r_pri, r_cent_rhs):
        """
        统一的 KKT 系统求解函数 (替代原有的 _build_kkt 和 solve 步骤)
        """
        n = Q.shape[0]
        m_eq = A.shape[0]
        m_ineq = len(s)
        total_size = n + m_eq + 2 * m_ineq
        
        # 1. 构建矩阵 (使用稀疏矩阵会更快，但这里为了清晰用稠密矩阵)
        # KKT 结构:
        # [ Q   A^T   G^T   0 ] [dx]   [ -r_dual ]
        # [ A    0     0    0 ] [dy] = [ -r_pri_eq ]
        # [ G    0     0    I ] [dz]   [ -r_pri_ineq ]
        # [ 0    0     Z    S ] [ds]   [ -r_cent_rhs ]
        
        KKT = np.zeros((total_size, total_size))
        
        # 填充 Q
        KKT[:n, :n] = Q
        
        # 填充 A 和 A^T
        if m_eq > 0:
            KKT[:n, n:n+m_eq] = A.T
            KKT[n:n+m_eq, :n] = A
            
        # 填充 G 和 G^T
        if m_ineq > 0:
            # G^T
            col_z_start = n + m_eq
            col_s_start = n + m_eq + m_ineq
            
            KKT[:n, col_z_start:col_s_start] = G.T
            # G
            KKT[col_z_start:col_s_start, :n] = G
            # I (对应 ds)
            KKT[col_z_start:col_s_start, col_s_start:] = np.eye(m_ineq)
            
            # Z (对应 dz) - 注意这里是对角阵
            row_last_start = col_s_start
            KKT[row_last_start:, col_z_start:col_s_start] = np.diag(s) # 注意: 标准形式是 S*dz + Z*ds
            # S (对应 ds)
            KKT[row_last_start:, col_s_start:] = np.diag(z)

        # 2. 构建右端向量
        rhs = np.zeros(total_size)
        rhs[:n] = -r_dual
        
        if m_eq > 0:
            rhs[n:n+m_eq] = -r_pri[:m_eq] # 等式残差
            
        if m_ineq > 0:
            # 不等式残差部分 (Ax - b 或 Gx+s-h)
            # r_pri 包含了 [r_eq; r_ineq]
            rhs[n+m_eq:n+m_eq+m_ineq] = -r_pri[m_eq:] 
            rhs[n+m_eq+m_ineq:] = -r_cent_rhs

        # 3. 求解
        # [Fix 2] 使用 solve 而不是 cholesky
        try:
            delta = la.solve(KKT, rhs)
        except la.LinAlgError:
            # 正则化策略：如果矩阵奇异，在对角线加微小扰动
            if self.verbose:
                print("Warning: Singular KKT matrix, adding regularization.")
            reg = 1e-7
            KKT += reg * np.eye(total_size)
            delta = la.solve(KKT, rhs)
            
        # 4. 提取分量
        dx = delta[:n]
        dy = delta[n:n+m_eq] if m_eq > 0 else np.zeros(0)
        
        if m_ineq > 0:
            dz = delta[n+m_eq:n+m_eq+m_ineq]
            ds = delta[n+m_eq+m_ineq:]
        else:
            dz = np.zeros(0)
            ds = np.zeros(0)
            
        return dx, dy, dz, ds

    def _initial_point(self, Q, c, G, h, A, b):
        """计算最小二乘初始点"""
        n = Q.shape[0]
        # 简单策略：求解 min ||x||^2 s.t. Ax=b (如果有 A)
        # 或者直接返回 0
        if A.shape[0] > 0:
            try:
                # x = A' * (AA')^-1 * b
                x = A.T @ la.solve(A @ A.T, b)
            except:
                x = np.zeros(n)
        else:
            x = np.zeros(n)
        return x
    
    def _compute_residuals(self, Q, c, G, h, A, b, x, y, z, s):
        """计算 KKT 残差"""
        # 1. 对偶残差: Qx + c + A^T y + G^T z = 0
        r_dual = Q @ x + c
        if len(y) > 0:
            r_dual += A.T @ y
        if len(z) > 0:
            r_dual += G.T @ z
            
        # 2. 原始残差: 
        # r_eq = Ax - b
        # r_ineq = Gx + s - h
        r_pri_eq = np.zeros(0)
        if len(y) > 0:
            r_pri_eq = A @ x - b
            
        r_pri_ineq = np.zeros(0)
        if len(z) > 0:
            r_pri_ineq = G @ x + s - h
            
        r_pri = np.concatenate([r_pri_eq, r_pri_ineq])
        
        # 3. 互补松弛残差: sz = 0 (实际上计算 sz - mu)
        r_cent = np.zeros(0)
        if len(s) > 0:
            r_cent = s * z # 这里只计算乘积，减去 mu 在外部做
            
        return r_dual, r_pri, r_cent
    
    def _compute_step_sizes(self, s, ds, z, dz, eta=0.9995):
        """
        计算保持非负性的最大步长
        s + alpha * ds >= 0  =>  alpha <= -s/ds (仅当 ds < 0)
        """
        if len(s) == 0:
            return 1.0, 1.0
            
        # 原始步长
        alpha_pri = 1.0
        # [Fix 3] 增加阈值检测，避免除以极其接近 0 的数
        neg_idx_s = ds < -1e-12 
        if np.any(neg_idx_s):
            ratios = -s[neg_idx_s] / ds[neg_idx_s]
            alpha_pri = min(1.0, np.min(ratios))
            
        # 对偶步长
        alpha_dual = 1.0
        neg_idx_z = dz < -1e-12
        if np.any(neg_idx_z):
            ratios = -z[neg_idx_z] / dz[neg_idx_z]
            alpha_dual = min(1.0, np.min(ratios))
            
        return alpha_pri * eta, alpha_dual * eta
    
    def _record_iteration(self, iter_idx, obj, pri_res, dual_res, gap, mu, step_p, step_d, t):
        self.history['iter'].append(iter_idx)
        self.history['objective'].append(obj)
        self.history['primal_residual'].append(pri_res)
        self.history['dual_residual'].append(dual_res)
        self.history['gap'].append(gap)
        self.history['mu'].append(mu)
        self.history['step_pri'].append(step_p)
        self.history['step_dual'].append(step_d)
        self.history['time'].append(t)


def test_solver():
    """测试求解器"""
    np.random.seed(42)
    n = 20
    m_ineq = 30
    m_eq = 5
    
    # 构造正定 Q
    Q = np.random.randn(n, n)
    Q = Q.T @ Q + 0.1 * np.eye(n)
    c = np.random.randn(n)
    
    # 约束
    G = np.random.randn(m_ineq, n)
    h = np.random.rand(m_ineq) + 1.0 # 保证可行域较大
    A = np.random.randn(m_eq, n)
    b = np.random.randn(m_eq)
    
    solver = InteriorPointSolver(verbose=True)
    res = solver.solve(Q, c, G, h, A, b)
    
    print("\n求解结束:")
    print(f"状态: {'收敛' if res['converged'] else '未收敛'}")
    print(f"目标值: {res['objective']:.4f}")
    print(f"迭代次数: {res['iterations']}")
    print(f"时间: {res['solve_time']:.4f}s")

if __name__ == '__main__':
    test_solver()