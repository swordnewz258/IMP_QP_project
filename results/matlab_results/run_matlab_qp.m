%% MATLAB Quadratic Programming Solver (Fixed Struct Version)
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
problem_files_all = {
    '../../problems/matlab/qp_n5_m10_eq0_seed114514.mat',
    '../../problems/matlab/qp_n6_m8_eq2_seed114517.mat',
    '../../problems/matlab/qp_n8_m15_eq0_seed114515.mat',
    '../../problems/matlab/qp_n10_m15_eq3_seed114518.mat',
    '../../problems/matlab/qp_n10_m20_eq0_seed114516.mat',
    '../../problems/matlab/qp_n20_m30_eq0_seed114519.mat',
    '../../problems/matlab/qp_n25_m40_eq5_seed114521.mat',
    '../../problems/matlab/qp_n30_m50_eq0_seed114520.mat',
    '../../problems/matlab/qp_n40_m60_eq8_seed114522.mat',
    '../../problems/matlab/qp_n50_m80_eq0_seed114523.mat'
};

% 验证文件存在性
problem_files = {};
for i = 1:length(problem_files_all)
    if exist(problem_files_all{i}, 'file')
        problem_files{end+1} = problem_files_all{i};
    else
        fprintf('警告: 文件不存在: %s\n', problem_files_all{i});
    end
end

if isempty(problem_files)
    error('没有找到任何问题文件！');
end
fprintf('找到 %d 个问题文件，准备开始求解...\n', length(problem_files));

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
    problem_file = problem_files{prob_idx};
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
        
        fprintf('完成 (Iter: %d, Obj: %.4f)\n', res.iterations, fval);
        
        % 保存详细 .mat 结果
        problem_result_file = fullfile(output_dir, sprintf('problem_%d_details.mat', prob_idx));
        save(problem_result_file, 'x', 'fval', 'exitflag', 'output', 'lambda', 'res');
        
    catch ME
        fprintf('失败: %s\n', ME.message);
        res.message = ME.message;
    end
    
    % 赋值回主数组 (此时 res 和 results(prob_idx) 结构完全一致，不会报错)
    results(prob_idx) = res;
end

%% 5. 生成汇总表格
fprintf('\n正在生成汇总表格...\n');

summary_table = table();
summary_table.Problem = {results.problem_file}';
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
disp(summary_table(:, {'Problem', 'n', 'Objective', 'Time_sec', 'Converged'}));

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
        detailed_table = [summary_table(:, {'Problem', 'n', 'Objective'}), x_table];
        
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
            'VariableNames', {'Total', 'Converged', 'Rate_Pct', 'Time_Mean', 'Time_Std', 'Time_Min', 'Time_Max', 'Iter_Mean'});
        writetable(stats_table, output_file, 'Sheet', 'Statistics');
    end
    
    fprintf('所有结果已保存至: %s\n', output_file);
catch ME
    fprintf('Excel保存失败: %s\n', ME.message);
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
        pie([sum(conv_mask), sum(~conv_mask)], {'Converged', 'Failed'});
        title('Convergence Status');
        
        plot_file = fullfile(output_dir, 'performance_plots.png');
        saveas(gcf, plot_file);
        fprintf('性能图表已保存。\n');
    catch ME
        fprintf('绘图失败: %s\n', ME.message);
    end
end

%% 8. 保存MATLAB数据文件（可选）
% 保存完整的MATLAB数据结构
matlab_data_file = fullfile(output_dir, 'all_results.mat');
save(matlab_data_file, 'results', 'summary_table', 'problem_files');

fprintf('\n=== MATLAB求解完成 ===\n');
fprintf('结果文件位置:\n');
fprintf('  Excel汇总: %s\n', output_file);
fprintf('  MATLAB数据: %s\n', matlab_data_file);
