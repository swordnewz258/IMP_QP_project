%% MATLAB与Python结果比较脚本 (修复版本)
% 此脚本比较MATLAB的quadprog和Python内点法的结果
% 修复了结构体相关的错误

clear; close all; clc;

%% 1. 配置
% 文件路径
matlab_results_dir = './results/matlab_results';
python_results_dir = '../results/python_results';

% 输出目录
comparison_dir = './results/comparison';
if ~exist(comparison_dir, 'dir')
    mkdir(comparison_dir);
end

%% 2. 加载MATLAB结果
fprintf('加载MATLAB结果...\n');
matlab_summary_file = fullfile(matlab_results_dir, 'quadprog_results.xlsx');
if exist(matlab_summary_file, 'file')
    matlab_summary = readtable(matlab_summary_file, 'Sheet', 'Quadprog_Results');
    fprintf('已加载MATLAB结果，共%d条记录\n', height(matlab_summary));
else
    error('MATLAB结果文件不存在: %s', matlab_summary_file);
end

%% 3. 加载Python结果
fprintf('加载Python结果...\n');
python_summary_files = dir(fullfile(python_results_dir, '*.xlsx'));
python_summary = table();

if isempty(python_summary_files)
    fprintf('警告: 未找到Python结果文件\n');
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
            fprintf('已加载: %s\n', python_summary_files(i).name);
        catch ME
            fprintf('无法读取工作表 "Summary" 从文件: %s\n', python_summary_files(i).name);
            fprintf('错误信息: %s\n', ME.message);
        end
    end
end

%% 4. 结果匹配与比较
if ~isempty(python_summary) && ~isempty(matlab_summary)
    fprintf('\n开始结果匹配与比较...\n');
    
    % 初始化比较结果结构体
    comparison_template = struct(...
        'Problem_ID', {}, ...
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
        matlab_problem_file = matlab_row.Problem{i};
        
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
    
    fprintf('成功匹配 %d 个问题\n', length(comparisons));
    
    %% 5. 生成比较表格
    if ~isempty(comparisons)
        fprintf('生成比较表格...\n');
        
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
        
        fprintf('比较结果已保存: %s\n', comparison_file);
        
        %% 7. 统计分析
        fprintf('\n=== 统计分析 ===\n');
        
        % 目标函数差异
        obj_diffs = comparison_table.Objective_AbsDiff(~isnan(comparison_table.Objective_AbsDiff));
        obj_rel_diffs = comparison_table.Objective_RelDiff(~isnan(comparison_table.Objective_RelDiff));
        
        fprintf('目标函数绝对差异:\n');
        fprintf('  平均值: %.2e\n', mean(obj_diffs));
        fprintf('  标准差: %.2e\n', std(obj_diffs));
        fprintf('  最大值: %.2e\n', max(obj_diffs));
        fprintf('  最小值: %.2e\n', min(obj_diffs));
        fprintf('\n');
        
        fprintf('目标函数相对差异:\n');
        fprintf('  平均值: %.2e\n', mean(obj_rel_diffs));
        fprintf('  标准差: %.2e\n', std(obj_rel_diffs));
        fprintf('  最大值: %.2e\n', max(obj_rel_diffs));
        fprintf('\n');
        
        % 求解时间比较
        time_ratios = comparison_table.Time_Ratio(~isnan(comparison_table.Time_Ratio));
        if ~isempty(time_ratios)
            fprintf('求解时间比 (Python/MATLAB):\n');
            fprintf('  平均值: %.3f\n', mean(time_ratios));
            fprintf('  标准差: %.3f\n', std(time_ratios));
            fprintf('  Python更快 (<1): %d/%d\n', sum(time_ratios < 1), length(time_ratios));
            fprintf('  MATLAB更快 (>1): %d/%d\n', sum(time_ratios > 1), length(time_ratios));
            fprintf('\n');
        end
        
        % 收敛性比较
        fprintf('收敛性比较:\n');
        fprintf('  MATLAB收敛: %d/%d\n', sum(comparison_table.Converged_Matlab), height(comparison_table));
        fprintf('  Python收敛: %d/%d\n', sum(comparison_table.Converged_Python), height(comparison_table));
        fprintf('  两者都收敛: %d/%d\n', sum(comparison_table.Both_Converged), height(comparison_table));
        
        %% 8. 可视化比较
        try
            fprintf('\n生成可视化图表...\n');
            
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
            legend({'MATLAB', 'Python'}, 'Location', 'best');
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
            xticklabels({'Python Yes', 'Python No'});
            yticklabels({'MATLAB Yes', 'MATLAB No'});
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
            fprintf('比较图表已保存: %s\n', comparison_plot_file);
            
        catch ME
            fprintf('可视化生成失败: %s\n', ME.message);
        end
        
    else
        fprintf('没有匹配的问题进行比较\n');
    end
    
else
    fprintf('无法进行结果比较，数据不足\n');
end

fprintf('\n=== 比较分析完成 ===\n');
