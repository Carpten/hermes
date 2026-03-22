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
