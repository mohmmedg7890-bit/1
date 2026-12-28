"use client";

/**
 * صفحة «الاستعلام»: عرض تفاعلي لدليل أوامر تشغيل Abu Ali AI.
 * المصدر: OPERATIONAL_COMMANDS_MD (مولّد من docs/OPERATIONAL_COMMANDS_v1.0.md).
 * بحث فوري برقم الأمر (ABU-001) أو بنصه، نسخ كل أمر، وتنزيل الملف الأصلي.
 */
import { useMemo, useState, type ReactNode } from "react";
import { OPERATIONAL_COMMANDS_MD } from "@/content/operational-commands";

type Block =
  | { kind: "quote"; text: string }
  | { kind: "para"; text: string }
  | { kind: "list"; items: string[] }
  | { kind: "table"; head: string[]; rows: string[][] };

interface CmdItem {
  code: string;
  title: string;
  blocks: Block[];
  copyText: string;
  search: string;
}

interface CmdSection {
  title: string;
  intro: Block[];
  items: CmdItem[];
}

/** تطبيع عربي خفيف للبحث: إزالة التشكيل وتوحيد الألفات والتاء المربوطة. */
function norm(s: string): string {
  return s
    .replace(/[\u064B-\u065F\u0670]/g, "")
    .replace(/[إأآٱ]/g, "ا")
    .replace(/ة/g, "ه")
    .replace(/ى/g, "ي")
    .toLowerCase();
}

function plain(blocks: Block[]): string {
  return blocks
    .map((b) => {
      if (b.kind === "list") return b.items.join("\n");
      if (b.kind === "table") return [b.head.join(" | "), ...b.rows.map((r) => r.join(" | "))].join("\n");
      return b.text;
    })
    .join("\n");
}

function parse(md: string): CmdSection[] {
  const sections: CmdSection[] = [];
  let section: CmdSection | null = null;
  let item: CmdItem | null = null;
  let started = false; // تخطي عنوان المستند وبياناته الأولى حتى أول قسم
  let quoteBuf: string[] = [];
  let listBuf: string[] = [];
  let paraBuf: string[] = [];
  let tableBuf: string[][] = [];

  const target = (): Block[] | null => {
    if (!section) return null;
    return item ? item.blocks : section.intro;
  };

  const flush = () => {
    const t = target();
    if (!t) {
      quoteBuf = []; listBuf = []; paraBuf = []; tableBuf = [];
      return;
    }
    if (quoteBuf.length) { t.push({ kind: "quote", text: quoteBuf.join(" ") }); quoteBuf = []; }
    if (listBuf.length) { t.push({ kind: "list", items: listBuf }); listBuf = []; }
    if (tableBuf.length) {
      const rows = tableBuf.filter((r) => !r.every((c) => /^:?-{2,}:?$/.test(c)));
      if (rows.length >= 2) t.push({ kind: "table", head: rows[0], rows: rows.slice(1) });
      else if (rows.length === 1) t.push({ kind: "para", text: rows[0].join(" | ") });
      tableBuf = [];
    }
    if (paraBuf.length) { t.push({ kind: "para", text: paraBuf.join(" ") }); paraBuf = []; }
  };

  for (const raw of md.split("\n")) {
    const line = raw.trim();
    if (line.startsWith("## ")) {
      flush();
      started = true;
      section = { title: line.slice(3).trim(), intro: [], items: [] };
      sections.push(section);
      item = null;
    } else if (line.startsWith("### ") && section) {
      flush();
      const heading = line.slice(4).trim();
      const m = heading.match(/^(ABU-\d+)\s*—\s*(.+)$/);
      item = {
        code: m ? m[1] : "",
        title: m ? m[2] : heading,
        blocks: [],
        copyText: "",
        search: "",
      };
      section.items.push(item);
    } else if (!started) {
      // عنوان المستند (H1) وسطرا البيانات يسبقان أول قسم — يُعرضان في ترويسة الصفحة
      continue;
    } else if (line === "") {
      flush();
    } else if (line.startsWith(">")) {
      paraBuf.length && flush();
      quoteBuf.push(line.replace(/^>\s?/, ""));
    } else if (line.startsWith("- ")) {
      if (quoteBuf.length || paraBuf.length) flush();
      listBuf.push(line.slice(2));
    } else if (line.startsWith("|")) {
      if (quoteBuf.length || listBuf.length || paraBuf.length) flush();
      const cells = line.replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      tableBuf.push(cells);
    } else {
      if (quoteBuf.length || listBuf.length || tableBuf.length) flush();
      paraBuf.push(line);
    }
  }
  flush();

  for (const s of sections) {
    for (const it of s.items) {
      const quotes = it.blocks.filter((b) => b.kind === "quote").map((b) => (b as { text: string }).text);
      it.copyText = quotes.length ? quotes.join("\n\n") : `${it.title}\n${plain(it.blocks)}`.trim();
      it.search = norm(`${it.code} ${it.title} ${plain(it.blocks)} ${s.title}`);
    }
  }
  return sections;
}

/** تنسيق داخلي خفيف: **عريض** و `كود`. */
function inline(text: string): ReactNode {
  const parts: ReactNode[] = [];
  const re = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith("**")) parts.push(<strong key={i++}>{tok.slice(2, -2)}</strong>);
    else parts.push(<code key={i++} dir="ltr">{tok.slice(1, -1)}</code>);
    last = m.index + tok.length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return <>{parts}</>;
}

function Blocks({ blocks }: { blocks: Block[] }) {
  return (
    <>
      {blocks.map((b, i) => {
        if (b.kind === "quote") return <blockquote key={i} className="cmd-quote">{inline(b.text)}</blockquote>;
        if (b.kind === "list")
          return (
            <ul key={i} className="cmd-list">
              {b.items.map((it, j) => <li key={j}>{inline(it)}</li>)}
            </ul>
          );
        if (b.kind === "table")
          return (
            <div key={i} className="cmd-table-wrap">
              <table className="data">
                <thead><tr>{b.head.map((c, j) => <th key={j}>{inline(c)}</th>)}</tr></thead>
                <tbody>
                  {b.rows.map((r, j) => (
                    <tr key={j}>{r.map((c, k) => <td key={k}>{inline(c)}</td>)}</tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        return <p key={i}>{inline(b.text)}</p>;
      })}
    </>
  );
}

async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch { ok = false; }
    ta.remove();
    return ok;
  }
}

function downloadMd() {
  const blob = new Blob([OPERATIONAL_COMMANDS_MD], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "Abu-Ali-AI-Operational-Commands-v1.0.md";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function CommandsGuide() {
  const sections = useMemo(() => parse(OPERATIONAL_COMMANDS_MD), []);
  const [query, setQuery] = useState("");
  const [copied, setCopied] = useState("");
  const total = useMemo(() => sections.reduce((n, s) => n + s.items.length, 0), [sections]);

  const q = norm(query.trim());
  const visible = sections
    .map((s) => {
      if (!q) return s;
      const sectionHit = norm(s.title).includes(q);
      const introHit = sectionHit || norm(plain(s.intro)).includes(q);
      const items = sectionHit ? s.items : s.items.filter((it) => it.search.includes(q));
      return { ...s, items, __introHit: introHit };
    })
    .filter((s) => !q || s.items.length > 0 || (s as unknown as { __introHit: boolean }).__introHit);
  const shown = visible.reduce((n, s) => n + s.items.length, 0);

  const doCopy = async (key: string, text: string) => {
    if (await copyToClipboard(text)) {
      setCopied(key);
      window.setTimeout(() => setCopied((c) => (c === key ? "" : c)), 1600);
    }
  };

  const copyBtn = (key: string, text: string, label = "نسخ الأمر") => (
    <button type="button" className="btn btn-ghost cmd-copy" onClick={() => void doCopy(key, text)}>
      {copied === key ? "تم النسخ ✓" : label}
    </button>
  );

  return (
    <>
      <div className="glass-card cmd-toolbar">
        <input
          className="cmd-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="ابحث برقم الأمر (ABU-001) أو بكلمة من نص الأمر…"
          aria-label="بحث في أوامر التشغيل"
        />
        <span className="muted">
          {q ? `${shown} من ${total}` : `${total}`} أمرًا في {sections.length} قسمًا
        </span>
        <button type="button" className="btn" onClick={downloadMd}>
          تنزيل الملف الأصلي
        </button>
      </div>

      {visible.length === 0 && (
        <section className="glass-card">
          <p style={{ margin: 0 }}>لا نتائج مطابقة — جرّب كلمة أخرى أو رقم أمر مثل <span dir="ltr">ABU-049</span>.</p>
        </section>
      )}

      {visible.map((s) => {
        const introQuote = s.intro.find((b) => b.kind === "quote") as { text: string } | undefined;
        return (
          <section key={s.title} className="cmd-section">
            <h2 className="cmd-h2">
              {s.title}
              {s.items.length > 0 && <span className="badge">{s.items.length} أمر</span>}
            </h2>

            {s.intro.length > 0 && (
              <div className="glass-card cmd-intro">
                <Blocks blocks={s.intro} />
                {introQuote && (
                  <div className="cmd-foot">{copyBtn(`intro-${s.title}`, introQuote.text)}</div>
                )}
              </div>
            )}

            {s.items.length > 0 && (
              <div className="cmd-grid">
                {s.items.map((it) => (
                  <article key={`${it.code}-${it.title}`} className="glass-card cmd-card">
                    <div className="cmd-head">
                      <h3 className="cmd-h3">
                        {it.code && (
                          <span className="badge" dir="ltr">{it.code}</span>
                        )}
                        {it.title}
                      </h3>
                      {copyBtn(it.code || it.title, it.copyText)}
                    </div>
                    <Blocks blocks={it.blocks} />
                  </article>
                ))}
              </div>
            )}
          </section>
        );
      })}
    </>
  );
}
