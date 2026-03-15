import { useState } from 'react';
import Card from '../components/Card';
import { usePolling } from '../hooks/usePolling';
import { getTrades } from '../services/api';

export default function TradeHistory() {
  const [trades, setTrades] = useState<any[]>([]);
  const [mode, setMode] = useState('mock');

  const fetchTrades = async () => {
    try {
      const { data } = await getTrades(mode, 100);
      setTrades(data);
    } catch {}
  };

  usePolling(fetchTrades, 5000);

  return (
    <Card
      title="Trade History"
      action={
        <div className="flex gap-1">
          {['mock', 'live'].map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={`text-xs px-3 py-1 rounded-lg transition-colors ${
                mode === m
                  ? 'bg-indigo-500 text-white'
                  : 'bg-[#0f1117] text-zinc-400 hover:text-zinc-200'
              }`}
            >
              {m.toUpperCase()}
            </button>
          ))}
        </div>
      }
    >
      {trades.length === 0 ? (
        <p className="text-zinc-500 text-sm text-center py-8">No trades yet</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-zinc-500 text-left text-xs">
                <th className="pb-3 pr-4">Time</th>
                <th className="pb-3 pr-4">Symbol</th>
                <th className="pb-3 pr-4">Side</th>
                <th className="pb-3 pr-4">Qty</th>
                <th className="pb-3 pr-4">Entry</th>
                <th className="pb-3 pr-4">Exit</th>
                <th className="pb-3 pr-4">P&L</th>
                <th className="pb-3">Strategy</th>
              </tr>
            </thead>
            <tbody>
              {trades.map((t: any) => (
                <tr key={t.id} className="border-t border-[#2a2d3e]">
                  <td className="py-2 pr-4 text-zinc-400 text-xs">
                    {new Date(t.timestamp).toLocaleString()}
                  </td>
                  <td className="py-2 pr-4 font-medium">{t.symbol}</td>
                  <td className="py-2 pr-4">
                    <span
                      className={`text-xs px-2 py-0.5 rounded ${
                        t.side === 'buy'
                          ? 'bg-green-500/15 text-green-400'
                          : 'bg-red-500/15 text-red-400'
                      }`}
                    >
                      {t.side.toUpperCase()}
                    </span>
                  </td>
                  <td className="py-2 pr-4">{t.quantity}</td>
                  <td className="py-2 pr-4">{t.entry_price?.toFixed(2)}</td>
                  <td className="py-2 pr-4">{t.exit_price?.toFixed(2) || '-'}</td>
                  <td
                    className={`py-2 pr-4 ${
                      t.pnl == null ? 'text-zinc-400' : t.pnl >= 0 ? 'text-green-400' : 'text-red-400'
                    }`}
                  >
                    {t.pnl != null ? t.pnl.toFixed(2) : '-'}
                  </td>
                  <td className="py-2 text-zinc-400">{t.strategy_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
