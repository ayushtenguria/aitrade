import { useState } from 'react';
import Card from '../components/Card';
import { usePolling } from '../hooks/usePolling';
import {
  getStrategies,
  createStrategy,
  startStrategy,
  stopStrategy,
} from '../services/api';
import { Play, Square, Plus } from 'lucide-react';

export default function Strategies() {
  const [strategies, setStrategies] = useState<any[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    name: '',
    strategy_type: 'rsi',
    description: '',
    instruments: '',
  });

  const fetchStrategies = async () => {
    try {
      const { data } = await getStrategies();
      setStrategies(data);
    } catch {}
  };

  usePolling(fetchStrategies, 5000);

  const handleCreate = async () => {
    try {
      await createStrategy({
        ...form,
        instruments: form.instruments.split(',').map((s) => s.trim()).filter(Boolean),
      });
      setShowCreate(false);
      setForm({ name: '', strategy_type: 'rsi', description: '', instruments: '' });
      fetchStrategies();
    } catch {}
  };

  const handleToggle = async (id: number, status: string) => {
    try {
      if (status === 'active') {
        await stopStrategy(id);
      } else {
        await startStrategy(id);
      }
      fetchStrategies();
    } catch {}
  };

  return (
    <div className="space-y-6">
      <Card
        title="Trading Strategies"
        action={
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="flex items-center gap-1 text-xs bg-indigo-500 hover:bg-indigo-600 px-3 py-1.5 rounded-lg transition-colors"
          >
            <Plus size={14} />
            New Strategy
          </button>
        }
      >
        {showCreate && (
          <div className="mb-6 p-4 bg-[#0f1117] rounded-lg space-y-3">
            <input
              placeholder="Strategy Name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full bg-[#1a1d29] border border-[#2a2d3e] rounded-lg px-3 py-2 text-sm outline-none focus:border-indigo-500"
            />
            <select
              value={form.strategy_type}
              onChange={(e) => setForm({ ...form, strategy_type: e.target.value })}
              className="w-full bg-[#1a1d29] border border-[#2a2d3e] rounded-lg px-3 py-2 text-sm outline-none focus:border-indigo-500"
            >
              <option value="rsi">RSI Strategy</option>
              <option value="moving_average">Moving Average Crossover</option>
              <option value="breakout">Breakout</option>
              <option value="ai">AI-Driven</option>
            </select>
            <input
              placeholder="Instruments (comma-separated, e.g. NIFTY,BANKNIFTY)"
              value={form.instruments}
              onChange={(e) => setForm({ ...form, instruments: e.target.value })}
              className="w-full bg-[#1a1d29] border border-[#2a2d3e] rounded-lg px-3 py-2 text-sm outline-none focus:border-indigo-500"
            />
            <textarea
              placeholder="Description (optional)"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full bg-[#1a1d29] border border-[#2a2d3e] rounded-lg px-3 py-2 text-sm outline-none focus:border-indigo-500 h-20 resize-none"
            />
            <button
              onClick={handleCreate}
              className="bg-indigo-500 hover:bg-indigo-600 px-4 py-2 rounded-lg text-sm transition-colors"
            >
              Create Strategy
            </button>
          </div>
        )}

        {strategies.length === 0 ? (
          <p className="text-zinc-500 text-sm text-center py-8">
            No strategies yet. Create one to get started.
          </p>
        ) : (
          <div className="space-y-3">
            {strategies.map((s: any) => (
              <div
                key={s.id}
                className="flex items-center justify-between p-4 bg-[#0f1117] rounded-lg"
              >
                <div>
                  <div className="flex items-center gap-3">
                    <h4 className="font-medium">{s.name}</h4>
                    <span
                      className={`text-xs px-2 py-0.5 rounded ${
                        s.status === 'active'
                          ? 'bg-green-500/15 text-green-400'
                          : 'bg-zinc-500/15 text-zinc-400'
                      }`}
                    >
                      {s.status}
                    </span>
                    <span className="text-xs px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400">
                      {s.strategy_type}
                    </span>
                  </div>
                  {s.description && (
                    <p className="text-xs text-zinc-500 mt-1">{s.description}</p>
                  )}
                  {s.instruments?.length > 0 && (
                    <p className="text-xs text-zinc-500 mt-1">
                      Instruments: {s.instruments.join(', ')}
                    </p>
                  )}
                </div>
                <button
                  onClick={() => handleToggle(s.id, s.status)}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    s.status === 'active'
                      ? 'bg-red-500/15 text-red-400 hover:bg-red-500/25'
                      : 'bg-green-500/15 text-green-400 hover:bg-green-500/25'
                  }`}
                >
                  {s.status === 'active' ? (
                    <>
                      <Square size={12} /> Stop
                    </>
                  ) : (
                    <>
                      <Play size={12} /> Start
                    </>
                  )}
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
