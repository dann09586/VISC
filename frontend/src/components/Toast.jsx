import { useContext } from 'react';
import { ToastContext_ } from './ToastProvider';

export const useToast = () => {
  const ctx = useContext(ToastContext_);
  if (!ctx) throw new Error('useToast must be used inside <ToastProvider>');
  return ctx;
};
