import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, X } from 'lucide-react';
import { PrimaryButton, SecondaryButton } from './PrimaryButton';
import { modalBackdropVariants, modalDialogVariants } from '../../utils/animations';
import './dialog.css';

export const ConfirmationDialog = ({
  isOpen = false,
  title = 'Confirm Action',
  description = 'Are you sure you want to proceed with this operation?',
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  confirmVariant = 'cyan', // cyan, danger
  loading = false,
  onConfirm,
  onCancel,
}) => {
  return (
    <AnimatePresence>
      {isOpen && (
        <div className="mr-dialog-portal">
          <motion.div
            className="mr-dialog-backdrop"
            variants={modalBackdropVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            onClick={onCancel}
          />
          <motion.div
            className="mr-dialog-container"
            variants={modalDialogVariants}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <div className="mr-dialog-header">
              <div className="mr-dialog-icon-wrap">
                <AlertTriangle size={20} className="mr-dialog-icon" />
              </div>
              <h3 className="mr-dialog-title">{title}</h3>
              <button className="mr-dialog-close" onClick={onCancel}>
                <X size={18} />
              </button>
            </div>

            <div className="mr-dialog-body">
              <p className="mr-dialog-description">{description}</p>
            </div>

            <div className="mr-dialog-footer">
              <SecondaryButton size="md" onClick={onCancel} disabled={loading}>
                {cancelLabel}
              </SecondaryButton>
              <PrimaryButton
                size="md"
                variant={confirmVariant}
                loading={loading}
                onClick={onConfirm}
              >
                {confirmLabel}
              </PrimaryButton>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};

export default ConfirmationDialog;

