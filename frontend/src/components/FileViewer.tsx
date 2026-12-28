"use client";

import { useState } from "react";
import { Modal } from "./Modal";

/** Safe file preview: PDFs/images via object URL; anything else is metadata only. */
export function FileViewer({ name, url }: { name: string; url?: string }) {
  const [open, setOpen] = useState(false);
  const isPreviewable = /\.(pdf|png|jpg|jpeg)$/i.test(name);
  return (
    <>
      <button type="button" className="btn btn-ghost" onClick={() => setOpen(true)}>
        عرض {name}
      </button>
      <Modal open={open} title={name} onClose={() => setOpen(false)}>
        {isPreviewable && url ? (
          /\.(png|jpe?g)$/i.test(name) ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={url} alt={name} style={{ maxWidth: "100%" }} />
          ) : (
            <iframe title={name} src={url} style={{ width: "100%", height: 480, border: 0 }} />
          )
        ) : (
          <p className="muted">لا توجد معاينة مباشرة لهذا النوع؛ نزّل الملف الأصلي من صفحة المستندات.</p>
        )}
      </Modal>
    </>
  );
}
