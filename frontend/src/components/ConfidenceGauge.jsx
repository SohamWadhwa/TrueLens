import { useMemo } from 'react';

export default function ConfidenceGauge({ score, size = 120 }) {
  const { color, label } = useMemo(() => {
    if (score >= 80) return { color: '#22c55e', label: 'High Confidence' };
    if (score >= 60) return { color: '#84cc16', label: 'Good Confidence' };
    if (score >= 40) return { color: '#eab308', label: 'Moderate Confidence' };
    if (score >= 20) return { color: '#f97316', label: 'Low Confidence' };
    return { color: '#ef4444', label: 'Very Low Confidence' };
  }, [score]);

  const radius = 45;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size} viewBox="0 0 100 100">
        {/* Background circle */}
        <circle
          cx="50"
          cy="50"
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth="8"
          className="text-gray-200 dark:text-gray-700"
        />
        {/* Progress circle */}
        <circle
          cx="50"
          cy="50"
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="gauge-fill"
          style={{
            transform: 'rotate(-90deg)',
            transformOrigin: '50% 50%',
          }}
        />
        {/* Score text */}
        <text
          x="50"
          y="50"
          textAnchor="middle"
          dominantBaseline="middle"
          className="fill-gray-900 dark:fill-white font-bold"
          style={{ fontSize: '24px' }}
        >
          {Math.round(score)}
        </text>
        <text
          x="50"
          y="65"
          textAnchor="middle"
          dominantBaseline="middle"
          className="fill-gray-500 dark:fill-gray-400"
          style={{ fontSize: '10px' }}
        >
          / 100
        </text>
      </svg>
      <span className="text-sm font-medium text-gray-600 dark:text-gray-400 mt-2">
        {label}
      </span>
    </div>
  );
}
