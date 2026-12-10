import React from 'react';
import { motion } from 'framer-motion';
import { Loader2 } from 'lucide-react';
import './buttons.css';

export const SecondaryButton = ({
  children,
  onClick,
  type = 'button',
  icon: Icon,
  iconPosition = 'left',
  loading = false,
  disabled = false,
  size = 'md',
  fullWidth = false,
  variant = 'outline', // outline, ghost, subtle
  className = '',
  ...props
}) => {
  const isDisabled = disabled || loading;

  return (
    <motion.button
      type={type}
      onClick={isDisabled ? undefined : onClick}
      disabled={isDisabled}
      whileHover={isDisabled ? {} : { scale: 1.015, y: -1 }}
      whileTap={isDisabled ? {} : { scale: 0.98 }}
      className={`mr-btn mr-btn-secondary mr-btn-secondary-${variant} mr-btn-${size} ${fullWidth ? 'w-full' : ''} ${className}`}
      {...props}
    >
      {loading ? (
        <span className="mr-btn-spinner-wrap">
          <Loader2 className="mr-spinner animate-spin" size={16} />
          <span>Loading...</span>
        </span>
      ) : (
        <>
          {Icon && iconPosition === 'left' && <Icon className="mr-btn-icon mr-btn-icon-left" size={16} />}
          <span>{children}</span>
          {Icon && iconPosition === 'right' && <Icon className="mr-btn-icon mr-btn-icon-right" size={16} />}
        </>
      )}
    </motion.button>
  );
};

export const IconButton = ({
  icon: Icon,
  onClick,
  label,
  variant = 'ghost', // ghost, outline, surface
  size = 'md', // sm, md, lg
  active = false,
  disabled = false,
  className = '',
  ...props
}) => {
  return (
    <motion.button
      type="button"
      onClick={disabled ? undefined : onClick}
      disabled={disabled}
      aria-label={label}
      title={label}
      whileHover={disabled ? {} : { scale: 1.08 }}
      whileTap={disabled ? {} : { scale: 0.92 }}
      className={`mr-icon-btn mr-icon-btn-${variant} mr-icon-btn-${size} ${active ? 'active' : ''} ${className}`}
      {...props}
    >
      {Icon && <Icon size={size === 'sm' ? 14 : size === 'lg' ? 22 : 18} />}
    </motion.button>
  );
};

