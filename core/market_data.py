import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple

class MarketDataAnalyzer:
    TICKER_TO_EPIC = {
        # メジャー通貨ペア
        "EURUSD=X": ("CS.D.EURUSD.CFD.IP", "CS.D.EURUSD.MINI.IP"),
        "GBPUSD=X": ("CS.D.GBPUSD.CFD.IP", "CS.D.GBPUSD.MINI.IP"),
        "AUDUSD=X": ("CS.D.AUDUSD.CFD.IP", "CS.D.AUDUSD.MINI.IP"),
        "NZDUSD=X": ("CS.D.NZDUSD.CFD.IP", "CS.D.NZDUSD.MINI.IP"),
        "USDCAD=X": ("CS.D.USDCAD.CFD.IP", "CS.D.USDCAD.MINI.IP"),
        "USDCHF=X": ("CS.D.USDCHF.CFD.IP", "CS.D.USDCHF.MINI.IP"),
        
        # クロス円ペア
        "USDJPY=X": ("CS.D.USDJPY.CFD.IP", "CS.D.USDJPY.MINI.IP"),
        "EURJPY=X": ("CS.D.EURJPY.CFD.IP", "CS.D.EURJPY.MINI.IP"),
        "GBPJPY=X": ("CS.D.GBPJPY.CFD.IP", "CS.D.GBPJPY.MINI.IP"),
        "AUDJPY=X": ("CS.D.AUDJPY.CFD.IP", "CS.D.AUDJPY.MINI.IP"),

        # 貴金属
        "GC=F": ("CS.D.USCGC.CFD.IP", "CS.D.USCGC.MINI.IP")
    }

    @staticmethod
    def calculate_volatility(df: pd.DataFrame, period: int = 14) -> Tuple[float, float]:
        """
        ATRおよびNATR(正規化ATR)を計算します。
        yfinanceの仕様変更に対応するため、Pandasのネイティブな演算メソッドを使用します。
        """
        # シリーズ(1次元データ)として確実に計算する
        high_low = df['High'] - df['Low']
        high_close = (df['High'] - df['Close'].shift()).abs()
        low_close = (df['Low'] - df['Close'].shift()).abs()
        
        # 列方向に結合して最大値を取得（True Range）
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        
        # ATRの算出
        atr_series = true_range.rolling(window=period).mean()
        # 欠損値(NaN)を除外し、最後のスカラー値を取得
        atr = float(atr_series.dropna().iloc[-1])
        
        # 現在の終値を取得してNATR（%）を算出
        current_close = float(df['Close'].dropna().iloc[-1])
        natr = (atr / current_close) * 100
        
        return natr, atr

    @staticmethod
    def calculate_macd(df: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """MACDラインとシグナルラインを算出します"""
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        macd = exp1 - exp2
        signal = macd.ewm(span=9, adjust=False).mean()
        return macd, signal

    @staticmethod
    def calculate_rsi(df: pd.DataFrame) -> pd.Series:
        """RSI(相対力指数)を算出します"""
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()

        # ゼロ除算防止処理を組み込んだRSの計算
        rs = gain / loss.replace(0, np.nan)
        rs = rs.fillna(0)
        
        rsi = 100 - (100 / (1 + rs))
        return rsi
        
    @classmethod
    def get_recent_news(cls, ticker: str) -> str:
        try:
            asset = yf.Ticker(ticker)
            news = asset.news
            if news:
                # 修正: item['title'] ではなく item.get('title') を使用し、キーが存在しない場合のエラーを回避
                news_details = "\n".join([f"- {item.get('title', 'No Title Available')} ({item.get('publisher', 'Unknown Publisher')})" for item in news[:5]])
                return news_details
            return "No recent news available for this asset."
        except Exception as e:
            print(f"[警告] {ticker} のニュース取得エラー: {e}")
            return "Error fetching news."

    @classmethod
    def select_best_market(cls) -> Dict[str, Any]:
        print(f"[Perception] {len(cls.TICKER_TO_EPIC)}つの市場スキャンを開始します。NATR(正規化ATR)による公平な比較を実施中...")
        
        best_asset = None
        highest_natr = 0.0
        best_atr_absolute = 0.0
        
        for ticker in cls.TICKER_TO_EPIC.keys():
            try:
                # yf.download() ではなく、構造が安定している yf.Ticker().history() を使用する
                asset = yf.Ticker(ticker)
                data = asset.history(period="1mo", interval="1d")
                
                if data.empty:
                    continue
                    
                natr, atr = cls.calculate_volatility(data)
                print(f" - スキャン完了: {ticker:<10} | ボラティリティ(NATR): {natr:.4f}% | 絶対ATR: {atr:.4f}")
                
                if natr > highest_natr:
                    highest_natr = natr
                    best_atr_absolute = atr
                    best_asset = ticker
            except Exception as e:
                print(f"[警告] {ticker} の市場データ分析をスキップしました: {e}")
                continue
                
        if not best_asset:
            raise ValueError("分析可能な市場データがありませんでした。ネットワークを確認してください。")
            
        standard_epic, mini_epic = cls.TICKER_TO_EPIC.get(best_asset, ("", ""))
        
        print(f"[Perception] 最終選定市場: {best_asset} (NATR: {highest_natr:.4f}%) - この市場に最も優位性があります。")
        print(f"[Perception] {best_asset} の最新ニュース・ファンダメンタル情報を取得しています...")
        
        news_data = cls.get_recent_news(best_asset)
        
        return {
            "target_ticker": best_asset,
            "standard_epic": standard_epic,
            "mini_epic": mini_epic,
            "asset_atr": best_atr_absolute,
            "news_data": news_data
        }

    # @staticmethod
    # def run_quick_backtest(df: pd.DataFrame) -> str:
    #     """
    #     簡易的なSMA(単純移動平均)クロスオーバー戦略のバックテストを実行し、
    #     AIに渡すためのテキストデータを生成します。
    #     """
    #     try:
    #         # 10日と30日の移動平均線を計算
    #         df['SMA_10'] = df['Close'].rolling(window=10).mean()
    #         df['SMA_30'] = df['Close'].rolling(window=30).mean()

    #         # シグナルの生成 (SMA10 > SMA30 なら 1 (買い)、それ以外は -1 (売り))
    #         df['Signal'] = np.where(df['SMA_10'] > df['SMA_30'], 1, -1)

    #         # 日次リターンと戦略リターン（前日のシグナルに基づく）の計算
    #         df['Return'] = df['Close'].pct_change()
    #         df['Strategy_Return'] = df['Signal'].shift(1) * df['Return']

    #         # 勝率と累積リターンの計算 (NaNを除外)
    #         strategy_returns = df['Strategy_Return'].dropna()
    #         if len(strategy_returns) == 0:
    #             return "Not enough data for backtesting."

    #         winning_trades = len(strategy_returns[strategy_returns > 0])
    #         total_trades = len(strategy_returns[strategy_returns != 0])
    #         win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
            
    #         cumulative_return = (strategy_returns + 1).cumprod().iloc[-1] - 1
    #         cumulative_return_pct = cumulative_return * 100

    #         backtest_result = (
    #             f"Strategy: SMA 10/30 Crossover\n"
    #             f"Win Rate (Past Month): {win_rate:.2f}%\n"
    #             f"Cumulative Return (Past Month): {cumulative_return_pct:.2f}%\n"
    #             f"Current Signal: {'BUY' if df['Signal'].iloc[-1] == 1 else 'SELL'}"
    #         )
    #         return backtest_result
            
    #     except Exception as e:
    #         print(f"[警告] バックテスト中にエラーが発生しました: {e}")
    #         return "Backtest failed due to data issues."
    @classmethod
    def run_quick_backtest(cls, df: pd.DataFrame) -> str:
        """
        MACDとRSIを組み合わせたテクニカル指標の防弾仕様バックテストマシーン。
        変数名の不整合エラー(KeyError: 'Return')を根本解決しています。
        """
        try:
            if df is None or len(df) < 35:
                return "Backtest Skipped: Insufficient data history (requires at least 35 bars)."

            # 破壊的変更を防ぐためローカルコピーを作成
            test_df = df.copy()

            # テクニカルインジケータの結合
            test_df['MACD'], test_df['MACD_Signal'] = cls.calculate_macd(test_df)
            test_df['RSI'] = cls.calculate_rsi(test_df)
            
            # 戦略シグナルの生成 (1: 買い, -1: 売り)
            # MACDゴールデンクロスかつRSIが30未満(売られすぎ)なら買い、それ以外は売り転換
            test_df['Strategy_Signal'] = np.where((test_df['MACD'] > test_df['MACD_Signal']) & (test_df['RSI'] < 30), 1, -1)
            
            # 日次リターンを正確に計算 (変数名エラーの修正ポイント)
            test_df['Market_Return'] = test_df['Close'].pct_change()
            
            # 戦略リターンの算出 (前日のシグナルに対して当日のリターンを乗算)
            test_df['Strategy_Return'] = test_df['Strategy_Signal'].shift(1) * test_df['Market_Return']
            
            # NaNと無限大の完全排除
            clean_returns = test_df['Strategy_Return'].replace([np.inf, -np.inf], np.nan).dropna()
            
            if clean_returns.empty or len(clean_returns) == 0:
                return "Backtest Skipped: Static asset price table detected."

            # 勝率の計算 (ゼロ除算の徹底ガード)
            winning_trades = len(clean_returns[clean_returns > 0])
            total_trades = len(clean_returns[clean_returns != 0])
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
            
            # 累積利益率の計算
            cumulative_return = (clean_returns + 1).cumprod().iloc[-1] - 1
            current_signal = "BUY" if test_df['Strategy_Signal'].iloc[-1] == 1 else "SELL"

            backtest_result = (
                f"Strategy: Live MACD/RSI Multi-Indicator\n"
                f"Win Rate (Past Periods): {win_rate:.2f}%\n"
                f"Cumulative Return (Past Periods): {cumulative_return * 100:.2f}%\n"
                f"Current Indicator Signal: {current_signal}"
            )
            return backtest_result
            
        except Exception as e:
            return f"Backtest suspended due to internal syntax constraint: {str(e)}"

    @classmethod
    def select_best_market(cls) -> Dict[str, Any]:
        print(f"[Perception] 市場スキャンおよびバックテスト分析を実施中...")
        
        best_asset = None
        highest_natr = 0.0
        best_atr_absolute = 0.0
        best_df = None # バックテスト用にデータフレームを保持
        
        for ticker in cls.TICKER_TO_EPIC.keys():
            try:
                asset = yf.Ticker(ticker)
                # バックテストの精度を上げるため、取得期間を3ヶ月(3mo)に延長
                data = asset.history(period="3mo", interval="1d")
                
                if data.empty:
                    continue
                    
                natr, atr = cls.calculate_volatility(data)
                
                if natr > highest_natr:
                    highest_natr = natr
                    best_atr_absolute = atr
                    best_asset = ticker
                    best_df = data
            except Exception as e:
                continue
                
        if not best_asset:
            raise ValueError("分析可能な市場データがありませんでした。")
            
        standard_epic, mini_epic = cls.TICKER_TO_EPIC.get(best_asset, ("", ""))
        news_data = cls.get_recent_news(best_asset)
        
        # 選定された市場に対してバックテストを実行
        print(f"[Perception] {best_asset} のテクニカル指標バックテストを実行中...")
        backtest_result = cls.run_quick_backtest(best_df)
        print(f" - バックテスト完了:\n{backtest_result}")
        
        return {
            "target_ticker": best_asset,
            "standard_epic": standard_epic,
            "mini_epic": mini_epic,
            "asset_atr": best_atr_absolute,
            "news_data": news_data,
            "backtest_data": backtest_result # 結果を辞書に追加
        }