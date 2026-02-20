"""
数据库模型定义
包含股票数据、交易记录、持仓等信息的模型
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class StockInfo(db.Model):
    """股票基本信息表"""
    __tablename__ = 'stock_info'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(20), nullable=False, index=True)  # 股票代码
    name = db.Column(db.String(100), nullable=False)  # 股票名称
    industry = db.Column(db.String(100))  # 所属行业
    concept = db.Column(db.String(200))  # 所属概念
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<StockInfo {self.symbol} - {self.name}>'

class DailyMarketData(db.Model):
    """每日市场数据表"""
    __tablename__ = 'daily_market_data'
    
    id = db.Column(db.Integer, primary_key=True)
    trade_date = db.Column(db.Date, nullable=False, index=True)  # 交易日期
    symbol = db.Column(db.String(20), nullable=False, index=True)  # 股票代码
    name = db.Column(db.String(100), nullable=False)  # 股票名称
    open_price = db.Column(db.Float)  # 开盘价
    close_price = db.Column(db.Float)  # 收盘价
    high_price = db.Column(db.Float)  # 最高价
    low_price = db.Column(db.Float)  # 最低价
    volume = db.Column(db.BigInteger)  # 成交量
    turnover = db.Column(db.Float)  # 成交额
    change_percent = db.Column(db.Float)  # 涨跌幅(%)
    change_amount = db.Column(db.Float)  # 涨跌额
    turnover_rate = db.Column(db.Float)  # 换手率
    pe_ratio = db.Column(db.Float)  # 市盈率
    pb_ratio = db.Column(db.Float)  # 市净率
    total_value = db.Column(db.Float)  # 总市值
    circulating_value = db.Column(db.Float)  # 流通市值
    limit_up = db.Column(db.Boolean)  # 是否涨停
    limit_down = db.Column(db.Boolean)  # 是否跌停
    continuous_limit_up_count = db.Column(db.Integer, default=0)  # 连续涨停次数
    continuous_limit_down_count = db.Column(db.Integer, default=0)  # 连续跌停次数
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<DailyMarketData {self.trade_date} {self.symbol} {self.close_price}>'

class ConceptIndustryData(db.Model):
    """概念/行业板块数据表"""
    __tablename__ = 'concept_industry_data'
    
    id = db.Column(db.Integer, primary_key=True)
    data_type = db.Column(db.String(20), nullable=False)  # 'concept' 或 'industry'
    name = db.Column(db.String(100), nullable=False, index=True)  # 板块名称
    stock_count = db.Column(db.Integer, default=0)  # 板块内股票数量
    limit_up_count = db.Column(db.Integer, default=0)  # 涨停家数
    limit_down_count = db.Column(db.Integer, default=0)  # 跌停家数
    avg_change_percent = db.Column(db.Float)  # 平均涨跌幅
    total_volume = db.Column(db.BigInteger)  # 总成交量
    total_turnover = db.Column(db.Float)  # 总成交额
    strength_score = db.Column(db.Float)  # 强度评分
    rank = db.Column(db.Integer)  # 排名
    trade_date = db.Column(db.Date, nullable=False, index=True)  # 交易日期
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<ConceptIndustryData {self.data_type} {self.name} {self.strength_score}>'

class MarketSummary(db.Model):
    """市场整体数据摘要表"""
    __tablename__ = 'market_summary'
    
    id = db.Column(db.Integer, primary_key=True)
    trade_date = db.Column(db.Date, nullable=False, index=True)  # 交易日期
    trade_time = db.Column(db.DateTime, nullable=False, index=True)  # 交易时间点
    total_stocks = db.Column(db.Integer, default=0)  # 总股票数
    limit_up_total = db.Column(db.Integer, default=0)  # 涨停总数
    limit_down_total = db.Column(db.Integer, default=0)  # 跌停总数
    up_5_percent = db.Column(db.Integer, default=0)  # 上涨5%以上股票数
    down_5_percent = db.Column(db.Integer, default=0)  # 下跌5%以上股票数
    up_stocks = db.Column(db.Integer, default=0)  # 上涨股票数
    down_stocks = db.Column(db.Integer, default=0)  # 下跌股票数
    flat_stocks = db.Column(db.Integer, default=0)  # 平盘股票数
    total_volume = db.Column(db.BigInteger)  # 总成交量
    total_turnover = db.Column(db.Float)  # 总成交额
    market_temperature = db.Column(db.Float)  # 市场温度值
   炸板_count = db.Column(db.Integer, default=0)  # 炸板数
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<MarketSummary {self.trade_date} {self.trade_time} T:{self.market_temperature}>'

class ContinuousLimitData(db.Model):
    """连续涨跌停数据表"""
    __tablename__ = 'continuous_limit_data'
    
    id = db.Column(db.Integer, primary_key=True)
    trade_date = db.Column(db.Date, nullable=False, index=True)  # 交易日期
    continuous_days = db.Column(db.Integer, nullable=False)  # 连续天数
    stock_symbol = db.Column(db.String(20), nullable=False)  # 股票代码
    stock_name = db.Column(db.String(100), nullable=False)  # 股票名称
    is_limit_up = db.Column(db.Boolean, default=True)  # 是否涨停(否则为跌停)
    close_price = db.Column(db.Float)  # 当日收盘价
    change_percent = db.Column(db.Float)  # 涨跌幅
    volume = db.Column(db.BigInteger)  # 成交量
    turnover = db.Column(db.Float)  # 成交额
    next_day_open_price = db.Column(db.Float)  # 次日开盘价
    next_day_close_price = db.Column(db.Float)  # 次日收盘价
    next_day_change_percent = db.Column(db.Float)  # 次日涨跌幅
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<ContinuousLimitData {self.stock_symbol} {self.continuous_days} days>'

class TradingRecord(db.Model):
    """交易记录表"""
    __tablename__ = 'trading_records'
    
    id = db.Column(db.Integer, primary_key=True)
    strategy_name = db.Column(db.String(100), nullable=False)  # 策略名称
    stock_symbol = db.Column(db.String(20), nullable=False)  # 股票代码
    stock_name = db.Column(db.String(100), nullable=False)  # 股票名称
    trade_type = db.Column(db.String(20), nullable=False)  # 'buy' 或 'sell'
    price = db.Column(db.Float, nullable=False)  # 交易价格
    quantity = db.Column(db.Integer, nullable=False)  # 交易数量
    amount = db.Column(db.Float, nullable=False)  # 交易金额
    trade_time = db.Column(db.DateTime, nullable=False, index=True)  # 交易时间
    commission = db.Column(db.Float, default=0)  # 手续费
    profit_loss = db.Column(db.Float)  # 盈亏金额
    note = db.Column(db.Text)  # 备注
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<TradingRecord {self.trade_type} {self.stock_symbol} {self.amount}>'

class Position(db.Model):
    """持仓表"""
    __tablename__ = 'positions'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_symbol = db.Column(db.String(20), nullable=False, index=True)  # 股票代码
    stock_name = db.Column(db.String(100), nullable=False)  # 股票名称
    quantity = db.Column(db.Integer, nullable=False, default=0)  # 持仓数量
    available_quantity = db.Column(db.Integer, nullable=False, default=0)  # 可用数量
    cost_price = db.Column(db.Float)  # 成本价
    current_price = db.Column(db.Float)  # 当前价格
    market_value = db.Column(db.Float)  # 市值
    profit_loss = db.Column(db.Float)  # 盈亏金额
    profit_loss_ratio = db.Column(db.Float)  # 盈亏比例
    last_updated = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # 最后更新时间
    created_at = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f'<Position {self.stock_symbol} {self.quantity}>'

class SelectedStocks(db.Model):
    """每日选股结果表"""
    __tablename__ = 'selected_stocks'
    
    id = db.Column(db.Integer, primary_key=True)
    selected_date = db.Column(db.Date, nullable=False, index=True)  # 选股日期
    strategy_name = db.Column(db.String(100), nullable=False)  # 策略名称
    stock_symbol = db.Column(db.String(20), nullable=False)  # 股票代码
    stock_name = db.Column(db.String(100), nullable=False)  # 股票名称
    score = db.Column(db.Float)  # 评分
    reason = db.Column(db.Text)  # 选股理由
    status = db.Column(db.String(20), default='active')  # 状态: active, bought, sold
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f'<SelectedStocks {self.selected_date} {self.stock_symbol}>'