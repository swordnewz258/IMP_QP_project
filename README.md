# 二次规划(QP)求解系统

一个完整的二次规划求解系统，包含问题生成、内点法求解、结果比较和可视化功能。

## 功能特点

1. **随机QP问题生成器**
   - 生成不同规模的凸二次规划问题
   - 控制条件数和稀疏度
   - 支持等式和不等式约束
   - 保存为Python和MATLAB格式

2. **纯内点法求解器**
   - 实现原始-对偶内点法
   - 预测-校正步骤
   - 自适应中心化参数
   - 完整迭代历史记录

3. **结果记录与比较**
   - 详细结果保存到Excel
   - 迭代历史记录
   - Python与MATLAB结果比较
   - 性能统计分析

4. **MATLAB集成**
   - 自动生成MATLAB求解脚本
   - 使用quadprog进行对比求解
   - 结果比较和可视化

## 系统要求

- Python 3.8+
- 主要依赖库:
  - numpy
  - scipy
  - pandas
  - openpyxl
  - scikit-learn (用于矩阵生成)
- MATLAB (可选，用于对比)

## 安装和配置

1. 克隆或下载项目代码
2. 安装Python依赖:
   ```bash
   pip install -r requirements.txt