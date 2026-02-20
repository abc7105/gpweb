"""
数据采集模块
负责从QMT获取股票数据并存储到数据库
"""

import os
import sys
import pandas as pd
from datetime import datetime, timedelta, date
import time
import threading
from typing import Dict, List, Optional

# 模拟QMT接口（实际使用时替换为真实的QMT接口）
class MockQMTAPI:
    """
    模拟QMT API接口，用于开发测试
    在实际部署时，替换为真实的QMT接口
    """
    
    @staticmethod
    def get_concept_industry_rankings():
        """获取概念和行业板块排名数据"""
        # 模拟概念板块数据
        concepts = [
            {'name': '人工智能', 'limit_up_count': 15, 'limit_down_count': 2, 'avg_change': 3.5},
            {'name': '新能源汽车', 'limit_up_count': 12, 'limit_down_count': 1, 'avg_change': 2.8},
            {'name': '芯片半导体', 'limit_up_count': 10, 'limit_down_count': 3, 'avg_change': 2.2},
            {'name': '光伏', 'limit_up_count': 8, 'limit_down_count': 4, 'avg_change': 1.9},
            {'name': '医药生物', 'limit_up_count': 6, 'limit_down_count': 5, 'avg_change': 0.8},
        ]
        
        # 模拟行业板块数据
        industries = [
            {'name': '计算机', 'limit_up_count': 18, 'limit_down_count': 2, 'avg_change': 3.2},
            {'name': '电子', 'limit_up_count': 14, 'limit_down_count': 3, 'avg_change': 2.6},
            {'name': '汽车', 'limit_up_count': 11, 'limit_down_count': 1, 'avg_change': 2.1},
            {'name': '电力设备', 'limit_up_count': 9, 'limit_down_count': 4, 'avg_change': 1.7},
            {'name': '医药', 'limit_up_count': 7, 'limit_down_count': 6, 'avg_change': 0.6},
        ]
        
        return concepts, industries
    
    @staticmethod
    def get_market_summary():
        """获取市场整体摘要数据"""
        # 模拟市场整体数据
        return {
            'total_stocks': 5200,
            'limit_up_total': 78,
            'limit_down_total': 12,
            'up_5_percent': 420,
            'down_5_percent': 280,
            'up_stocks': 3200,
            'down_stocks': 1800,
            'flat_stocks': 200,
            'total_volume': 123456789012,
            'total_turnover': 15678901234.56,
            '炸板_count': 25
        }
    
    @staticmethod
    def get_continuous_limit_data():
        """获取连续涨跌停数据"""
        # 模拟连续涨停/跌停数据
        return [
            {'symbol': '000001', 'name': '平安银行', 'days': 1, 'is_limit_up': True},
            {'symbol': '000002', 'name': '万科A', 'days': 2, 'is_limit_up': True},
            {'symbol': '600000', 'name': '浦发银行', 'days': 1, 'is_limit_up': True},
            {'symbol': '000009', 'name': '中国宝安', 'days': 3, 'is_limit_up': True},
            {'symbol': '600036', 'name': '招商银行', 'days': 1, 'is_limit_up': True},
        ]
    
    @staticmethod
    def get_stock_list():
        """获取股票列表"""
        # 模拟股票数据
        stocks = []
        symbols = ['000001', '000002', '600000', '000009', '600036', '000858', '000568', '600519']
        names = ['平安银行', '万科A', '浦发银行', '中国宝安', '招商银行', '五粮液', '泸州老窖', '贵州茅台']
        
        for i, (sym, name) in enumerate(zip(symbols, names)):
            stocks.append({
                'symbol': sym,
                'name': name,
                'close': 10.0 + i * 0.5,
                'change_percent': 2.0 + i * 0.2,
                'volume': 1000000 + i * 100000,
                'turnover': 10000000 + i * 1000000,
                'limit_up': i < 3,
                'limit_down': False,
                'industry': '金融' if i < 4 else '消费',
                'concept': '银行' if i < 4 else '白酒'
            })
        
        return stocks

class DataCollector:
    """数据采集器"""
    
    def __init__(self, app, db):
        self.app = app
        self.db = db
        self.qmt_api = MockQMTAPI()  # 实际使用时替换为真实的QMT接口
        self.is_running = False
        self.collection_thread = None
        
    def collect_basic_stock_info(self):
        """收集股票基本信息"""
        with self.app.app_context():
            stocks = self.qmt_api.get_stock_list()
            
            for stock in stocks:
                existing = self.db.session.query(self.app.models.StockInfo).filter_by(symbol=stock['symbol']).first()
                
                if not existing:
                    stock_info = self.app.models.StockInfo(
                        symbol=stock['symbol'],
                        name=stock['name'],
                        industry=stock['industry'],
                        concept=stock['concept']
                    )
                    self.db.session.add(stock_info)
            
            self.db.session.commit()
    
    def collect_daily_market_data(self, trade_date=None):
        """收集每日市场数据"""
        if trade_date is None:
            trade_date = date.today()
            
        with self.app.app_context():
            stocks = self.qmt_api.get_stock_list()
            
            for stock in stocks:
                daily_data = self.app.models.DailyMarketData(
                    trade_date=trade_date,
                    symbol=stock['symbol'],
                    name=stock['name'],
                    close_price=stock['close'],
                    change_percent=stock['change_percent'],
                    volume=stock['volume'],
                    turnover=stock['turnover'],
                    limit_up=stock['limit_up'],
                    limit_down=stock['limit_down'],
                    continuous_limit_up_count=1 if stock['limit_up'] else 0
                )
                self.db.session.add(daily_data)
            
            self.db.session.commit()
    
    def collect_concept_industry_data(self, trade_date=None):
        """收集概念/行业板块数据"""
        if trade_date is None:
            trade_date = date.today()
            
        with self.app.app_context():
            concepts, industries = self.qmt_api.get_concept_industry_rankings()
            
            # 处理概念板块数据
            for i, concept in enumerate(concepts):
                concept_data = self.app.models.ConceptIndustryData(
                    data_type='concept',
                    name=concept['name'],
                    limit_up_count=concept['limit_up_count'],
                    limit_down_count=concept['limit_down_count'],
                    avg_change_percent=concept['avg_change'],
                    strength_score=concept['limit_up_count'] * 2 + concept['avg_change'],
                    rank=i+1,
                    trade_date=trade_date
                )
                self.db.session.add(concept_data)
            
            # 处理行业板块数据
            for i, industry in enumerate(industries):
                industry_data = self.app.models.ConceptIndustryData(
                    data_type='industry',
                    name=industry['name'],
                    limit_up_count=industry['limit_up_count'],
                    limit_down_count=industry['limit_down_count'],
                    avg_change_percent=industry['avg_change'],
                    strength_score=industry['limit_up_count'] * 2 + industry['avg_change'],
                    rank=i+1,
                    trade_date=trade_date
                )
                self.db.session.add(industry_data)
            
            self.db.session.commit()
    
    def collect_market_summary(self, trade_date=None):
        """收集市场整体摘要数据"""
        if trade_date is None:
            trade_date = date.today()
            
        with self.app.app_context():
            market_summary = self.qmt_api.get_market_summary()
            
            summary = self.app.models.MarketSummary(
                trade_date=trade_date,
                trade_time=datetime.now(),
                total_stocks=market_summary['total_stocks'],
                limit_up_total=market_summary['limit_up_total'],
                limit_down_total=market_summary['limit_down_total'],
                up_5_percent=market_summary['up_5_percent'],
                down_5_percent=market_summary['down_5_percent'],
                up_stocks=market_summary['up_stocks'],
                down_stocks=market_summary['down_stocks'],
                flat_stocks=market_summary['flat_stocks'],
                total_volume=market_summary['total_volume'],
                total_turnover=market_summary['total_turnover'],
                market_temperature=self._calculate_market_temperature(market_summary),
                炸板_count=market_summary['炸板_count']
            )
            self.db.session.add(summary)
            self.db.session.commit()
    
    def _calculate_market_temperature(self, market_summary):
        """计算市场温度"""
        # 简单的市场温度计算公式，可以根据需要调整
        total_active = market_summary['up_stocks'] + market_summary['down_stocks']
        if total_active == 0:
            return 50.0  # 默认温度
        
        # 计算上涨权重（涨停、上涨5%以上、普通上涨）
        up_weight = (
            market_summary['limit_up_total'] * 3 +  # 涨停权重最高
            market_summary['up_5_percent'] * 2 +    # 涨幅5%以上次之
            (market_summary['up_stocks'] - market_summary['up_5_percent']) * 1  # 普通上涨
        )
        
        # 计算下跌权重（跌停、下跌5%以上、普通下跌）
        down_weight = (
            market_summary['limit_down_total'] * 3 +  # 跌停权重最高
            market_summary['down_5_percent'] * 2 +    # 跌幅5%以上次之
            (market_summary['down_stocks'] - market_summary['down_5_percent']) * 1  # 普通下跌
        )
        
        # 温度范围0-100，50为中性
        temperature = 50 + ((up_weight - down_weight) / max(total_active, 1)) * 10
        return max(0, min(100, temperature))  # 限制在0-100范围内
    
    def collect_continuous_limit_data(self, trade_date=None):
        """收集连续涨跌停数据"""
        if trade_date is None:
            trade_date = date.today()
            
        with self.app.app_context():
            continuous_data = self.qmt_api.get_continuous_limit_data()
            
            for data in continuous_data:
                limit_data = self.app.models.ContinuousLimitData(
                    trade_date=trade_date,
                    continuous_days=data['days'],
                    stock_symbol=data['symbol'],
                    stock_name=data['name'],
                    is_limit_up=data['is_limit_up']
                )
                self.db.session.add(limit_data)
            
            self.db.session.commit()
    
    def collect_all_data(self, trade_date=None):
        """收集所有数据"""
        print(f"[{datetime.now()}] 开始收集数据...")
        
        # 收集股票基本信息（只需要执行一次）
        try:
            self.collect_basic_stock_info()
        except Exception as e:
            print(f"收集股票基本信息失败: {e}")
        
        # 收集其他数据
        try:
            self.collect_daily_market_data(trade_date)
            self.collect_concept_industry_data(trade_date)
            self.collect_market_summary(trade_date)
            self.collect_continuous_limit_data(trade_date)
            print(f"[{datetime.now()}] 数据收集完成")
        except Exception as e:
            print(f"收集数据失败: {e}")
    
    def start_collection_loop(self, interval_minutes=1):
        """启动数据收集循环"""
        if self.is_running:
            print("数据收集已在运行中")
            return
            
        self.is_running = True
        print(f"启动数据收集循环，间隔 {interval_minutes} 分钟")
        
        def collection_loop():
            while self.is_running:
                try:
                    self.collect_all_data()
                    time.sleep(interval_minutes * 60)  # 转换为秒
                except Exception as e:
                    print(f"数据收集循环出错: {e}")
                    time.sleep(60)  # 出错后等待1分钟再继续
        
        self.collection_thread = threading.Thread(target=collection_loop, daemon=True)
        self.collection_thread.start()
    
    def stop_collection(self):
        """停止数据收集"""
        self.is_running = False
        if self.collection_thread:
            self.collection_thread.join(timeout=5)  # 等待最多5秒
        print("数据收集已停止")

# 示例使用方法
if __name__ == "__main__":
    # 仅为测试目的，实际使用时会在Flask应用中初始化
    pass