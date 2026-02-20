"""
自动交易引擎
负责根据预设条件执行自动买卖操作
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd

class TradingEngine:
    """自动交易引擎"""
    
    def __init__(self, app, db, data_processor):
        self.app = app
        self.db = db
        self.data_processor = data_processor
        self.is_running = False
        self.trading_thread = None
        self.strategies = {}  # 存储交易策略
        
    def register_strategy(self, strategy_name: str, strategy_func):
        """注册交易策略"""
        self.strategies[strategy_name] = strategy_func
        print(f"策略 '{strategy_name}' 已注册")
    
    def buy_stock(self, stock_symbol: str, stock_name: str, price: float, quantity: int, strategy_name: str = "default"):
        """买入股票"""
        with self.app.app_context():
            try:
                # 创建交易记录
                record = self.app.models.TradingRecord(
                    strategy_name=strategy_name,
                    stock_symbol=stock_symbol,
                    stock_name=stock_name,
                    trade_type='buy',
                    price=price,
                    quantity=quantity,
                    amount=price * quantity,
                    trade_time=datetime.now()
                )
                self.db.session.add(record)
                
                # 更新持仓
                position = self.db.session.query(self.app.models.Position)\
                    .filter_by(stock_symbol=stock_symbol).first()
                
                if position:
                    # 更新现有持仓
                    total_cost = position.cost_price * position.quantity + price * quantity
                    position.quantity += quantity
                    position.available_quantity += quantity
                    position.cost_price = total_cost / position.quantity
                else:
                    # 创建新持仓
                    position = self.app.models.Position(
                        stock_symbol=stock_symbol,
                        stock_name=stock_name,
                        quantity=quantity,
                        available_quantity=quantity,
                        cost_price=price
                    )
                    self.db.session.add(position)
                
                self.db.session.commit()
                print(f"买入成功: {stock_symbol} {stock_name} {quantity}股 @ {price}元")
                return True
                
            except Exception as e:
                print(f"买入失败: {e}")
                self.db.session.rollback()
                return False
    
    def sell_stock(self, stock_symbol: str, stock_name: str, price: float, quantity: int, strategy_name: str = "default"):
        """卖出股票"""
        with self.app.app_context():
            try:
                # 检查持仓
                position = self.db.session.query(self.app.models.Position)\
                    .filter_by(stock_symbol=stock_symbol).first()
                
                if not position or position.available_quantity < quantity:
                    print(f"卖出失败: 持仓不足 {stock_symbol} 可用: {position.available_quantity if position else 0}, 请求: {quantity}")
                    return False
                
                # 创建交易记录
                record = self.app.models.TradingRecord(
                    strategy_name=strategy_name,
                    stock_symbol=stock_symbol,
                    stock_name=stock_name,
                    trade_type='sell',
                    price=price,
                    quantity=quantity,
                    amount=price * quantity,
                    trade_time=datetime.now()
                )
                self.db.session.add(record)
                
                # 更新持仓
                position.quantity -= quantity
                position.available_quantity -= quantity
                
                # 如果全部卖出，删除持仓记录
                if position.quantity == 0:
                    self.db.session.delete(position)
                
                self.db.session.commit()
                print(f"卖出成功: {stock_symbol} {stock_name} {quantity}股 @ {price}元")
                return True
                
            except Exception as e:
                print(f"卖出失败: {e}")
                self.db.session.rollback()
                return False
    
    def update_position_values(self):
        """更新持仓市值和盈亏"""
        with self.app.app_context():
            try:
                positions = self.db.session.query(self.app.models.Position).all()
                
                for position in positions:
                    # 获取当前价格（这里简化处理，实际应从实时数据获取）
                    latest_data = self.db.session.query(self.app.models.DailyMarketData)\
                        .filter_by(symbol=position.stock_symbol)\
                        .order_by(self.app.models.DailyMarketData.trade_date.desc())\
                        .first()
                    
                    if latest_data:
                        current_price = latest_data.close_price
                        position.current_price = current_price
                        position.market_value = current_price * position.quantity
                        
                        if position.cost_price and position.cost_price > 0:
                            pl = (current_price - position.cost_price) * position.quantity
                            position.profit_loss = pl
                            position.profit_loss_ratio = (current_price - position.cost_price) / position.cost_price * 100
                
                self.db.session.commit()
            except Exception as e:
                print(f"更新持仓价值失败: {e}")
                self.db.session.rollback()
    
    def execute_strategy(self, strategy_name: str):
        """执行特定交易策略"""
        if strategy_name not in self.strategies:
            print(f"策略 '{strategy_name}' 未找到")
            return
        
        try:
            # 获取策略函数并执行
            strategy_func = self.strategies[strategy_name]
            signals = strategy_func()
            
            # 处理交易信号
            for signal in signals:
                if signal['action'] == 'BUY':
                    self.buy_stock(
                        signal['symbol'],
                        signal['name'],
                        signal['price'],
                        signal['quantity'],
                        strategy_name
                    )
                elif signal['action'] == 'SELL':
                    self.sell_stock(
                        signal['symbol'],
                        signal['name'],
                        signal['price'],
                        signal['quantity'],
                        strategy_name
                    )
        except Exception as e:
            print(f"执行策略 '{strategy_name}' 失败: {e}")
    
    def execute_all_strategies(self):
        """执行所有注册的策略"""
        for strategy_name in self.strategies:
            self.execute_strategy(strategy_name)
    
    def market_making_strategy(self):
        """做市策略示例"""
        signals = []
        
        # 获取市场温度
        temp_data = self.data_processor.calculate_market_temperature()
        if temp_data and temp_data['temperature']:
            temp = temp_data['temperature']
            
            # 如果市场过热且持仓较多，考虑卖出部分
            if temp > 75:
                with self.app.app_context():
                    positions = self.db.session.query(self.app.models.Position).all()
                    for pos in positions:
                        if pos.profit_loss_ratio and pos.profit_loss_ratio > 5:  # 盈利超过5%
                            signals.append({
                                'action': 'SELL',
                                'symbol': pos.stock_symbol,
                                'name': pos.stock_name,
                                'price': pos.current_price or pos.cost_price,
                                'quantity': pos.quantity // 2,  # 卖出一半
                                'reason': '市场过热，锁定利润'
                            })
        
        return signals
    
    def trend_following_strategy(self):
        """趋势跟踪策略示例"""
        signals = []
        
        # 获取强势板块
        top_concepts = self.data_processor.get_top_concepts_industries('concept', limit=5)
        
        for concept in top_concepts[:2]:  # 关注前两个强势概念
            # 这里可以进一步分析概念内的个股
            # 简化示例：假设我们要买入某个强势板块的龙头股
            pass
        
        return signals
    
    def contrarian_strategy(self):
        """逆向策略示例"""
        signals = []
        
        # 获取市场温度
        temp_data = self.data_processor.calculate_market_temperature()
        if temp_data and temp_data['temperature']:
            temp = temp_data['temperature']
            
            # 如果市场极度悲观，寻找抄底机会
            if temp < 25:
                signals.append({
                    'action': 'BUY',
                    'symbol': '000001',  # 示例股票
                    'name': '平安银行',
                    'price': 10.5,  # 示例价格
                    'quantity': 1000,
                    'reason': '市场极度悲观，逢低布局'
                })
        
        return signals
    
    def start_trading_loop(self, interval_seconds=60):
        """启动交易循环"""
        if self.is_running:
            print("交易引擎已在运行中")
            return
        
        # 注册默认策略
        self.register_strategy('market_making', self.market_making_strategy)
        self.register_strategy('trend_following', self.trend_following_strategy)
        self.register_strategy('contrarian', self.contrarian_strategy)
        
        self.is_running = True
        print(f"启动交易引擎，检查间隔 {interval_seconds} 秒")
        
        def trading_loop():
            while self.is_running:
                try:
                    # 更新持仓价值
                    self.update_position_values()
                    
                    # 执行所有策略
                    self.execute_all_strategies()
                    
                    time.sleep(interval_seconds)
                except Exception as e:
                    print(f"交易循环出错: {e}")
                    time.sleep(60)  # 出错后等待1分钟再继续
        
        self.trading_thread = threading.Thread(target=trading_loop, daemon=True)
        self.trading_thread.start()
    
    def stop_trading(self):
        """停止交易引擎"""
        self.is_running = False
        if self.trading_thread:
            self.trading_thread.join(timeout=5)  # 等待最多5秒
        print("交易引擎已停止")
    
    def get_trading_status(self):
        """获取交易状态"""
        return {
            'is_running': self.is_running,
            'registered_strategies': list(self.strategies.keys()),
            'portfolio_analysis': self.data_processor.get_portfolio_analysis()
        }
    
    def place_manual_order(self, action: str, symbol: str, name: str, price: float, quantity: int, strategy: str = "manual"):
        """手动下单"""
        if action.upper() == 'BUY':
            return self.buy_stock(symbol, name, price, quantity, strategy)
        elif action.upper() == 'SELL':
            return self.sell_stock(symbol, name, price, quantity, strategy)
        else:
            print(f"无效的操作类型: {action}")
            return False