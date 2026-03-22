# A股数据下载工具使用文档

## 概述

本工具用于从Tushare下载A股市场数据，包括股票列表、交易日历、财务报表、财务指标、每日指标，并计算两个时间段的股价涨幅。

## 环境要求

### Python依赖
```bash
pip install tushare pandas
```

### Tushare Token配置
在运行脚本前，需要将`YOUR_TOKEN_HERE`替换为你的Tushare API Token。

在`download_stock_data.py`文件中：
```python
TUSHARE_TOKEN = "YOUR_TOKEN_HERE"  # 替换为你的真实Token
```

## 功能说明

### 1. 下载股票列表
- **接口**：`stock_basic`
- **说明**：获取所有正常上市交易的股票信息
- **包含字段**：股票代码、名称、行业、上市日期等完整字段
- **数据表**：`stock_basic`

### 2. 下载交易日历
- **接口**：`trade_cal`
- **说明**：获取上交所交易日历数据
- **日期范围**：2020年1月1日 至 当前日期
- **数据表**：`trade_cal`
- **用途**：用于确定每年4月最后一个交易日

### 3. 下载年报财务数据
- **接口**：`income_vip`, `balancesheet_vip`, `cashflow_vip`
- **说明**：使用VIP接口一次性获取指定年份所有A股的年报数据
- **报告期**：20201231, 20211231, 20221231, 20231231, 20241231
- **包含报表**：
  - 利润表（`income`）
  - 资产负债表（`balancesheet`）
  - 现金流量表（`cashflow`）
- **特点**：VIP接口可一次性获取全市场数据

### 4. 下载财务指标
- **接口**：`fina_indicator_vip`
- **说明**：获取4月最后一个交易日公布的财务指标数据
- **报告期**：20201231, 20211231, 20221231, 20231231, 20241231
- **筛选条件**：仅保留 ann_date = 次年4月最后一个交易日 的数据
  - 20201231年报 → 仅保留 ann_date = 2021年4月最后一个交易日
  - 20211231年报 → 仅保留 ann_date = 2022年4月最后一个交易日
  - 20221231年报 → 仅保留 ann_date = 2023年4月最后一个交易日
  - 20231231年报 → 仅保留 ann_date = 2024年4月最后一个交易日
  - 20241231年报 → 仅保留 ann_date = 2025年4月最后一个交易日
- **数据表**：`fina_indicator`
- **特点**：包含单季度指标和同比增长率等

### 5. 下载市场指标
- **接口**：`daily_basic`
- **说明**：获取4月最后一个交易日的市场指标数据（一次性获取全市场数据）
- **下载依据**：根据income表中的年报报告期，下载次年4月最后一个交易日的市场指标
  - 20201231年报 → 2021年4月最后一个交易日
  - 20211231年报 → 2022年4月最后一个交易日
  - 20221231年报 → 2023年4月最后一个交易日
  - 20231231年报 → 2024年4月最后一个交易日
  - 20241231年报 → 2025年4月最后一个交易日
- **数据表**：`daily_basic`
- **包含指标**：PE、PB、换手率、市值等

### 6. 计算股价涨幅
- **接口**：`daily_basic` + `adj_factor`
- **说明**：计算两个时间段的股价涨幅
- **复权方式**：前复权（使用adj_factor接口计算）
- **计算时间范围**：
  - **公告后一年涨幅**：本年4月最后一个交易日 至 次年4月最后一个交易日
    - 例如2023年报：2024年4月最后一个交易日 至 2025年4月最后一个交易日
    - 若未到次年4月最后一个交易日，则取最后一个交易日
  - **最近一年涨幅**：上年4月最后一个交易日 至 本年4月最后一个交易日
    - 例如2023年报：2023年4月最后一个交易日 至 2024年4月最后一个交易日
- **数据表**：`price_change`
- **字段说明**：
  - `start_date`: 公告后一年涨幅的起始日期（本年4月最后一个交易日）
  - `end_date_range`: 公告后一年涨幅的结束日期（次年4月最后一个交易日）
  - `actual_end_date`: 实际结束日期（若未到次年4月最后一个交易日则为最后一个交易日）
  - `recent_start_date`: 最近一年涨幅的起始日期（上年4月最后一个交易日）
  - `recent_end_date`: 最近一年涨幅的结束日期（本年4月最后一个交易日）
  - `recent_one_year_price_change_pct`: 最近一年涨幅百分比
  - `price_change_pct`: 公告后一年涨幅百分比
- **优化**：批量获取所有需要日期的收盘价和复权因子，避免逐个股票查询

## 使用方法

### 完整运行
```bash
python download_stock_data.py
```

这将按顺序执行以下步骤：
1. 下载股票列表
2. 下载交易日历
3. 下载2020-2024年年报财务数据
4. 下载2020-2024年财务指标
5. 下载4月最后一个交易日的市场指标
6. 计算两个时间段的股价涨幅

### 分步运行

#### 仅下载股票列表
```python
from download_stock_data import *
init_database()
download_stock_basic()
```

#### 仅下载交易日历
```python
from download_stock_data import *
init_database()
download_trade_calendar()
```

#### 仅下载特定年份财务数据
```python
from download_stock_data import *
init_database()
download_financial_data_vip('20231231')
download_fina_indicator_vip('20231231')
```

#### 仅下载市场指标（4月最后一个交易日）
```python
from download_stock_data import *
download_daily_basic()
```

#### 仅计算股价涨幅
```python
from download_stock_data import *
calculate_price_change()
```

## 数据库结构

所有数据保存在SQLite数据库文件`stock_data.db`中。

### 数据表

1. **stock_basic** - 股票基础信息
2. **trade_cal** - 交易日历
3. **income** - 利润表
4. **balancesheet** - 资产负债表
5. **cashflow** - 现金流量表
6. **fina_indicator** - 财务指标
7. **daily_basic** - 每日指标
8. **price_change** - 股价涨幅
   - 包含公告后一年涨幅和最近一年涨幅两个指标

详细字段说明请参考`README.md`

## 注意事项

### API限制
- 普通接口：2000积分
- VIP接口（财务数据）：5000积分
- 交易日历接口：2000积分

### 运行时间
- 股票列表：约1分钟
- 交易日历：约1分钟
- 每年财务数据：约2-3分钟（含三张表）
- 每年财务指标：约1-2分钟
- 市场指标：约1-2分钟（一次性获取全市场4月最后一个交易日数据）
- 股价涨幅计算：约10-20分钟（批量获取所有需要日期的收盘价和复权因子）

### 数据完整性
- 财务数据：按公告日获取，每只股票可能有多次公告
- 每日指标：只获取交易日数据，非交易日无数据
- 股价涨幅：只计算起始日期和结束日期都有交易日的股票

### 错误处理
- 网络错误会自动跳过并继续处理
- 已有数据不会重复下载（使用`if_exists='append'`）
- 失败的股票会记录错误日志

## 常见问题

### Q1: 提示积分不足
A: 请到Tushare官网（https://tushare.pro）检查你的积分余额，财务数据需要至少5000积分。

### Q2: 下载中断怎么办
A: 脚本支持断点续传，已下载的数据会保存在数据库中，重新运行时会继续下载未完成的部分。

### Q3: 如何更新数据
A: 直接运行脚本，财务数据会覆盖已有报表期数据，每日指标会追加新日期数据。

### Q4: 数据库文件过大
A: 可以使用SQLite工具压缩数据库，或者删除不需要的数据表。

### Q5: 如何导出数据
A: 使用Python的pandas读取SQLite数据：
```python
import pandas as pd
import sqlite3

conn = sqlite3.connect('stock_data.db')
df = pd.read_sql('SELECT * FROM income WHERE end_date="20231231"', conn)
df.to_excel('income_2023.xlsx', index=False)
```

## 数据查询示例

### 查询某只股票的财务数据
```python
import pandas as pd
import sqlite3

conn = sqlite3.connect('stock_data.db')

# 查询平安银行2023年利润表
df = pd.read_sql('''
    SELECT * FROM income 
    WHERE ts_code='000001.SZ' AND end_date='20231231'
    ORDER BY ann_date DESC
''', conn)
```

### 查询涨幅最高的股票（公告后一年涨幅）
```python
import pandas as pd
import sqlite3

conn = sqlite3.connect('stock_data.db')

df = pd.read_sql('''
    SELECT * FROM price_change 
    WHERE price_change_pct IS NOT NULL
    ORDER BY price_change_pct DESC 
    LIMIT 10
''', conn)
```

### 查询最近一年涨幅最高的股票
```python
import pandas as pd
import sqlite3

conn = sqlite3.connect('stock_data.db')

df = pd.read_sql('''
    SELECT * FROM price_change 
    WHERE recent_one_year_price_change_pct IS NOT NULL
    ORDER BY recent_one_year_price_change_pct DESC 
    LIMIT 10
''', conn)
```

### 查询特定日期的市场指标（4月最后一个交易日）
```python
import pandas as pd
import sqlite3

conn = sqlite3.connect('stock_data.db')

df = pd.read_sql('''
    SELECT * FROM daily_basic 
    WHERE trade_date='20240430'
    ORDER BY turnover_rate DESC
    LIMIT 20
''', conn)
```

### 查询某年份4月最后一个交易日
```python
import pandas as pd
import sqlite3

conn = sqlite3.connect('stock_data.db')

# 查询2024年4月最后一个交易日
cursor = conn.cursor()
cursor.execute('''
    SELECT cal_date FROM trade_cal 
    WHERE cal_date LIKE '202404%' AND is_open = '1'
    ORDER BY cal_date DESC LIMIT 1
''')
result = cursor.fetchone()
print(f"2024年4月最后一个交易日: {result[0] if result else '无数据'}")
```

## 版本信息

- 脚本版本：3.0.0
- Tushare SDK要求：>= 1.2.26
- Python要求：>= 3.6
- 最后更新：2026年3月

## 更新日志

### v3.0.0 (2026-03-22)
- 新增步骤2：下载交易日历
- 步骤3、4改为4月最后一个交易日（而非固定4月30日）
- 步骤6股价涨幅计算优化：
  - 公告后一年涨幅：本年4月最后一个交易日 → 次年4月最后一个交易日
  - 最近一年涨幅：上年4月最后一个交易日 → 本年4月最后一个交易日
  - 批量获取所有需要日期的收盘价和复权因子，避免逐个股票查询
- 使用 daily_basic + adj_factor 替代 daily 接口

### v2.0.0 (2026-03-21)
- 时间范围扩展为2020-2024年
- 财务指标仅保留4月30日公布的数据
- 市场指标改为下载4月底全市场数据
- 股价涨幅计算两个时间段：公告后一年涨幅、最近一年涨幅
- 接口优化：使用 pro.daily + pro.adj_factor 替代 ts.pro_bar

### v1.0.0 (2024-03-21)
- 初始版本
- 支持下载股票列表
- 支持下载2021-2023年年报数据
- 支持下载财务指标和每日指标
- 支持计算公告一年后股价涨幅