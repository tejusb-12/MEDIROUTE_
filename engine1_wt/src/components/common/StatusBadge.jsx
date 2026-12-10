import React from 'react';
import './statusBadge.css';

const STATUS_CONFIGS = {
  success: { label: 'Completed', color: 'success' },
  delivered: { label: 'Delivered', color: 'success' },
  warning: { label: 'Attention', color: 'warning' },
  in_transit: { label: 'In Transit', color: 'warning' },
  error: { label: 'Failed', color: 'error' },
  delayed: { label: 'Delayed', color: 'error' },
  info: { label: 'Active', color: 'info' },
  scheduled: { label: 'Scheduled', color: 'info' },
  pending: { label: 'Pending', color: 'neutral' },
  neutral: { label: 'Inactive', color: 'neutral' },
};

export const StatusBadge = ({
  status = 'neutral',
  label,
  showDot = true,
  pulse = false,
  size = 'md',
  className = '',
}) => {
  const normalizedStatus = (status || '').toLowerCase().replace(/[\s-]/g, '_');
  const config = STATUS_CONFIGS[normalizedStatus] || STATUS_CONFIGS.neutral;
  const displayLabel = label || config.label;
  const colorClass = config.color;

  return (
    <span className={`mr-badge mr-badge-${colorClass} mr-badge-${size} ${className}`}>
      {showDot && (
        <span className="mr-badge-dot-wrap">
          <span className={`mr-badge-dot ${pulse ? 'pulse' : ''}`} />
          {pulse && <span className="mr-badge-ping" />}
        </span>
      )}
      <span className="mr-badge-text">{displayLabel}</span>
    </span>
  );
};

export default StatusBadge;

