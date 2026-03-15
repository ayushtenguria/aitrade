import type { ReactNode } from 'react';

interface CardProps {
  title?: string;
  children: ReactNode;
  className?: string;
  action?: ReactNode;
}

export default function Card({ title, children, className = '', action }: CardProps) {
  return (
    <div className={`bg-[#1e2130] rounded-xl border border-[#2a2d3e] ${className}`}>
      {title && (
        <div className="flex items-center justify-between px-5 py-3 border-b border-[#2a2d3e]">
          <h3 className="text-sm font-medium text-zinc-300">{title}</h3>
          {action}
        </div>
      )}
      <div className="p-5">{children}</div>
    </div>
  );
}
