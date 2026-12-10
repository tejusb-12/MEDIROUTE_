import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X } from 'lucide-react';
import { modalBackdropVariants, modalDialogVariants, drawerVariants } from '../../utils/animations';
import './modal.css';

export const Modal = ({
  isOpen = false,
  onClose,
  title,
  subtitle,
  children,
  maxWidth = '560px',
  footer,
  className = '',
}) => {
  return (
    <AnimatePresence>
      {isOpen && (
        <div className="mr-modal-portal">
          <motion.div
            className="mr-modal-backdrop"
            variants={modalBackdropVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            onClick={onClose}
          />
          <motion.div
            className={`mr-modal-dialog ${className}`}
            style={{ maxWidth }}
            variants={modalDialogVariants}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <div className="mr-modal-header">
              <div className="mr-modal-title-wrap">
                <h3 className="mr-modal-title">{title}</h3>
                {subtitle && <p className="mr-modal-subtitle">{subtitle}</p>}
              </div>
              <button className="mr-modal-close" onClick={onClose} aria-label="Close modal">
                <X size={18} />
              </button>
            </div>
            <div className="mr-modal-body">{children}</div>
            {footer && <div className="mr-modal-footer">{footer}</div>}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};

export const Drawer = ({
  isOpen = false,
  onClose,
  title,
  subtitle,
  children,
  width = '420px',
  footer,
  className = '',
}) => {
  return (
    <AnimatePresence>
      {isOpen && (
        <div className="mr-drawer-portal">
          <motion.div
            className="mr-modal-backdrop"
            variants={modalBackdropVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            onClick={onClose}
          />
          <motion.div
            className={`mr-drawer-panel ${className}`}
            style={{ width }}
            variants={drawerVariants}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <div className="mr-drawer-header">
              <div className="mr-drawer-title-wrap">
                <h3 className="mr-drawer-title">{title}</h3>
                {subtitle && <p className="mr-drawer-subtitle">{subtitle}</p>}
              </div>
              <button className="mr-modal-close" onClick={onClose} aria-label="Close drawer">
                <X size={18} />
              </button>
            </div>
            <div className="mr-drawer-body">{children}</div>
            {footer && <div className="mr-drawer-footer">{footer}</div>}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};

export default Modal;

