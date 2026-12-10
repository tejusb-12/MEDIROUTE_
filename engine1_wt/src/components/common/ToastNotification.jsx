import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from 'lucide-react';
import { toastVariants } from '../../utils/animations';
import './toast.css';

const ICONS = {
  success: CheckCircle2,
  error: AlertCircle,
  warning: AlertTriangle,
  info: Info,
};

export const ToastNotification = ({
  id,
  type = 'info', // success, error, warning, info
  title,
  message,
  onDismiss,
}) => {
  const Icon = ICONS[type] || Info;

  return (
    <motion.div
      variants={toastVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      className={`mr-toast mr-toast-${type}`}
      layout
    >
      <div className="mr-toast-icon-wrap">
        <Icon size={18} />
      </div>
      <div className="mr-toast-content">
        {title && <h5 className="mr-toast-title">{title}</h5>}
        <p className="mr-toast-message">{message}</p>
      </div>
      {onDismiss && (
        <button
          className="mr-toast-close"
          onClick={() => onDismiss(id)}
          aria-label="Dismiss toast"
        >
          <X size={15} />
        </button>
      )}
    </motion.div>
  );
};

export const ToastContainer = ({ toasts = [], onDismiss }) => {
  return (
    <div className="mr-toast-container">
      <AnimatePresence>
        {toasts.map((toast) => (
          <ToastNotification
            key={toast.id}
            {...toast}
            onDismiss={onDismiss}
          />
        ))}
      </AnimatePresence>
    </div>
  );
};

