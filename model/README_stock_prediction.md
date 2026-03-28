# 股票预测模型文档

## 概述

本项目实现了基于XGBoost的股票预测模型，通过分析财务指标特征，预测股票后一年的涨跌表现（TOP 10%为正样本）。

## 项目结构

```
model/
├── stock_prediction_model.py    # 主训练脚本
├── data_preprocessing.py         # 数据预处理模块
├── model_trainer.py             # 模型训练模块
├── model_evaluator.py           # 模型评估模块
├── stock_prediction_model.json   # 训练好的模型
├── evaluation_report.md         # 模型评估报告
├── financial_data_2023_with_prediction.csv  # 预测结果
└── README_stock_prediction.md    # 本文档
```

## 数据说明

### 输入数据格式

- **文件格式**: CSV (GBK编码)
- **特征列**: D列到AA列（索引3-26），共24个财务指标
  - roe, roe同比增长
  - netprofit_margin, netprofit_margin同比增长
  - grossprofit_margin, grossprofit_margin同比增长
  - debt_to_assets, debt_to_assets同比增长
  - current_ratio, current_ratio同比增长
  - assets_turn, assets_turn同比增长
  - rd_exp_to_revenue, rd_exp_to_revenue同比增长
  - sales_cost_rate, sales_cost_rate同比增长
  - contract_liabilities_ratio, contract_liabilities_ratio同比增长
  - ar_turn, ar_turn同比增长同比增长
  - revenue_yoy, revenue_yoy同比增长
  - netprofit_yoy, netprofit_yoy同比增长

- **目标列**: AC列（索引28，"后一年涨幅"）
- **标签定义**: TOP 10%涨幅为正样本(1)，其他为负样本(0)

### 数据预处理

1. **Winsorize异常值处理**: 将超过99分位数的值截断到99分位数，低于1分位数的截断到1分位数
2. **删除缺失值**: 删除包含缺失值的行，保证数据质量
3. **类别权重**: 使用`scale_pos_weight`参数自动调整类别权重，处理样本不平衡

## 模型配置

### XGBoost参数

```python
{
    'objective': 'binary:logistic',      # 二分类
    'eval_metric': 'logloss',            # 对数损失
    'max_depth': 6,                      # 树的最大深度
    'eta': 0.1,                          # 学习率
    'subsample': 0.8,                    # 每棵树使用的样本比例
    'colsample_bytree': 0.8,             # 每棵树使用的特征比例
    'min_child_weight': 1,               # 子节点最小权重
    'gamma': 0.1,                        # 分裂最小增益
    'num_boost_round': 200,              # 提升轮数
    'scale_pos_weight': 计算值          # 类别权重自动计算
}
```

## 使用方法

### 1. 训练模型

```bash
cd D:\aiprojects\hermes\model
python stock_prediction_model.py
```

**输出**:
- `stock_prediction_model.json`: 训练好的模型
- `financial_data_2023_with_prediction.csv`: 2023年数据的预测结果
- `evaluation_report.md`: 模型评估报告

### 2. 使用模型进行预测

```python
import pandas as pd
from data_preprocessing import preprocess_test_data
from model_trainer import load_model, predict_with_model

# 加载模型
model = load_model('stock_prediction_model.json')

# 预处理新数据
X_new, _, stock_info = preprocess_test_data('new_data.csv')

# 预测
y_pred_proba, y_pred = predict_with_model(model, X_new)

# 查看结果
result = stock_info.copy()
result['预测概率'] = y_pred_proba
result['预测标签'] = y_pred
print(result)
```

### 3. 模型评估

评估指标包括：
- **准确率 (Accuracy)**: 预测正确的样本比例
- **精确率 (Precision)**: 预测为正样本中实际为正的比例
- **召回率 (Recall)**: 实际为正样本中被正确预测的比例
- **F1分数 (F1-Score)**: 精确率和召回率的调和平均
- **ROC-AUC**: ROC曲线下面积
- **PR-AUC**: PR曲线下面积（适合不平衡数据）

查看详细评估报告:
```bash
cat evaluation_report.md
```

## 模型维护

### 模型更新

当有新的财务数据时，按以下步骤更新模型：

1. 准备新年份的财务数据CSV文件
2. 将新数据作为测试数据，当前数据作为训练数据
3. 运行训练脚本重新训练模型
4. 评估模型性能，必要时调整超参数

### 超参数调优

如果需要调整模型性能，可以修改`model_trainer.py`中的`get_default_xgboost_params()`函数：

```python
def get_default_xgboost_params():
    return {
        'max_depth': 8,  # 增加深度可以提高复杂度，但可能过拟合
        'eta': 0.05,    # 降低学习率需要更多轮数
        'num_boost_round': 500,
        # ... 其他参数
    }
```

### 特征工程

添加新特征：
1. 在数据提取脚本中添加新指标
2. 确保新特征在训练和测试数据中都有
3. 重新训练模型
4. 查看特征重要性分析结果

## 常见问题

### Q1: 如何提高模型准确率？

**A**: 
1. 增加训练数据量（添加更多年份的数据）
2. 进行特征工程，添加更多有意义的财务指标
3. 调整模型超参数（深度、学习率等）
4. 使用网格搜索或贝叶斯优化寻找最佳参数
5. 考虑集成多个模型

### Q2: 模型对正样本的召回率较低怎么办？

**A**:
1. 降低决策阈值（从0.5降到0.4或更低）
2. 使用SMOTE等过采样技术增加正样本
3. 增加`scale_pos_weight`参数值
4. 调整`gamma`参数，使模型对正样本更敏感

### Q3: 如何处理新的股票数据？

**预测新数据时需要确保**:
1. 数据格式与训练数据一致（24个特征列）
2. 使用相同的Winsorize参数处理异常值
3. 删除缺失值或填充处理
4. 使用相同的模型进行预测

### Q4: 模型性能下降怎么办？

**检查步骤**:
1. 验证输入数据质量（缺失值、异常值）
2. 检查特征分布是否发生漂移
3. 重新训练模型
4. 考虑使用滚动窗口验证
5. 如果市场环境发生重大变化，可能需要重新设计特征

## 技术栈

- **Python**: 3.x
- **pandas**: 数据处理
- **scikit-learn**: 评估指标、交叉验证
- **XGBoost**: 梯度提升树模型
- **scipy**: 统计计算

## 依赖安装

```bash
pip install pandas numpy scikit-learn xgboost scipy matplotlib seaborn
```

## 版本历史

- **v1.0** (2026-03-29): 初始版本
  - 实现基于XGBoost的股票预测模型
  - 支持2022年数据训练，2023年数据验证
  - 自动类别权重处理
  - Winsorize异常值处理
  - 完整的评估报告生成

## 联系方式

如有问题或建议，请联系开发团队。

## 参考资料

- [XGBoost Documentation](https://xgboost.readthedocs.io/)
- [scikit-learn User Guide](https://scikit-learn.org/stable/user_guide.html)
- 财务指标分析相关文献
