"""
Flask主应用
集成数据采集、处理、交易等功能
"""

import os
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO
from datetime import datetime
import json

from models import db
from data_collector import DataCollector
from data_processor import DataProcessor
from trading_engine import TradingEngine


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///stock_data.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # 初始化扩展
    db.init_app(app)
    
    # 创建数据库表
    with app.app_context():
        db.create_all()
    
    # 初始化数据采集器、处理器和交易引擎
    data_collector = DataCollector(app, db)
    data_processor = DataProcessor(app, db)
    trading_engine = TradingEngine(app, db, data_processor)
    
    # 将实例附加到app上，以便在路由中使用
    app.data_collector = data_collector
    app.data_processor = data_processor
    app.trading_engine = trading_engine
    app.models = db
    
    return app


# 创建应用实例
app = create_app()
socketio = SocketIO(app, cors_allowed_origins="*")


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/market_temperature')
def get_market_temperature():
    """获取市场温度"""
    temp_data = app.data_processor.calculate_market_temperature()
    return jsonify(temp_data)


@app.route('/api/top_concepts')
def get_top_concepts():
    """获取涨幅前N名概念板块"""
    concepts = app.data_processor.get_top_concepts_industries('concept', limit=10)
    return jsonify(concepts)


@app.route('/api/top_industries')
def get_top_industries():
    """获取涨幅前N名行业板块"""
    industries = app.data_processor.get_top_concepts_industries('industry', limit=10)
    return jsonify(industries)


@app.route('/api/limit_statistics')
def get_limit_statistics():
    """获取涨跌停统计"""
    stats = app.data_processor.get_limit_statistics()
    return jsonify(stats)


@app.route('/api/board_statistics/<board_name>')
def get_board_statistics(board_name):
    """获取指定板块统计数据"""
    stats = app.data_processor.get_board_statistics([board_name])
    return jsonify(stats.get(board_name, {}))


@app.route('/api/trading_signals')
def get_trading_signals():
    """获取交易信号"""
    signals = app.data_processor.generate_trading_signals()
    return jsonify(signals)


@app.route('/api/portfolio_analysis')
def get_portfolio_analysis():
    """获取投资组合分析"""
    analysis = app.data_processor.get_portfolio_analysis()
    return jsonify(analysis)


@app.route('/api/historical_trends')
def get_historical_trends():
    """获取历史市场趋势"""
    trends = app.data_processor.get_historical_market_trends(days=30)
    return jsonify(trends)


@app.route('/api/trading_status')
def get_trading_status():
    """获取交易状态"""
    status = app.trading_engine.get_trading_status()
    return jsonify(status)


@app.route('/api/manual_trade', methods=['POST'])
def manual_trade():
    """手动交易"""
    data = request.json
    action = data.get('action')
    symbol = data.get('symbol')
    name = data.get('name')
    price = float(data.get('price'))
    quantity = int(data.get('quantity'))
    
    success = app.trading_engine.place_manual_order(action, symbol, name, price, quantity)
    return jsonify({'success': success})


@app.route('/api/start_data_collection', methods=['POST'])
def start_data_collection():
    """启动数据收集"""
    interval = request.json.get('interval', 1)  # 默认1分钟
    app.data_collector.start_collection_loop(interval)
    return jsonify({'message': f'数据收集已启动，间隔{interval}分钟'})


@app.route('/api/stop_data_collection', methods=['POST'])
def stop_data_collection():
    """停止数据收集"""
    app.data_collector.stop_collection()
    return jsonify({'message': '数据收集已停止'})


@app.route('/api/start_trading', methods=['POST'])
def start_trading():
    """启动交易引擎"""
    interval = request.json.get('interval', 60)  # 默认60秒
    app.trading_engine.start_trading_loop(interval)
    return jsonify({'message': f'交易引擎已启动，检查间隔{interval}秒'})


@app.route('/api/stop_trading', methods=['POST'])
def stop_trading():
    """停止交易引擎"""
    app.trading_engine.stop_trading()
    return jsonify({'message': '交易引擎已停止'})


@socketio.on('connect')
def handle_connect():
    print('Client connected')


@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')


def emit_realtime_updates():
    """发送实时更新到客户端"""
    while True:
        # 发送市场温度
        temp_data = app.data_processor.calculate_market_temperature()
        if temp_data:
            socketio.emit('market_temperature_update', temp_data)
        
        # 发送交易信号
        signals = app.data_processor.generate_trading_signals()
        if signals:
            socketio.emit('trading_signals_update', signals)
        
        # 发送投资组合分析
        portfolio = app.data_processor.get_portfolio_analysis()
        socketio.emit('portfolio_update', portfolio)
        
        socketio.sleep(60)  # 每分钟更新一次


if __name__ == '__main__':
    # 启动定时任务以发送实时更新
    socketio.start_background_task(emit_realtime_updates)
    
    # 启动应用
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)