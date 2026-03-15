import { useState, useEffect } from 'react';
import Card from '../components/Card';
import Chart from '../components/Chart';
import { usePolling } from '../hooks/usePolling';
import {
  getBotStatus,
  getPnL,
  getPositions,
  getMultipleQuotes,
  getHistoricalData,
  startBot,
  stopBot,
  killSwitch,
} from '../services/api';
import {
  Play,
  Square,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  DollarSign,
  BarChart3,
} from 'lucide-react';

export default function Dashboard() {
  const [botStatus, setBotStatus] = useState<any>(null);
  const [pnl, setPnl] = useState<any>(null);
  const [positions, setPositions] = useState<any[]>([]);
  const [quotes, setQuotes] = useState<Record<string, any>>({});
  const [chartData, setChartData] = useState<any[]>([]);
  const [loading, setLoading] = useState('');

  // Fetch bot status, pnl, positions (fast DB calls)
  const fetchCoreData = async () => {
    try {
      const [statusRes, pnlRes, posRes] = await Promise.all([
        getBotStatus(),
        getPnL(),
        getPositions(),
      ]);
      setBotStatus(statusRes.data);
      setPnl(pnlRes.data);
      setPositions(posRes.data);
    } catch (e) {
      console.error('Core data fetch error:', e);
    }
  };

  // Fetch quotes separately (slower external API)
  const fetchQuotes = async () => {
    try {
      const res = await getMultipleQuotes('NIFTY 50,NIFTY BANK,RELIANCE');
      if (res.data && Object.keys(res.data).length > 0) {
        setQuotes(res.data);
      }
    } catch (e) {
      console.error('Quotes fetch error:', e);
    }
  };

  usePolling(fetchCoreData, 5000);
  usePolling(fetchQuotes, 15000); // quotes refresh every 15s (yfinance rate limit)

  // Fetch NIFTY chart on mount
  useEffect(() => {
    (async () => {
      try {
        const res = await getHistoricalData('NIFTY 50', '1d', '3mo');
        if (res.data?.data?.length > 0) {
          setChartData(res.data.data);
        }
      } catch (e) {
        console.error('Chart data fetch error:', e);
      }
    })();
  }, []);

  const handleStart = async () => {
    setLoading('start');
    try { await startBot('mock'); } finally { setLoading(''); }
  };

  const handleStop = async () => {
    setLoading('stop');
    try { await stopBot(); } finally { setLoading(''); }
  };

  const handleKill = async () => {
    if (window.confirm('EMERGENCY STOP: This will close all positions. Continue?')) {
      setLoading('kill');
      try { await killSwitch(); } finally { setLoading(''); }
    }
  };

  const isRunning = botStatus?.strategy_engine?.running;

  return (
    <div className="space-y-6">
      {/* Stats Row */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard
          label="Total P&L"
          value={`${(pnl?.total_pnl || 0) >= 0 ? '+' : ''}${(pnl?.total_pnl || 0).toFixed(2)}`}
          icon={<DollarSign size={20} />}
          color={(pnl?.total_pnl || 0) >= 0 ? 'green' : 'red'}
        />
        <StatCard
          label="Realized P&L"
          value={`${(pnl?.realized_pnl || 0).toFixed(2)}`}
          icon={<TrendingUp size={20} />}
          color={(pnl?.realized_pnl || 0) >= 0 ? 'green' : 'red'}
        />
        <StatCard
          label="Unrealized P&L"
          value={`${(pnl?.unrealized_pnl || 0).toFixed(2)}`}
          icon={<TrendingDown size={20} />}
          color={(pnl?.unrealized_pnl || 0) >= 0 ? 'green' : 'red'}
        />
        <StatCard
          label="Total Trades"
          value={`${pnl?.trade_count || 0}`}
          icon={<BarChart3 size={20} />}
          color="indigo"
        />
      </div>

      {/* Chart + Controls */}
      <div className="grid grid-cols-3 gap-4">
        <Card title="NIFTY 50" className="col-span-2">
          <Chart data={chartData} height={350} loading={chartData.length === 0} />
          {/* Quick quotes strip */}
          {Object.keys(quotes).length > 0 && (
            <div className="flex gap-4 mt-4 pt-4 border-t border-[#2a2d3e]">
              {Object.entries(quotes).map(([symbol, q]: [string, any]) => (
                <div key={symbol} className="flex-1 text-center">
                  <p className="text-xs text-zinc-500">{symbol}</p>
                  <p className="font-bold text-lg">
                    {q.last_price?.toLocaleString('en-IN', { maximumFractionDigits: 2 })}
                  </p>
                  <p className={`text-xs ${(q.change || 0) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {(q.change || 0) >= 0 ? '+' : ''}{q.change?.toFixed(2) || '0'}
                    {' '}({q.change_percent >= 0 ? '+' : ''}{q.change_percent}%)
                  </p>
                </div>
              ))}
            </div>
          )}
          {Object.keys(quotes).length === 0 && (
            <p className="text-zinc-500 text-xs text-center mt-4 pt-4 border-t border-[#2a2d3e]">
              Loading live quotes...
            </p>
          )}
        </Card>

        <Card title="Bot Control">
          <div className="space-y-4">
            <div className="text-center py-4">
              <div
                className={`inline-block w-4 h-4 rounded-full ${
                  isRunning ? 'bg-green-500 animate-pulse' : 'bg-zinc-600'
                }`}
              />
              <p className="mt-2 text-lg font-semibold">
                {isRunning ? 'Running' : 'Stopped'}
              </p>
              <p className="text-xs text-zinc-500">
                Mode: {botStatus?.execution_mode || 'mock'}
              </p>
            </div>

            <div className="space-y-2">
              <button
                onClick={handleStart}
                disabled={isRunning || loading === 'start'}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-lg bg-green-600 hover:bg-green-700 disabled:opacity-40 disabled:cursor-not-allowed text-sm font-medium transition-colors"
              >
                <Play size={16} />
                Start Bot
              </button>

              <button
                onClick={handleStop}
                disabled={!isRunning || loading === 'stop'}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-lg bg-zinc-600 hover:bg-zinc-700 disabled:opacity-40 disabled:cursor-not-allowed text-sm font-medium transition-colors"
              >
                <Square size={16} />
                Stop Bot
              </button>

              <button
                onClick={handleKill}
                disabled={loading === 'kill'}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-lg bg-red-600 hover:bg-red-700 text-sm font-medium transition-colors mt-4"
              >
                <AlertTriangle size={16} />
                Emergency Stop
              </button>
            </div>

            <div className="mt-4 pt-4 border-t border-[#2a2d3e] text-xs text-zinc-500 space-y-1">
              <p>Active strategies: {botStatus?.strategy_engine?.active_strategies?.length || 0}</p>
              <p>Broker: {botStatus?.broker_connected ? 'Connected' : 'Not connected'}</p>
            </div>
          </div>
        </Card>
      </div>

      {/* Positions */}
      <Card title="Open Positions">
        {positions.length === 0 ? (
          <p className="text-zinc-500 text-sm text-center py-8">No open positions</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-zinc-500 text-left">
                <th className="pb-3">Symbol</th>
                <th className="pb-3">Qty</th>
                <th className="pb-3">Avg Price</th>
                <th className="pb-3">Current</th>
                <th className="pb-3">P&L</th>
                <th className="pb-3">Strategy</th>
              </tr>
            </thead>
            <tbody>
              {positions.map((pos: any) => (
                <tr key={pos.id} className="border-t border-[#2a2d3e]">
                  <td className="py-2 font-medium">{pos.symbol}</td>
                  <td className="py-2">{pos.quantity}</td>
                  <td className="py-2">{pos.avg_price?.toFixed(2)}</td>
                  <td className="py-2">{pos.current_price?.toFixed(2) || '-'}</td>
                  <td className={`py-2 ${pos.unrealized_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {pos.unrealized_pnl?.toFixed(2)}
                  </td>
                  <td className="py-2 text-zinc-400">{pos.strategy_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

function StatCard({
  label,
  value,
  icon,
  color,
}: {
  label: string;
  value: string;
  icon: React.ReactNode;
  color: string;
}) {
  const colors: Record<string, string> = {
    green: 'text-green-400',
    red: 'text-red-400',
    indigo: 'text-indigo-400',
  };

  return (
    <div className="bg-[#1e2130] rounded-xl border border-[#2a2d3e] p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-zinc-500 text-xs">{label}</span>
        <span className="text-zinc-600">{icon}</span>
      </div>
      <p className={`text-2xl font-bold ${colors[color] || 'text-zinc-200'}`}>{value}</p>
    </div>
  );
}
