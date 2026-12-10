import React from 'react';
import { motion } from 'framer-motion';
import { Loader2 } from 'lucide-react';
import './buttons.css';

export const PrimaryButton = ({
  children,
  onClick,
  type = 'button',
  icon: Icon,
  iconPosition = 'left',
  loading = false,
  disabled = false,
  size = 'md', // sm, md, lg
  fullWidth = false,
  variant = 'cyan', // cyan, blue, success, danger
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
      className={`mr-btn mr-btn-primary mr-btn-${variant} mr-btn-${size} ${fullWidth ? 'w-full' : ''} ${className}`}
      {...props}
    >
      {loading ? (
        <span className="mr-btn-spinner-wrap">
          <Loader2 className="mr-spinner animate-spin" size={size === 'sm' ? 14 : size === 'lg' ? 20 : 16} />
          <span>Processing...</span>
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

export { SecondaryButton, IconButton } from './SecondaryButton';
export default PrimaryButton;
