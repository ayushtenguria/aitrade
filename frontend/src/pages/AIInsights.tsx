import { useState, useEffect, useRef } from 'react';
import Card from '../components/Card';
import { getAIPrediction, getAIInsight, generateAIStrategy, startAutoTrade, getTradeLog, stopBot, killSwitch } from '../services/api';
import { Brain, Send, Loader2, Zap, Play, Square, AlertTriangle, ChevronDown, ChevronUp, Activity } from 'lucide-react';

export default function AIInsights() {
  const [symbol, setSymbol] = useState('RELIANCE');
  const [prediction, setPrediction] = useState<any>(null);
  const [insight, setInsight] = useState<any>(null);
  const [strategy, setStrategy] = useState<any>(null);
  const [autoResult, setAutoResult] = useState<any>(null);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState('');
  const [riskTolerance, setRiskTolerance] = useState('moderate');
  const [tradingStyle, setTradingStyle] = useState('swing');
  const [showRules, setShowRules] = useState(false);
  const [tradeLog, setTradeLog] = useState<any>(null);
  const [isPolling, setIsPolling] = useState(false);
  const [botRunning, setBotRunning] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const startPollingTradeLog = () => {
    if (pollRef.current) return;
    setIsPolling(true);
    const fetchLog = async () => {
      try {
        const { data } = await getTradeLog();
        setTradeLog(data);
      } catch { /* ignore */ }
    };
    fetchLog();
    pollRef.current = setInterval(fetchLog, 5000);
  };

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const handlePredict = async () => {
    setLoading('predict');
    setPrediction(null);
    try {
      const { data } = await getAIPrediction(symbol);
      setPrediction(data);
    } catch (e: any) {
      setPrediction({ prediction: 'Error', confidence: 0, reasoning: e.message || 'Failed' });
    }
    setLoading('');
  };

  const handleInsight = async () => {
    if (!question.trim()) return;
    setLoading('insight');
    try {
      const { data } = await getAIInsight(symbol, question);
      setInsight(data);
    } catch {
      setInsight({ insight: 'Failed to get insight', recommendations: [] });
    }
    setLoading('');
  };

  const handleGenerateStrategy = async () => {
    setLoading('strategy');
    setStrategy(null);
    try {
      const { data } = await generateAIStrategy({
        symbol,
        risk_tolerance: riskTolerance,
        trading_style: tradingStyle,
      });
      setStrategy(data);
    } catch (e: any) {
      setStrategy({ error: e.response?.data?.detail || e.message || 'Failed to generate strategy' });
    }
    setLoading('');
  };

  const handleAutoTrade = async () => {
    if (!window.confirm(`Start AI auto-trading for ${symbol} in MOCK mode?`)) return;
    setLoading('auto');
    setAutoResult(null);
    try {
      const { data } = await startAutoTrade({
        symbol,
        mode: 'mock',
        risk_tolerance: riskTolerance,
        trading_style: tradingStyle,
        auto_adjust: true,
      });
      setAutoResult(data);
      setBotRunning(true);
      startPollingTradeLog();
    } catch (e: any) {
      setAutoResult({ error: e.response?.data?.detail || e.message || 'Failed' });
    }
    setLoading('');
  };

  const handleStopBot = async () => {
    setLoading('stop');
    try {
      await stopBot();
      setBotRunning(false);
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
      setIsPolling(false);
      setAutoResult(null);
    } catch (e: any) {
      alert('Failed to stop bot: ' + (e.message || 'Unknown error'));
    }
    setLoading('');
  };

  const handleKillSwitch = async () => {
    if (!window.confirm('EMERGENCY STOP: This will halt all trading and close all positions. Continue?')) return;
    setLoading('kill');
    try {
      await killSwitch();
      setBotRunning(false);
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
      setIsPolling(false);
      setAutoResult(null);
    } catch (e: any) {
      alert('Kill switch failed: ' + (e.message || 'Unknown error'));
    }
    setLoading('');
  };

  return (
    <div className="space-y-6">
      {/* Symbol + Config */}
      <div className="flex gap-3 items-end">
        <div className="flex-1">
          <label className="text-xs text-zinc-500 mb-1 block">Symbol</label>
          <input
            placeholder="e.g. RELIANCE, NIFTY 50, TCS"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            className="w-full bg-[#1e2130] border border-[#2a2d3e] rounded-lg px-4 py-2.5 text-sm outline-none focus:border-indigo-500"
          />
        </div>
        <div>
          <label className="text-xs text-zinc-500 mb-1 block">Risk</label>
          <select
            value={riskTolerance}
            onChange={(e) => setRiskTolerance(e.target.value)}
            className="bg-[#1e2130] border border-[#2a2d3e] rounded-lg px-3 py-2.5 text-sm outline-none focus:border-indigo-500"
          >
            <option value="conservative">Conservative</option>
            <option value="moderate">Moderate</option>
            <option value="aggressive">Aggressive</option>
          </select>
        </div>
        <div>
          <label className="text-xs text-zinc-500 mb-1 block">Style</label>
          <select
            value={tradingStyle}
            onChange={(e) => setTradingStyle(e.target.value)}
            className="bg-[#1e2130] border border-[#2a2d3e] rounded-lg px-3 py-2.5 text-sm outline-none focus:border-indigo-500"
          >
            <option value="scalp">Scalp</option>
            <option value="day">Day Trade</option>
            <option value="swing">Swing</option>
            <option value="position">Position</option>
          </select>
        </div>
        <button
          onClick={handlePredict}
          disabled={loading === 'predict'}
          className="flex items-center gap-2 bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 px-5 py-2.5 rounded-lg text-sm font-medium transition-colors"
        >
          {loading === 'predict' ? <Loader2 size={16} className="animate-spin" /> : <Brain size={16} />}
          Analyze
        </button>
      </div>

      {/* Action Buttons */}
      <div className="flex gap-3">
        <button
          onClick={handleGenerateStrategy}
          disabled={!!loading}
          className="flex-1 flex items-center justify-center gap-2 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 px-5 py-3 rounded-lg text-sm font-medium transition-colors"
        >
          {loading === 'strategy' ? <Loader2 size={16} className="animate-spin" /> : <Zap size={16} />}
          {loading === 'strategy' ? 'AI Analyzing Market Data...' : 'Generate AI Strategy'}
        </button>

        {!botRunning ? (
          <button
            onClick={handleAutoTrade}
            disabled={!!loading}
            className="flex-1 flex items-center justify-center gap-2 bg-green-600 hover:bg-green-700 disabled:opacity-50 px-5 py-3 rounded-lg text-sm font-medium transition-colors"
          >
            {loading === 'auto' ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />}
            {loading === 'auto' ? 'Setting Up Auto-Trade...' : 'One-Click Auto Trade (Mock)'}
          </button>
        ) : (
          <>
            <button
              onClick={handleStopBot}
              disabled={!!loading}
              className="flex-1 flex items-center justify-center gap-2 bg-yellow-600 hover:bg-yellow-700 disabled:opacity-50 px-5 py-3 rounded-lg text-sm font-medium transition-colors"
            >
              {loading === 'stop' ? <Loader2 size={16} className="animate-spin" /> : <Square size={16} />}
              {loading === 'stop' ? 'Stopping...' : 'Stop Bot'}
            </button>
            <button
              onClick={handleKillSwitch}
              disabled={!!loading}
              className="flex items-center justify-center gap-2 bg-red-600 hover:bg-red-700 disabled:opacity-50 px-4 py-3 rounded-lg text-sm font-medium transition-colors"
            >
              {loading === 'kill' ? <Loader2 size={16} className="animate-spin" /> : <AlertTriangle size={16} />}
              Kill
            </button>
          </>
        )}
      </div>

      {/* Auto Trade Result */}
      {autoResult && (
        <Card title={autoResult.error ? 'Auto-Trade Failed' : 'Auto-Trade Active'}>
          {autoResult.error ? (
            <p className="text-red-400 text-sm">{autoResult.error}</p>
          ) : (
            <div className="space-y-3">
              <div className="flex items-center gap-3">
                <span className="w-3 h-3 rounded-full bg-green-500 animate-pulse" />
                <span className="text-green-400 font-medium">{autoResult.strategy_name}</span>
                <span className="text-xs px-2 py-0.5 bg-indigo-500/20 text-indigo-400 rounded">
                  {autoResult.mode} mode
                </span>
              </div>
              <p className="text-sm text-zinc-300">{autoResult.reasoning}</p>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="bg-[#0f1117] rounded-lg p-3">
                  <p className="text-xs text-zinc-500 mb-1">Buy Rules</p>
                  {autoResult.rules?.buy_conditions?.map((c: any, i: number) => (
                    <p key={i} className="text-green-400 text-xs">{c.description || `${c.indicator} ${c.operator} ${c.value}`}</p>
                  ))}
                </div>
                <div className="bg-[#0f1117] rounded-lg p-3">
                  <p className="text-xs text-zinc-500 mb-1">Sell Rules</p>
                  {autoResult.rules?.sell_conditions?.map((c: any, i: number) => (
                    <p key={i} className="text-red-400 text-xs">{c.description || `${c.indicator} ${c.operator} ${c.value}`}</p>
                  ))}
                </div>
              </div>
            </div>
          )}
        </Card>
      )}

      {/* Live Trade Log */}
      {(isPolling || tradeLog) && (
        <Card title="Live Trade Log">
          {tradeLog?.stats && (
            <div className="grid grid-cols-5 gap-3 mb-4">
              <div className="bg-[#0f1117] rounded-lg p-3 text-center">
                <p className="text-xs text-zinc-500">Signals</p>
                <p className="text-lg font-bold text-indigo-400">{tradeLog.stats.total_signals}</p>
              </div>
              <div className="bg-[#0f1117] rounded-lg p-3 text-center">
                <p className="text-xs text-zinc-500">Trades</p>
                <p className="text-lg font-bold text-white">{tradeLog.stats.total_trades}</p>
              </div>
              <div className="bg-[#0f1117] rounded-lg p-3 text-center">
                <p className="text-xs text-zinc-500">Buys</p>
                <p className="text-lg font-bold text-green-400">{tradeLog.stats.buy_trades}</p>
              </div>
              <div className="bg-[#0f1117] rounded-lg p-3 text-center">
                <p className="text-xs text-zinc-500">Sells</p>
                <p className="text-lg font-bold text-red-400">{tradeLog.stats.sell_trades}</p>
              </div>
              <div className="bg-[#0f1117] rounded-lg p-3 text-center">
                <p className="text-xs text-zinc-500">Blocked</p>
                <p className="text-lg font-bold text-yellow-400">{tradeLog.stats.blocked_trades}</p>
              </div>
            </div>
          )}

          {tradeLog?.trades?.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-xs text-zinc-500 border-b border-[#2a2d3e]">
                    <th className="text-left py-2 px-2">Time</th>
                    <th className="text-left py-2 px-2">Symbol</th>
                    <th className="text-left py-2 px-2">Side</th>
                    <th className="text-right py-2 px-2">Price</th>
                    <th className="text-right py-2 px-2">Qty</th>
                    <th className="text-left py-2 px-2">Status</th>
                    <th className="text-right py-2 px-2">Confidence</th>
                    <th className="text-left py-2 px-2">Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {tradeLog.trades.map((t: any, i: number) => (
                    <tr key={i} className="border-b border-[#1e2130] hover:bg-[#1e2130]/50">
                      <td className="py-2 px-2 text-xs text-zinc-400">
                        {new Date(t.timestamp).toLocaleTimeString()}
                      </td>
                      <td className="py-2 px-2 font-medium">{t.symbol}</td>
                      <td className={`py-2 px-2 font-medium ${t.side === 'BUY' ? 'text-green-400' : 'text-red-400'}`}>
                        {t.side}
                      </td>
                      <td className="py-2 px-2 text-right font-mono">{t.price?.toFixed(2)}</td>
                      <td className="py-2 px-2 text-right">{t.quantity}</td>
                      <td className="py-2 px-2">
                        <span className={`text-xs px-1.5 py-0.5 rounded ${
                          t.status === 'executed' ? 'bg-green-500/20 text-green-400' :
                          t.status === 'blocked' ? 'bg-yellow-500/20 text-yellow-400' :
                          'bg-zinc-500/20 text-zinc-400'
                        }`}>
                          {t.status}
                        </span>
                      </td>
                      <td className="py-2 px-2 text-right text-xs text-indigo-400">
                        {((t.confidence || 0) * 100).toFixed(0)}%
                      </td>
                      <td className="py-2 px-2 text-xs text-zinc-400 max-w-[200px] truncate">
                        {t.reason || t.block_reason || '-'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="flex items-center justify-center gap-2 py-6 text-zinc-500 text-sm">
              <Activity size={16} className="animate-pulse" />
              Waiting for trade signals...
            </div>
          )}
        </Card>
      )}

      {/* Generated Strategy */}
      {strategy && (
        <Card title={strategy.error ? 'Strategy Generation Failed' : strategy.strategy_name}>
          {strategy.error ? (
            <p className="text-red-400 text-sm">{strategy.error}</p>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <span className="text-xs px-2 py-0.5 bg-purple-500/20 text-purple-400 rounded">
                  AI Generated
                </span>
                <span className="text-xs px-2 py-0.5 bg-indigo-500/20 text-indigo-400 rounded">
                  Confidence: {(strategy.confidence * 100).toFixed(0)}%
                </span>
                {strategy.stop_loss_pct && (
                  <span className="text-xs px-2 py-0.5 bg-red-500/20 text-red-400 rounded">
                    SL: {strategy.stop_loss_pct}%
                  </span>
                )}
                {strategy.take_profit_pct && (
                  <span className="text-xs px-2 py-0.5 bg-green-500/20 text-green-400 rounded">
                    TP: {strategy.take_profit_pct}%
                  </span>
                )}
              </div>

              <p className="text-sm text-zinc-300">{strategy.description}</p>

              <div className="bg-[#0f1117] rounded-lg p-4">
                <p className="text-xs text-zinc-500 mb-2">AI Reasoning</p>
                <p className="text-sm text-zinc-300">{strategy.reasoning}</p>
              </div>

              <button
                onClick={() => setShowRules(!showRules)}
                className="flex items-center gap-1 text-xs text-indigo-400 hover:text-indigo-300"
              >
                {showRules ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                {showRules ? 'Hide' : 'Show'} Trading Rules
              </button>

              {showRules && (
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="bg-[#0f1117] rounded-lg p-3">
                    <p className="text-xs text-zinc-500 mb-2 font-medium">Buy Conditions ({strategy.condition_logic})</p>
                    {strategy.buy_conditions?.map((c: any, i: number) => (
                      <div key={i} className="text-xs text-green-400 py-1 border-b border-[#2a2d3e] last:border-0">
                        <span className="text-zinc-400">{c.indicator}</span> {c.operator} <span className="font-mono">{c.value}</span>
                        {c.description && <p className="text-zinc-500 mt-0.5">{c.description}</p>}
                      </div>
                    ))}
                  </div>
                  <div className="bg-[#0f1117] rounded-lg p-3">
                    <p className="text-xs text-zinc-500 mb-2 font-medium">Sell Conditions ({strategy.condition_logic})</p>
                    {strategy.sell_conditions?.map((c: any, i: number) => (
                      <div key={i} className="text-xs text-red-400 py-1 border-b border-[#2a2d3e] last:border-0">
                        <span className="text-zinc-400">{c.indicator}</span> {c.operator} <span className="font-mono">{c.value}</span>
                        {c.description && <p className="text-zinc-500 mt-0.5">{c.description}</p>}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>
      )}

      <div className="grid grid-cols-2 gap-4">
        {/* Prediction */}
        <Card title="AI Market Analysis">
          {prediction ? (
            <div className="space-y-4">
              <div className="text-center py-4">
                <p className="text-zinc-500 text-sm mb-1">{prediction.symbol}</p>
                <p
                  className={`text-3xl font-bold ${
                    prediction.prediction === 'Bullish'
                      ? 'text-green-400'
                      : prediction.prediction === 'Bearish'
                      ? 'text-red-400'
                      : 'text-yellow-400'
                  }`}
                >
                  {prediction.prediction}
                </p>
                <p className="text-zinc-400 mt-2">
                  Confidence: <span className="text-indigo-400 font-medium">{(prediction.confidence * 100).toFixed(0)}%</span>
                </p>
              </div>
              <div className="bg-[#0f1117] rounded-lg p-3">
                <p className="text-xs text-zinc-500 mb-1">Analysis</p>
                <p className="text-sm text-zinc-300">{prediction.reasoning}</p>
              </div>
            </div>
          ) : (
            <p className="text-zinc-500 text-sm text-center py-8">Click Analyze to get AI market analysis</p>
          )}
        </Card>

        {/* Ask AI */}
        <Card title="Ask AI">
          <div className="space-y-4">
            <div className="flex gap-2">
              <input
                placeholder="Ask about trading strategy..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleInsight()}
                className="flex-1 bg-[#0f1117] border border-[#2a2d3e] rounded-lg px-3 py-2 text-sm outline-none focus:border-indigo-500"
              />
              <button
                onClick={handleInsight}
                disabled={loading === 'insight'}
                className="bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 p-2 rounded-lg transition-colors"
              >
                {loading === 'insight' ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
              </button>
            </div>
            {insight ? (
              <div className="space-y-3">
                <div className="bg-[#0f1117] rounded-lg p-3">
                  <p className="text-sm text-zinc-300">{insight.insight}</p>
                </div>
                {insight.recommendations?.length > 0 && (
                  <div>
                    <p className="text-xs text-zinc-500 mb-2">Recommendations</p>
                    <ul className="space-y-1">
                      {insight.recommendations.map((r: string, i: number) => (
                        <li key={i} className="text-sm text-zinc-400 bg-[#0f1117] rounded-lg px-3 py-2">{r}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-zinc-500 text-sm text-center py-4">Ask a question about {symbol}</p>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
