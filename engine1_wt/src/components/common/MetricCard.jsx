import React from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import './metricCard.css';

export const MetricCard = ({
  title,
  value,
  unit = '',
  change = null, // e.g. +12.4% or -3.2%
  changeType = 'neutral', // positive, negative, neutral
  icon: Icon,
  accentColor = 'cyan', // cyan, blue, success, warning
  subtitle,
  onClick,
  className = '',
}) => {
  return (
    <motion.div
      whileHover={{ y: -3, transition: { duration: 0.2 } }}
      onClick={onClick}
      className={`mr-metric-card mr-metric-${accentColor} ${onClick ? 'clickable' : ''} ${className}`}
    >
      <div className="mr-metric-header">
        <span className="mr-metric-title">{title}</span>
        {Icon && (
          <div className="mr-metric-icon-wrap">
            <Icon size={18} />
          </div>
        )}
      </div>

      <div className="mr-metric-body">
        <div className="mr-metric-value-wrap">
          <span className="mr-metric-value">{value}</span>
          {unit && <span className="mr-metric-unit">{unit}</span>}
        </div>

        {change !== null && (
          <div className={`mr-metric-trend trend-${changeType}`}>
            {changeType === 'positive' && <TrendingUp size={13} />}
            {changeType === 'negative' && <TrendingDown size={13} />}
            {changeType === 'neutral' && <Minus size={13} />}
            <span>{change}</span>
          </div>
        )}
      </div>

      {subtitle && <p className="mr-metric-subtitle">{subtitle}</p>}
      <div className="mr-metric-accent-bar" />
    </motion.div>
  );
};

export default MetricCard;

