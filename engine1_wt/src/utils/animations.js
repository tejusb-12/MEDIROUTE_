/**
 * REUSABLE FRAMER MOTION ANIMATION PRESETS
 * Engine 1 — Web Technology (WT)
 * Designed for crisp, smooth 60fps micro-interactions
 */

export const pageTransitionVariants = {
  initial: {
    opacity: 0,
    y: 12,
  },
  animate: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.35,
      ease: [0.16, 1, 0.3, 1], // Custom smooth ease-out
      when: 'beforeChildren',
      staggerChildren: 0.08,
    },
  },
  exit: {
    opacity: 0,
    y: -8,
    transition: {
      duration: 0.2,
      ease: [0.4, 0, 1, 1],
    },
  },
};

export const cardEntranceVariants = {
  initial: {
    opacity: 0,
    y: 16,
    scale: 0.98,
  },
  animate: (index = 0) => ({
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      duration: 0.3,
      delay: index * 0.05,
      ease: [0.16, 1, 0.3, 1],
    },
  }),
  hover: {
    y: -3,
    transition: { duration: 0.2 },
  },
};

export const modalBackdropVariants = {
  initial: { opacity: 0 },
  animate: { opacity: 1, transition: { duration: 0.2 } },
  exit: { opacity: 0, transition: { duration: 0.15 } },
};

export const modalDialogVariants = {
  initial: { opacity: 0, scale: 0.95, y: 16 },
  animate: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: {
      duration: 0.25,
      ease: [0.16, 1, 0.3, 1],
    },
  },
  exit: {
    opacity: 0,
    scale: 0.96,
    y: 10,
    transition: { duration: 0.18 },
  },
};

export const drawerVariants = {
  initial: { x: '100%', opacity: 0.8 },
  animate: {
    x: 0,
    opacity: 1,
    transition: { duration: 0.3, ease: [0.16, 1, 0.3, 1] },
  },
  exit: {
    x: '100%',
    opacity: 0.8,
    transition: { duration: 0.24, ease: [0.4, 0, 0.2, 1] },
  },
};

export const toastVariants = {
  initial: { opacity: 0, y: 24, scale: 0.9 },
  animate: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { duration: 0.25, ease: [0.16, 1, 0.3, 1] },
  },
  exit: {
    opacity: 0,
    y: 16,
    scale: 0.95,
    transition: { duration: 0.2 },
  },
};

export const buttonTapVariants = {
  tap: { scale: 0.97 },
  hover: { scale: 1.01 },
};

