import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, PackageOpen, RefreshCw } from 'lucide-react';
import { PrimaryButton, SecondaryButton } from './PrimaryButton';
import './feedbackStates.css';

export const LoadingSkeleton = ({
  width = '100%',
  height = '20px',
  borderRadius = 'var(--mr-radius-sm)',
  count = 1,
  className = '',
}) => {
  return (
    <div className={`mr-skeleton-group ${className}`} style={{ width }}>
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="mr-skeleton animate-shimmer"
          style={{
            height,
            borderRadius,
            marginBottom: count > 1 && i < count - 1 ? '8px' : 0,
          }}
        />
      ))}
    </div>
  );
};

export const EmptyState = ({
  icon: Icon = PackageOpen,
  title = 'No Data Found',
  description = 'There are no active records matching your criteria.',
  actionLabel,
  onAction,
  className = '',
}) => {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`mr-feedback-state mr-empty-state ${className}`}
    >
      <div className="mr-feedback-icon-ring">
        <Icon size={28} className="mr-feedback-icon" />
      </div>
      <h4 className="mr-feedback-title">{title}</h4>
      <p className="mr-feedback-desc">{description}</p>
      {actionLabel && onAction && (
        <PrimaryButton size="sm" onClick={onAction}>
          {actionLabel}
        </PrimaryButton>
      )}
    </motion.div>
  );
};

export const ErrorState = ({
  icon: Icon = AlertTriangle,
  title = 'Something Went Wrong',
  description = 'An unexpected error occurred while communicating with the system.',
  retryLabel = 'Retry Request',
  onRetry,
  className = '',
}) => {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className={`mr-feedback-state mr-error-state ${className}`}
    >
      <div className="mr-feedback-icon-ring ring-error">
        <Icon size={28} className="mr-feedback-icon icon-error" />
      </div>
      <h4 className="mr-feedback-title">{title}</h4>
      <p className="mr-feedback-desc">{description}</p>
      {onRetry && (
        <SecondaryButton
          size="sm"
          icon={RefreshCw}
          variant="outline"
          onClick={onRetry}
        >
          {retryLabel}
        </SecondaryButton>
      )}
    </motion.div>
  );
};

