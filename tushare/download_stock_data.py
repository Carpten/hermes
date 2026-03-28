import tushare as ts
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
import time
import os

TUSHARE_TOKEN = ""
DB_FILE = "stock_data.db"


def init_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_basic (
            ts_code TEXT PRIMARY KEY,
            symbol TEXT,
            name TEXT,
            area TEXT,
            industry TEXT,
            fullname TEXT,
            enname TEXT,
            cnspell TEXT,
            market TEXT,
            exchange TEXT,
            curr_type TEXT,
            list_status TEXT,
            list_date TEXT,
            delist_date TEXT,
            is_hs TEXT,
            act_name TEXT,
            act_ent_type TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trade_cal (
            cal_date TEXT PRIMARY KEY,
            is_open TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS price_change (
            ts_code TEXT,
            year TEXT,
            recent_one_year_price_change_pct REAL,
            price_change_pct TEXT,
            UNIQUE(ts_code, year)
        )
    """)

    conn.commit()
    conn.close()


def download_stock_basic():
    print("开始下载股票列表...")
    pro = ts.pro_api(TUSHARE_TOKEN)
    df = pro.stock_basic(exchange="", list_status="L")

    conn = sqlite3.connect(DB_FILE)
    df.to_sql("stock_basic", conn, if_exists="replace", index=False)
    conn.close()

    print(f"股票列表下载完成，共{len(df)}只股票")
    return df


def download_trade_calendar():
    print("开始下载交易日历...")
    pro = ts.pro_api(TUSHARE_TOKEN)

    start_date = "20200101"
    end_date = datetime.now().strftime("%Y%m%d")

    df = pro.trade_cal(exchange="SSE", start_date=start_date, end_date=end_date)

    conn = sqlite3.connect(DB_FILE)
    df[["cal_date", "is_open"]].to_sql(
        "trade_cal", conn, if_exists="replace", index=False
    )
    conn.close()

    print(f"交易日历下载完成，共{len(df)}条记录")
    return df


def get_april_last_trading_day(year):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    start_date = f"{year}0401"
    end_date = f"{year}0430"

    cursor.execute(
        "SELECT cal_date FROM trade_cal WHERE cal_date >= ? AND cal_date <= ? AND is_open = '1' ORDER BY cal_date DESC LIMIT 1",
        (start_date, end_date),
    )
    result = cursor.fetchone()

    conn.close()

    return result[0] if result else 20260327


def download_financial_data_vip(period):
    print(f"开始下载{period}财务数据（使用VIP接口）...")
    pro = ts.pro_api(TUSHARE_TOKEN)

    income_df = pro.income_vip(period=period)
    balancesheet_df = pro.balancesheet_vip(period=period)
    cashflow_df = pro.cashflow_vip(period=period)

    conn = sqlite3.connect(DB_FILE)

    income_df.to_sql("income", conn, if_exists="append", index=False)
    balancesheet_df.to_sql("balancesheet", conn, if_exists="append", index=False)
    cashflow_df.to_sql("cashflow", conn, if_exists="append", index=False)

    conn.close()

    print(
        f"{period}财务数据下载完成：利润表{len(income_df)}条，资产负债表{len(balancesheet_df)}条，现金流量表{len(cashflow_df)}条"
    )

    return income_df, balancesheet_df, cashflow_df


def download_fina_indicator_vip(period):
    print(f"开始下载{period}财务指标数据（使用VIP接口）...")
    pro = ts.pro_api(TUSHARE_TOKEN)

    df = pro.fina_indicator_vip(period=period)

    conn = sqlite3.connect(DB_FILE)
    df.to_sql("fina_indicator", conn, if_exists="append", index=False)
    conn.close()

    print(f"{period}财务指标数据下载完成，共{len(df)}条")
    return df


def get_announcement_dates():
    conn = sqlite3.connect(DB_FILE)

    income_df = pd.read_sql(
        'SELECT ts_code, ann_date, end_date FROM income WHERE end_date LIKE "____1231"',
        conn,
    )

    conn.close()

    return income_df


def calculate_price_change(year):
    print(f"开始计算{year}股价涨幅...")
    pro = ts.pro_api(TUSHARE_TOKEN)
    day1 = get_april_last_trading_day(year)
    day2 = get_april_last_trading_day(year + 1)
    day3 = get_april_last_trading_day(year + 2)
    daily1 = pro.daily_basic(trade_date=day1, fields="ts_code,close")
    daily2 = pro.daily_basic(trade_date=day2, fields="ts_code,close")
    daily3 = pro.daily_basic(trade_date=day3, fields="ts_code,close")
    adj1 = pro.adj_factor(trade_date=day1, fields="ts_code,adj_factor")
    adj2 = pro.adj_factor(trade_date=day2, fields="ts_code,adj_factor")
    adj3 = pro.adj_factor(trade_date=day3, fields="ts_code,adj_factor")

    merged1 = pd.merge(daily1, adj1, on="ts_code", how="inner")
    merged2 = pd.merge(daily2, adj2, on="ts_code", how="inner")
    merged3 = pd.merge(daily3, adj3, on="ts_code", how="inner")

    merged1 = merged1.set_index("ts_code")
    merged2 = merged2.set_index("ts_code")
    merged3 = merged3.set_index("ts_code")

    result = pd.DataFrame(
        {
            "recent_one_year_price_change_pct": (
                                                        merged2["close"] * merged2["adj_factor"]
                                                )
                                                / (merged1["close"] * merged1["adj_factor"]),
            "price_change_pct": (merged3["close"] * merged3["adj_factor"])
                                / (merged2["close"] * merged2["adj_factor"]),
        }
    )
    result = result.reset_index()
    print(f'result:{result}')
    result["year"] = str(year)
    conn = sqlite3.connect(DB_FILE)
    result.to_sql("price_change", conn, if_exists="append", index=False)

def main():
    init_database()

    print("=== 步骤1：下载股票列表 ===")
    stock_basic_df = download_stock_basic()

    print("\n=== 步骤2：下载交易日历 ===")
    download_trade_calendar()

    print("\n=== 步骤3：下载年报数据（2020-2024） ===")
    for year in [2020, 2021, 2022, 2023, 2024]:
        period = f"{year}1231"
        download_financial_data_vip(period)
        time.sleep(1)

    print("\n=== 步骤4：下载财务指标数据（2020-2024） ===")
    for year in [2020, 2021, 2022, 2023, 2024]:
        period = f"{year}1231"
        download_fina_indicator_vip(period)
        time.sleep(1)

    print("\n=== 步骤5：计算股价涨幅 ===")
    for year in [2020, 2021, 2022, 2023, 2024]:
        calculate_price_change(year)

    print("\n所有任务完成！")


if __name__ == "__main__":
    main()