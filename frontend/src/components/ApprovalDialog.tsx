"use client";

import { useState } from "react";
import { Modal } from "./Modal";
import { MoneyInput } from "./MoneyInput";

/** Human approval with a frozen snapshot: the approver sees exactly what
 *  will be executed; any payload change invalidates the approval. */
export function ApprovalDialog({
  open,
  title,
  amount,
  snapshotHash,
  onConfirm = () => undefined,
  onClose = () => undefined,
}: {
  open: boolean;
  title: string;
  amount: string;
  snapshotHash: string;
  onConfirm?: (note: string) => void;
  onClose?: () => void;
}) {
  const [note, setNote] = useState("");
  const [confirmAmount, setConfirmAmount] = useState("");
  return (
    <Modal open={open} title={title} onClose={onClose}>
      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        <p className="muted">
          الاعتماد يجمّد محتوى الإجراء. أي تغيير في البيانات يُبطل هذا الاعتماد ويتطلب إعادة اعتماد.
        </p>
        <MoneyInput label="المبلغ المراد اعتماده" value={confirmAmount} onChange={setConfirmAmount} />
        <p style={{ margin: 0 }}>
          بصمة اللقطة: <code dir="ltr">{snapshotHash || "—"}</code>
        </p>
        <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
          <span>ملاحظة المراجع</span>
          <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} />
        </label>
        <div style={{ display: "flex", gap: "0.5rem", justifyContent: "flex-end" }}>
          <button type="button" className="btn btn-ghost" onClick={onClose}>إلغاء</button>
          <button
            type="button"
            className="btn"
            disabled={amount !== "" && confirmAmount !== amount}
            onClick={() => onConfirm(note)}
          >
            اعتماد نهائي
          </button>
        </div>
      </div>
    </Modal>
  );
}
