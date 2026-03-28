import sqlite3
import pandas as pd


def extract_financial_data(year):
    """
    提取指定年份的财务数据

    Args:
        year: 要提取的年份（如2022, 2023）
    """

    year_str = str(year)
    prev_year = year - 1
    prev_year_str = str(prev_year)

    end_date = f"{year}1231"
    prev_end_date = f"{prev_year}1231"

    year_label = f"{year}年"

    # 连接数据库
    db_path = r"D:\aiprojects\hermes\tushare\stock_data.db"
    conn = sqlite3.connect(db_path)

    print(f"开始提取{year}年财务指标...")
    query_current = f"""
    SELECT 
        fi.ts_code,
        sb.name as stock_name,
        sb.industry,
        fi.roe as roe_current,
        fi.netprofit_margin as netprofit_margin_current,
        fi.grossprofit_margin as grossprofit_margin_current,
        fi.debt_to_assets as debt_to_assets_current,
        fi.current_ratio as current_ratio_current,
        fi.assets_turn as assets_turn_current,
        fi.ar_turn as ar_turn_current,
        fi.or_yoy as revenue_yoy_current,
        fi.netprofit_yoy as netprofit_yoy_current
    FROM fina_indicator fi
    LEFT JOIN stock_basic sb ON fi.ts_code = sb.ts_code
    WHERE fi.end_date = '{end_date}'
    """

    df_current = pd.read_sql_query(query_current, conn)
    # 去重，保留第一条记录
    df_current = df_current.drop_duplicates(subset=["ts_code"], keep="first")
    print(f"{year}年财务指标数据: {len(df_current)} 条")

    print(f"\n开始提取{prev_year}年财务指标...")
    query_prev = f"""
    SELECT 
        ts_code,
        roe as roe_prev,
        netprofit_margin as netprofit_margin_prev,
        grossprofit_margin as grossprofit_margin_prev,
        debt_to_assets as debt_to_assets_prev,
        current_ratio as current_ratio_prev,
        assets_turn as assets_turn_prev,
        ar_turn as ar_turn_prev,
        or_yoy as revenue_yoy_prev,
        netprofit_yoy as netprofit_yoy_prev
    FROM fina_indicator
    WHERE end_date = '{prev_end_date}'
    """

    df_prev = pd.read_sql_query(query_prev, conn)
    # 去重，保留第一条记录
    df_prev = df_prev.drop_duplicates(subset=["ts_code"], keep="first")
    print(f"{prev_year}年财务指标数据: {len(df_prev)} 条")

    print("\n开始提取利润表数据...")
    query_income = f"""
    SELECT 
        ts_code,
        end_date,
        revenue,
        rd_exp,
        total_cogs
    FROM income
    WHERE end_date IN ('{prev_end_date}', '{end_date}')
    """

    df_income = pd.read_sql_query(query_income, conn)
    # 去重，保留第一条记录
    df_income = df_income.drop_duplicates(subset=["ts_code", "end_date"], keep="first")
    print(f"利润表数据: {len(df_income)} 条")

    print("\n开始提取资产负债表数据...")
    query_balance = f"""
    SELECT 
        ts_code,
        end_date,
        contract_liab,
        total_liab
    FROM balancesheet
    WHERE end_date IN ('{prev_end_date}', '{end_date}')
    """

    df_balance = pd.read_sql_query(query_balance, conn)
    # 去重，保留第一条记录
    df_balance = df_balance.drop_duplicates(
        subset=["ts_code", "end_date"], keep="first"
    )
    print(f"资产负债表数据: {len(df_balance)} 条")

    print(f"\n开始提取股价变化数据...")
    query_price = f"""
    SELECT 
        ts_code,
        recent_one_year_price_change_pct,
        price_change_pct
    FROM price_change
    WHERE year = '{year_str}'
    """

    df_price = pd.read_sql_query(query_price, conn)
    print(f"股价变化数据: {len(df_price)} 条")

    conn.close()

    print("\n合并数据...")
    df = df_current.copy()

    df = df.merge(df_prev, on="ts_code", how="left")

    income_current = df_income[df_income["end_date"] == end_date][
        ["ts_code", "revenue", "rd_exp", "total_cogs"]
    ].copy()
    income_current.columns = [
        "ts_code",
        "revenue_current",
        "rd_exp_current",
        "total_cogs_current",
    ]

    income_prev = df_income[df_income["end_date"] == prev_end_date][
        ["ts_code", "revenue", "rd_exp", "total_cogs"]
    ].copy()
    income_prev.columns = ["ts_code", "revenue_prev", "rd_exp_prev", "total_cogs_prev"]

    df = df.merge(income_current, on="ts_code", how="left")
    df = df.merge(income_prev, on="ts_code", how="left")

    balance_current = df_balance[df_balance["end_date"] == end_date][
        ["ts_code", "contract_liab", "total_liab"]
    ].copy()
    balance_current.columns = ["ts_code", "contract_liab_current", "total_liab_current"]

    balance_prev = df_balance[df_balance["end_date"] == prev_end_date][
        ["ts_code", "contract_liab", "total_liab"]
    ].copy()
    balance_prev.columns = ["ts_code", "contract_liab_prev", "total_liab_prev"]

    df = df.merge(balance_current, on="ts_code", how="left")
    df = df.merge(balance_prev, on="ts_code", how="left")

    df = df.merge(df_price, on="ts_code", how="left")

    print(f"合并后的数据行数: {len(df)}")

    print("\n计算同比增长...")
    df[f"{year_label}roe同比增长"] = df["roe_current"] - df["roe_prev"]
    df[f"{year_label}netprofit_margin同比增长"] = (
        df["netprofit_margin_current"] - df["netprofit_margin_prev"]
    )
    df[f"{year_label}grossprofit_margin同比增长"] = (
        df["grossprofit_margin_current"] - df["grossprofit_margin_prev"]
    )
    df[f"{year_label}debt_to_assets同比增长"] = (
        df["debt_to_assets_current"] - df["debt_to_assets_prev"]
    )
    df[f"{year_label}current_ratio同比增长"] = (
        df["current_ratio_current"] - df["current_ratio_prev"]
    )
    df[f"{year_label}assets_turn同比增长"] = (
        df["assets_turn_current"] - df["assets_turn_prev"]
    )
    df[f"{year_label}ar_turn同比增长同比增长"] = (
        df["ar_turn_current"] - df["ar_turn_prev"]
    )
    df[f"{year_label}revenue_yoy同比增长"] = (
        df["revenue_yoy_current"] - df["revenue_yoy_prev"]
    )
    df[f"{year_label}netprofit_yoy同比增长"] = (
        df["netprofit_yoy_current"] - df["netprofit_yoy_prev"]
    )

    print("\n计算衍生指标...")
    df[f"{year_label}rd_exp_to_revenue"] = (
        df["rd_exp_current"] / df["revenue_current"]
    ).fillna(0)
    rd_exp_to_revenue_prev = (df["rd_exp_prev"] / df["revenue_prev"]).fillna(0)
    df[f"{year_label}rd_exp_to_revenue同比增长"] = (
        df[f"{year_label}rd_exp_to_revenue"] - rd_exp_to_revenue_prev
    )

    df[f"{year_label}sales_cost_rate"] = (
        df["total_cogs_current"] / df["revenue_current"]
    ).fillna(0)
    sales_cost_rate_prev = (df["total_cogs_prev"] / df["revenue_prev"]).fillna(0)
    df[f"{year_label}sales_cost_rate同比增长"] = (
        df[f"{year_label}sales_cost_rate"] - sales_cost_rate_prev
    )

    df[f"{year_label}contract_liabilities_ratio"] = (
        df["contract_liab_current"] / df["total_liab_current"]
    ).fillna(0)
    contract_liabilities_ratio_prev = (
        df["contract_liab_prev"] / df["total_liab_prev"]
    ).fillna(0)
    df[f"{year_label}contract_liabilities_ratio同比增长"] = (
        df[f"{year_label}contract_liabilities_ratio"] - contract_liabilities_ratio_prev
    )

    print("\n选择最终字段...")
    result = df[
        [
            "ts_code",
            "stock_name",
            "industry",
            "roe_current",
            f"{year_label}roe同比增长",
            "netprofit_margin_current",
            f"{year_label}netprofit_margin同比增长",
            "grossprofit_margin_current",
            f"{year_label}grossprofit_margin同比增长",
            "debt_to_assets_current",
            f"{year_label}debt_to_assets同比增长",
            "current_ratio_current",
            f"{year_label}current_ratio同比增长",
            "assets_turn_current",
            f"{year_label}assets_turn同比增长",
            f"{year_label}rd_exp_to_revenue",
            f"{year_label}rd_exp_to_revenue同比增长",
            f"{year_label}sales_cost_rate",
            f"{year_label}sales_cost_rate同比增长",
            f"{year_label}contract_liabilities_ratio",
            f"{year_label}contract_liabilities_ratio同比增长",
            "ar_turn_current",
            f"{year_label}ar_turn同比增长同比增长",
            "revenue_yoy_current",
            f"{year_label}revenue_yoy同比增长",
            "netprofit_yoy_current",
            f"{year_label}netprofit_yoy同比增长",
            "recent_one_year_price_change_pct",
            "price_change_pct",
        ]
    ]

    result.columns = [
        "股票代码",
        "股票名称",
        "行业",
        "roe",
        "roe同比增长",
        "netprofit_margin",
        "netprofit_margin同比增长",
        "grossprofit_margin",
        "grossprofit_margin同比增长",
        "debt_to_assets",
        "debt_to_assets同比增长",
        "current_ratio",
        "current_ratio同比增长",
        "assets_turn",
        "assets_turn同比增长",
        "rd_exp_to_revenue",
        "rd_exp_to_revenue同比增长",
        "sales_cost_rate",
        "sales_cost_rate同比增长",
        "contract_liabilities_ratio",
        "contract_liabilities_ratio同比增长",
        "ar_turn",
        "ar_turn同比增长同比增长",
        "revenue_yoy",
        "revenue_yoy同比增长",
        "netprofit_yoy",
        "netprofit_yoy同比增长",
        "最近一年涨幅",
        "后一年涨幅",
    ]

    output_path = rf"D:\aiprojects\hermes\model\financial_data_{year}.csv"
    result.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n数据已导出到: {output_path}")
    print(f"共提取 {len(result)} 只股票的数据")

    return result


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        year = int(sys.argv[1])
    else:
        year = 2022

    print(f"开始提取{year}年财务数据...")
    extract_financial_data(year)
