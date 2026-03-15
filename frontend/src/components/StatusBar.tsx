import { useState } from 'react';
import { Circle } from 'lucide-react';
import { getBotStatus } from '../services/api';
import { usePolling } from '../hooks/usePolling';

export default function StatusBar() {
  const [status, setStatus] = useState<any>(null);

  const fetchStatus = async () => {
    try {
      const { data } = await getBotStatus();
      setStatus(data);
    } catch {
      setStatus(null);
    }
  };

  usePolling(fetchStatus, 5000);

  const isRunning = status?.strategy_engine?.running;
  const mode = status?.execution_mode || 'mock';
  const dailyPnl = status?.risk_manager?.daily_pnl || 0;

  return (
    <header className="h-14 bg-[#1a1d29] border-b border-[#2a2d3e] flex items-center justify-between px-6 fixed top-0 left-60 right-0 z-10">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 text-sm">
          <Circle
            size={10}
            className={isRunning ? 'fill-green-500 text-green-500' : 'fill-zinc-500 text-zinc-500'}
          />
          <span className={isRunning ? 'text-green-400' : 'text-zinc-400'}>
            {isRunning ? 'Bot Running' : 'Bot Stopped'}
          </span>
        </div>
        <span className="text-xs px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-400 uppercase font-medium">
          {mode}
        </span>
      </div>

      <div className="flex items-center gap-6 text-sm">
        <div>
          <span className="text-zinc-500 mr-2">Daily P&L:</span>
          <span className={dailyPnl >= 0 ? 'text-green-400' : 'text-red-400'}>
            {dailyPnl >= 0 ? '+' : ''}{dailyPnl.toFixed(2)}
          </span>
        </div>
        <div>
          <span className="text-zinc-500 mr-2">Positions:</span>
          <span>{status?.risk_manager?.open_positions || 0}/{status?.risk_manager?.max_positions || 5}</span>
        </div>
      </div>
    </header>
  );
}
