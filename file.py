import pandas as pd
import numpy as np
import os
import glob
import matplotlib.pyplot as plt
import seaborn as sns

sns.set(style='whitegrid', palette='deep')


def load_stock_data(folder_path):
    data = {}
    csv_files = glob.glob(os.path.join(folder_path, '*.csv'))
    
    if not csv_files:
        print(f"No CSV files found in the specified directory: {folder_path}")
        return None

    print(f"Found {len(csv_files)} files, starting to process...")

    for filepath in csv_files:
        try:
            ticker = os.path.basename(filepath).split('.')[0]
            df = pd.read_csv(filepath)
            
            required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
            if not all(col in df.columns for col in required_cols):
                print(f"Skipping {ticker}: missing required columns.")
                continue
                
            df['date'] = pd.to_datetime(df['date'], utc=True)
            df.set_index('date', inplace=True)
            
            df_daily = df.resample('D').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            })
            
            df_daily.dropna(inplace=True) 
            
            if not df_daily.empty:
                data[ticker] = df_daily
        except Exception as e:
            print(f"Error processing {filepath}: {e}")
            
    print("Data loading complete.")
    return data


class Backtester:
    def __init__(self, initial_capital, floor_percentage, multiplier, stock_data, transaction_cost_pct=0.001):
        self.initial_capital = initial_capital
        self.floor = initial_capital * floor_percentage 
        self.multiplier = multiplier
        self.stock_data = stock_data
        self.transaction_cost_pct = transaction_cost_pct 
        
        self.close_prices = pd.concat(
            {ticker: df['close'] for ticker, df in stock_data.items()}, axis=1
        ).replace(0, np.nan).ffill()
        
        self.tickers = self.close_prices.columns.tolist()
        
        self.cash = initial_capital
        self.holdings = {ticker: 0 for ticker in self.tickers} 
        self.portfolio_history = []

    def get_portfolio_value(self, date):
        asset_value = 0.0
        current_prices = self.close_prices.loc[date] 

        for ticker in self.tickers:
            shares = self.holdings.get(ticker, 0)
            if shares > 0:
                price = current_prices.get(ticker)
                
                if price is not None and not pd.isna(price):
                    asset_value += shares * price
                    
        return self.cash + asset_value

    def run(self, start_date, end_date):
        all_trading_days = self.close_prices.loc[start_date:end_date].index
        rebalance_dates = all_trading_days.to_series().resample('W-MON').first().dropna().index
        
        print(f"Backtest running from {all_trading_days[0].date()} to {all_trading_days[-1].date()}...")
        print(f"Found {len(all_trading_days)} trading days and {len(rebalance_dates)} rebalance dates.")

        for date in all_trading_days:
            current_value = self.get_portfolio_value(date)
            self.portfolio_history.append({'date': date, 'value': current_value})

            if date in rebalance_dates:
                if date < self.close_prices.index.min() + pd.Timedelta(days=90):
                    continue
                self.rebalance(date, current_value)
        
        print("Backtest complete.")
        return pd.DataFrame(self.portfolio_history).set_index('date')

    def rebalance(self, date, current_value):
        
        try:
            date_loc = self.close_prices.index.get_loc(date)
            if date_loc == 0: return
            signal_date = self.close_prices.index[date_loc - 1] 
            signal_data = self.close_prices.loc[:signal_date]
            trade_prices = self.close_prices.loc[date]
        except Exception as e:
            print(f"Skipping rebalance on {date}: Error getting signal/trade data. {e}")
            return

        cushion = current_value - self.floor
        target_equity_exposure = self.multiplier * cushion if cushion > 0 else 0 
        target_equity_exposure = min(target_equity_exposure, current_value) 

        if len(signal_data) < 63: return
            
        returns_3m = signal_data.pct_change(63, fill_method=None).iloc[-1]
        
        returns_3m = returns_3m.replace([np.inf, -np.inf], np.nan).dropna()
        top_5_stocks = returns_3m.nlargest(5).index.tolist()

        target_weights = pd.Series(0.0, index=self.tickers) 
        
        if top_5_stocks and target_equity_exposure > 0:
            if len(signal_data) < 21: return
                
            volatility_1m = signal_data[top_5_stocks].pct_change(fill_method=None).rolling(21).std().iloc[-1]
            
            volatility_1m[volatility_1m <= 1e-8] = np.nan 
            inverse_vol = 1.0 / volatility_1m
            total_inverse_vol = inverse_vol.sum()
            
            if total_inverse_vol > 0 and not pd.isna(total_inverse_vol):
                weights_normalized = inverse_vol.div(total_inverse_vol).fillna(0)
                target_weights[top_5_stocks] = weights_normalized
            else:
                target_weights[top_5_stocks] = 1.0 / len(top_5_stocks)
        
        target_holdings_shares = {}
        for ticker in self.tickers:
            target_holdings_shares[ticker] = 0
            
            if ticker in top_5_stocks:
                trade_price = trade_prices.get(ticker)
                
                if trade_price is not None and not pd.isna(trade_price) and trade_price > 0:
                    target_rupee_value = target_equity_exposure * target_weights[ticker]
                    target_shares = int(target_rupee_value / trade_price)
                    target_holdings_shares[ticker] = target_shares
                else:
                    target_holdings_shares[ticker] = self.holdings.get(ticker, 0)
            
        for ticker in self.tickers:
            shares_to_trade = target_holdings_shares[ticker] - self.holdings[ticker]
            
            if shares_to_trade < 0:
                trade_price = trade_prices.get(ticker)
                
                if trade_price is not None and not pd.isna(trade_price) and trade_price > 0:
                    proceeds = abs(shares_to_trade) * trade_price * (1 - self.transaction_cost_pct)
                    self.cash += proceeds
                    self.holdings[ticker] += shares_to_trade
            
        for ticker in self.tickers:
            shares_to_trade = target_holdings_shares[ticker] - self.holdings[ticker]

            if shares_to_trade > 0:
                trade_price = trade_prices.get(ticker)
                
                if trade_price is not None and not pd.isna(trade_price) and trade_price > 0:
                    cost = shares_to_trade * trade_price * (1 + self.transaction_cost_pct)
                    
                    if self.cash >= cost:
                        self.cash -= cost
                        self.holdings[ticker] += shares_to_trade
                    else:
                        affordable_shares = int(self.cash / (trade_price * (1 + self.transaction_cost_pct)))
                        if affordable_shares > 0:
                            cost = affordable_shares * trade_price * (1 + self.transaction_cost_pct)
                            self.cash -= cost
                            self.holdings[ticker] += affordable_shares


def calculate_performance_metrics(portfolio_values):
    if portfolio_values.empty or portfolio_values['value'].isnull().all():
        return {'Cumulative Return': 'N/A', 'Annualized Return (CAGR)': 'N/A',
                'Annualized Volatility': 'N/A', 'Sharpe Ratio': 'N/A',
                'Max Drawdown': 'N/A'}
    
    returns = portfolio_values['value'].pct_change(fill_method=None).dropna()
    
    if returns.empty:
        return {'Cumulative Return': '0.0%', 'Annualized Return (CAGR)': '0.0%',
                'Annualized Volatility': '0.0%', 'Sharpe Ratio': 'N/A',
                'Max Drawdown': '0.0%'}
    
    total_return = (portfolio_values['value'].iloc[-1] / portfolio_values['value'].iloc[0]) - 1
    
    years = (portfolio_values.index[-1] - portfolio_values.index[0]).days / 365.25
    if years == 0: years = 1.0
    cagr = ((1 + total_return) ** (1/years)) - 1
    
    annualized_volatility = returns.std() * np.sqrt(252)
    
    sharpe_ratio = cagr / annualized_volatility if annualized_volatility != 0 else 0
    
    rolling_max = portfolio_values['value'].cummax()
    drawdown = (portfolio_values['value'] - rolling_max) / rolling_max
    max_drawdown = drawdown.min()
    
    metrics = {
        'Cumulative Return': f"{total_return:.1%}",
        'Annualized Return (CAGR)': f"{cagr:.1%}",
        'Annualized Volatility': f"{annualized_volatility:.1%}",
        'Sharpe Ratio': f"{sharpe_ratio:.2f}",
        'Max Drawdown': f"{max_drawdown:.1%}"
    }
    return metrics


def main():
    data_folder_path = r"C:\Users\rwerwer\Desktop\VSC Projects\portfolio\nifty_500_5min"
    
    stock_data = load_stock_data(data_folder_path)    

    if not stock_data:
        print("Exiting: No stock data was loaded. Check your 'data_folder_path'.")
        return
        
    print("-" * 50)
    print(f"Successfully loaded {len(stock_data)} stocks:")
    print(list(stock_data.keys()))
    print("-" * 50)

    backtester = Backtester(
        initial_capital=1_500_000,
        floor_percentage=0.50,
        multiplier=7,
        stock_data=stock_data,
        transaction_cost_pct=0.001
    )
    
    start_date = '2020-01-01'
    end_date = '2025-08-26'
    strategy_results = backtester.run(start_date, end_date)
    
    if strategy_results.empty:
        print("Backtest produced no results. Check start/end dates and data.")
        return

    all_close_prices = pd.concat(
        {ticker: df['close'] for ticker, df in stock_data.items()}, axis=1
    ).replace(0, np.nan).ffill()
    
    benchmark_daily_returns = all_close_prices.loc[start_date:end_date].pct_change(fill_method=None).mean(axis=1).dropna()
    
    benchmark_cumulative_returns = (1 + benchmark_daily_returns).cumprod()
    benchmark_results = 1_500_000 * benchmark_cumulative_returns
    
    benchmark_results = benchmark_results.reindex(strategy_results.index).ffill()
    
    if pd.isna(benchmark_results.iloc[0]):
        benchmark_results.iloc[0] = 1_500_000
        benchmark_results.ffill(inplace=True) 
        
    benchmark_results.name = 'value'
    
    strategy_metrics = calculate_performance_metrics(strategy_results)
    benchmark_metrics = calculate_performance_metrics(benchmark_results.to_frame(name='value'))
    
    metrics_df = pd.DataFrame({
        'Strategy': strategy_metrics,
        'Benchmark': benchmark_metrics
    })
    
    print("\n--- Performance Metrics ---")
    print(metrics_df)
    print("-" * 50)
    
    plt.figure(figsize=(14, 8))
    plt.plot(strategy_results.index, strategy_results['value'], label='Dynamic Momentum with CPPI', color='navy', linewidth=2)
    plt.plot(benchmark_results.index, benchmark_results, label='Benchmark (Equal Weight)', color='gray', linestyle='--')
    
    floor_value = 1_500_000 * 0.50
    plt.axhline(floor_value, color='red', linestyle=':', label=f'CPPI Floor (₹{floor_value:,.0f})')
    
    plt.title('Portfolio Performance: Strategy vs. Benchmark', fontsize=16)
    plt.xlabel('Date')
    plt.ylabel('Portfolio Value (INR) - Log Scale')
    plt.legend(fontsize=12)
    plt.yscale('log') 
    plt.figtext(0.15, 0.02, 'Chart shows growth of ₹1,500,000. Y-axis is log scale to show relative growth.', ha='left', fontsize=10)
    plt.show()

if __name__ == "__main__":
    main()