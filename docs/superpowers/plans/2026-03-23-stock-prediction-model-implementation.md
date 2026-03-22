# 股票预测模型训练实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建基于Tushare金融数据的股票涨跌预测模型，使用随机森林分类器预测股票未来一年涨跌方向

**Architecture:** 从只读SQLite数据库加载数据 → 构建33个特征 → 训练随机森林分类器 → 在验证集评估 → 生成Markdown报告

**Tech Stack:** Python 3.7+, pandas, scikit-learn, numpy, SQLite

---

## 文件结构

```
model/
├── stock_prediction_model.py    # 主程序：数据处理、模型训练、评估
├── train_stock_model.py         # 入口脚本
├── README.md                    # 项目文档
├── requirements.txt             # Python依赖
└── data/                        # 数据目录
    ├── train_positive.csv        # 训练集正样本（标签=1）
    ├── train_negative.csv        # 训练集负样本（标签=-1）
    ├── val_positive.csv          # 验证集正样本（标签=1）
    ├── val_negative.csv          # 验证集负样本（标签=-1）
    └── model_report.md          # 模型评估报告
```

### 文件职责

**stock_prediction_model.py**
- 包含所有核心功能函数
- 数据加载、特征工程、模型训练、评估、报告生成

**train_stock_model.py**
- 入口脚本
- 配置参数
- 调用主程序函数

**requirements.txt**
- Python依赖包列表

**README.md**
- 项目文档、使用说明

---

### Task 1: 创建项目文件结构

**Files:**
- Create: `D:\aiprojects\hermes\model\requirements.txt`
- Create: `D:\aiprojects\hermes\model\stock_prediction_model.py`
- Create: `D:\aiprojects\hermes\model\train_stock_model.py`
- Create: `D:\aiprojects\hermes\model\README.md`

- [ ] **Step 1: 创建requirements.txt**

```txt
pandas>=1.3.0
scikit-learn>=1.0.0
numpy>=1.21.0
```

- [ ] **Step 2: 创建stock_prediction_model.py（空文件）**

```python
"""
股票预测模型训练主程序
"""
```

- [ ] **Step 3: 创建train_stock_model.py（空文件）**

```python
"""
股票预测模型训练入口脚本
"""
```

- [ ] **Step 4: 创建README.md（基础文档）**

```markdown
# 股票预测模型训练

基于Tushare金融数据，训练股票涨跌预测模型。

## 安装依赖

```bash
pip install -r requirements.txt
```

## 运行

```bash
python train_stock_model.py
```

## 输出

- data/train_positive.csv
- data/train_negative.csv
- data/val_positive.csv
- data/val_negative.csv
- data/model_report.md
```

- [ ] **Step 5: Commit**

```bash
cd D:\aiprojects\hermes\model
git add requirements.txt stock_prediction_model.py train_stock_model.py README.md
git commit -m "chore: create project structure and files"
```

---

### Task 2: 实现数据加载功能

**Files:**
- Modify: `D:\aiprojects\hermes\model\stock_prediction_model.py`

- [ ] **Step 1: 实现数据库连接和基础查询函数**

```python
import sqlite3
import pandas as pd
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = r"D:\aiprojects\hermes\tushare\stock_data.db"


def get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """获取数据库连接"""
    try:
        conn = sqlite3.connect(db_path)
        logger.info(f"成功连接数据库: {db_path}")
        return conn
    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        raise
```

- [ ] **Step 2: 实现加载财务指标函数**

```python
def load_financial_indicators(
    years: List[str],
    db_path: str = DB_PATH
) -> pd.DataFrame:
    """
    从数据库加载指定年份的财务指标数据

    Args:
        years: 年份列表，如 ['20211231', '20221231']
        db_path: 数据库路径

    Returns:
        财务指标DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        placeholders = ','.join(['?' for _ in years])
        query = f"""
            SELECT ts_code, end_date,
                   roe, netprofit_margin, grossprofit_margin,
                   debt_to_assets, current_ratio, assets_turn,
                   operating_cash_ratio, rd_exp_to_revenue,
                   sales_cost_rate, contract_liabilities_ratio, ar_turn,
                   revenue_yoy, netprofit_yoy, assets_yoy, contract_liab_yoy
            FROM fina_indicator
            WHERE end_date IN ({placeholders})
        """
        df = pd.read_sql(query, conn, params=years)
        logger.info(f"加载财务指标数据: {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载财务指标失败: {e}")
        raise
    finally:
        conn.close()
```

- [ ] **Step 3: 实现加载每日指标函数**

```python
def load_daily_basic(
    trade_date: str,
    db_path: str = DB_PATH
) -> pd.DataFrame:
    """
    从数据库加载指定日期的市场指标数据

    Args:
        trade_date: 交易日期，如 '2023-04-28'
        db_path: 数据库路径

    Returns:
        每日指标DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        query = """
            SELECT ts_code, trade_date, pe_ttm, pb, total_mv
            FROM daily_basic
            WHERE trade_date = ?
        """
        df = pd.read_sql(query, conn, params=[trade_date])
        logger.info(f"加载每日指标数据 ({trade_date}): {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载每日指标失败: {e}")
        raise
    finally:
        conn.close()
```

- [ ] **Step 4: 实现加载股价涨幅函数**

```python
def load_price_changes(
    years: List[str],
    db_path: str = DB_PATH
) -> pd.DataFrame:
    """
    从数据库加载指定年份的股价涨幅数据

    Args:
        years: 年份列表，如 ['20221231', '20231231']
        db_path: 数据库路径

    Returns:
        股价涨幅DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        placeholders = ','.join(['?' for _ in years])
        query = f"""
            SELECT ts_code, end_date, price_change_pct
            FROM price_change
            WHERE end_date IN ({placeholders})
            AND price_change_pct IS NOT NULL
        """
        df = pd.read_sql(query, conn, params=years)
        logger.info(f"加载股价涨幅数据: {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载股价涨幅失败: {e}")
        raise
    finally:
        conn.close()
```

- [ ] **Step 5: 实现加载股票基础信息函数**

```python
def load_stock_basic(db_path: str = DB_PATH) -> pd.DataFrame:
    """
    从数据库加载股票基础信息，过滤正常上市股票

    Args:
        db_path: 数据库路径

    Returns:
        股票基础DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        query = """
            SELECT ts_code, list_status
            FROM stock_basic
            WHERE list_status = 'L'
        """
        df = pd.read_sql(query, conn)
        logger.info(f"加载股票基础信息: {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载股票基础信息失败: {e}")
        raise
    finally:
        conn.close()
```

- [ ] **Step 6: Commit**

```bash
cd D:\aiprojects\hermes\model
git add stock_prediction_model.py
git commit -m "feat: implement data loading functions"
```

---

### Task 3: 实现特征工程功能

**Files:**
- Modify: `D:\aiprojects\hermes\model\stock_prediction_model.py`

- [ ] **Step 1: 实现特征拼接函数**

```python
import numpy as np

def build_feature_dataframe(
    financial_df: pd.DataFrame,
    market_df: pd.DataFrame,
    target_years: List[str],
    stock_basic_df: pd.DataFrame = None
) -> pd.DataFrame:
    """
    构建特征DataFrame

    Args:
        financial_df: 财务指标数据（多年度）
        market_df: 市场指标数据（单日期）
        target_years: 目标年度，如 ['20211231', '20221231']
        stock_basic_df: 股票基础信息，用于过滤上市股票

    Returns:
        特征DataFrame，每个股票一行，包含33个特征
    """
    # 过滤目标年份的财务数据
    financial_filtered = financial_df[financial_df['end_date'].isin(target_years)].copy()

    # 透视表：将年度转换为列
    pivot_cols = [
        'roe', 'netprofit_margin', 'grossprofit_margin',
        'debt_to_assets', 'current_ratio', 'assets_turn',
        'operating_cash_ratio', 'rd_exp_to_revenue',
        'sales_cost_rate', 'contract_liabilities_ratio', 'ar_turn',
        'revenue_yoy', 'netprofit_yoy', 'assets_yoy', 'contract_liab_yoy'
    ]

    financial_pivot = financial_filtered.pivot_table(
        index='ts_code',
        columns='end_date',
        values=pivot_cols
    )

    # 展平列名
    financial_pivot.columns = [f"{col}_{year}" for col, year in financial_pivot.columns]

    # 合并市场指标
    market_selected = market_df[['ts_code', 'pe_ttm', 'pb', 'total_mv']].copy()
    market_selected['total_mv'] = np.log(market_selected['total_mv'])

    features_df = financial_pivot.reset_index().merge(
        market_selected,
        on='ts_code',
        how='inner'
    )

    # 过滤上市股票
    if stock_basic_df is not None:
        valid_stocks = stock_basic_df['ts_code'].tolist()
        features_df = features_df[features_df['ts_code'].isin(valid_stocks)]
        logger.info(f"过滤后保留上市股票: {len(features_df)} 个样本")

    logger.info(f"构建特征数据: {len(features_df)} 个样本, {features_df.shape[1]-1} 个特征")
    return features_df
```

- [ ] **Step 2: 实现标签创建函数**

```python
def create_labels(
    price_change_df: pd.DataFrame,
    target_year: str
) -> pd.DataFrame:
    """
    创建标签（前20%=1, 后20%=-1, 中间=0）

    Args:
        price_change_df: 股价涨幅数据
        target_year: 目标年度，如 '20221231'

    Returns:
        包含ts_code和label的DataFrame
    """
    # 过滤目标年度
    filtered = price_change_df[price_change_df['end_date'] == target_year].copy()

    # 计算分位数
    q20 = filtered['price_change_pct'].quantile(0.2)
    q80 = filtered['price_change_pct'].quantile(0.8)

    logger.info(f"标签分位数: 20%={q20:.2f}%, 80%={q80:.2f}%")

    # 分配标签
    filtered['label'] = np.where(
        filtered['price_change_pct'] > q80, 1,
        np.where(filtered['price_change_pct'] < q20, -1, 0)
    )

    logger.info(f"标签分布: 标签1={len(filtered[filtered['label']==1]}, "
                f"标签-1={len(filtered[filtered['label']==-1]}, "
                f"标签0={len(filtered[filtered['label']==0])}")

    return filtered[['ts_code', 'label']]
```

- [ ] **Step 3: 实现删除缺失值函数**

```python
def remove_missing_samples(
    features_df: pd.DataFrame,
    labels_df: pd.DataFrame
) -> tuple:
    """
    删除包含缺失值的样本

    Args:
        features_df: 特征DataFrame
        labels_df: 标签DataFrame

    Returns:
        (清洗后的特征, 清洗后的标签, 缺失比例)
    """
    original_count = len(features_df)

    # 合并数据
    merged = features_df.merge(labels_df, on='ts_code', how='inner')

    # 删除包含缺失值的行
    cleaned = merged.dropna()

    # 分离特征和标签
    ts_codes = cleaned['ts_code']
    labels = cleaned['label']
    features = cleaned.drop(['ts_code', 'label'], axis=1)

    cleaned_count = len(features)
    missing_ratio = (original_count - cleaned_count) / original_count * 100

    logger.info(f"缺失值处理: 原始={original_count}, 清洗后={cleaned_count}, "
                f"缺失比例={missing_ratio:.2f}%")

    return features, labels, missing_ratio
```

- [ ] **Step 4: 实现保存样本函数**

```python
import os

def save_samples(
    features: pd.DataFrame,
    labels: pd.Series,
    ts_codes: pd.Series,
    output_dir: str,
    prefix: str = 'train'
):
    """
    保存正负样本到CSV

    Args:
        features: 特征DataFrame
        labels: 标签Series
        ts_codes: 股票代码Series
        output_dir: 输出目录
        prefix: 文件名前缀（train或val）
    """
    os.makedirs(output_dir, exist_ok=True)

    df = pd.concat([ts_codes, features, labels], axis=1)

    # 保存正样本
    positive = df[df['label'] == 1]
    positive.to_csv(os.path.join(output_dir, f'{prefix}_positive.csv'), index=False)
    logger.info(f"保存{prefix}正样本: {len(positive)} 条")

    # 保存负样本
    negative = df[df['label'] == -1]
    negative.to_csv(os.path.join(output_dir, f'{prefix}_negative.csv'), index=False)
    logger.info(f"保存{prefix}负样本: {len(negative)} 条")
```

- [ ] **Step 5: Commit**

```bash
cd D:\aiprojects\hermes\model
git add stock_prediction_model.py
git commit -m "feat: implement feature engineering functions"
```

---

### Task 4: 实现模型训练和评估功能

**Files:**
- Modify: `D:\aiprojects\hermes\model\stock_prediction_model.py`

- [ ] **Step 1: 实现模型训练函数**

```python
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

def train_model(
    X_train: pd.DataFrame,
    y_train: pd.Series
) -> RandomForestClassifier:
    """
    训练随机森林模型

    Args:
        X_train: 训练特征
        y_train: 训练标签

    Returns:
        训练好的模型
    """
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        n_jobs=-1
    )

    logger.info("开始训练随机森林模型...")
    model.fit(X_train, y_train)

    return model
```

- [ ] **Step 2: 实现模型评估函数**

```python
def evaluate_model(
    model: RandomForestClassifier,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series
) -> Dict:
    """
    评估模型性能

    Args:
        model: 训练好的模型
        X_train: 训练特征
        y_train: 训练标签
        X_val: 验证特征
        y_val: 验证标签

    Returns:
        评估指标字典
    """
    # 训练集预测
    y_train_pred = model.predict(X_train)
    train_acc = accuracy_score(y_train, y_train_pred)

    # 验证集预测
    y_val_pred = model.predict(X_val)

    metrics = {
        'train_accuracy': train_acc,
        'val_accuracy': accuracy_score(y_val, y_val_pred),
        'confusion_matrix': confusion_matrix(y_val, y_val_pred),
        'classification_report': classification_report(y_val, y_val_pred, output_dict=True),
        'train_samples': len(X_train),
        'val_samples': len(X_val),
        'train_label_counts': y_train.value_counts().to_dict(),
        'val_label_counts': y_val.value_counts().to_dict()
    }

    logger.info(f"训练集准确率: {train_acc:.4f}")
    logger.info(f"验证集准确率: {metrics['val_accuracy']:.4f}")

    return metrics
```

- [ ] **Step 3: 实现报告生成函数**

```python
def generate_report(
    metrics: Dict,
    feature_importance: np.ndarray,
    feature_names: List[str],
    missing_ratio_train: float,
    missing_ratio_val: float,
    output_path: str
):
    """
    生成Markdown评估报告

    Args:
        metrics: 评估指标
        feature_importance: 特征重要性
        feature_names: 特征名称
        missing_ratio_train: 训练集缺失比例
        missing_ratio_val: 验证集缺失比例
        output_path: 输出路径
    """
    # 特征重要性排序
    importance_df = pd.DataFrame({
        'feature': feature_names,
        'importance': feature_importance
    }).sort_values('importance', ascending=False)

    report = f"""# 股票预测模型训练报告

## 数据统计
- 训练样本数：{metrics['train_samples']}
- 验证样本数：{metrics['val_samples']}
- 训练集正样本（标签=1）：{metrics['train_label_counts'].get(1, 0)}
- 训练集负样本（标签=-1）：{metrics['train_label_counts'].get(-1, 0)}
- 训练集中性样本（标签=0）：{metrics['train_label_counts'].get(0, 0)}
- 验证集正样本（标签=1）：{metrics['val_label_counts'].get(1, 0)}
- 验证集负样本（标签=-1）：{metrics['val_label_counts'].get(-1, 0)}
- 验证集中性样本（标签=0）：{metrics['val_label_counts'].get(0, 0)}
- 缺失数据比例：训练集{missing_ratio_train:.2f}%，验证集{missing_ratio_val:.2f}%

## 模型性能
- 训练准确率: {metrics['train_accuracy']:.4f}
- 验证准确率: {metrics['val_accuracy']:.4f}

## 混淆矩阵（验证集）
| 真实\\预测 | -1 | 0 | 1 |
|------------|----|---|---|
| -1         | {metrics['confusion_matrix'][0,0]} | {metrics['confusion_matrix'][0,1]} | {metrics['confusion_matrix'][0,2]} |
| 0          | {metrics['confusion_matrix'][1,0]} | {metrics['confusion_matrix'][1,1]} | {metrics['confusion_matrix'][1,2]} |
| 1          | {metrics['confusion_matrix'][2,0]} | {metrics['confusion_matrix'][2,1]} | {metrics['confusion_matrix'][2,2]} |

## 特征重要性Top10
"""

    for idx, row in importance_df.head(10).iterrows():
        report += f"{idx+1}. {row['feature']}: {row['importance']:.4f}\n"

    report += "\n## 分类报告（验证集）\n"
    report += "| 类别 | Precision | Recall | F1-score | Support |\n"
    report += "|------|-----------|--------|----------|--------|\n"

    for label in ['-1', '0', '1']:
        if label in metrics['classification_report']:
            cr = metrics['classification_report'][label]
            report += f"| {label} | {cr['precision']:.4f} | {cr['recall']:.4f} | {cr['f1-score']:.4f} | {int(cr['support'])} |\n"

    report += f"| avg | {metrics['classification_report']['macro avg']['precision']:.4f} | "
    report += f"{metrics['classification_report']['macro avg']['recall']:.4f} | "
    report += f"{metrics['classification_report']['macro avg']['f1-score']:.4f} | |\n"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存: {output_path}")
```

- [ ] **Step 4: Commit**

```bash
cd D:\aiprojects\hermes\model
git add stock_prediction_model.py
git commit -m "feat: implement model training and evaluation functions"
```

---

### Task 5: 实现主流程

**Files:**
- Modify: `D:\aiprojects\hermes\model\train_stock_model.py`

- [ ] **Step 1: 实现主函数**

```python
import sys
sys.path.insert(0, r'D:\aiprojects\hermes\model')

from stock_prediction_model import (
    load_financial_indicators, load_daily_basic, load_price_changes,
    load_stock_basic, build_feature_dataframe, create_labels,
    remove_missing_samples, save_samples, train_model,
    evaluate_model, generate_report
)

def main():
    logger.info("=" * 50)
    logger.info("股票预测模型训练开始")
    logger.info("=" * 50)

    # 1. 加载数据
    logger.info("步骤1: 加载数据")
    stock_basic = load_stock_basic()

    # 训练集数据
    financial_train = load_financial_indicators(['20211231', '20221231'])
    market_train = load_daily_basic('2023-04-28')
    price_change_train = load_price_changes(['20221231'])

    # 验证集数据
    financial_val = load_financial_indicators(['20221231', '20231231'])
    market_val = load_daily_basic('2024-04-30')
    price_change_val = load_price_changes(['20231231'])

    # 2. 构建特征和标签
    logger.info("步骤2: 构建特征和标签")
    features_train = build_feature_dataframe(
        financial_train, market_train, ['20211231', '20221231'], stock_basic
    )
    labels_train = create_labels(price_change_train, '20221231')

    features_val = build_feature_dataframe(
        financial_val, market_val, ['20221231', '20231231'], stock_basic
    )
    labels_val = create_labels(price_change_val, '20231231')

    # 3. 数据清洗
    logger.info("步骤3: 数据清洗")
    X_train, y_train, missing_ratio_train = remove_missing_samples(features_train, labels_train)
    X_val, y_val, missing_ratio_val = remove_missing_samples(features_val, labels_val)

    # 4. 保存样本
    logger.info("步骤4: 保存样本")
    output_dir = r'D:\aiprojects\hermes\model\data'

    # 保存训练集样本
    save_samples(X_train, y_train, X_train.index, output_dir, 'train')

    # 保存验证集样本
    save_samples(X_val, y_val, X_val.index, output_dir, 'val')

    # 5. 训练模型
    logger.info("步骤5: 训练模型")
    model = train_model(X_train, y_train)

    # 6. 评估模型
    logger.info("步骤6: 评估模型")
    metrics = evaluate_model(model, X_train, y_train, X_val, y_val)

    # 7. 生成报告
    logger.info("步骤7: 生成报告")
    generate_report(
        metrics,
        model.feature_importances_,
        X_train.columns.tolist(),
        missing_ratio_train,
        missing_ratio_val,
        os.path.join(output_dir, 'model_report.md')
    )

    logger.info("=" * 50)
    logger.info("训练完成!")
    logger.info("=" * 50)

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
cd D:\aiprojects\hermes\model
git add train_stock_model.py
git commit -m "feat: implement main training pipeline"
```

---

### Task 6: 测试完整流程

**Files:**
- None

- [ ] **Step 1: 运行主程序**

```bash
cd D:\aiprojects\hermes\model
python train_stock_model.py
```

- [ ] **Step 2: 验证输出文件**

```bash
# 检查文件是否存在
dir data
```

- [ ] **Step 3: 查看模型报告**

```bash
type data\model_report.md
```

- [ ] **Step 4: Commit（如果运行成功）**

```bash
cd D:\aiprojects\hermes\model
git add data/
git commit -m "chore: add training results"
```

---

## 验证清单

- [ ] 数据库连接成功
- [ ] 财务指标数据加载正确
- [ ] 每日指标数据加载正确
- [ ] 股价涨幅数据加载正确
- [ ] 特征拼接正确（33个特征）
- [ ] 标签创建正确（三分类）
- [ ] 缺失值处理正确
- [ ] 模型训练成功
- [ ] 模型评估成功
- [ ] 报告生成成功
- [ ] 所有输出文件存在
