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
            ann_date TEXT,
            end_date TEXT,
            first_price REAL,
            last_price REAL,
            price_change_pct REAL,
            start_date TEXT,
            end_date_range TEXT,
            recent_one_year_price_change_pct REAL,
            recent_start_date TEXT,
            recent_end_date TEXT,
            UNIQUE(ts_code, ann_date)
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

    return result[0] if result else None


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
    print(f"开始下载{period}财务指标数据（使用VIP接口，仅4月最后一个交易日公布的）...")
    pro = ts.pro_api(TUSHARE_TOKEN)

    df = pro.fina_indicator_vip(period=period)

    year = int(period[:4]) + 1
    target_date = get_april_last_trading_day(year)

    if target_date:
        df = df[df["ann_date"] == target_date]
    else:
        df = pd.DataFrame()

    conn = sqlite3.connect(DB_FILE)
    df.to_sql("fina_indicator", conn, if_exists="append", index=False)
    conn.close()

    print(f"{period}财务指标数据下载完成，共{len(df)}条（{target_date}公布）")
    return df


def download_daily_basic():
    print("开始下载4月底的市场指标数据...")
    pro = ts.pro_api(TUSHARE_TOKEN)

    conn = sqlite3.connect(DB_FILE)

    income_df = pd.read_sql(
        'SELECT DISTINCT end_date FROM income WHERE end_date LIKE "____1231"',
        conn,
    )

    april_dates = {}
    for end_date in income_df["end_date"]:
        year = int(end_date[:4]) + 1
        april_last_day = get_april_last_trading_day(year)
        if april_last_day:
            april_dates[april_last_day] = end_date

    print(f"共{len(april_dates)}个4月底日期需要下载")

    for april_date in april_dates:
        try:
            df = pro.daily_basic(trade_date=april_date)
            if df is not None and len(df) > 0:
                df.to_sql("daily_basic", conn, if_exists="append", index=False)
                print(f"{april_date}市场指标下载完成，{len(df)}条")
            else:
                print(f"{april_date}无数据")
        except Exception as e:
            print(f"{april_date}下载失败：{e}")

    conn.close()
    print("市场指标数据下载完成")


def get_announcement_dates():
    conn = sqlite3.connect(DB_FILE)

    income_df = pd.read_sql(
        'SELECT ts_code, ann_date, end_date FROM income WHERE end_date LIKE "____1231"',
        conn,
    )

    conn.close()

    return income_df


def calculate_price_change():
    print("开始计算股价涨幅...")
    pro = ts.pro_api(TUSHARE_TOKEN)

    conn = sqlite3.connect(DB_FILE)

    ann_df = pd.read_sql(
        'SELECT ts_code, ann_date, end_date FROM income WHERE end_date LIKE "____1231"',
        conn,
    )

    conn.close()

    today = datetime.now()
    today_str = today.strftime("%Y%m%d")

    results = []

    all_years = set()
    for idx in range(len(ann_df)):
        end_date = str(ann_df.iloc[idx]["end_date"])
        report_year = int(end_date[:4])
        all_years.add(report_year)
        all_years.add(report_year + 1)
        all_years.add(report_year + 2)

    april_last_days = {}
    for year in all_years:
        april_day = get_april_last_trading_day(year)
        if april_day:
            april_last_days[year] = april_day

    all_dates = list(set(april_last_days.values()))

    print(f"共需要{len(all_dates)}个交易日的数据")

    print("正在下载所有需要日期的收盘价数据...")
    daily_basic_data = {}
    for date in all_dates:
        df = pro.daily_basic(trade_date=date, fields="ts_code,close")
        if df is not None and len(df) > 0:
            daily_basic_data[date] = dict(zip(df["ts_code"], df["close"]))
        else:
            daily_basic_data[date] = {}
        print(f"已下载{date}的收盘价数据，{len(daily_basic_data[date])}条")

    print("正在下载所有需要日期的复权因子数据...")
    adj_factor_data = {}
    for date in all_dates:
        df = pro.adj_factor(trade_date=date)
        if df is not None and len(df) > 0:
            adj_factor_data[date] = dict(zip(df["ts_code"], df["adj_factor"]))
        else:
            adj_factor_data[date] = {}
        print(f"已下载{date}的复权因子数据，{len(adj_factor_data[date])}条")

    for idx in range(len(ann_df)):
        ts_code = str(ann_df.iloc[idx]["ts_code"])
        ann_date = str(ann_df.iloc[idx]["ann_date"])
        end_date = str(ann_df.iloc[idx]["end_date"])

        try:
            report_year = int(end_date[:4])

            current_year = report_year + 1
            last_year = report_year
            next_year = report_year + 2

            current_year_april = april_last_days.get(current_year)
            last_year_april = april_last_days.get(last_year)
            next_year_april = april_last_days.get(next_year)

            if not current_year_april or not last_year_april:
                continue

            def get_price(trade_date):
                return daily_basic_data.get(trade_date, {}).get(ts_code, None)

            def get_adj_factor(trade_date):
                return adj_factor_data.get(trade_date, {}).get(ts_code, None)

            current_price = get_price(current_year_april)
            last_price = get_price(last_year_april)
            current_adj = get_adj_factor(current_year_april)
            last_adj = get_adj_factor(last_year_april)

            recent_one_year_price_change = None
            if current_price and last_price and current_adj and last_adj:
                adj_current_price = current_price * current_adj
                adj_last_price = last_price * last_adj
                recent_one_year_price_change = (
                    (adj_current_price - adj_last_price) / adj_last_price * 100
                )

            next_price_change = None
            actual_end_date = next_year_april

            if next_year_april:
                if today < datetime.strptime(next_year_april, "%Y%m%d"):
                    df_all = pro.daily(ts_code=ts_code, start_date=current_year_april)
                    if df_all is not None and len(df_all) > 0:
                        actual_end_date = str(df_all.iloc[0]["trade_date"])

                if actual_end_date not in daily_basic_data:
                    df_extra = pro.daily_basic(
                        trade_date=actual_end_date, fields="ts_code,close"
                    )
                    if df_extra is not None and len(df_extra) > 0:
                        daily_basic_data[actual_end_date] = dict(
                            zip(df_extra["ts_code"], df_extra["close"])
                        )
                    else:
                        daily_basic_data[actual_end_date] = {}

                if actual_end_date not in adj_factor_data:
                    df_extra_adj = pro.adj_factor(trade_date=actual_end_date)
                    if df_extra_adj is not None and len(df_extra_adj) > 0:
                        adj_factor_data[actual_end_date] = dict(
                            zip(df_extra_adj["ts_code"], df_extra_adj["adj_factor"])
                        )
                    else:
                        adj_factor_data[actual_end_date] = {}

                actual_end_price = get_price(actual_end_date)
                actual_end_adj = get_adj_factor(actual_end_date)

                if (
                    current_price
                    and actual_end_price
                    and current_adj
                    and actual_end_adj
                ):
                    adj_current_price = current_price * current_adj
                    adj_actual_end_price = actual_end_price * actual_end_adj
                    next_price_change = (
                        (adj_actual_end_price - adj_current_price)
                        / adj_current_price
                        * 100
                    )

            results.append(
                {
                    "ts_code": ts_code,
                    "ann_date": ann_date,
                    "end_date": end_date,
                    "recent_one_year_price_change_pct": recent_one_year_price_change,
                    "recent_start_date": last_year_april,
                    "recent_end_date": current_year_april,
                    "price_change_pct": next_price_change,
                    "start_date": current_year_april,
                    "end_date_range": next_year_april,
                    "actual_end_date": actual_end_date if next_year_april else None,
                }
            )

            if idx % 100 == 0:
                print(f"已处理{idx + 1}/{len(ann_df)}只股票")

        except Exception as e:
            print(f"{ts_code}计算失败：{e}")
            continue

    result_df = pd.DataFrame(results)

    if len(result_df) > 0:
        conn = sqlite3.connect(DB_FILE)
        result_df.to_sql("price_change", conn, if_exists="replace", index=False)
        conn.close()

    print(f"股价涨幅计算完成，共{len(result_df)}条记录")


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

    print("\n=== 步骤5：下载每日指标数据 ===")
    download_daily_basic()

    print("\n=== 步骤6：计算股价涨幅 ===")
    calculate_price_change()

    print("\n所有任务完成！")


if __name__ == "__main__":
    main()
