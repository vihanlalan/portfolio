# Dynamic Portfolio Rebalancing System for NIFTY 500

A sophisticated quantitative trading backtesting engine that combines momentum investing with Constant Proportion Portfolio Insurance (CPPI) for systematic risk management.

## 🎯 Project Overview

This project implements an automated portfolio allocation system that dynamically rebalances investments across NIFTY 500 stocks using momentum signals, inverse volatility weighting, and CPPI-based risk management.

### Key Features

- **Momentum-Based Stock Selection**: Identifies top 5 performing stocks using 3-month rolling returns
- **Inverse Volatility Weighting**: Allocates capital proportionally to risk-adjusted returns
- **CPPI Risk Management**: Maintains a capital floor while dynamically adjusting equity exposure
- **Weekly Rebalancing**: Systematic portfolio adjustments based on predefined signals
- **Transaction Cost Modeling**: Realistic 0.1% transaction costs on all trades
- **Robust Data Handling**: Comprehensive error handling for missing data, price gaps, and edge cases

## 🏗️ System Architecture

### 1. Data Pipeline
- Loads 5-minute granular stock data from CSV files
- Aggregates to daily OHLCV (Open, High, Low, Close, Volume)
- Handles timezone conversion (UTC)
- Cleans data: replaces zero prices with NaN, forward-fills missing values

### 2. Backtesting Engine
The `Backtester` class implements:
- **Daily Mark-to-Market**: Calculates portfolio value every trading day
- **Weekly Rebalancing**: Executes trades every Monday
- **CPPI Logic**: 
  - Cushion = Current Portfolio Value - Floor
  - Target Equity Exposure = Multiplier × Cushion
  - Dynamically adjusts exposure based on portfolio performance

### 3. Trading Strategy

#### Stock Selection (Momentum)
```
1. Calculate 3-month (63-day) returns for all stocks
2. Rank stocks by returns
3. Select top 5 performers
```

#### Position Sizing (Inverse Volatility)
```
1. Calculate 21-day rolling volatility for selected stocks
2. Compute inverse volatility: weight = 1 / volatility
3. Normalize weights to sum to 1
4. Allocate target exposure proportionally
```

#### Risk Management (CPPI)
```
Floor = Initial Capital × Floor Percentage (50%)
Cushion = Portfolio Value - Floor
Target Exposure = min(Multiplier × Cushion, Portfolio Value)

Example:
- Portfolio Value: ₹2,000,000
- Floor: ₹750,000
- Cushion: ₹1,250,000
- Target Equity: 7 × ₹1,250,000 = ₹8,750,000 (capped at ₹2,000,000)
```

## 📊 Performance Metrics

The system calculates and displays:
- **Cumulative Return**: Total return over the backtest period
- **CAGR (Compound Annual Growth Rate)**: Annualized return
- **Annualized Volatility**: Risk measure (standard deviation × √252)
- **Sharpe Ratio**: Risk-adjusted return (CAGR / Volatility)
- **Maximum Drawdown**: Largest peak-to-trough decline

### Benchmark Comparison
Strategy performance is compared against an equal-weight buy-and-hold portfolio of all stocks.

## 🛠️ Technical Stack

- **Python 3.x**
- **pandas**: Data manipulation and time series analysis
- **numpy**: Numerical computations
- **matplotlib**: Visualization
- **seaborn**: Statistical plotting


## 🚀 Getting Started

### Prerequisites

```bash
pip install pandas numpy matplotlib seaborn
```

### Data Format

Each CSV file should contain the following columns:
- `date`: Timestamp (will be converted to UTC)
- `open`: Opening price
- `high`: Highest price
- `low`: Lowest price
- `close`: Closing price
- `volume`: Trading volume

### Configuration

Edit the `main()` function to customize parameters:

```python
# Strategy Parameters
initial_capital = 1_500_000      # Starting capital (₹15 Lakhs)
floor_percentage = 0.50          # 50% capital protection
multiplier = 7                   # CPPI multiplier
transaction_cost_pct = 0.001     # 0.1% transaction costs

# Backtest Period
start_date = '2020-01-01'
end_date = '2025-08-26'

# Data Location
data_folder_path = "path/to/your/data"
```

### Running the Backtest

```bash
python main.py
```

### Output

The system will:
1. Load and process all stock data
2. Run the backtest with daily MTM and weekly rebalancing
3. Calculate performance metrics
4. Display a comparison table (Strategy vs. Benchmark)
5. Generate a performance visualization chart

## 🧪 Key Implementation Details

### Data Cleaning
- **Zero Price Handling**: Replaces zero prices with NaN to prevent division errors
- **Forward Filling**: Fills missing values with last known prices
- **Infinity Checks**: Removes inf/-inf values from return calculations

### Edge Cases Handled
- Insufficient historical data (requires 90+ days before first rebalance)
- Missing price data on rebalance dates
- Stocks with zero or negative prices
- Insufficient cash for purchases (partial fills)
- Division by zero in volatility calculations

### Trade Execution Logic
```
1. Calculate target positions
2. Execute SELLs first (generate cash)
3. Execute BUYs second (deploy cash)
4. Handle partial fills when cash insufficient
```

## 📈 Strategy Rationale

### Why Momentum?
Stocks that have performed well recently tend to continue performing well in the short term (momentum effect).

### Why Inverse Volatility?
Higher allocation to stable stocks reduces portfolio volatility while maintaining exposure to winners.

### Why CPPI?
- Protects capital during market downturns
- Allows participation in market uptrends
- Dynamically adjusts risk exposure
- Prevents catastrophic losses

## ⚠️ Limitations & Assumptions

1. **Survivorship Bias**: Uses current NIFTY 500 constituents (doesn't account for delisting)
2. **Slippage**: Assumes trades execute at close prices
3. **Market Impact**: Doesn't model price impact of large orders
4. **Liquidity**: Assumes all stocks are perfectly liquid
5. **Dividends**: Not included in calculations
6. **Taxes**: Tax implications not modeled
7. **Short Selling**: Not supported (long-only strategy)

## 🔮 Future Enhancements

- [ ] Incorporate fundamental factors (P/E, P/B ratios)
- [ ] Add machine learning for stock selection
- [ ] Implement dynamic volatility targeting
- [ ] Add sector constraints for diversification
- [ ] Include dividend reinvestment
- [ ] Multi-asset allocation (equity/debt)
- [ ] Real-time data integration
- [ ] Walk-forward optimization
- [ ] Monte Carlo simulation for stress testing

## 📚 References

- **CPPI**: Black, F., & Perold, A. (1992). "Theory of constant proportion portfolio insurance"
- **Momentum**: Jegadeesh, N., & Titman, S. (1993). "Returns to Buying Winners and Selling Losers"
- **Risk Parity**: Qian, E. (2005). "Risk Parity Portfolios"

## 📝 License

This project is for educational and research purposes only. Not intended for actual trading without proper risk assessment.

## 👤 Author

Vihan Lalan
- Email: vihanlalan1@gmail.com
- GitHub: vihanlalan

## 🙏 Acknowledgments

- Inspired by quantitative finance research and systematic trading strategies

---

**Disclaimer**: Past performance is not indicative of future results. This backtesting system is for educational purposes only and should not be used as the sole basis for investment decisions. Always consult with a qualified financial advisor.
