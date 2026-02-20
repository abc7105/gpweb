"""
数据分析处理模块
负责对收集到的数据进行分析，生成市场温度计等指标
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
import json

class DataProcessor:
    """数据处理器"""
    
    def __init__(self, app, db):
        self.app = app
        self.db = db
    
    def calculate_market_temperature(self, trade_date=None):
        """计算市场温度指数"""
        if trade_date is None:
            trade_date = date.today()
        
        with self.app.app_context():
            # 获取当天的市场汇总数据
            summary = self.db.session.query(self.app.models.MarketSummary)\
                .filter_by(trade_date=trade_date)\
                .order_by(self.app.models.MarketSummary.trade_time.desc())\
                .first()
            
            if summary:
                return {
                    'temperature': summary.market_temperature,
                    'timestamp': summary.trade_time,
                    'details': {
                        'total_stocks': summary.total_stocks,
                        'limit_up_total': summary.limit_up_total,
                        'limit_down_total': summary.limit_down_total,
                        'up_5_percent': summary.up_5_percent,
                        'down_5_percent': summary.down_5_percent,
                        'up_stocks': summary.up_stocks,
                        'down_stocks': summary.down_stocks
                    }
                }
            else:
                return None
    
    def get_top_concepts_industries(self, data_type='concept', limit=10, trade_date=None):
        """获取涨幅前N名的概念或行业板块"""
        if trade_date is None:
            trade_date = date.today()
        
        with self.app.app_context():
            query = self.db.session.query(self.app.models.ConceptIndustryData)\
                .filter_by(data_type=data_type, trade_date=trade_date)\
                .order_by(self.app.models.ConceptIndustryData.strength_score.desc())\
                .limit(limit)
            
            results = []
            for item in query.all():
                results.append({
                    'name': item.name,
                    'strength_score': item.strength_score,
                    'limit_up_count': item.limit_up_count,
                    'limit_down_count': item.limit_down_count,
                    'avg_change_percent': item.avg_change_percent,
                    'rank': item.rank
                })
            
            return results
    
    def get_board_statistics(self, board_names, trade_date=None):
        """获取指定板块的统计数据"""
        if trade_date is None:
            trade_date = date.today()
        
        with self.app.app_context():
            results = {}
            for board_name in board_names:
                query = self.db.session.query(self.app.models.ConceptIndustryData)\
                    .filter_by(name=board_name, trade_date=trade_date)\
                    .first()
                
                if query:
                    results[board_name] = {
                        'limit_up_count': query.limit_up_count,
                        'limit_down_count': query.limit_down_count,
                        'avg_change_percent': query.avg_change_percent,
                        'strength_score': query.strength_score,
                        'stock_count': query.stock_count
                    }
            
            return results
    
    def get_limit_statistics(self, trade_date=None):
        """获取涨跌停统计"""
        if trade_date is None:
            trade_date = date.today()
        
        with self.app.app_context():
            # 获取市场汇总数据
            summary = self.db.session.query(self.app.models.MarketSummary)\
                .filter_by(trade_date=trade_date)\
                .order_by(self.app.models.MarketSummary.trade_time.desc())\
                .first()
            
            # 获取连续涨停数据
            continuous_limits = self.db.session.query(self.app.models.ContinuousLimitData)\
                .filter_by(trade_date=trade_date)\
                .all()
            
            # 统计各连板数量
            continuous_counts = defaultdict(int)
            continuous_stocks = defaultdict(list)
            
            for item in continuous_limits:
                if item.is_limit_up:
                    continuous_counts[item.continuous_days] += 1
                    continuous_stocks[item.continuous_days].append({
                        'symbol': item.stock_symbol,
                        'name': item.stock_name,
                        'close_price': item.close_price,
                        'change_percent': item.change_percent
                    })
            
            return {
                'summary': {
                    'limit_up_total': summary.limit_up_total if summary else 0,
                    'limit_down_total': summary.limit_down_total if summary else 0,
                    '炸板_count': summary.炸板_count if summary else 0,
                    'up_5_percent': summary.up_5_percent if summary else 0,
                    'down_5_percent': summary.down_5_percent if summary else 0
                },
                'continuous_limits': dict(continuous_counts),
                'continuous_stocks': dict(continuous_stocks)
            }
    
    def analyze_stock_performance(self, stock_symbols, days=5):
        """分析股票近期表现"""
        end_date = date.today()
        start_date = end_date - timedelta(days=days*2)  # 多取几天以防非交易日
        
        with self.app.app_context():
            results = {}
            
            for symbol in stock_symbols:
                # 获取该股票最近几天的数据
                data = self.db.session.query(self.app.models.DailyMarketData)\
                    .filter(
                        self.app.models.DailyMarketData.symbol == symbol,
                        self.app.models.DailyMarketData.trade_date >= start_date,
                        self.app.models.DailyMarketData.trade_date <= end_date
                    )\
                    .order_by(self.app.models.DailyMarketData.trade_date.asc())\
                    .all()
                
                if data:
                    prices = [d.close_price for d in data]
                    changes = [d.change_percent for d in data]
                    
                    results[symbol] = {
                        'current_price': prices[-1] if prices else None,
                        'price_history': prices,
                        'change_history': changes,
                        'avg_change': sum(changes) / len(changes) if changes else 0,
                        'max_change': max(changes) if changes else 0,
                        'min_change': min(changes) if changes else 0
                    }
            
            return results
    
    def get_selected_stocks_analysis(self, strategy_name=None, date_range_days=7):
        """获取选股票策略分析"""
        end_date = date.today()
        start_date = end_date - timedelta(days=date_range_days)
        
        with self.app.app_context():
            query = self.db.session.query(self.app.models.SelectedStocks)
            
            if strategy_name:
                query = query.filter_by(strategy_name=strategy_name)
            
            selected_stocks = query.filter(
                self.app.models.SelectedStocks.selected_date >= start_date,
                self.app.models.SelectedStocks.selected_date <= end_date
            ).all()
            
            # 按日期分组
            analysis = defaultdict(list)
            for stock in selected_stocks:
                analysis[stock.selected_date].append({
                    'symbol': stock.stock_symbol,
                    'name': stock.stock_name,
                    'score': stock.score,
                    'reason': stock.reason,
                    'status': stock.status
                })
            
            return dict(analysis)
    
    def generate_trading_signals(self):
        """生成交易信号"""
        signals = []
        
        # 这里可以实现各种技术指标分析
        # 例如：RSI超买超卖、MACD金叉死叉、均线突破等
        
        # 示例：基于市场温度的简单信号
        temp_data = self.calculate_market_temperature()
        if temp_data and temp_data['temperature']:
            temp = temp_data['temperature']
            if temp > 80:
                signals.append({
                    'signal': 'OVERHEATED',
                    'description': '市场过热，考虑减仓',
                    'strength': 'HIGH',
                    'timestamp': temp_data['timestamp']
                })
            elif temp < 20:
                signals.append({
                    'signal': 'OVERSOLD',
                    'description': '市场超跌，可考虑加仓',
                    'strength': 'MEDIUM',
                    'timestamp': temp_data['timestamp']
                })
        
        # 示例：基于涨停板数据的信号
        limit_stats = self.get_limit_statistics()
        if limit_stats['summary']['limit_up_total'] > 100:
            signals.append({
                'signal': 'HIGH_LIMIT_UP_ACTIVITY',
                'description': f'今日涨停家数过多({limit_stats["summary"]["limit_up_total"]})，注意风险',
                'strength': 'MEDIUM',
                'timestamp': datetime.now()
            })
        
        return signals
    
    def get_portfolio_analysis(self):
        """获取投资组合分析"""
        with self.app.app_context():
            positions = self.db.session.query(self.app.models.Position).all()
            
            if not positions:
                return {
                    'total_positions': 0,
                    'total_value': 0,
                    'total_profit_loss': 0,
                    'positions_detail': []
                }
            
            total_value = sum(p.market_value or 0 for p in positions)
            total_pl = sum(p.profit_loss or 0 for p in positions)
            
            positions_detail = []
            for pos in positions:
                positions_detail.append({
                    'symbol': pos.stock_symbol,
                    'name': pos.stock_name,
                    'quantity': pos.quantity,
                    'cost_price': pos.cost_price,
                    'current_price': pos.current_price,
                    'market_value': pos.market_value,
                    'profit_loss': pos.profit_loss,
                    'profit_loss_ratio': pos.profit_loss_ratio
                })
            
            return {
                'total_positions': len(positions),
                'total_value': total_value,
                'total_profit_loss': total_pl,
                'positions_detail': positions_detail
            }
    
    def get_historical_market_trends(self, days=30):
        """获取历史市场趋势"""
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        with self.app.app_context():
            summaries = self.db.session.query(self.app.models.MarketSummary)\
                .filter(
                    self.app.models.MarketSummary.trade_date >= start_date,
                    self.app.models.MarketSummary.trade_date <= end_date
                )\
                .order_by(self.app.models.MarketSummary.trade_date.asc())\
                .all()
            
            trends = []
            for summary in summaries:
                trends.append({
                    'date': summary.trade_date.strftime('%Y-%m-%d'),
                    'temperature': summary.market_temperature,
                    'limit_up_total': summary.limit_up_total,
                    'limit_down_total': summary.limit_down_total,
                    'up_stocks': summary.up_stocks,
                    'down_stocks': summary.down_stocks,
                    'total_turnover': summary.total_turnover
                })
            
            return trends