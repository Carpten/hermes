# 股票预测模型训练设计规范

## 项目概述

基于Tushare金融数据，训练股票涨跌预测模型。使用2021-2022年财务数据和2023-04-28市场指标作为训练集，使用2022-2023年财务数据和2024-04-30市场指标作为验证集。采用随机森林分类器预测股票未来一年涨跌方向（前20%=上涨，后20%=下跌，中间60%=持平）。

## 设计目标

1. 从Tushare数据库提取财务指标、市场指标和股价涨幅数据
2. 构建33个特征（22个财务比率+8个增长率+3个市场指标）
2-1. 注意总共不是18个特征集，财务比率和增长率都是两年的数据，市场指标只取22年年报公布时的（即从23年四月最后一个交易日的每日指标提取）
3. 训练随机森林分类模型
4. 在验证集上评估模型性能
5. 生成详细的评估报告（Markdown格式）
6. 保存正负样本副本便于后续分析

## 数据源

### 数据库路径
- 位置：`D:\aiprojects\hermes\tushare\stock_data.db`
- 权限：只读，禁止任何修改

### 数据表
1. **fina_indicator** - 财务指标表
   - 关键字段：ts_code, ann_date, end_date, roe, netprofit_margin, grossprofit_margin, debt_to_assets, current_ratio, assets_turn, operating_cash_ratio, rd_exp_to_revenue, sales_cost_rate, contract_liabilities_ratio, ar_turn, revenue_yoy, netprofit_yoy, assets_yoy, contract_liab_yoy

2. **daily_basic** - 每日指标表
   - 关键字段：ts_code, trade_date, pe_ttm, pb, total_mv

3. **price_change** - 股价涨幅表
   - 关键字段：ts_code, end_date, price_change_pct

4. **stock_basic** - 股票基础信息表
   - 关键字段：ts_code, list_status

## 特征工程

### 训练集特征构建（33个特征）

**财务比率（11个 × 2年 = 22个）：**
- 2021年年报：roe, netprofit_margin, grossprofit_margin, debt_to_assets, current_ratio, assets_turn, operating_cash_ratio, rd_exp_to_revenue, sales_cost_rate, contract_liabilities_ratio, ar_turn
- 2022年年报：roe, netprofit_margin, grossprofit_margin, debt_to_assets, current_ratio, assets_turn, operating_cash_ratio, rd_exp_to_revenue, sales_cost_rate, contract_liabilities_ratio, ar_turn

**增长率（4个 × 2年 = 8个）：**
- 2021年年报：revenue_yoy, netprofit_yoy, assets_yoy, contract_liab_yoy
- 2022年年报：revenue_yoy, netprofit_yoy, assets_yoy, contract_liab_yoy

**市场指标（3个，仅2022年报公布时）：**
- 2023-04-28市场指标：pe_ttm, pb, log(total_mv)

### 验证集特征构建（33个特征）

**财务比率（11个 × 2年 = 22个）：**
- 2022年年报：roe, netprofit_margin, grossprofit_margin, debt_to_assets, current_ratio, assets_turn, operating_cash_ratio, rd_exp_to_revenue, sales_cost_rate, contract_liabilities_ratio, ar_turn
- 2023年年报：roe, netprofit_margin, grossprofit_margin, debt_to_assets, current_ratio, assets_turn, operating_cash_ratio, rd_exp_to_revenue, sales_cost_rate, contract_liabilities_ratio, ar_turn

**增长率（4个 × 2年 = 8个）：**
- 2022年年报：revenue_yoy, netprofit_yoy, assets_yoy, contract_liab_yoy
- 2023年年报：revenue_yoy, netprofit_yoy, assets_yoy, contract_liab_yoy

**市场指标（3个，仅2023年报公布时）：**
- 2024-04-30市场指标：pe_ttm, pb, log(total_mv)

### 数据处理

1. **股票过滤**
   - 只保留上市状态为L的股票（stock_basic.list_status='L'）
   - 只保留在所有数据表中都存在的股票代码

2. **缺失值处理**
   - 删除任何包含缺失值的样本
   - 打印缺失数据比例

3. **特征变换**
   - 对total_mv取对数：log(total_mv)

4. **时间对齐**
   - 财务指标：按end_date筛选年报（20211231, 20221231, 20231231），按ann_date筛选对应年份4月最后一个交易日
   - 每日指标：按trade_date筛选特定日期（2023-04-28, 2024-04-30）
   - 股价涨幅：按end_date筛选年报，使用price_change_pct

## 标签构建

### 标签定义
基于公告后一年股价涨幅（price_change_pct）：
- 涨幅 > 80%分位数：标签 = 1（上涨，前20%）
- 涨幅 < 20%分位数：标签 = -1（下跌，后20%）
- 其他：标签 = 0（持平，中间60%）

### 训练集标签
- 只使用2022年年报对应的股价涨幅（预测2022年报公布后一年股价表现）

### 验证集标签
- 只使用2023年年报对应的股价涨幅（预测2023年报公布后一年股价表现）

## 模型设计

### 算法
- RandomForestClassifier（随机森林分类器）

### 参数配置
- n_estimators=100
- random_state=42
- 其他参数使用默认值

### 特征缩放
- 不进行归一化或标准化
- 原因：随机森林基于决策树分割，对特征尺度不敏感

## 训练流程

1. **数据加载**
    - 从数据库加载2021、2022年财务指标（训练集）
    - 从数据库加载2023-04-28市场指标（训练集）
    - 从数据库加载2022年股价涨幅（训练集标签）
    - 从数据库加载2022、2023年财务指标（验证集）
    - 从数据库加载2024-04-30市场指标（验证集）
    - 从数据库加载2023年股价涨幅（验证集标签）

2. **特征拼接**
   - 训练集：拼接2021+2022年财务指标 + 2023-04-28市场指标
   - 验证集：拼接2022+2023年财务指标 + 2024-04-30市场指标

3. **标签创建**
    - 计算训练集所有样本涨幅的20%和80%分位数（全局计算，不是按年分别计算）
    - 根据全局分位数分配标签（1/-1/0）
    - 验证集使用相同的阈值逻辑

4. **数据清洗**
   - 删除包含缺失值的样本
   - 打印缺失数据比例和样本统计

5. **样本保存**
   - 保存训练集正样本到`data/train_positive.csv`
   - 保存训练集负样本到`data/train_negative.csv`
   - 保存验证集正样本到`data/val_positive.csv`
   - 保存验证集负样本到`data/val_negative.csv`

6. **模型训练**
   - 初始化RandomForestClassifier
   - 使用训练集拟合模型
   - 在训练集上预测

7. **模型评估**
   - 在验证集上预测
   - 计算准确率、混淆矩阵、分类报告
   - 提取特征重要性

8. **报告生成**
   - 生成Markdown格式评估报告
   - 保存到`data/model_report.md`

## 评估指标

### 1. 准确率（Accuracy）
- 整体预测正确的比例

### 2. 混淆矩阵（Confusion Matrix）
- 展示三个类别的预测分布
- 行：真实标签（-1, 0, 1）
- 列：预测标签（-1, 0, 1）

### 3. 分类报告（Classification Report）
- 每个类别的Precision（精确率）
- 每个类别的Recall（召回率）
- 每个类别的F1-score
- 支持度（Support）

### 4. 特征重要性（Feature Importance）
- 按重要性排序的特征列表
- 展示Top10特征

## 输出文件

### 数据文件
```
data/
├── train_positive.csv      # 训练集正样本（标签=1）
├── train_negative.csv      # 训练集负样本（标签=-1）
├── val_positive.csv        # 验证集正样本（标签=1）
├── val_negative.csv        # 验证集负样本（标签=-1）
└── model_report.md        # 模型评估报告
```

### 报告格式
```markdown
# 股票预测模型训练报告

## 数据统计
- 训练样本数：xxx
- 验证样本数：xxx
- 训练集正样本（标签=1）：xxx
- 训练集负样本（标签=-1）：xxx
- 训练集中性样本（标签=0）：xxx
- 验证集正样本（标签=1）：xxx
- 验证集负样本（标签=-1）：xxx
- 验证集中性样本（标签=0）：xxx
- 缺失数据比例：x%

## 模型性能
- 训练准确率：x%
- 验证准确率：x%

## 混淆矩阵（验证集）
[表格]

## 分类报告（验证集）
[表格]

## 特征重要性Top10
1. 特征名: importance
...
```

## 代码结构

### 文件列表
```
model/
├── stock_prediction_model.py    # 主程序：数据处理、模型训练、评估
├── train_stock_model.py         # 入口脚本
├── README.md                    # 项目文档
└── requirements.txt             # Python依赖
```

### 核心函数（stock_prediction_model.py）

```python
def load_features_from_db(years, ann_dates, trade_dates, db_path):
    """从数据库加载财务指标和每日指标"""
    pass

def load_price_changes(years, db_path):
    """从数据库加载股价涨幅数据"""
    pass

def build_feature_dataframe(financial_data, market_data):
    """构建完整的特征DataFrame"""
    pass

def create_labels(price_changes):
    """创建标签（前20%=1, 后20%=-1, 中间=0）"""
    pass

def remove_missing_samples(X, y):
    """删除包含缺失值的样本，返回比例"""
    pass

def save_samples(X, y, filepath):
    """保存样本到CSV"""
    pass

def train_and_evaluate(X_train, y_train, X_val, y_val):
    """训练和评估模型"""
    pass

def generate_report(metrics, feature_importance, output_path):
    """生成Markdown报告"""
    pass
```

### 入口脚本（train_stock_model.py）

```python
def main():
    # 1. 配置参数
    # 2. 加载数据
    # 3. 构建特征和标签
    # 4. 训练模型
    # 5. 评估模型
    # 6. 生成报告
    pass
```

## 依赖环境

### Python依赖（requirements.txt）
```
pandas>=1.3.0
scikit-learn>=1.0.0
numpy>=1.21.0
```

### Python版本
- Python >= 3.7

## 运行方式

### 完整训练
```bash
cd D:\aiprojects\hermes\model
python train_stock_model.py
```

### 预期输出
- 控制台日志：数据统计、训练进度、评估结果
- 数据文件：训练和验证的正负样本CSV
- 报告文件：model_report.md

## 错误处理

### 数据库连接错误
- 检查数据库文件是否存在
- 检查表结构是否完整
- 提供清晰的错误提示

### 数据完整性检查
- 检查每年是否有数据
- 检查股票代码是否匹配
- 检查特征列是否存在
- 如果某个表为空，输出警告并跳过

### 样本数量不足
- 如果训练集样本数 < 10，警告样本过少
- 如果某个标签类别的样本数 < 5，警告类别不平衡

### 分位数计算边界
- 如果所有涨幅相同（极端情况），使用固定阈值
- 处理NaN或inf值

### 数值异常值处理
- 检查无限大值（inf）
- 检查超出合理范围的异常值
- 打印异常值统计

## 维护说明

### 模型迭代
- 如需提升性能，可调整随机森林参数（n_estimators, max_depth等）
- 可尝试其他模型（XGBoost, LightGBM）
- 可添加更多特征（技术指标、行业特征等）

### 数据更新
- 当有新年份数据可用时，可滚动更新训练集和验证集
- 建议定期重新训练模型以反映市场变化

### 文档更新
- README.md应包含最新的使用说明和依赖信息
- 每次模型迭代应更新版本号和变更日志

## 设计决策记录

### 1. 为什么选择随机森林？
- 对表格数据表现优秀
- 抗过拟合能力强
- 可解释性好（特征重要性）
- 对特征尺度不敏感（无需归一化）

### 2. 为什么删除缺失值而不是填充？
- 金融数据缺失可能有重要含义（公司经营问题）
- 填充可能引入偏差
- 样本量通常充足，删除影响较小

### 3. 为什么使用三分类而不是二分类？
- 提供更细粒度的预测
- 识别明显的上涨和下跌股票
- 中间类别可减少误判风险

### 4. 为什么不用交叉验证？
- 使用独立的验证集（2023年数据）更符合实际应用场景
- 避免时间序列数据的泄露问题
- 计算效率更高

## 版本信息

- 设计版本：1.0.0
- 创建日期：2026-03-23
- 设计者：OpenCode
