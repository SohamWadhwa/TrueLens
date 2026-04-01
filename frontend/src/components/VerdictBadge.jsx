import { CheckCircle, XCircle, AlertTriangle, HelpCircle, MinusCircle } from 'lucide-react';

const verdictConfig = {
  true: {
    label: 'True',
    icon: CheckCircle,
    color: 'text-green-500',
    bg: 'bg-green-100 dark:bg-green-900/30',
    border: 'border-green-500',
  },
  false: {
    label: 'False',
    icon: XCircle,
    color: 'text-red-500',
    bg: 'bg-red-100 dark:bg-red-900/30',
    border: 'border-red-500',
  },
  misleading: {
    label: 'Misleading',
    icon: AlertTriangle,
    color: 'text-amber-500',
    bg: 'bg-amber-100 dark:bg-amber-900/30',
    border: 'border-amber-500',
  },
  partially_true: {
    label: 'Partially True',
    icon: MinusCircle,
    color: 'text-yellow-500',
    bg: 'bg-yellow-100 dark:bg-yellow-900/30',
    border: 'border-yellow-500',
  },
  unverifiable: {
    label: 'Unverifiable',
    icon: HelpCircle,
    color: 'text-gray-500',
    bg: 'bg-gray-100 dark:bg-gray-700',
    border: 'border-gray-500',
  },
};

export default function VerdictBadge({ verdict, size = 'md' }) {
  const config = verdictConfig[verdict] || verdictConfig.unverifiable;
  const Icon = config.icon;

  const sizeClasses = {
    sm: 'px-2 py-1 text-xs gap-1',
    md: 'px-3 py-1.5 text-sm gap-1.5',
    lg: 'px-4 py-2 text-base gap-2',
  };

  const iconSizes = {
    sm: 'w-3 h-3',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
  };

  return (
    <span
      className={`inline-flex items-center font-semibold rounded-full border ${config.bg} ${config.border} ${config.color} ${sizeClasses[size]}`}
    >
      <Icon className={iconSizes[size]} />
      {config.label}
    </span>
  );
}
