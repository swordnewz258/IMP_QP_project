%% 示例：如何运行QP求解器
% 此脚本演示如何使用生成的MATLAB求解器

clear; close all; clc;

%% 方法1：直接运行求解脚本
fprintf('方法1：运行完整求解脚本\n');
fprintf('在命令行输入: run_matlab_qp\n\n');

%% 方法2：分段运行
fprintf('方法2：分段运行\n');
fprintf('1. 首先确保在正确目录: cd scripts\n');
fprintf('2. 运行主脚本: run_matlab_qp\n');
fprintf('3. 查看结果: open ./results/matlab_results/quadprog_results.xlsx\n\n');

%% 方法3：从Python调用MATLAB（需要MATLAB引擎）
fprintf('方法3：从Python调用MATLAB\n');
fprintf('在Python中:\n');
fprintf('import matlab.engine\n');
fprintf('eng = matlab.engine.start_matlab()\n');
fprintf('eng.cd("scripts")\n');
fprintf('eng.run_matlab_qp(nargout=0)\n');
fprintf('eng.quit()\n');

%% 注意事项
fprintf('\n注意事项:\n');
fprintf('1. 确保MATLAB问题文件存在: ../problems/matlab/*.mat\n');
fprintf('2. 确保有足够的磁盘空间保存结果\n');
fprintf('3. 求解大规模问题可能需要较长时间\n');
fprintf('4. 结果将保存到: ./results/matlab_results/\n');
