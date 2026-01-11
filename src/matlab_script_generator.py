"""
MATLAB脚本生成器
生成用于在MATLAB中运行quadprog的脚本（修复结构体版本）
"""

import os
import numpy as np
from typing import List, Dict, Optional
import glob


class MatlabScriptGenerator:
    """
    生成MATLAB求解脚本（修复结构体版本）
    """
    
    def __init__(self, matlab_problems_dir='../problems/matlab',
                 output_dir='../results/matlab_results'):
        """
        初始化生成器
        
        参数:
        matlab_problems_dir: MATLAB问题文件目录
        output_dir: 输出目录
        """
        self.matlab_problems_dir = matlab_problems_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def generate_solver_script(self, script_name='run_matlab_qp.m'):
        """
        生成MATLAB求解脚本（修复结构体版本）
        
        参数:
        script_name: 脚本文件名
        
        返回:
        script_path: 脚本文件路径
        """
        script_path = os.path.join(self.output_dir, script_name)
        
        # 获取问题文件列表
        problem_files = self._get_problem_files()
        
        # 生成脚本内容
        script_content = self._create_matlab_script(problem_files)
        
        # 写入脚本文件
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
            
        print(f"MATLAB求解脚本已生成: {script_path}")
        
        # 生成示例调用脚本
        self._generate_example_runner()
        
        return script_path
    
    def _get_problem_files(self) -> List[str]:
        """
        获取问题文件列表
        
        返回:
        问题文件路径列表
        """
        if os.path.exists(self.matlab_problems_dir):
            # 获取所有.mat文件
            mat_files = glob.glob(os.path.join(self.matlab_problems_dir, '*.mat'))
            
            # 按问题维度排序
            def get_problem_dimension(filepath):
                """从文件名提取问题维度"""
                filename = os.path.basename(filepath)
                # 匹配 n= 后面的数字
                import re
                match = re.search(r'n(\d+)_', filename)
                return int(match.group(1)) if match else 0
            
            # 按维度排序
            mat_files.sort(key=get_problem_dimension)
            
            return mat_files
        else:
            print(f"警告: MATLAB问题目录不存在: {self.matlab_problems_dir}")
            return []
    
    def _create_matlab_script(self, problem_files: List[str]) -> str:
        """
        创建MATLAB脚本内容（修复结构体版本）
        
        参数:
        problem_files: 问题文件路径列表
        
        返回:
        MATLAB脚本内容
        """
        # 转换文件路径为MATLAB格式
        matlab_problem_files = []
        for file_path in problem_files:
            # 转换为MATLAB路径格式（使用正斜杠）
            matlab_path = file_path.replace('\\', '/')
            matlab_problem_files.append(f"    '../{matlab_path}'")
        
        problem_files_str = ',\n'.join(matlab_problem_files) if matlab_problem_files else "'../../problems/matlab/example.mat'"
        
        script = f"""%% MATLAB Quadratic Programming Solver (Fixed Struct Version)
% 此脚本使用MATLAB的quadprog函数求解二次规划问题
% 修复内容：解决了 "不同结构体之间进行下标赋值" 的错误
% 核心改动：使用 explicit template (显式模板) 进行结构体预分配

clear; close all; clc;

%% 1. 配置
% 设置求解器选项
options = optimoptions('quadprog', ...
    'Algorithm', 'interior-point-convex', ...
    'Display', 'off', ...                     
    'OptimalityTolerance', 1e-6, ...
    'ConstraintTolerance', 1e-6, ...
    'MaxIterations', 200, ...
    'StepTolerance', 1e-10);

% 输出目录
output_dir = './results/matlab_results';
if ~exist(output_dir, 'dir')
    mkdir(output_dir);
end
output_file = fullfile(output_dir, 'quadprog_results.xlsx');

%% 2. 问题文件列表
problem_files_all = {{
{problem_files_str}
}};

% 验证文件存在性
problem_files = {{}};
for i = 1:length(problem_files_all)
    if exist(problem_files_all{{i}}, 'file')
        problem_files{{end+1}} = problem_files_all{{i}};
    else
        fprintf('警告: 文件不存在: %s\\n', problem_files_all{{i}});
    end
end

if isempty(problem_files)
    error('没有找到任何问题文件！');
end
fprintf('找到 %d 个问题文件，准备开始求解...\\n', length(problem_files));

%% 3. 结构体初始化 (关键修复)
% 定义标准结果模板，确保所有字段顺序和名称一致
result_template = struct(...
    'problem_file', '', ...
    'n', NaN, ...
    'm_ineq', 0, ...
    'm_eq', 0, ...
    'x', [], ...
    'objective', NaN, ...
    'exitflag', -1, ...
    'iterations', 0, ...
    'solve_time', NaN, ...
    'ineq_violation', NaN, ...
    'eq_violation', NaN, ...
    'dual_gap', NaN, ...
    'converged', false, ...
    'message', '初始化');

% 使用模板预分配结构体数组
% repmat 确保 results 数组的每个元素都拥有和 template 完全相同的字段结构
results = repmat(result_template, length(problem_files), 1);

%% 4. 循环求解
for prob_idx = 1:length(problem_files)
    problem_file = problem_files{{prob_idx}};
    [~, fileName, ~] = fileparts(problem_file);
    
    fprintf('正在求解 [%d/%d]: %s ... ', prob_idx, length(problem_files), fileName);
    
    % 使用模板初始化当前结果变量
    res = result_template;
    res.problem_file = problem_file;
    
    try
        % 加载数据
        data = load(problem_file);
        
        Q = data.Q;
        c = data.c(:); % 强制列向量
        
        % 提取约束
        if isfield(data, 'G') && ~isempty(data.G), G = data.G; h = data.h(:); else, G = []; h = []; end
        if isfield(data, 'A') && ~isempty(data.A), A = data.A; b = data.b(:); else, A = []; b = []; end
        
        res.n = size(Q, 1);
        res.m_ineq = size(G, 1);
        res.m_eq = size(A, 1);
        
        % 求解
        t_start = tic;
        [x, fval, exitflag, output, lambda] = ...
            quadprog(Q, c, G, h, A, b, [], [], [], options);
        res.solve_time = toc(t_start);
        
        % 记录结果
        res.x = x(:); % 强制列向量
        res.objective = fval;
        res.exitflag = exitflag;
        res.iterations = output.iterations;
        res.message = output.message;
        res.converged = (exitflag == 1);
        
        % 计算指标
        if ~isempty(G) && ~isempty(x)
            v = G * x - h;
            res.ineq_violation = max(0, max(v(:))); 
        else
            res.ineq_violation = 0;
        end
        
        if ~isempty(A) && ~isempty(x)
            v = abs(A * x - b);
            res.eq_violation = max(v(:));
        else
            res.eq_violation = 0;
        end
        
        % 对偶间隙估算
        if ~isempty(lambda) && res.converged
            try
                dual_obj = 0;
                if ~isempty(lambda.ineqlin) && ~isempty(h), dual_obj = dual_obj - lambda.ineqlin(:)' * h(:); end
                if ~isempty(lambda.eqlin) && ~isempty(b), dual_obj = dual_obj - lambda.eqlin(:)' * b(:); end
                res.dual_gap = abs(fval - dual_obj);
            catch
                res.dual_gap = NaN;
            end
        end
        
        fprintf('完成 (Iter: %d, Obj: %.4f)\\n', res.iterations, fval);
        
        % 保存详细 .mat 结果
        problem_result_file = fullfile(output_dir, sprintf('problem_%d_details.mat', prob_idx));
        save(problem_result_file, 'x', 'fval', 'exitflag', 'output', 'lambda', 'res');
        
    catch ME
        fprintf('失败: %s\\n', ME.message);
        res.message = ME.message;
    end
    
    % 赋值回主数组 (此时 res 和 results(prob_idx) 结构完全一致，不会报错)
    results(prob_idx) = res;
end

%% 5. 生成汇总表格
fprintf('\\n正在生成汇总表格...\\n');

summary_table = table();
summary_table.Problem = {{results.problem_file}}';
summary_table.n = [results.n]';
summary_table.m_ineq = [results.m_ineq]';
summary_table.m_eq = [results.m_eq]';
summary_table.Objective = [results.objective]';
summary_table.Time_sec = [results.solve_time]';
summary_table.Iterations = [results.iterations]';
summary_table.ExitFlag = [results.exitflag]';
summary_table.Converged = [results.converged]';
summary_table.Ineq_Violation = [results.ineq_violation]';
summary_table.Eq_Violation = [results.eq_violation]';

% 显示简要结果
disp('=== 求解结果摘要 ===');
disp(summary_table(:, {{'Problem', 'n', 'Objective', 'Time_sec', 'Converged'}}));

%% 6. 保存结果到Excel
try
    % Sheet 1: 汇总
    writetable(summary_table, output_file, 'Sheet', 'Quadprog_Results');
    
    % Sheet 2: 详细解向量 (使用矩阵方法构建，比动态Table更稳定)
    max_n = max([results.n]);
    if isnan(max_n), max_n = 0; end
    
    if max_n > 0
        % 预分配解矩阵
        x_matrix = NaN(length(results), max_n);
        for i = 1:length(results)
            if ~isempty(results(i).x)
                len = min(length(results(i).x), max_n);
                x_matrix(i, 1:len) = results(i).x(1:len)';
            end
        end
        
        x_table = array2table(x_matrix);
        x_table.Properties.VariableNames = arrayfun(@(i) sprintf('x%d', i), 1:max_n, 'UniformOutput', false);
        detailed_table = [summary_table(:, {{'Problem', 'n', 'Objective'}}), x_table];
        
        writetable(detailed_table, output_file, 'Sheet', 'Detailed_Solutions');
    end
    
    % Sheet 3: 统计信息
    valid_mask = [results.converged] & [results.solve_time] > 0;
    if any(valid_mask)
        times = [results(valid_mask).solve_time];
        iters = [results(valid_mask).iterations];
        
        stats_table = table(...
            length(results), sum(valid_mask), sum(valid_mask)/length(results)*100, ...
            mean(times), std(times), min(times), max(times), ...
            mean(iters), ...
            'VariableNames', {{'Total', 'Converged', 'Rate_Pct', 'Time_Mean', 'Time_Std', 'Time_Min', 'Time_Max', 'Iter_Mean'}});
        writetable(stats_table, output_file, 'Sheet', 'Statistics');
    end
    
    fprintf('所有结果已保存至: %s\\n', output_file);
catch ME
    fprintf('Excel保存失败: %s\\n', ME.message);
end

%% 7. 绘图分析
if length(results) > 1
    try
        figure('Position', [100, 100, 1000, 600], 'Name', 'Performance Analysis');
        
        n_vals = [results.n];
        t_vals = [results.solve_time];
        conv_mask = [results.converged];
        
        subplot(1, 2, 1);
        if any(conv_mask)
            scatter(n_vals(conv_mask), t_vals(conv_mask), 80, 'filled', 'b');
            xlabel('Problem Dimension (n)');
            ylabel('Solve Time (s)');
            title('Time vs Dimension');
            grid on;
        else
            text(0.5, 0.5, 'No Converged Solutions');
        end
        
        subplot(1, 2, 2);
        pie([sum(conv_mask), sum(~conv_mask)], {{'Converged', 'Failed'}});
        title('Convergence Status');
        
        plot_file = fullfile(output_dir, 'performance_plots.png');
        saveas(gcf, plot_file);
        fprintf('性能图表已保存。\\n');
    catch ME
        fprintf('绘图失败: %s\\n', ME.message);
    end
end

%% 8. 保存MATLAB数据文件（可选）
% 保存完整的MATLAB数据结构
matlab_data_file = fullfile(output_dir, 'all_results.mat');
save(matlab_data_file, 'results', 'summary_table', 'problem_files');

fprintf('\\n=== MATLAB求解完成 ===\\n');
fprintf('结果文件位置:\\n');
fprintf('  Excel汇总: %s\\n', output_file);
fprintf('  MATLAB数据: %s\\n', matlab_data_file);
"""
        
        return script
    
    def generate_comparison_script(self, python_results_dir: Optional[str] = None,
                                  script_name: str = 'compare_results.m') -> str:
        """
        生成MATLAB结果比较脚本
        
        参数:
        python_results_dir: Python结果目录（Excel文件）
        script_name: 脚本文件名
        
        返回:
        script_path: 脚本文件路径
        """
        script_path = os.path.join(self.output_dir, script_name)
        
        if python_results_dir is None:
            python_results_dir = '../results/python_results'
        
        script_content = self._create_comparison_script(python_results_dir)
        
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
            
        print(f"MATLAB比较脚本已生成: {script_path}")
        return script_path
    
    def _create_comparison_script(self, python_results_dir: str) -> str:
        """
        创建MATLAB比较脚本内容
        """
        script = f"""%% MATLAB与Python结果比较脚本 (修复版本)
% 此脚本比较MATLAB的quadprog和Python内点法的结果
% 修复了结构体相关的错误

clear; close all; clc;

%% 1. 配置
% 文件路径
matlab_results_dir = './results/matlab_results';
python_results_dir = '{python_results_dir}';

% 输出目录
comparison_dir = './results/comparison';
if ~exist(comparison_dir, 'dir')
    mkdir(comparison_dir);
end

%% 2. 加载MATLAB结果
fprintf('加载MATLAB结果...\\n');
matlab_summary_file = fullfile(matlab_results_dir, 'quadprog_results.xlsx');
if exist(matlab_summary_file, 'file')
    matlab_summary = readtable(matlab_summary_file, 'Sheet', 'Quadprog_Results');
    fprintf('已加载MATLAB结果，共%d条记录\\n', height(matlab_summary));
else
    error('MATLAB结果文件不存在: %s', matlab_summary_file);
end

%% 3. 加载Python结果
fprintf('加载Python结果...\\n');
python_summary_files = dir(fullfile(python_results_dir, '*.xlsx'));
python_summary = table();

if isempty(python_summary_files)
    fprintf('警告: 未找到Python结果文件\\n');
else
    for i = 1:length(python_summary_files)
        python_file = fullfile(python_results_dir, python_summary_files(i).name);
        try
            % 尝试读取Summary工作表
            python_data = readtable(python_file, 'Sheet', 'Summary');
            if isempty(python_summary)
                python_summary = python_data;
            else
                python_summary = [python_summary; python_data];
            end
            fprintf('已加载: %s\\n', python_summary_files(i).name);
        catch ME
            fprintf('无法读取工作表 "Summary" 从文件: %s\\n', python_summary_files(i).name);
            fprintf('错误信息: %s\\n', ME.message);
        end
    end
end

%% 4. 结果匹配与比较
if ~isempty(python_summary) && ~isempty(matlab_summary)
    fprintf('\\n开始结果匹配与比较...\\n');
    
    % 初始化比较结果结构体
    comparison_template = struct(...
        'Problem_ID', {{}}, ...
        'n', NaN, ...
        'm_ineq', 0, ...
        'm_eq', 0, ...
        'Objective_Matlab', NaN, ...
        'Objective_Python', NaN, ...
        'Time_Matlab', NaN, ...
        'Time_Python', NaN, ...
        'Iterations_Matlab', 0, ...
        'Iterations_Python', 0, ...
        'Converged_Matlab', false, ...
        'Converged_Python', false);
    
    comparisons = repmat(comparison_template, 0, 1);
    
    % 匹配问题
    for i = 1:height(matlab_summary)
        matlab_row = matlab_summary(i, :);
        matlab_problem_file = matlab_row.Problem{{i}};
        
        % 从文件名提取问题标识
        [~, filename, ~] = fileparts(matlab_problem_file);
        
        % 在Python结果中查找匹配问题
        python_match_idx = [];
        for j = 1:height(python_summary)
            python_row = python_summary(j, :);
            
            % 检查问题ID或文件名匹配
            if ismember('Problem_ID', python_row.Properties.VariableNames)
                python_id = python_row.Problem_ID;
                if contains(filename, num2str(python_id))
                    python_match_idx = j;
                    break;
                end
            end
            
            % 检查维度匹配
            if ismember('Dimension_n', python_row.Properties.VariableNames)
                if python_row.Dimension_n == matlab_row.n
                    python_match_idx = j;
                    break;
                end
            end
        end
        
        if ~isempty(python_match_idx)
            python_row = python_summary(python_match_idx, :);
            
            % 创建比较条目
            comp = comparison_template;
            comp.Problem_ID = filename;
            comp.n = matlab_row.n;
            comp.m_ineq = matlab_row.m_ineq;
            comp.m_eq = matlab_row.m_eq;
            comp.Objective_Matlab = matlab_row.Objective;
            comp.Time_Matlab = matlab_row.Time_sec;
            comp.Iterations_Matlab = matlab_row.Iterations;
            comp.Converged_Matlab = matlab_row.Converged;
            
            % 提取Python结果
            if ismember('Objective_Value', python_row.Properties.VariableNames)
                comp.Objective_Python = python_row.Objective_Value;
            elseif ismember('Objective', python_row.Properties.VariableNames)
                comp.Objective_Python = python_row.Objective;
            end
            
            if ismember('Solve_Time_sec', python_row.Properties.VariableNames)
                comp.Time_Python = python_row.Solve_Time_sec;
            elseif ismember('Time_sec', python_row.Properties.VariableNames)
                comp.Time_Python = python_row.Time_sec;
            end
            
            if ismember('Iterations', python_row.Properties.VariableNames)
                comp.Iterations_Python = python_row.Iterations;
            end
            
            if ismember('Converged', python_row.Properties.VariableNames)
                comp.Converged_Python = python_row.Converged;
            end
            
            comparisons = [comparisons; comp];
        end
    end
    
    fprintf('成功匹配 %d 个问题\\n', length(comparisons));
    
    %% 5. 生成比较表格
    if ~isempty(comparisons)
        fprintf('生成比较表格...\\n');
        
        % 转换为表格
        comparison_table = struct2table(comparisons);
        
        % 计算差异
        comparison_table.Objective_AbsDiff = abs(comparison_table.Objective_Matlab - comparison_table.Objective_Python);
        comparison_table.Objective_RelDiff = comparison_table.Objective_AbsDiff ./ max(abs(comparison_table.Objective_Matlab), abs(comparison_table.Objective_Python));
        comparison_table.Objective_RelDiff(isnan(comparison_table.Objective_RelDiff)) = 0;
        
        comparison_table.Time_Ratio = comparison_table.Time_Python ./ comparison_table.Time_Matlab;
        comparison_table.Time_Ratio(isinf(comparison_table.Time_Ratio)) = NaN;
        
        comparison_table.Iterations_Ratio = comparison_table.Iterations_Python ./ comparison_table.Iterations_Matlab;
        comparison_table.Iterations_Ratio(isinf(comparison_table.Iterations_Ratio)) = NaN;
        
        comparison_table.Both_Converged = comparison_table.Converged_Matlab & comparison_table.Converged_Python;
        
        %% 6. 保存比较结果
        comparison_file = fullfile(comparison_dir, 'matlab_python_comparison.xlsx');
        writetable(comparison_table, comparison_file, 'Sheet', 'Comparison');
        
        fprintf('比较结果已保存: %s\\n', comparison_file);
        
        %% 7. 统计分析
        fprintf('\\n=== 统计分析 ===\\n');
        
        % 目标函数差异
        obj_diffs = comparison_table.Objective_AbsDiff(~isnan(comparison_table.Objective_AbsDiff));
        obj_rel_diffs = comparison_table.Objective_RelDiff(~isnan(comparison_table.Objective_RelDiff));
        
        fprintf('目标函数绝对差异:\\n');
        fprintf('  平均值: %.2e\\n', mean(obj_diffs));
        fprintf('  标准差: %.2e\\n', std(obj_diffs));
        fprintf('  最大值: %.2e\\n', max(obj_diffs));
        fprintf('  最小值: %.2e\\n', min(obj_diffs));
        fprintf('\\n');
        
        fprintf('目标函数相对差异:\\n');
        fprintf('  平均值: %.2e\\n', mean(obj_rel_diffs));
        fprintf('  标准差: %.2e\\n', std(obj_rel_diffs));
        fprintf('  最大值: %.2e\\n', max(obj_rel_diffs));
        fprintf('\\n');
        
        % 求解时间比较
        time_ratios = comparison_table.Time_Ratio(~isnan(comparison_table.Time_Ratio));
        if ~isempty(time_ratios)
            fprintf('求解时间比 (Python/MATLAB):\\n');
            fprintf('  平均值: %.3f\\n', mean(time_ratios));
            fprintf('  标准差: %.3f\\n', std(time_ratios));
            fprintf('  Python更快 (<1): %d/%d\\n', sum(time_ratios < 1), length(time_ratios));
            fprintf('  MATLAB更快 (>1): %d/%d\\n', sum(time_ratios > 1), length(time_ratios));
            fprintf('\\n');
        end
        
        % 收敛性比较
        fprintf('收敛性比较:\\n');
        fprintf('  MATLAB收敛: %d/%d\\n', sum(comparison_table.Converged_Matlab), height(comparison_table));
        fprintf('  Python收敛: %d/%d\\n', sum(comparison_table.Converged_Python), height(comparison_table));
        fprintf('  两者都收敛: %d/%d\\n', sum(comparison_table.Both_Converged), height(comparison_table));
        
        %% 8. 可视化比较
        try
            fprintf('\\n生成可视化图表...\\n');
            
            figure('Position', [100, 100, 1200, 800], 'Name', 'MATLAB vs Python Comparison');
            
            % 子图1: 目标函数值比较
            subplot(2, 3, 1);
            scatter(comparison_table.Objective_Matlab, comparison_table.Objective_Python, 50, 'filled');
            hold on;
            x_lims = xlim;
            y_lims = ylim;
            lims = [min([x_lims(1), y_lims(1)]), max([x_lims(2), y_lims(2)])];
            plot(lims, lims, 'r--', 'LineWidth', 1.5);
            xlabel('MATLAB Objective');
            ylabel('Python Objective');
            title('Objective Value Comparison');
            grid on;
            axis equal;
            
            % 子图2: 求解时间比较
            subplot(2, 3, 2);
            bar_data = [comparison_table.Time_Matlab, comparison_table.Time_Python]';
            bar(bar_data);
            xlabel('Problem Index');
            ylabel('Solve Time (s)');
            title('Solve Time Comparison');
            legend({{'MATLAB', 'Python'}}, 'Location', 'best');
            grid on;
            
            % 子图3: 时间比分布
            subplot(2, 3, 3);
            histogram(time_ratios, 15);
            xlabel('Time Ratio (Python/MATLAB)');
            ylabel('Frequency');
            title('Time Ratio Distribution');
            grid on;
            
            % 子图4: 迭代次数比较
            subplot(2, 3, 4);
            scatter(comparison_table.Iterations_Matlab, comparison_table.Iterations_Python, 50, 'filled');
            hold on;
            x_lims = xlim;
            y_lims = ylim;
            lims = [min([x_lims(1), y_lims(1)]), max([x_lims(2), y_lims(2)])];
            plot(lims, lims, 'r--', 'LineWidth', 1.5);
            xlabel('MATLAB Iterations');
            ylabel('Python Iterations');
            title('Iterations Comparison');
            grid on;
            axis equal;
            
            % 子图5: 相对差异分布
            subplot(2, 3, 5);
            histogram(obj_rel_diffs, 15);
            xlabel('Relative Objective Difference');
            ylabel('Frequency');
            title('Objective Difference Distribution');
            grid on;
            
            % 子图6: 收敛状态矩阵
            subplot(2, 3, 6);
            conv_matrix = [...
                sum(comparison_table.Converged_Matlab & comparison_table.Converged_Python), ...
                sum(comparison_table.Converged_Matlab & ~comparison_table.Converged_Python); ...
                sum(~comparison_table.Converged_Matlab & comparison_table.Converged_Python), ...
                sum(~comparison_table.Converged_Matlab & ~comparison_table.Converged_Python)];
            
            imagesc(conv_matrix);
            colorbar;
            colormap(parula);
            xticks([1, 2]);
            yticks([1, 2]);
            xticklabels({{'Python Yes', 'Python No'}});
            yticklabels({{'MATLAB Yes', 'MATLAB No'}});
            title('Convergence Status Matrix');
            
            % 添加数值标签
            textStrings = num2str(conv_matrix(:), '%d');
            textStrings = strtrim(cellstr(textStrings));
            [x, y] = meshgrid(1:2, 1:2);
            text(x(:), y(:), textStrings(:), ...
                'HorizontalAlignment', 'center', ...
                'Color', 'white', 'FontWeight', 'bold');
            
            % 保存图表
            comparison_plot_file = fullfile(comparison_dir, 'comparison_plots.png');
            saveas(gcf, comparison_plot_file);
            fprintf('比较图表已保存: %s\\n', comparison_plot_file);
            
        catch ME
            fprintf('可视化生成失败: %s\\n', ME.message);
        end
        
    else
        fprintf('没有匹配的问题进行比较\\n');
    end
    
else
    fprintf('无法进行结果比较，数据不足\\n');
end

fprintf('\\n=== 比较分析完成 ===\\n');
"""
        
        return script
    
    def _generate_example_runner(self):
        """
        生成示例运行脚本
        """
        example_script = """%% 示例：如何运行QP求解器
% 此脚本演示如何使用生成的MATLAB求解器

clear; close all; clc;

%% 方法1：直接运行求解脚本
fprintf('方法1：运行完整求解脚本\\n');
fprintf('在命令行输入: run_matlab_qp\\n\\n');

%% 方法2：分段运行
fprintf('方法2：分段运行\\n');
fprintf('1. 首先确保在正确目录: cd scripts\\n');
fprintf('2. 运行主脚本: run_matlab_qp\\n');
fprintf('3. 查看结果: open ./results/matlab_results/quadprog_results.xlsx\\n\\n');

%% 方法3：从Python调用MATLAB（需要MATLAB引擎）
fprintf('方法3：从Python调用MATLAB\\n');
fprintf('在Python中:\\n');
fprintf('import matlab.engine\\n');
fprintf('eng = matlab.engine.start_matlab()\\n');
fprintf('eng.cd("scripts")\\n');
fprintf('eng.run_matlab_qp(nargout=0)\\n');
fprintf('eng.quit()\\n');

%% 注意事项
fprintf('\\n注意事项:\\n');
fprintf('1. 确保MATLAB问题文件存在: ../problems/matlab/*.mat\\n');
fprintf('2. 确保有足够的磁盘空间保存结果\\n');
fprintf('3. 求解大规模问题可能需要较长时间\\n');
fprintf('4. 结果将保存到: ./results/matlab_results/\\n');
"""
        
        example_path = os.path.join(self.output_dir, 'how_to_run.m')
        with open(example_path, 'w', encoding='utf-8') as f:
            f.write(example_script)
        
        print(f"示例运行脚本已生成: {example_path}")
    
    def generate_all_scripts(self):
        """
        生成所有MATLAB脚本
        """
        print("生成所有MATLAB脚本...")
        
        # 生成求解脚本
        solver_script = self.generate_solver_script('run_matlab_qp.m')
        
        # 生成比较脚本
        comparison_script = self.generate_comparison_script(
            python_results_dir='../results/python_results',
            script_name='compare_results.m'
        )
        
        # 生成测试脚本
        test_script = self._generate_test_script()
        
        print(f"\n所有MATLAB脚本已生成:")
        print(f"1. 求解脚本: {solver_script}")
        print(f"2. 比较脚本: {comparison_script}")
        print(f"3. 测试脚本: {test_script}")
        print(f"4. 示例脚本: {os.path.join(self.output_dir, 'how_to_run.m')}")
        
        return solver_script, comparison_script, test_script
    
    def _generate_test_script(self):
        """
        生成测试脚本，用于验证MATLAB环境
        """
        script = """%% MATLAB环境测试脚本
% 测试MATLAB环境是否适合运行QP求解器

clear; close all; clc;

fprintf('=== MATLAB环境测试 ===\\n\\n');

%% 1. 检查MATLAB版本
fprintf('1. 检查MATLAB版本:\\n');
ver_info = ver('MATLAB');
fprintf('   版本: %s\\n', ver_info.Version);
fprintf('   发布日期: %s\\n', ver_info.Release);
fprintf('\\n');

%% 2. 检查必要工具箱
fprintf('2. 检查必要工具箱:\\n');
required_toolboxes = {'Optimization Toolbox', 'Statistics and Machine Learning Toolbox'};

for i = 1:length(required_toolboxes)
    tb = required_toolboxes{i};
    if any(strcmp({ver.Name}, tb))
        fprintf('   ✓ %s 已安装\\n', tb);
    else
        fprintf('   ✗ %s 未安装\\n', tb);
    end
end
fprintf('\\n');

%% 3. 测试优化函数
fprintf('3. 测试优化函数:\\n');
try
    % 创建一个简单的QP问题
    H = [1, -1; -1, 2];
    f = [-2; -6];
    A = [1, 1; -1, 2; 2, 1];
    b = [2; 2; 3];
    lb = [0; 0];
    
    options = optimoptions('quadprog', 'Display', 'off');
    [x, fval, exitflag] = quadprog(H, f, A, b, [], [], lb, [], [], options);
    
    if exitflag == 1
        fprintf('   ✓ quadprog函数工作正常\\n');
        fprintf('   测试问题结果:\\n');
        fprintf('     解: x = [%.4f, %.4f]\\n', x(1), x(2));
        fprintf('     目标值: %.4f\\n', fval);
    else
        fprintf('   ✗ quadprog求解失败 (exitflag = %d)\\n', exitflag);
    end
catch ME
    fprintf('   ✗ quadprog测试失败: %s\\n', ME.message);
end
fprintf('\\n');

%% 4. 测试文件操作
fprintf('4. 测试文件操作:\\n');
test_dir = './test_temp';
if ~exist(test_dir, 'dir')
    mkdir(test_dir);
    fprintf('   ✓ 创建目录成功\\n');
else
    fprintf('   ✓ 目录已存在\\n');
end

% 测试文件读写
test_file = fullfile(test_dir, 'test_data.mat');
test_data = struct('test', 1, 'value', pi);
save(test_file, 'test_data');
if exist(test_file, 'file')
    fprintf('   ✓ 文件保存成功\\n');
    
    loaded_data = load(test_file);
    if isequal(loaded_data.test_data, test_data)
        fprintf('   ✓ 文件加载成功\\n');
    end
end

% 清理测试文件
delete(test_file);
rmdir(test_dir);
fprintf('   ✓ 清理测试文件\\n');
fprintf('\\n');

%% 5. 测试Excel读写（需要Windows或适当配置）
fprintf('5. 测试Excel读写:\\n');
try
    test_excel_file = './test_temp.xlsx';
    test_table = table([1;2;3], {'A';'B';'C'}, 'VariableNames', {'ID', 'Name'});
    writetable(test_table, test_excel_file);
    
    if exist(test_excel_file, 'file')
        fprintf('   ✓ Excel写入成功\\n');
        
        loaded_table = readtable(test_excel_file);
        if height(loaded_table) == 3
            fprintf('   ✓ Excel读取成功\\n');
        end
    end
    
    delete(test_excel_file);
    fprintf('   ✓ 清理Excel测试文件\\n');
catch ME
    fprintf('   ✗ Excel测试失败: %s\\n', ME.message);
    fprintf('   注意: 在Linux/macOS上可能需要安装额外的库\\n');
end
fprintf('\\n');

%% 6. 性能测试
fprintf('6. 性能测试:\\n');
try
    % 测试矩阵运算性能
    n = 500;
    A = randn(n);
    B = randn(n);
    
    tic;
    C = A * B;
    matmul_time = toc;
    
    fprintf('   矩阵乘法 (%d×%d): %.4f 秒\\n', n, n, matmul_time);
    
    % 测试求解小规模QP
    n_small = 10;
    H = randn(n_small);
    H = H' * H + eye(n_small);
    f = randn(n_small, 1);
    
    tic;
    x = quadprog(H, f, [], [], [], [], [], [], [], options);
    qp_time = toc;
    
    fprintf('   QP求解 (n=%d): %.4f 秒\\n', n_small, qp_time);
    
catch ME
    fprintf('   性能测试失败: %s\\n', ME.message);
end
fprintf('\\n');

%% 总结
fprintf('=== 测试完成 ===\\n');
fprintf('如果所有测试都通过，您的MATLAB环境适合运行QP求解器。\\n');
fprintf('如果有失败的测试，请参考错误信息进行修复。\\n');
"""
        
        test_script_path = os.path.join(self.output_dir, 'test_matlab_env.m')
        with open(test_script_path, 'w', encoding='utf-8') as f:
            f.write(script)
        
        print(f"测试脚本已生成: {test_script_path}")
        return test_script_path


def test_generator():
    """
    测试脚本生成器
    """
    print("测试MATLAB脚本生成器...")
    
    # 创建测试目录
    test_dir = './test_matlab_scripts_fixed'
    os.makedirs(test_dir, exist_ok=True)
    
    # 创建生成器
    generator = MatlabScriptGenerator(
        matlab_problems_dir='./test_problems',
        output_dir=test_dir
    )
    
    # 创建测试问题目录
    test_problems_dir = './test_problems'
    os.makedirs(test_problems_dir, exist_ok=True)
    
    # 创建几个测试的.mat文件（模拟真实生成的问题）
    import scipy.io as sio
    for i in range(3):
        n = 5 + i * 3
        Q = np.random.randn(n, n)
        Q = Q.T @ Q + np.eye(n)
        c = np.random.randn(n)
        G = np.random.randn(3, n)
        h = np.random.randn(3) + 1.0
        A = np.random.randn(2, n)
        b = np.random.randn(2)
        
        problem_file = os.path.join(test_problems_dir, f'qp_n{n}_m3_eq2_seed{i+1}.mat')
        sio.savemat(problem_file, {
            'Q': Q, 'c': c, 'G': G, 'h': h, 'A': A, 'b': b,
            'n': n, 'm_ineq': 3, 'm_eq': 2, 'seed': i+1,
            'cond_number': np.linalg.cond(Q)
        })
    
    print(f"创建了 {len(os.listdir(test_problems_dir))} 个测试问题文件")
    
    # 生成所有脚本
    solver_script, comparison_script, test_script = generator.generate_all_scripts()
    
    print(f"\n生成的脚本:")
    print(f"1. 求解脚本: {solver_script}")
    print(f"2. 比较脚本: {comparison_script}")
    print(f"3. 测试脚本: {test_script}")
    print(f"4. 示例脚本: {os.path.join(test_dir, 'how_to_run.m')}")
    
    # 显示生成的脚本内容预览
    print("\n脚本内容预览:")
    print("-" * 50)
    with open(solver_script, 'r', encoding='utf-8') as f:
        lines = f.readlines()[:20]
        print("".join(lines[:20]))
        print("...")
    
    return solver_script, comparison_script, test_script


if __name__ == '__main__':
    test_generator()