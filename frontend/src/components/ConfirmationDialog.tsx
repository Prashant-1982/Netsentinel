import { Modal } from "./Modal";

interface ConfirmationDialogProps {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  destructive?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmationDialog({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  destructive = false,
  onConfirm,
  onCancel,
}: ConfirmationDialogProps) {
  return (
    <Modal open={open} onClose={onCancel} title={title}>
      <p className="text-sm text-slate-400 mb-6">{message}</p>
      <div className="flex justify-end gap-3">
        <button
          onClick={onCancel}
          className="text-sm px-4 py-2 rounded-xl text-slate-400 hover:text-slate-200 hover:bg-line/5 transition-colors"
        >
          Cancel
        </button>
        <button
          onClick={onConfirm}
          className={`text-sm px-4 py-2 rounded-xl font-medium transition-colors ${
            destructive
              ? "bg-status-critical/90 hover:bg-status-critical text-white"
              : "bg-accent-500 hover:bg-accent-600 text-base-950"
          }`}
        >
          {confirmLabel}
        </button>
      </div>
    </Modal>
  );
}
